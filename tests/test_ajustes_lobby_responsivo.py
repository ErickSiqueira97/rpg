"""Ajustes do lobby responsivo (dez/2026).

2) Campanha em grupo "zumbi": o último que sai encerra a campanha (sai do contador do painel); quem
   sobra sozinho escolhe encerrar ou continuar (a mesa não trava); 30 min sem ação encerra.
3) A abertura aparece uma vez só no log: a narração da rodada 1 que reconta a abertura perde os
   parágrafos repetidos (sem nova chamada: continua 1 narração por rodada).
5) Entrar duas vezes pelo código não posta "entrou pelo código" de novo.
7) A resposta da rodada em grupo traz provedor, modelo e motivo (quando houve fallback), como o
   turno solo, que agora também preenche provedor e motivo.
1, 4, 6) Proteção contra rolagem horizontal, "Taro (usuário)" e avisos fora da navegação (estáticos).
"""

from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.grupo import CAMPANHA_INATIVA_SEGUNDOS, _sem_repeticao
from app.llm import USO_DO_TURNO, Piece, resumo_da_ia

RAIZ = Path(__file__).resolve().parents[1]
HISTORIA = "grupo-corvo-marinho"
SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}
ABERTURA = ("A maré baixa deixa à mostra o casco do Corvo-Marinho, deitado de lado na Praia dos Ossos. "
            "Gaivotas brigam sobre as tábuas e o cheiro de sal e piche toma conta da areia molhada. "
            "Ao longe, os saqueadores acendem uma fogueira e contam as horas até a maré cheia.")


class Clock:
    def __init__(self):
        self.t = 1_800_000_000

    def __call__(self):
        return self.t


@pytest.fixture
async def mesa(tmp_path):
    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=clock)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        players = {}
        # Três heróis com o MESMO nome, em contas diferentes (o caso "Faltam: Taro, Taro, Taro").
        for name in ("novato_solo11", "novato_solo12", "novato_solo13", "lia"):
            token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
            headers = {"Authorization": f"Bearer {token}"}
            character = (await client.post("/api/personagens", headers=headers, json={**SHEET, "nome": "Taro"})).json()
            players[name] = {"h": headers, "c": character["id"]}
        yield client, players, clock, app
    app.state.store.close()


async def _post(client, p, quem, url, corpo=None):
    return await client.post(url, headers=p[quem]["h"], json=corpo or {})


async def _iniciada(client, p, convidados=("novato_solo12", "novato_solo13")):
    criada = await _post(client, p, "novato_solo11", "/api/grupos",
                         {"historiaId": HISTORIA, "personagemId": p["novato_solo11"]["c"], "convidados": list(convidados)})
    gid = criada.json()["id"]
    # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
    assert (await _post(client, p, "novato_solo11", f"/api/grupos/{gid}/aceitar", {"personagemId": p["novato_solo11"]["c"]})).status_code == 200
    for nome in convidados:
        assert (await _post(client, p, nome, f"/api/grupos/{gid}/aceitar", {"personagemId": p[nome]["c"]})).status_code == 200
    iniciada = await _post(client, p, "novato_solo11", f"/api/grupos/{gid}/iniciar")
    assert iniciada.status_code == 200, iniciada.text
    return gid


def _contador(app):
    return app.state.grupos.contadores_admin()["campanhasGrupo"]


# --------------------------------------------------------------------------- 2) campanha zumbi


@pytest.mark.asyncio
async def test_ultimo_que_sai_encerra_a_campanha_e_sai_do_painel(mesa):
    client, p, _clock, app = mesa
    gid = await _iniciada(client, p, convidados=("novato_solo12",))
    assert _contador(app) == 1
    assert (await _post(client, p, "novato_solo11", f"/api/grupos/{gid}/sair")).status_code == 200
    assert _contador(app) == 1  # ainda tem 1 jogador na mesa
    assert (await _post(client, p, "novato_solo12", f"/api/grupos/{gid}/sair")).status_code == 200
    estado, resultado = app.state.store._db.execute("SELECT state, resultado FROM grupos WHERE id = ?", (gid,)).fetchone()
    assert (estado, resultado) == ("encerrado", "abandonada")
    assert _contador(app) == 0


@pytest.mark.asyncio
async def test_campanha_sem_ninguem_na_mesa_e_encerrada_ao_contar(mesa):
    """Campanhas que já ficaram zumbis antes deste ajuste (todos 'saiu') saem do contador na próxima leitura."""
    client, p, _clock, app = mesa
    gid = await _iniciada(client, p, convidados=("novato_solo12",))
    with app.state.store._lock, app.state.store._db:
        app.state.store._db.execute("UPDATE grupo_membros SET state = 'saiu' WHERE grupo_id = ?", (gid,))
    assert _contador(app) == 0


@pytest.mark.asyncio
async def test_quem_sobra_sozinho_escolhe_continuar_ou_encerrar(mesa):
    client, p, _clock, app = mesa
    gid = await _iniciada(client, p, convidados=("novato_solo12",))
    # O anfitrião sai: o outro vira anfitrião e vê a escolha.
    await _post(client, p, "novato_solo11", f"/api/grupos/{gid}/sair")
    visto = (await client.get(f"/api/grupos/{gid}", headers=p["novato_solo12"]["h"])).json()
    assert visto["sozinho"] is True and visto["sozinhoDecidido"] is False and visto["anfitriao"] is True
    # Continuar: a mesa não trava, a ação dele sozinho fecha a rodada.
    cont = await _post(client, p, "novato_solo12", f"/api/grupos/{gid}/sozinho", {"escolha": "continuar"})
    assert cont.status_code == 200 and cont.json()["sozinhoDecidido"] is True
    rodada = await _post(client, p, "novato_solo12", f"/api/grupos/{gid}/acao", {"texto": "Examino o casco", "pronto": True})
    assert rodada.json()["rodada"] == 2
    # Encerrar: status finalizada e fora do painel.
    fim = await _post(client, p, "novato_solo12", f"/api/grupos/{gid}/sozinho", {"escolha": "encerrar"})
    assert fim.status_code == 200 and fim.json()["estado"] == "encerrado" and fim.json()["resultado"] == "encerrada"
    assert _contador(app) == 0


@pytest.mark.asyncio
async def test_sozinho_so_vale_com_um_jogador(mesa):
    client, p, _clock, _app = mesa
    gid = await _iniciada(client, p)
    r = await _post(client, p, "novato_solo11", f"/api/grupos/{gid}/sozinho", {"escolha": "encerrar"})
    assert r.status_code == 409 and r.json()["codigo"] == "nao_sozinho"


@pytest.mark.asyncio
async def test_quem_sai_por_ultimo_a_ficar_pronto_nao_trava_a_rodada(mesa):
    client, p, _clock, _app = mesa
    gid = await _iniciada(client, p)
    await _post(client, p, "novato_solo11", f"/api/grupos/{gid}/acao", {"texto": "Examino o casco", "pronto": True})
    await _post(client, p, "novato_solo12", f"/api/grupos/{gid}/acao", {"texto": "Vigio a praia", "pronto": True})
    # Faltava só o novato_solo13, que sai: a rodada é narrada com quem ficou.
    await _post(client, p, "novato_solo13", f"/api/grupos/{gid}/sair")
    visto = (await client.get(f"/api/grupos/{gid}", headers=p["novato_solo11"]["h"])).json()
    assert visto["rodada"] == 2 and visto["estado"] == "ativo"


@pytest.mark.asyncio
async def test_trinta_minutos_sem_acao_pausa_e_guarda_o_pronto(mesa):
    # Fase 1d: a mesa parada não morre mais. Pausa com o estado salvo, sai do contador de campanhas rodando
    # e o pronto que não foi narrado fica guardado para a retomada (cartão 353).
    client, p, clock, app = mesa
    gid = await _iniciada(client, p)
    await _post(client, p, "novato_solo11", f"/api/grupos/{gid}/acao", {"texto": "Examino o casco", "pronto": True})
    store = app.state.store
    uid = store.user_by_username("novato_solo11").id
    dia = store._db.execute("SELECT turno_dia FROM grupo_acoes WHERE grupo_id = ? AND user_id = ?", (gid, uid)).fetchone()[0]
    usados = store.daily_turns(uid, dia)
    clock.t += CAMPANHA_INATIVA_SEGUNDOS - 60
    assert _contador(app) == 1  # 29 min: ainda rodando
    clock.t += 120
    assert _contador(app) == 0
    assert app.state.grupos.contadores_admin()["campanhasPausadas"] == 1
    visto = (await client.get(f"/api/grupos/{gid}", headers=p["novato_solo12"]["h"])).json()
    assert visto["estado"] == "ativo" and visto["pausa"]["motivo"] == "inativa" and visto["resultado"] == ""
    assert any("pausada depois de 30 minutos" in m["texto"] and m["texto"].endswith("da mesma rodada.")
               for m in visto["mensagens"])  # a mensagem inteira, sem corte
    # Cartão 353 (substitui o contrato da fase 1d, que devolvia o turno): "tudo fica salvo" vale também para o
    # pronto que não foi narrado. Ele segue pronto e pago, e a retomada narra a rodada dele.
    linha = store._db.execute("SELECT pronto, turno_dia FROM grupo_acoes WHERE grupo_id = ? AND user_id = ?", (gid, uid)).fetchone()
    assert (linha[0], linha[1]) == (1, dia)
    assert store.daily_turns(uid, dia) == usados


@pytest.mark.asyncio
async def test_acao_mantem_a_campanha_viva(mesa):
    client, p, clock, app = mesa
    gid = await _iniciada(client, p)
    clock.t += CAMPANHA_INATIVA_SEGUNDOS - 60
    await _post(client, p, "novato_solo12", f"/api/grupos/{gid}/acao", {"texto": "Rascunho", "pronto": False})
    clock.t += CAMPANHA_INATIVA_SEGUNDOS - 60
    assert _contador(app) == 1


# --------------------------------------------------------------------------- 3) abertura única


def test_sem_repeticao_tira_paragrafo_que_reconta_a_abertura():
    variacao = ABERTURA.replace("brigam sobre", "disputam").replace("toma conta da", "cobre a")
    nova = variacao + "\nRizzo sobe no casco e acha o diário de bordo preso entre duas tábuas."
    assert _sem_repeticao(nova, [ABERTURA]) == "Rizzo sobe no casco e acha o diário de bordo preso entre duas tábuas."
    # Tudo novo: nada muda.
    assert _sem_repeticao("Sasa conversa com os saqueadores.", [ABERTURA]) == "Sasa conversa com os saqueadores."


class _GatewayRepeteAbertura:
    """Narrador que, na rodada 1, devolve a abertura de novo antes da cena nova (o bug do log)."""

    def __init__(self, base):
        self.base, self.calls = base, []

    async def complete_json(self, *a, **kw):
        return await self.base.complete_json(*a, **kw)

    async def stream(self, route, messages, *, expect="prose", temperature=None, **kw):
        self.calls.append((route, messages))
        if expect == "json":
            async for piece in self.base.stream(route, messages, expect=expect, temperature=temperature):
                yield piece
            return
        pedido = messages[-1]["content"]
        cena = ABERTURA if "<abertura>" in pedido else ABERTURA + "\nO grupo se espalha pela praia e o casco range sob o vento."
        yield Piece(text=f"<narrativa>\n{cena}\n</narrativa>\n<estado>\n{{\"beat\":\"b\"}}\n</estado>", model="fake-free")


@pytest.mark.asyncio
async def test_abertura_aparece_uma_vez_no_log_da_rodada_1(mesa):
    client, p, _clock, app = mesa
    gateway = _GatewayRepeteAbertura(app.state.gateway)
    app.state.grupos.narrator.gateway = gateway
    gid = await _iniciada(client, p, convidados=("novato_solo12",))
    narr_antes = sum(1 for _r, m in gateway.calls if "<abertura>" in m[-1]["content"] or "RODADA" in m[-1]["content"])
    await _post(client, p, "novato_solo11", f"/api/grupos/{gid}/acao", {"texto": "Examino o casco", "pronto": True})
    mesa_ = (await _post(client, p, "novato_solo12", f"/api/grupos/{gid}/acao", {"texto": "Vigio a praia", "pronto": True})).json()
    narracoes = [m["texto"] for m in mesa_["mensagens"] if m["papel"] == "narrador"]
    assert len(narracoes) == 2
    log = "\n".join(narracoes)
    assert log.count("A maré baixa deixa à mostra") == 1
    assert narracoes[1] == "O grupo se espalha pela praia e o casco range sob o vento."
    # Continua 1 chamada de narração por rodada (sem reescrita).
    narr_depois = sum(1 for _r, m in gateway.calls if "<abertura>" in m[-1]["content"] or "RODADA" in m[-1]["content"])
    assert narr_depois - narr_antes == 1


def test_front_nao_redesenha_a_mesma_narracao():
    js = (RAIZ / "static" / "grupo.js").read_text(encoding="utf-8")
    assert "narracoesVistas" in js and "narracoesVistas.has(chave)" in js


# --------------------------------------------------------------------------- 4) heróis de mesmo nome se distinguem


@pytest.mark.asyncio
async def test_herois_de_nome_igual_trazem_o_usuario(mesa):
    client, p, _clock, _app = mesa
    gid = await _iniciada(client, p)
    await _post(client, p, "novato_solo11", f"/api/grupos/{gid}/acao", {"texto": "Examino", "pronto": True})
    await _post(client, p, "novato_solo12", f"/api/grupos/{gid}/acao", {"texto": "Vigio", "pronto": True})
    mesa_ = (await _post(client, p, "novato_solo13", f"/api/grupos/{gid}/acao", {"texto": "Corro", "pronto": True})).json()
    assert {(j["nome"], j["usuario"]) for j in mesa_["jogadores"]} == {("Taro", "novato_solo11"), ("Taro", "novato_solo12"), ("Taro", "novato_solo13")}
    jogadas = [m for m in mesa_["mensagens"] if m["papel"] == "jogador"]
    assert [m["usuario"] for m in jogadas] == ["novato_solo11", "novato_solo12", "novato_solo13"]
    # Auditoria de UX de 23/12 (A10): a tela distingue os homônimos pelo assento ("Taro (2º assento)"), não pelo login
    # entre parênteses, que era o "Faltam: Mira (gpbmy0dw3dq3131)". O servidor segue mandando `usuario` (a chave).
    js = (RAIZ / "static" / "grupo.js").read_text(encoding="utf-8")
    assert 'nome + " (" + usuario + ")"' not in js
    assert 'homonimos.set(j.usuario, j.nome + " (" + (Number(j.assento) + 1) + "º assento)")' in js
    # Cartão 375: o "Faltam" é da presença do componente; o nome de cada um vem de quem() (o assento nos homônimos).
    assert "nomeDe: (j) => quem(j.nome, true, j.usuario)" in js
    tela = (RAIZ / "static" / "missao-tela.js").read_text(encoding="utf-8")
    assert 'faltam: d.solo ? [] : aceitos.filter(falta).map((j) => (j.voce ? "você" : nome(j).replace(/^Um herói$/, "um herói"))),' in tela


# --------------------------------------------------------------------------- 5) entrar duas vezes pelo link


@pytest.mark.asyncio
async def test_entrar_duas_vezes_pelo_link_avisa_uma_vez(mesa):
    client, p, _clock, _app = mesa
    sala = (await _post(client, p, "novato_solo11", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["novato_solo11"]["c"]})).json()
    # Cartão 147: quem abre a sala entra pelo próprio convite; o link é de quem está pronto e vem na resposta do aceite.
    link = (await _post(client, p, "novato_solo11", f"/api/grupos/{sala['id']}/aceitar", {"personagemId": p["novato_solo11"]["c"]})).json()["link"]
    for _ in range(3):
        r = await _post(client, p, "lia", "/api/salas/entrar", {"token": link})
        assert r.status_code == 200
    # Saiu: não volta pelo link (cartão 147, parte 2). Chamada de novo pelo nome, abre o mesmo link e cai na sala,
    # sem repetir o recado.
    await _post(client, p, "lia", f"/api/grupos/{sala['id']}/sair")
    assert (await _post(client, p, "lia", "/api/salas/entrar", {"token": link})).status_code == 404
    assert (await _post(client, p, "novato_solo11", f"/api/grupos/{sala['id']}/convidar", {"usuario": "lia"})).status_code == 200
    assert (await _post(client, p, "lia", "/api/salas/entrar", {"token": link})).status_code == 200
    chat = (await client.get(f"/api/grupos/{sala['id']}", headers=p["novato_solo11"]["h"])).json()["chat"]
    assert [c["texto"] for c in chat if c["sistema"]].count("Taro entrou pelo link.") == 1  # A10: o herói de lia, nunca o login


# --------------------------------------------------------------------------- 7) provedor, modelo e motivo


def test_resumo_da_ia_com_e_sem_fallback():
    direto = resumo_da_ia([{"provedor": "gemini", "modelo": "gemini/gemini-2.5-flash", "motivo": "ok"}], "gemini/gemini-2.5-flash", "free")
    assert direto == {"provedor": "gemini", "modelo": "gemini/gemini-2.5-flash", "motivo": ""}
    fallback = resumo_da_ia([
        {"provedor": "gemini", "modelo": "gemini/gemini-2.5-flash", "motivo": "cota"},
        {"provedor": "groq", "modelo": "groq/llama", "motivo": "timeout"},
        {"provedor": "openrouter", "modelo": "openrouter/x", "motivo": "ok"},
    ], "openrouter/x", "free")
    assert fallback == {"provedor": "openrouter", "modelo": "openrouter/x", "motivo": "gemini: cota; groq: timeout"}
    # Sem uso registrado: o prefixo do modelo devolvido.
    assert resumo_da_ia(None, "deepseek/deepseek-chat", "paid")["provedor"] == "deepseek"
    # Narração de reserva (nenhum provedor respondeu): provedor "motor" e o motivo das falhas.
    reserva = resumo_da_ia([{"provedor": "gemini", "modelo": "g", "motivo": "cota"}], "", "free", reserva=True)
    assert reserva["provedor"] == "motor" and reserva["motivo"] == "gemini: cota"


class _GatewayComFallback:
    """Imita o gateway real: registra no uso do turno uma falha de cota antes do provedor que respondeu."""

    def __init__(self, base):
        self.base, self.calls = base, []

    async def complete_json(self, *a, **kw):
        return await self.base.complete_json(*a, **kw)

    async def stream(self, route, messages, *, expect="prose", temperature=None, **kw):
        self.calls.append((route, messages))
        uso = USO_DO_TURNO.get()
        if uso is not None:
            uso.append({"provedor": "gemini", "modelo": "gemini/gemini-2.5-flash", "motivo": "cota"})
            uso.append({"provedor": "groq", "modelo": "groq/openai/gpt-oss-20b", "motivo": "ok"})
        async for piece in self.base.stream(route, messages, expect=expect, temperature=temperature):
            yield Piece(text=piece.text, model="groq/openai/gpt-oss-20b")


@pytest.mark.asyncio
async def test_rodada_em_grupo_traz_provedor_modelo_e_motivo(mesa):
    client, p, _clock, app = mesa
    app.state.grupos.narrator.gateway = _GatewayComFallback(app.state.gateway)
    gid = await _iniciada(client, p, convidados=("novato_solo12",))
    await _post(client, p, "novato_solo11", f"/api/grupos/{gid}/acao", {"texto": "Examino o casco", "pronto": True})
    mesa_ = (await _post(client, p, "novato_solo12", f"/api/grupos/{gid}/acao", {"texto": "Vigio a praia", "pronto": True})).json()
    assert mesa_["provedor"] == "groq"
    assert mesa_["modelo"] == "groq/openai/gpt-oss-20b"
    assert mesa_["motivo"] == "gemini: cota"
    assert mesa_["rodadaNarrada"] == 1
    # Quem consulta a mesa depois (polling) vê o mesmo.
    visto = (await client.get(f"/api/grupos/{gid}", headers=p["novato_solo12"]["h"])).json()
    assert (visto["provedor"], visto["motivo"]) == ("groq", "gemini: cota")


@pytest.mark.asyncio
async def test_turno_solo_preenche_provedor_e_motivo(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                              trial_turns_per_day=20, free_turns_per_day=20))
    app.state.narrator.gateway = _GatewayComFallback(app.state.gateway)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": "Lia"})).json()
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": ficha["id"]})).json()
        r = await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})
        assert r.status_code == 200, r.text
        dados = r.json()
        assert dados["provedor"] == "groq" and dados["modelo"] == "groq/openai/gpt-oss-20b"
        assert dados["motivo"] == "gemini: cota"
    app.state.store.close()


# --------------------------------------------------------------------------- 1, 6) estáticos


def test_css_protege_contra_rolagem_horizontal_e_corrige_a_causa():
    css = (RAIZ / "static" / "gravura.css").read_text(encoding="utf-8")
    bloco = css[css.index("Responsividade: texto longo nunca estoura"):]
    assert "html, body { max-width: 100%; overflow-x: hidden; }" in bloco
    assert "overflow-wrap: anywhere; word-break: break-word; min-width: 0; max-width: 100%; white-space: normal;" in bloco
    # A causa: a lista "Aventura em andamento" era grid com coluna automática (crescia com a palavra).
    assert "#lobby .pendencias ul { grid-template-columns: minmax(0, 1fr); }" in bloco
    assert "img, video, canvas, iframe, table, pre { max-width: 100%; }" in bloco
    # O nome do herói no painel (#hub-nome) saiu na limpeza do herói (21/12); o nome fica no cartão (".card > *").
    for alvo in ("#grupo-mesa .grupo-msg", "#grupo-mesa [class*=\"chat\"] li", "#amigos .amigo-cartao", ":is(#jogo, #grupo-partida, #torre) :is(#log, #grupo-log, #torre-log)", ".card > *"):
        assert alvo in bloco
    # Sem nowrap no aviso da aventura no celular.
    assert "#lobby .pendencias .pendencia p {\n  white-space: normal;" in bloco


def test_avisos_nao_cobrem_a_navegacao():
    css = (RAIZ / "static" / "gravura.css").read_text(encoding="utf-8")
    js = (RAIZ / "static" / "aviso.js").read_text(encoding="utf-8")
    assert "--aviso-baixo" in css and "--aviso-topo" in css and "safe-area-inset-bottom" in css
    assert "body > .barra-superior summary" in js and "function posicionar()" in js
    assert ".barra-superior:has(#status:not(:empty)) { flex-wrap: wrap; }" in css
