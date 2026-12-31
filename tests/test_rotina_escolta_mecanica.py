"""Molde da escolta (docs/fases/fase-rotina-escolta.md): a rota é uma escolha com preço.

Rota curta: emboscada inteira, bônus de Runas e uma pista. Rota longa: emboscada pela metade (chefe perde vida antes
da luta), desgaste em PV e sem bônus. Registrada em ESCOLHAS para as 30 escoltas, só para elas.
"""

import httpx
import pytest

from app import rotina as R
from app.config import Settings
from app.escolhas import RUNAS_MAX, aberta, eco, reconhecer, registrar
from app.escolhas_dados import ESCOLHAS
from app.factory import create_app
from app.narrator import new_saga_world
from app.story import Character
from test_guilda_rank import FICHA_API, _conta

ATTRS = {"forca": 14, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
ESCOLTAS = sorted(rid for rid in R.ROTINAS if rid.startswith(f"{R.PREFIXO}escolta-"))


def _heroi(nivel=1, vida=12):
    return Character("c1", "u1", "Rizzo", "Véspera", "Errante", "", dict(ATTRS),
                     {"classeId": "espadachim", "racaId": "humano", "nivel": nivel, "vidaMax": vida},
                     {"inventario": [], "equipados": {}})


def _opcoes(rid):
    return {o["id"]: o for o in ESCOLHAS[rid]["opcoes"]}


# ---------------------------------------------------------------- dados
def test_as_30_escoltas_tem_a_escolha_da_rota_com_duas_saidas_distintas_e_validas():
    assert len(ESCOLTAS) == 30
    for rid in ESCOLTAS:
        escolha = ESCOLHAS[rid]
        assert escolha["pergunta"].endswith("?") and "{" not in escolha["pergunta"], rid
        curta, longa = _opcoes(rid)["curta"], _opcoes(rid)["longa"]
        assert set(_opcoes(rid)) == {"curta", "longa"}
        for o in (curta, longa):
            assert set(o["efeito"]) <= {"pista", "chefe", "vida", "runas", "reduzirVidaMax"}, (rid, o["id"])
            assert o["diario"] and o["eco"] and "{" not in o["diario"] + o["eco"], (rid, o["id"])
            assert reconhecer(escolha, o["texto"]) is o, (rid, o["id"])  # o chip escolhe a própria opção
        # Curta: emboscada inteira, a pressa paga (Runas dentro do teto) e uma pista.
        assert "chefe" not in curta["efeito"] and "vida" not in curta["efeito"]
        assert 0 < curta["efeito"]["runas"] <= RUNAS_MAX and curta["efeito"]["pista"]
        # Longa: a emboscada chega menor, a volta cansa e não há bônus.
        assert 0 < longa["efeito"]["chefe"] <= 0.25 and longa["efeito"]["vida"] > 0
        assert "runas" not in longa["efeito"] and "pista" not in longa["efeito"]


def test_textos_usam_o_lugar_e_o_bando_da_emboscada():
    for lugar in R.LUGARES:
        bando = lugar["inimigos"]["escolta"]
        for rank in ("e", "s"):
            escolha = ESCOLHAS[f"rotina-escolta-{lugar['id']}-{rank}"]
            assert lugar["por"] in escolha["pergunta"] and bando in escolha["pergunta"]
            curta, longa = escolha["opcoes"]
            assert bando in curta["eco"] and bando in curta["efeito"]["pista"] and lugar["de"] in curta["diario"]
            assert bando in longa["eco"] and lugar["por"] in longa["diario"]


def test_o_preco_cresce_com_o_rank():
    def efeitos(rank):
        curta, longa = ESCOLHAS[f"rotina-escolta-vespera-{rank}"]["opcoes"]
        return curta["efeito"]["runas"], longa["efeito"]["vida"]

    runas, vida = zip(*(efeitos(r) for r in "edcbas"))
    assert list(runas) == sorted(runas) and list(vida) == sorted(vida) and vida[0] < vida[-1]


def test_nenhuma_outra_rotina_ganha_escolha():
    outras = [rid for rid in R.ROTINAS if rid not in ESCOLTAS and rid in ESCOLHAS]
    assert outras == []
    assert {rid for rid in ESCOLHAS if R.eh_rotina(rid)} == set(ESCOLTAS)


def test_palavras_da_rota_nao_disparam_com_a_decisao_final_da_carga():
    escolha = ESCOLHAS["rotina-escolta-vespera-e"]
    for texto in ("Decido: entrego a carga à Guilda do Arremate.", "Abro a carga.", "Devolvo a carga à Guilda.",
                  "Penso se pego a rota curta ou a rota longa"):
        assert reconhecer(escolha, texto) is None, texto


# ---------------------------------------------------------------- fluxo no motor
def _mundo(rid="rotina-escolta-cinzario-c", nivel=6, vida=40):
    world = new_saga_world(_heroi(nivel, vida), R.ROTINAS[rid])
    assert world["roteiroId"] == rid
    return world


def _emboscada(world):
    return next(e for e in world["inimigos"] if e.get("final"))


def test_rota_longa_reduz_a_vida_inicial_da_emboscada_e_cansa_o_heroi():
    world = _mundo()
    assert registrar(world, "", abertura=True)[0].startswith("⚖️ Escolha:")
    assert aberta(world)["opcoes"][0]["id"] == "curta"
    vida_heroi, bando = world["vida"], _emboscada(world)
    assert bando["vida"] == bando["vidaMax"]
    antes = bando["vidaMax"]
    linhas = registrar(world, "Pego a rota longa, dando a volta segura.")
    assert linhas[0].startswith("⚖️ Escolha feita")
    assert bando["vida"] == bando["vidaMax"] == antes - max(1, int(antes * 0.2))
    assert world["vida"] == vida_heroi - 4  # rank C: 4 PV de desgaste
    assert not world.get("runasDaEscolha")
    assert any(e["tipo"] == "escolha" for e in world["eventos"])  # Diário
    assert eco(world)[0].startswith("Porque você pegou a volta longa") and "Saqueadores do Rescaldo" in eco(world)[0]
    assert aberta(world) is None  # escolhida, não pergunta de novo


def test_rota_curta_nao_reduz_a_emboscada_e_paga_a_pressa():
    world = _mundo()
    registrar(world, "", abertura=True)
    vida_heroi, bando = world["vida"], _emboscada(world)
    registrar(world, "Vou pelo atalho, pela rota curta, que a carga tem pressa.")
    assert bando["vida"] == bando["vidaMax"]
    assert world["vida"] == vida_heroi
    assert world["runasDaEscolha"] == 10  # rank C
    assert any("trecho estreito" in p for p in world["pistas"])
    assert eco(world)[0].startswith("Porque você pegou a rota curta")


# ---------------------------------------------------------------- fluxo pela API (solo, com o narrador falso)
async def _rodar(client, app, monkeypatch, nome, rid, texto_rota):
    h = await _conta(client, nome)
    pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
    uid = app.state.store.user_by_username(nome).id
    monkeypatch.setattr(R, "oferta_do_dia", lambda *_a, **_k: [R.ROTINAS[rid]])
    r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": rid})
    assert r.status_code == 200, r.text
    sid = r.json()["id"]
    url = f"/api/sagas/{sid}/turnos"
    abertura = (await client.post(url, headers=h, json={"abertura": True})).json()
    assert [o["id"] for o in abertura["mundo"]["escolhaAberta"]["opcoes"]] == ["curta", "longa"]
    vida_bando = _emboscada(app.state.store.saga_memory(uid, sid)["mundo"])["vida"]
    r = await client.post(url, headers=h, json={"texto": texto_rota})
    assert r.status_code == 200, r.text
    mundo = app.state.store.saga_memory(uid, sid)["mundo"]
    assert mundo["progressoConclusao"]["rotaEscolhida"] is True
    return h, uid, pid, sid, vida_bando, mundo


async def _concluir(client, app, h, uid, pid, sid, rid):
    store = app.state.store
    w = store.saga_memory(uid, sid)["mundo"]
    script = R.ROTINAS[rid]
    w["progressoConclusao"][script.markers[1][0]] = True
    for inimigo in w.get("inimigos") or []:
        inimigo["vida"] = 0
    w["turnosHeroi"] = 3
    store.save_world(uid, sid, w)
    antes = store.wallet_balance("personagem", pid, "runas", 2_000_000_000)
    r = await client.post(f"/api/sagas/{sid}/turnos", headers=h,
                          json={"texto": "Decido: entrego a carga à Guilda do Arremate."})
    assert r.status_code == 200, r.text
    mundo = store.saga_memory(uid, sid)["mundo"]
    assert mundo["objetivoStatus"] == "concluida", mundo.get("progressoConclusao")
    return mundo, store.wallet_balance("personagem", pid, "runas", 2_000_000_000) - antes


@pytest.mark.asyncio
async def test_api_rota_longa_emboscada_menor_e_sem_bonus(tmp_path, monkeypatch):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    rid = "rotina-escolta-vespera-e"
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, uid, pid, sid, vida_bando, mundo = await _rodar(client, app, monkeypatch, "escolta_longa", rid,
                                                           "Pego a rota longa, dando a volta segura.")
        feitas = [e for e in mundo["escolhasFeitas"] if e["tipo"] == "consequente"]
        assert [e["id"] for e in feitas] == ["longa"]
        assert _emboscada(mundo)["vida"] < vida_bando
        final, runas = await _concluir(client, app, h, uid, pid, sid, rid)
        assert runas == 25  # meia Runa do rank E, sem bônus
        # A tela de recompensas devolve a consequência: o bloco "eco" e a lista de ganhos da conclusão.
        assert final["recompensa"]["eco"][0].startswith("Porque você pegou a volta longa")
        assert final["recompensa"]["eco"][0] in final["ganhosDaConclusao"]
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_rota_curta_emboscada_inteira_e_bonus_na_conclusao(tmp_path, monkeypatch):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    rid = "rotina-escolta-vespera-e"
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, uid, pid, sid, vida_bando, mundo = await _rodar(client, app, monkeypatch, "escolta_curta", rid,
                                                           "Pego a rota curta, pelo atalho do trecho estreito.")
        assert [e["id"] for e in mundo["escolhasFeitas"] if e["tipo"] == "consequente"] == ["curta"]
        assert _emboscada(mundo)["vida"] == vida_bando
        assert mundo["runasDaEscolha"] == 5
        final, runas = await _concluir(client, app, h, uid, pid, sid, rid)
        assert runas == 25 + 5  # meia Runa do rank E + a pressa
        # A tela de recompensas devolve a consequência: o bloco "eco" e a lista de ganhos da conclusão.
        assert final["recompensa"]["eco"][0].startswith("Porque você pegou a rota curta")
        assert final["recompensa"]["eco"][0] in final["ganhosDaConclusao"]
    app.state.store.close()


# ---------------------------------------------------------------- mesa: a mesma escolha vira votação (app/grupo_votos.py)
def test_mesa_rota_longa_vota_e_aplica_o_mesmo_preco_a_cada_heroi():
    from app.grupo_votos import aplicar

    world = _mundo("rotina-escolta-avesso-b", nivel=9, vida=60)
    world["grupo"] = {"herois": {"u1": {"vida": 30}, "u2": {"vida": 20}, "u3": {"vida": 0}}}
    assert aberta(world) is not None  # a votação abre na rotina
    bando = _emboscada(world)
    antes = bando["vidaMax"]
    linhas = aplicar(world, _opcoes("rotina-escolta-avesso-b")["longa"], {"u1": "longa", "u2": "longa"})
    assert world["progressoConclusao"]["rotaEscolhida"] is True
    assert "−6 PV para cada herói pela escolha." in linhas  # rank B
    assert [h["vida"] for h in world["grupo"]["herois"].values()] == [24, 14, 0]  # caído não paga
    assert bando["vida"] == bando["vidaMax"] < antes and aberta(world) is None


@pytest.mark.parametrize("rota", ["curta", "longa"])
def test_escolha_credita_uma_vez_em_todas_as_escoltas(rota):
    from app.engine.acao_comum import _in_combat

    for rid in ESCOLTAS:
        world = _mundo(rid)
        opcao = _opcoes(rid)[rota]
        registrar(world, opcao["texto"])
        assert not _in_combat(world), rid
        assert world["progressoConclusao"]["rotaEscolhida"] is True, rid
        assert not registrar(world, opcao["texto"])
        assert [m["id"] for m in world["marcosOrdem"]] == ["rotaEscolhida"]
        assert len(world["escolhasFeitas"]) == 1


# ---------------------------------------------------------------- saída padrão: avançar na rota sem dizer qual
def _vencido(world, acao):
    return {"rolagem": {"tipo": "teste", "resultado": "sucesso"}, "mundo": {**world, "ultimaAcao": acao}}


def test_teste_vencido_mirando_a_rota_sem_dizer_qual_segue_a_volta_segura_e_credita_no_diario():
    """CI do PR #517: o marco rotaEscolhida só vem da escolha; quem avança nele sem escrever "curta" ou "longa"
    ficava preso no passo para sempre. Com teste vencido mirando o marco, o motor registra a saída padrão."""
    world = _mundo()
    registrar(world, "", abertura=True)
    vida_heroi, bando = world["vida"], _emboscada(world)
    acao = "Convenço o carregador a me ajudar: rota escolhida."
    linhas = registrar(world, acao, resolvido=_vencido(world, acao))
    assert linhas[0].startswith("⚖️ Sem uma saída dita, segue a padrão:")
    assert world["progressoConclusao"]["rotaEscolhida"] is True
    feita = [e for e in world["escolhasFeitas"] if e["tipo"] == "consequente"]
    assert [(e["id"], e.get("padrao")) for e in feita] == [("longa", True)]
    assert any(e["tipo"] == "escolha" for e in world["eventos"])  # Diário
    assert world["vida"] == vida_heroi - 4 and bando["vida"] == bando["vidaMax"]  # o preço da longa, rank C
    assert aberta(world) is None


def test_sem_teste_vencido_ou_antes_da_oferta_a_rota_segue_em_aberto():
    world = _mundo()
    acao = "Convenço o carregador a me ajudar: rota escolhida."
    # Antes de oferecida, nada de padrão: o primeiro turno só apresenta a pergunta.
    assert registrar(world, acao, resolvido=_vencido(world, acao))[0].startswith("⚖️ Escolha:")
    assert not world["progressoConclusao"].get("rotaEscolhida")
    # Oferecida, mas sem teste vencido: a escolha espera o jogador.
    assert registrar(world, acao, resolvido={"rolagem": None, "mundo": world}) == []
    falhou = {"rolagem": {"tipo": "teste", "resultado": "falha"}, "mundo": world}
    assert registrar(world, acao, resolvido=falhou) == []
    assert not world["progressoConclusao"].get("rotaEscolhida") and not world.get("escolhasFeitas")
    # Teste vencido com outra coisa (a decisão da carga) não escolhe a rota.
    outra = "Abro a carga para ver o que levo."
    assert registrar(world, outra, resolvido=_vencido(world, outra)) == []
    assert not world["progressoConclusao"].get("rotaEscolhida")


@pytest.mark.parametrize("acao", ["Leio o terreno antes de escolher a rota.", "Observo os dois caminhos da rota.",
                                  "Pergunto aos moradores qual rota é mais segura."])
def test_ler_o_terreno_mirando_a_rota_nao_escolhe_nem_cobra(acao):
    """Cartão 142: o passo convida a ler o terreno ou ouvir os moradores antes de escolher; vencer esse teste não
    grava a rota longa padrão nem cobra o desgaste dela. A escolha segue aberta, com os chips."""
    world = _mundo()
    registrar(world, "", abertura=True)
    vida_heroi = world["vida"]
    linhas = registrar(world, acao, resolvido=_vencido(world, acao))
    assert not any(ln.startswith("⚖️ Sem uma saída dita") for ln in linhas)
    assert world["vida"] == vida_heroi and not world.get("escolhasFeitas")
    assert not world["progressoConclusao"].get("rotaEscolhida") and aberta(world) is not None
