"""Guilda, Fase 5 (e Fase C2): a jornada de um herói novo de E até S, pela API.

O narrador é roteirizado (só conta a cena e pede um teste) e os dados saem no máximo: o resultado não
depende da sorte. O motor decide tudo: marcos, conclusão, XP, feitos, trava de rank e reavaliação.
"""

import json

import httpx
import pytest

from app import guilda
from app.config import Settings
from app.contratos import CONTRATOS
from app.engine import prova
from app.factory import create_app
from app.llm import FakeGateway, Piece
from app.missions import CATALOG
from tests.test_fase0_missao_farol import dados_no_maximo  # noqa: F401 (fixture)

pytestmark = pytest.mark.guilda

FICHA = {"nome": "Lume Cardoso", "origem": "Vale", "arquetipo": "Errante", "conceito": "aprendiz da Guilda",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}


class NarradorDeContrato(FakeGateway):
    """Para cada ação, pede um teste fácil de persuasão e marca o próximo marco pendente do roteiro."""

    def __init__(self):
        super().__init__()
        self.roteiro = None

    def _proximo(self):
        if self.roteiro is None:
            return {}
        feitos = self.feitos
        for chave, rotulo, tipo in self.roteiro.markers:
            if chave not in feitos:
                return {chave: (f"Decide: {rotulo.lower()}" if tipo == "final" else True)}
        return {}

    def _vez_do_chefe(self):
        """O próximo marco é o chefe: o jogador luta (o chefe não se pula, app/engine/chefe.py)."""
        if self.roteiro is None:
            return False
        pendentes = [tipo for chave, _rotulo, tipo in self.roteiro.markers if chave not in self.feitos]
        return bool(pendentes) and pendentes[0] == "inimigo"

    async def stream(self, route, messages, *, expect="prose", temperature=None):
        self.calls.append((route, messages))
        marcos = self._proximo()
        estado = {"beat": "A cena avança.", "marcos": marcos}
        if self.roteiro is not None and any(k == self.roteiro.markers[-1][0] for k in marcos):
            estado["objetivoStatus"] = "concluida"  # o desfecho: o motor confere os marcos antes de aceitar
        if expect == "json":
            teste = {"tipo": "pericia", "atributo": "essencia", "pericia": "persuasao", "dificuldade": "facil",
                     "vantagem": "nenhuma"}
            intencao = "agir"
            if self._vez_do_chefe():
                teste, intencao = {"tipo": "ataque", "atributo": "forca", "pericia": "", "dificuldade": "medio",
                                   "vantagem": "nenhuma"}, "atacar"
            yield Piece(text=json.dumps({"intencao": intencao, "teste": teste,
                                         "riscos": {"falha": "nenhum", "condicao_na_falha": None},
                                         "ganchos": {"sucesso": "", "falha": ""},
                                         "narrativa": {"cena": "", "sucesso": "A cena avança.", "falha": "A cena avança."},
                                         "estado": estado}, ensure_ascii=False), model="fake")
            return
        yield Piece(text=f"<narrativa>\nA cena avança.\n</narrativa>\n<estado>\n{json.dumps(estado)}\n</estado>", model="fake")


def _fala(roteiro, feitos, i):
    """O jogador convence quem está na cena; na vez do chefe, luta com ele. O chefe não se pula e só se deixa
    convencer com um 20 natural (app/engine/chefe.py, PR #227): na mesa, quase sempre é na luta, que paga o XP cheio.
    Convencer todos os chefes (25% a menos) não é a conta do balanceamento."""
    for chave, rotulo, tipo in roteiro.markers:
        if chave not in feitos:
            if tipo == "inimigo" and getattr(roteiro, "final_enemy", None):
                # Pelo nome, como o jogador escreve (o nome curto da Roca não casava dentro da tupla da ficha).
                return f"Ataco {roteiro.final_enemy[1]} com a espada ({i})."
            if tipo == "final":
                # Fase 2, item 10: a decisão final só credita com a escolha dita pelo jogador.
                return f"Decido: {rotulo.lower()} ({i})."
            # Fase 2, item 15: o marco só vem da ação que mira ele (citando o objetivo ou no lugar dele).
            return f"Convenço quem está aqui a me ajudar: {rotulo.lower()} ({i})."
    return f"Convenço quem está aqui a me ajudar ({i})."


DIA = 86400


class Jornada:
    def __init__(self, tmp_path):
        self.agora = 1_800_000_000
        self.app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"),
                              now=lambda: self.agora)
        self.narrador = NarradorDeContrato()
        self.narrador.feitos = set()
        self.app.state.narrator.gateway = self.app.state.gateway = self.narrador
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://test")
        self.h = {}
        self.diario = []
        self.dias_de_cota = 0

    async def entrar(self, cadastro=False):
        rota = "/api/cadastro" if cadastro else "/api/entrar"
        token = (await self.client.post(rota, json={"usuario": "lume_teste", "senha": "segredo"})).json()["token"]
        self.h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}

    async def turno(self, url, **corpo):
        r = await self.client.post(url, headers=self.h, json=corpo)
        if r.status_code == 402 and r.json().get("codigo") == "cota":
            # Os turnos do dia acabaram: como um jogador de verdade, volta no dia seguinte e segue a mesma missão.
            self.agora += DIA
            self.dias_de_cota += 1
            await self.entrar()
            r = await self.client.post(url, headers=self.h, json=corpo)
        assert r.status_code == 200, r.text
        return r.json()

    async def abertura(self, pid):
        """Portão do jogador novo: a primeira missão (o Farol) vem antes da Prova."""
        r = await self.jogar(pid, "farol-de-vespera")
        self.narrador.roteiro = None
        return r

    async def prova(self, pid):
        self.narrador.roteiro = None
        saga = (await self.client.post("/api/sagas", headers=self.h,
                                       json={"personagemId": pid, "roteiroId": prova.PROVA_ID})).json()
        url = f"/api/sagas/{saga['id']}/turnos"
        await self.turno(url, abertura=True)
        await self.turno(url, texto="Cumprimento Quitéria.")
        await self.turno(url, texto="Faço a tentativa.")
        for _ in range(prova.RODADAS_BONECO + 1):
            r = await self.turno(url, texto="Ataco o Boneco de Aferição com a espada.")
            if r["mundo"]["progressoConclusao"].get("provaCombate"):
                break
        r = await self.turno(url, texto="Levanto a viga e protejo o recruta primeiro.")
        assert r["mundo"]["objetivoStatus"] == "concluida"

    async def jogar(self, pid, roteiro_id):
        roteiro = CATALOG.get(roteiro_id)
        if roteiro is None:
            from app.rotina import ROTINAS

            roteiro = ROTINAS[roteiro_id]
        r = await self.client.post("/api/sagas", headers=self.h, json={"personagemId": pid, "roteiroId": roteiro_id})
        assert r.status_code == 200, (roteiro_id, r.text)
        url = f"/api/sagas/{r.json()['id']}/turnos"
        self.narrador.roteiro, self.narrador.feitos = roteiro, set()
        await self.turno(url, abertura=True)
        for i in range(30):
            r = await self.turno(url, texto=_fala(roteiro, self.narrador.feitos, i))
            self.narrador.feitos = {k for k, v in (r["mundo"].get("progressoConclusao") or {}).items() if v}
            if r["mundo"].get("objetivoStatus") == "concluida":
                return r
        raise AssertionError(f"{roteiro_id} não concluiu: {r['mundo'].get('progressoConclusao')}")

    async def reavaliar_se_der(self, pid):
        while (await self.client.get(f"/api/personagens/{pid}/cidade", headers=self.h)).json()["guilda"]["reavaliacaoDisponivel"]:
            r = (await self.client.post(f"/api/personagens/{pid}/guilda/reavaliar", headers=self.h)).json()
            assert r["mudou"]
            self.diario.append(f"rank {r['de']} -> {r['rank']}")


@pytest.mark.asyncio
async def test_jornada_de_e_ate_s_pela_api(tmp_path, dados_no_maximo, monkeypatch):  # noqa: F811
    # O jogador de mentira fecha cada missão com o mínimo de turnos; um jogador de verdade joga a cena. A conta
    # aqui é da tabela por rank e do teto diário, não do XP proporcional aos turnos (Fase 1d), que fica de fora.
    from app import progressao

    monkeypatch.setattr(progressao, "TURNOS_PARA_CHEIO", {k: 1 for k in progressao.TURNOS_PARA_CHEIO})
    j = Jornada(tmp_path)
    await j.entrar(cadastro=True)
    pid = (await j.client.post("/api/personagens", headers=j.h, json=FICHA)).json()["id"]
    try:
        await j.abertura(pid)
        await j.prova(pid)
        g = (await j.client.get(f"/api/personagens/{pid}/guilda", headers=j.h)).json()
        assert g["rank"] == "E"
        feitos, dias, rotinas = set(), 0, 0
        rotinas_ate, dias_ate = {}, {}
        for _passo in range(1500):
            await j.reavaliar_se_der(pid)
            g = (await j.client.get(f"/api/personagens/{pid}/guilda", headers=j.h)).json()
            if g["rank"] not in rotinas_ate:
                rotinas_ate[g["rank"]], dias_ate[g["rank"]] = rotinas, dias + j.dias_de_cota
            if g["rank"] == "S":
                break
            quadro = (await j.client.get(f"/api/missoes?personagemId={pid}", headers=j.h)).json()["missoes"]
            # Só o conteúdo da Guilda: contratos e rotina (as sagas e missões de sempre têm testes próprios).
            novas = sorted((m for m in quadro if m.get("contrato") and m["id"] not in feitos
                            and m["id"] != prova.PROVA_ID and m.get("liberada", True)),
                           key=lambda m: (m.get("nivelSugerido") or 1, m["id"]))
            if novas:
                await j.jogar(pid, novas[0]["id"])
                feitos.add(novas[0]["id"])
                j.diario.append(f"concluiu {novas[0]['id']}")
                continue
            rotina = next((m for m in quadro if m.get("rotina") and m.get("rotinaRestantesHoje", 0) > 0), None)
            if rotina is not None:
                await j.jogar(pid, rotina["id"])
                rotinas += 1
                continue
            j.agora += DIA  # o dia vira: nova oferta de rotina
            dias += 1
            await j.entrar()
        ficha = (await j.client.get(f"/api/personagens/{pid}/cidade", headers=j.h)).json()
        g = (await j.client.get(f"/api/personagens/{pid}/guilda", headers=j.h)).json()
        print("\n".join(j.diario[-40:]))
        print(f"FIM: rank {g['rank']}, contratos {sorted(feitos)}, rotinas {rotinas}, "
              f"dias {dias + j.dias_de_cota}, rotinas até cada rank {rotinas_ate}, dias até cada rank {dias_ate}")
        assert g["rank"] == "S"
        # Subiu uma letra por vez (sozinha desde o cartão 417, ou pela reavaliação) e nunca caiu.
        assert [(x["de"], x["para"]) for x in g["historico"]] == [
            (None, "E"), ("E", "D"), ("D", "C"), ("C", "B"), ("B", "A"), ("A", "S")]
        # Para A: os contratos B e o chefe de um deles. Para S: os contratos A e o chefe de um deles.
        assert {"contrato-poco-segundo", "contrato-torres-de-cinza", "contrato-lote-sem-mundo",
                "contrato-caderno-de-cinzas"} <= feitos
        assert {"contrato-fenda-rubra", "contrato-cartas-ao-ontem", "contrato-estalagem-sem-nome"} <= feitos
        assert ficha["guilda"]["rank"] == "S"
        # O contrato S só abre depois do rank S: é o fim de jogo, não o degrau.
        assert "contrato-cacada-do-rasgo" not in feitos
        # Balanceamento (Fases 5 e C2): a conta de docs/guilda-balanceamento.md. Se mudar muito, refazer a conta.
        # Fase 1d (18/12): com o XP 40% menor e o teto por faixa, a jornada leva umas 111 rotinas até o A e uns 74
        # dias até o S (eram até 80 rotinas). O S fica dentro do ritmo-alvo do pesado (nível 20 entre 55 e 75 dias).
        assert 80 <= rotinas_ate["A"] <= 140, rotinas_ate
        assert rotinas_ate["S"] - rotinas_ate["A"] <= 130, rotinas_ate
        assert 45 <= dias_ate["S"] <= 90, dias_ate
    finally:
        await j.client.aclose()
        j.app.state.store.close()


def test_boneco_superado_sem_luta_fecha_a_segunda_prova():
    """Playtest da Fase 5: o árbitro tratou "convenço o boneco" como acordo, o motor aceitou o inimigo como
    superado e a Prova ficava parada no combate para sempre."""
    world = prova.preparar({"roteiroId": prova.PROVA_ID, "progressoConclusao": {}, "vida": 10}, {"nivel": 1})
    world["prova"]["etapa"] = "combate"
    world["inimigos"][0].update({"ativo": False, "superado": True})
    prova.depois(world, {"linhas": []})
    assert world["prova"]["etapa"] == "decisao"
    assert world["prova"]["resultados"]["combate"] == "superou" and world["prova"]["pontos"]["combate"] == 2


@pytest.mark.asyncio
async def test_um_contrato_de_ponta_a_ponta(tmp_path, dados_no_maximo):  # noqa: F811
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    narrador = NarradorDeContrato()
    narrador.feitos = set()
    app.state.narrator.gateway = app.state.gateway = narrador
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "lume_teste", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        pid = (await client.post("/api/personagens", headers=h, json=FICHA)).json()["id"]
        roteiro = CONTRATOS[0]

        def mutate(sheet, _s):
            sheet["guilda"] = {**(sheet.get("guilda") or {}), "rank": "E", "ultimaAvaliacao": 1}
            return {"ok": True}

        with app.state.store.transaction() as db:
            uid = db.execute("SELECT user_id FROM characters WHERE id = ?", (pid,)).fetchone()["user_id"]
        app.state.store.mutate_character(uid, pid, mutate)
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": roteiro.id})).json()
        url = f"/api/sagas/{saga['id']}/turnos"
        narrador.roteiro = roteiro
        await client.post(url, headers=h, json={"abertura": True})
        for i in range(30):
            r = (await client.post(url, headers=h, json={"texto": _fala(roteiro, narrador.feitos, i)})).json()
            narrador.feitos = {k for k, v in (r["mundo"].get("progressoConclusao") or {}).items() if v}
            if r["mundo"].get("objetivoStatus") == "concluida":
                break
        assert r["mundo"]["objetivoStatus"] == "concluida"
        # Fase 2, Frente C: a conclusão jogada pela API traz a revelação montada pelo servidor.
        rec = r["mundo"]["recompensa"]
        assert rec["xp"]["ganho"] > 0 and rec["xp"]["total"] >= rec["xp"]["ganho"] and rec["runas"]["ganho"] > 0
        assert rec["diamantes"] is None or rec["diamantes"]["origem"]
        assert all(i["origem"] and i["raridade"] for i in rec["itens"])
    app.state.store.close()
