"""Fase 1d, campanha em grupo ("As Provas dos Novatos", app/grupo_provas.py): um teste por bug do cluster.

Os testes de tela (bugs 1, 3, 5, 7, 9, 12, 13, 14 e 15 do lado do navegador) ficam em
tests/js/grupo-fase1d.test.mjs. O bug 4 (Liga fecha só na conclusão formal) é conferido também em
tests/test_liga_mesa.py::test_a_campanha_e_uma_partida_que_fecha_no_ultimo_ato.
"""

import httpx
import pytest

from app.config import Settings
from app.desfecho import marcos_por_evento
from app.engine.resolve import fresh_world
from app.factory import create_app
from app.grupo_historias import HISTORIAS
from app.limite_ia import mensagem_limite, sem_turnos
from app.plans import day_key
from tests.test_grupo_c5 import SHEET, Clock, _comecar, _gravar, _mundo, _rodada

HID = "grupo-provas-dos-novatos"
DUPLA = ("ana", "bia")


@pytest.fixture
async def mesa(tmp_path):
    """Dupla de rank S (a mesa testa a campanha, não o portão de rank) com cota de plano curta (5 turnos por dia)."""
    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                              trial_turns_per_day=5, free_turns_per_day=5), now=clock)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        players = {}
        for name in DUPLA:
            token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
            headers = {"Authorization": f"Bearer {token}"}
            ch = (await client.post("/api/personagens", headers=headers, json={**SHEET, "nome": name.title()})).json()
            uid = app.state.store.user_by_token(token).id
            ficha = app.state.store.get_character(uid, ch["id"])
            ficha.sheet = {**(ficha.sheet or {}), "guilda": {**((ficha.sheet or {}).get("guilda") or {}), "rank": "S"}}
            app.state.store.update_character_sheet(ficha)
            players[name] = {"h": headers, "c": ch["id"], "uid": uid}
        yield client, players, app, clock
    app.state.store.close()


async def _ver(client, p, nome, gid):
    return (await client.get(f"/api/grupos/{gid}", headers=p[nome]["h"])).json()


async def _agir(client, p, gid, nome, texto, pronto=True):
    return await client.post(f"/api/grupos/{gid}/acao", headers=p[nome]["h"], json={"texto": texto, "pronto": pronto})


async def _noite_dois(client, p, app):
    """Vence a noite I (o objetivo concluído pelo motor) e devolve a mesa já na noite II."""
    gid, _m = await _comecar(client, p, HID, DUPLA)
    w, _d, _a = _mundo(app, gid)
    w.update(objetivoStatus="concluida", recompensaElegivel=True)
    _gravar(app, gid, w)
    await _rodada(client, p, gid, DUPLA)
    _w, _d, ato = _mundo(app, gid)
    assert ato == 1
    return gid


def _herois_na(app, gid, frente):
    w, _d, _a = _mundo(app, gid)
    for heroi in w["grupo"]["herois"].values():
        heroi["local"] = frente
    _gravar(app, gid, w)


# ---------------------------------------------------------------- bug 1: marco de chegada vale pela chegada
@pytest.mark.asyncio
async def test_bug1_marco_de_chegada_credita_pela_chegada(mesa):
    """Pedido do Erick: chegar à Ponte Velha cumpre "A Ponte Velha do Relento alcançada" na rodada da chegada, sem
    teste novo escondido; antes de chegar, a tela diz o que falta."""
    client, p, app, _clock = mesa
    gid = await _noite_dois(client, p, app)
    _herois_na(app, gid, "estrada")
    ver = await _ver(client, p, "ana", gid)
    ponte = next(m for m in ver["marcos"] if "Ponte Velha" in m["rotulo"])
    assert not ponte["feito"] and ponte["falta"] == "um herói chegar à frente Ponte Velha"
    # Agir longe da ponte não cumpre nada.
    await _rodada(client, p, gid, DUPLA, texto="Seguro o perseguidor na estrada")
    w, _d, _a = _mundo(app, gid)
    assert not w["progressoConclusao"]["pontePerto"]
    # Chegar à ponte, pela ação escrita, leva o herói à frente e cumpre o marco nesta rodada.
    await _agir(client, p, gid, "ana", "Corro até a Ponte Velha do Relento atrás de Nico")
    fim = (await _agir(client, p, gid, "bia", "Seguro o perseguidor na estrada")).json()
    w, _d, _a = _mundo(app, gid)
    assert w["progressoConclusao"]["pontePerto"] is True
    assert w["grupo"]["herois"][p["ana"]["uid"]]["local"] == "ponte"
    assert any(m["texto"] == "Marco cumprido: A Ponte Velha do Relento alcançada." for m in fim["mensagens"])
    assert next(m for m in fim["marcos"] if "Ponte Velha" in m["rotulo"])["feito"]


def test_bug1_marco_de_chegada_nao_vale_fora_do_lugar_nem_na_travessia():
    w = {"roteiroId": "grupo-provas-2", "progressoConclusao": {"pontePerto": False},
         "marcosConclusao": [{"id": "pontePerto", "rotulo": "A Ponte Velha do Relento alcançada", "tipo": "narrativo"}]}
    assert marcos_por_evento(w, lugares=["Estrada do Relento", "estrada"]) == []
    assert marcos_por_evento(w, lugares=["Ponte Velha"]) == ["pontePerto"]


# ---------------------------------------------------------------- bug 2: o atalho é de Severino
def test_bug2_atalho_descoberto_ligado_a_severino_e_nao_a_rival():
    ato = HISTORIAS[HID].atos[0].script
    assert all("marcoAoIdentificar" not in a for a in ato.atores)
    assert dict(ato.marcos_extras)["atalhoDescoberto"]["inimigo"] == "severino_atalho"


@pytest.mark.asyncio
async def test_bug2_desmascarar_severino_cumpre_o_marco(mesa):
    client, p, app, _clock = mesa
    gid, m = await _comecar(client, p, HID, DUPLA)
    atalho = next(x for x in m["marcos"] if x["rotulo"].startswith("Quem oferece"))
    assert atalho["falta"] == "encarar ou desmascarar Severino Atalho"
    await _agir(client, p, gid, "ana", "Acuso Severino Atalho diante da turma: é ele quem vende o carimbo")
    fim = (await _agir(client, p, gid, "bia", "Fico de olho na rival")).json()
    w, _d, _a = _mundo(app, gid)
    assert w["progressoConclusao"]["atalhoDescoberto"] is True
    assert next(x for x in fim["marcos"] if x["rotulo"].startswith("Quem oferece"))["feito"]


# ---------------------------------------------------------------- bug 4: noite do meio não é vitória
@pytest.mark.asyncio
async def test_bug4_fim_da_noite_um_nao_encerra_nem_abre_vitoria(mesa):
    client, p, app, _clock = mesa
    gid = await _noite_dois(client, p, app)
    ver = await _ver(client, p, "ana", gid)
    assert ver["estado"] == "ativo" and ver["resultado"] in (None, "") and not ver["ligaPendente"]


# ---------------------------------------------------------------- bug 5: parceiro sem turnos não trava a mesa
@pytest.mark.asyncio
async def test_bug5_turnos_esgotados_nao_travam_o_parceiro(mesa):
    """Pedido do Erick: bia gastou a cota do plano no meio da campanha. Antes o "pronto" dela era recusado e a mesa
    esperava por ela para sempre. Agora a rodada segue com ana, e ana escolhe pausar ou seguir sem bia."""
    client, p, app, clock = mesa
    gid, _m = await _comecar(client, p, HID, DUPLA)
    store = app.state.store
    dia = day_key(clock(), -3)
    while store.consume_turn(p["bia"]["uid"], dia, 5)[0]:
        pass
    barrado = await _agir(client, p, gid, "bia", "Ataco a raposa")
    assert barrado.status_code == 402 and "Você usou 5 de 5 turnos de hoje" in barrado.json()["mensagem"]
    ver = await _ver(client, p, "ana", gid)
    assert ver["semTurnos"] == [{"usuario": "bia", "nome": "Bia"}]
    seguiu = (await _agir(client, p, gid, "ana", "Guardo a insígnia no bosque")).json()
    assert seguiu["rodada"] == 2  # a rodada foi narrada sem esperar bia
    escolha = await client.post(f"/api/grupos/{gid}/sem-turnos", headers=p["ana"]["h"], json={"escolha": "seguir"})
    assert escolha.status_code == 200 and escolha.json()["seguindoSem"] == ["bia"]
    assert any("decidiu seguir sem bia" in m["texto"] for m in escolha.json()["mensagens"])


@pytest.mark.asyncio
async def test_bug5_pausar_quando_o_parceiro_fica_sem_turnos(mesa):
    client, p, app, clock = mesa
    gid, _m = await _comecar(client, p, HID, DUPLA)
    store = app.state.store
    while store.consume_turn(p["bia"]["uid"], day_key(clock(), -3), 5)[0]:
        pass
    r = (await client.post(f"/api/grupos/{gid}/sem-turnos", headers=p["ana"]["h"], json={"escolha": "pausar"})).json()
    assert r["estado"] == "ativo" and r["pausada"] and r["pausa"]["motivo"] == "sem_turnos"
    assert "O progresso está salvo" in r["pausa"]["mensagem"]
    volta = (await client.post(f"/api/grupos/{gid}/retomar", headers=p["ana"]["h"])).json()
    assert not volta["pausada"] and volta["pausa"] is None and volta["estado"] == "ativo"


# ---------------------------------------------------------------- bug 6: uma conta de turnos só
def test_bug6_aviso_mostra_a_conta_real_e_nunca_barra_abaixo_do_teto():
    now = 1_800_000_000
    texto, _reset = mensagem_limite(40, now, -3, usados=41)
    assert texto.startswith("Você usou 41 turnos com narrador hoje, e o limite é 40.")
    assert mensagem_limite(40, now, -3)[0].startswith("Você usou os 40 turnos com narrador de hoje.")
    assert sem_turnos({"usados": 4, "limite": 5, "turnosIa": 39, "turnosIaLimite": 40}, now, -3) is None
    plano = sem_turnos({"usados": 5, "limite": 5, "turnosIa": 2, "turnosIaLimite": 40}, now, -3)
    assert plano["codigo"] == "cota" and plano["mensagem"].startswith("Você usou 5 de 5 turnos de hoje.")
    assert sem_turnos({"usados": 0, "limite": None, "turnosIa": 40, "turnosIaLimite": 40}, now, -3)["codigo"] == "limite_ia"


@pytest.mark.asyncio
async def test_bug6_mesa_e_lobby_mostram_a_mesma_conta(mesa):
    client, p, app, clock = mesa
    gid, _m = await _comecar(client, p, HID, DUPLA)
    await _agir(client, p, gid, "ana", "Guardo a insígnia no bosque")
    eu = (await client.get("/api/eu", headers=p["ana"]["h"])).json()
    cota = (await _ver(client, p, "ana", gid))["topo"]["cota"]
    assert (cota["usados"], cota["limite"], cota["turnosIa"], cota["turnosIaLimite"]) == (
        eu["turnosUsados"], eu["turnosLimite"], eu["turnosIa"], eu["turnosIaLimite"])
    # A contagem do narrador nunca passa do teto (a abertura do anfitrião no limite não conta).
    servico, store = app.state.grupos, app.state.store
    dia = day_key(clock(), -3)
    while store.turnos_ia_do_dia(p["bia"]["uid"], dia) < 40:
        store.contar_turno_ia(p["bia"]["uid"], dia)
    servico._contar_turnos_ia([p["bia"]["uid"]])
    assert store.turnos_ia_do_dia(p["bia"]["uid"], dia) == 40


# ---------------------------------------------------------------- bug 7: campanha parada pausa, não morre
@pytest.mark.asyncio
async def test_bug7_mesa_parada_pausa_e_retoma_pelo_codigo(mesa):
    client, p, app, clock = mesa
    gid, _m = await _comecar(client, p, HID, DUPLA)
    await _agir(client, p, gid, "ana", "Guardo a insígnia no bosque")
    clock.t += 31 * 60
    lista = (await client.get("/api/grupos", headers=p["bia"]["h"])).json()["mesas"]
    resumo = next(m for m in lista if m["id"] == gid)
    assert resumo["estado"] == "ativo" and resumo["pausada"]
    ver = await _ver(client, p, "bia", gid)
    assert ver["pausa"]["motivo"] == "inativa" and ver["pausa"]["codigo"]
    # A mensagem vai inteira (por que parou, que nada se perdeu e como voltar), também no registro da mesa.
    texto = ver["pausa"]["mensagem"]
    assert texto.startswith("A campanha foi pausada depois de 30 minutos sem nenhuma ação na mesa.")
    assert texto.endswith(f"ou entre com o código {ver['pausa']['codigo']}.")
    assert any(m["texto"] == texto for m in ver["mensagens"])
    # A ação marcada antes da pausa devolveu o turno; ninguém perdeu nada.
    assert not ver["minhaAcao"]["pronto"]
    # Quem não está na mesa não entra pelo código; quem está, retoma de onde parou.
    volta = await client.post("/api/grupos/entrar-codigo", headers=p["bia"]["h"], json={"codigo": ver["pausa"]["codigo"]})
    assert volta.status_code == 200 and volta.json()["id"] == gid and not volta.json()["pausada"]
    assert volta.json()["rodadaGeral"] == ver["rodadaGeral"]
    assert any("retomou a campanha" in m["texto"] for m in volta.json()["mensagens"])


@pytest.mark.asyncio
async def test_bug7_agir_numa_campanha_pausada_retoma(mesa):
    client, p, _app, clock = mesa
    gid, _m = await _comecar(client, p, HID, DUPLA)
    clock.t += 31 * 60
    assert (await _ver(client, p, "ana", gid))["pausada"]
    r = await _agir(client, p, gid, "ana", "Guardo a insígnia no bosque", pronto=False)
    assert r.status_code == 200 and not r.json()["pausada"]


# ---------------------------------------------------------------- bug 8: noite II com a ficha depois da recompensa
@pytest.mark.asyncio
async def test_bug8_noite_dois_montada_com_a_ficha_relida(mesa):
    client, p, app, _clock = mesa
    gid = await _noite_dois(client, p, app)
    w, _d, _a = _mundo(app, gid)
    script = HISTORIAS[HID].atos[1].script
    for nome in DUPLA:
        ficha = app.state.store.get_character(p[nome]["uid"], p[nome]["c"])
        esperado = fresh_world(ficha, script.place, script.objective)
        heroi = w["grupo"]["herois"][p[nome]["uid"]]
        assert (heroi["vidaMax"], heroi["peMax"]) == (esperado["vidaMax"], esperado["peMax"]), nome
        assert int((ficha.sheet or {}).get("xp") or 0) > 0  # a recompensa da noite I já estava paga


# ---------------------------------------------------------------- bug 9: o Diário guarda as noites anteriores
@pytest.mark.asyncio
async def test_bug9_diario_guarda_pessoas_e_pistas_da_noite_um(mesa):
    client, p, app, _clock = mesa
    gid, _m = await _comecar(client, p, HID, DUPLA)
    w, _d, _a = _mundo(app, gid)
    w["pistas"] = [*(w.get("pistas") or []), "Um cartão sem selo da Guilda fala da Ponte Velha."]
    w["npcs"] = [*(w.get("npcs") or []), {"nome": "Fausto Régua", "papel": "examinador", "presente": True}]
    w.update(objetivoStatus="concluida", recompensaElegivel=True)
    _gravar(app, gid, w)
    await _rodada(client, p, gid, DUPLA)
    _w2, dados, ato = _mundo(app, gid)
    assert ato == 1
    ver = await _ver(client, p, "ana", gid)
    assert "Um cartão sem selo da Guilda fala da Ponte Velha." in ver["diario"]["pistas"]
    assert any(pessoa.startswith("Fausto Régua · examinador") for pessoa in ver["diario"]["pessoas"])
    assert dados["diario"]["pessoas"][0]["noite"] == 1


# ---------------------------------------------------------------- bugs 10 e 11: a recompensa diz de onde veio
@pytest.mark.asyncio
async def test_bug10_11_recompensa_diz_a_fonte_dos_diamantes_e_o_livro_usa_o_tipo_da_campanha(mesa):
    client, p, app, _clock = mesa
    gid = await _noite_dois(client, p, app)
    ver = await _ver(client, p, "ana", gid)
    linha = next(m["texto"] for m in ver["mensagens"] if m["texto"].startswith("Recompensa de Ana:"))
    assert "XP" in linha and "Runas" in linha
    if "Diamantes" in linha:
        assert "+5 Diamantes pela conclusão da noite" in linha
    linhas = app.state.store._db.execute(
        "SELECT reason, source_type, idempotency_key FROM wallet_transactions WHERE owner_id IN (?, ?) AND amount > 0 "
        "AND idempotency_key LIKE 'recompensa:%'", (p["ana"]["c"], p["ana"]["uid"])).fetchall()
    assert linhas, "a noite I pagou Runas"
    for reason, fonte, chave in linhas:
        assert (reason, fonte) == ("Recompensa da conclusão de uma noite de campanha em grupo", "campanha"), chave
        assert chave.startswith(("recompensa:missao:grupo:", "recompensa:diamantes:grupo:"))  # chaves de antes


# ---------------------------------------------------------------- bug 13: "Jogaram com você" sem a própria conta
@pytest.mark.asyncio
async def test_bug13_jogaram_com_voce_nao_lista_a_propria_conta(mesa):
    client, p, app, _clock = mesa
    gid, _m = await _comecar(client, p, HID, DUPLA)
    await client.post(f"/api/grupos/{gid}/sair", headers=p["bia"]["h"])
    companheiros = app.state.grupos.companheiros(p["ana"]["uid"], 0)
    assert [nome for _uid, nome in companheiros] == ["bia"]
    ver = await _ver(client, p, "ana", gid)
    assert [j["usuario"] for j in ver["jogadores"] if not j["voce"]] == []


# ---------------------------------------------------------------- bug 14: entrar pelo código depois de convite
@pytest.mark.asyncio
async def test_bug14_convite_vencido_vira_entrada_pelo_codigo(mesa):
    client, p, _app, clock = mesa
    criada = (await client.post("/api/grupos", headers=p["ana"]["h"], json={
        "historiaId": HID, "personagemId": p["ana"]["c"], "convidados": ["bia"]})).json()
    gid, codigo = criada["id"], criada["codigo"]
    clock.t += 49 * 3600  # o convite pelo nome venceu, mas a sala segue aberta com alguém nela
    await client.post(f"/api/grupos/{gid}/chat", headers=p["ana"]["h"], json={"texto": "Alguém aí?"})
    codigo = (await client.post(f"/api/grupos/{gid}/codigo", headers=p["ana"]["h"])).json()["codigo"]  # o de 24 h venceu
    entrou = await client.post("/api/grupos/entrar-codigo", headers=p["bia"]["h"], json={"codigo": codigo})
    assert entrou.status_code == 200, entrou.text[:300]
    assert entrou.json()["meuEstado"] == "convidado"
    pronto = await client.post(f"/api/grupos/{gid}/aceitar", headers=p["bia"]["h"], json={"personagemId": p["bia"]["c"]})
    assert pronto.status_code == 200
    sala = await _ver(client, p, "ana", gid)
    bia = next(j for j in sala["jogadores"] if j["usuario"] == "bia")
    assert bia["estado"] == "aceito" and not bia["pendente"]


# ---------------------------------------------------------------- bug 15: o topo vem em cada resposta da mesa
@pytest.mark.asyncio
async def test_bug15_resposta_da_mesa_traz_o_topo(mesa):
    client, p, app, _clock = mesa
    gid = await _noite_dois(client, p, app)
    topo = (await _ver(client, p, "ana", gid))["topo"]
    store = app.state.store
    ficha = store.get_character(p["ana"]["uid"], p["ana"]["c"])
    assert topo["personagemId"] == p["ana"]["c"]
    assert topo["runas"] == store.wallet_balance("personagem", p["ana"]["c"], "runas") > 0
    assert topo["diamantes"] == store.wallet_balance("conta", p["ana"]["uid"], "diamantes")
    assert topo["nivel"] == int(ficha.sheet.get("nivel") or 1)
    w, _d, _a = _mundo(app, gid)
    assert (topo["vida"], topo["vidaMax"]) == (w["grupo"]["herois"][p["ana"]["uid"]]["vida"],
                                               w["grupo"]["herois"][p["ana"]["uid"]]["vidaMax"])
    assert {"usados", "limite", "turnosIa", "turnosIaLimite", "plano"} <= set(topo["cota"])


def test_bug10_11_linha_da_recompensa_diz_o_motivo_do_xp_e_a_fonte_de_cada_ganho():
    from app.grupo_narracao import _linha_da_recompensa

    linha = _linha_da_recompensa("Ana", 12, {"runas": 30, "motivo": "missão abaixo do seu nível"},
                                 "teto do dia: passou de um nível hoje", {"pagou": {"runas": 30, "diamantes": 5}},
                                 None, [], ultimo=False)
    assert linha == ("Recompensa de Ana: +12 XP, +30 Runas, +5 Diamantes pela conclusão da noite. XP menor por: "
                     "missão abaixo do seu nível; teto do dia: passou de um nível hoje.")
    fim = _linha_da_recompensa("Ana", 50, {"runas": 30}, "", {"pagou": {"runas": 30, "diamantes": 0}},
                               {"nome": "Lâmina Rara", "runas": 5}, [{"nome": "Apito de Turma"}], ultimo=True)
    assert fim == ("Recompensa de Ana: +50 XP, +35 Runas pela conclusão da campanha; Apito de Turma (item da campanha), "
                   "Lâmina Rara (achado épico).")
