"""Fase 2, Frente A: bugs da aceitação de 18/12 e do feedback de jogador. Um teste (ou mais) por item, com o número no nome."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from test_bug05_tecnicas import _kong, _mundo, _turno  # noqa: E402

from app.engine.resolve import resolve_action  # noqa: E402

LOBO = {"id": "lobo", "nome": "Lobo Cinzento", "vida": 30, "vidaMax": 30, "ca": 12, "ataque": 4, "dado": 6, "danoMod": 2,
        "zona": "corpo", "salvaguarda": -20, "ativo": False}


def _texto(res) -> str:
    return "\n".join(res["linhas"])


# ---------------------------------------------------------------- item 1: técnica sem alvo
def test_item01_tecnica_nomeada_sem_alvo_e_sem_inimigo_recusa_sem_criar_opositor():
    res = _turno("Uso Peso do Poço", {"tipo": "tecnica", "intencao": "tecnica"})
    assert "Não há alvo em cena para Peso do Poço" in _texto(res)
    assert res["mundo"]["inimigos"] == [] and res["mundo"]["pe"] == 6


def test_item01_alvo_que_a_ia_preencheu_nao_puxa_inimigo_que_o_jogador_nao_citou():
    guardiao = {**LOBO, "id": "guardiao", "nome": "Guardião do Farol"}
    res = _turno("Uso Peso do Poço", {"tipo": "tecnica", "intencao": "tecnica", "alvo": "Guardião do Farol"},
                 _mundo(inimigos=[guardiao]))
    assert not res["mundo"]["inimigos"][0].get("ativo")
    assert "inicia o combate" not in _texto(res) and res["mundo"]["pe"] == 6


def test_item01_inimigo_de_outro_local_nao_entra_na_luta_mesmo_citado():
    longe = {**LOBO, "local": "Farol"}
    res = _turno("Uso Peso do Poço no Lobo Cinzento", {"tipo": "tecnica", "intencao": "tecnica", "alvo": "Lobo"},
                 _mundo(inimigos=[longe], local="Cais"))
    assert not res["mundo"]["inimigos"][0].get("ativo") and res["mundo"]["pe"] == 6


def test_item01_com_dois_inimigos_ativos_e_nenhum_citado_pergunta_em_quem():
    a = {**LOBO, "ativo": True}
    b = {**LOBO, "id": "corvo", "nome": "Corvo de Cinza", "ativo": True}
    res = _turno("Uso Peso do Poço", {"tipo": "tecnica", "intencao": "tecnica"}, _mundo(inimigos=[a, b]))
    texto = _texto(res)
    assert "Em quem?" in texto and "Lobo Cinzento" in texto and "Corvo de Cinza" in texto
    assert res["mundo"]["pe"] == 6


def test_item01_inimigo_em_cena_citado_pelo_jogador_inicia_a_luta():
    res = _turno("Uso Peso do Poço no Lobo Cinzento", {"tipo": "tecnica", "intencao": "tecnica", "alvo": "Lobo"},
                 _mundo(inimigos=[json.loads(json.dumps(LOBO))]))
    assert "inicia o combate contra Lobo Cinzento" in _texto(res)


# ---------------------------------------------------------------- item 2: Inspiração depois do ataque que errou
def _ataque_que_errou(**extra):
    return {"tipo": "ataque", "rotulo": "Ataque", "dados": [2], "usado": 2, "mod": 4, "total": 6, "cd": 12,
            "resultado": "falha", "golpe": 0, "alvoChave": "lobo", "dano": 0, **extra}


def _kong_inspirado():
    from test_bug05_tecnicas import _kong

    kong = _kong()
    kong.sheet["inspiracao"] = True
    return kong


def test_item02_ataque_que_errou_oferece_rerrolar():
    from app.engine.acao_testes import pode_rerrolar

    mundo = _mundo(ultimaRolagem=_ataque_que_errou())
    assert pode_rerrolar({"inspiracao": True}, mundo)
    assert not pode_rerrolar({"inspiracao": False}, mundo)
    assert not pode_rerrolar({"inspiracao": True}, _mundo(ultimaRolagem=_ataque_que_errou(bonusAplicado=True)))
    app_js = Path("static/app.js").read_text(encoding="utf-8")
    assert '(ultima.tipo === "teste" || ultima.tipo === "ataque")' in app_js


def test_item02_uso_da_inspiracao_rerrola_o_golpe_mostra_antes_e_depois_e_nao_passa_a_vez():
    from app.engine.resolve import resolve_action

    lobo = {**LOBO, "ativo": True}
    mundo = _mundo(inimigos=[lobo], ultimaRolagem=_ataque_que_errou())
    res = resolve_action(character=_kong_inspirado(), world=json.loads(json.dumps(mundo)), action="Uso minha inspiração.",
                         intent={"tipo": "nenhum"}, seed="insp-atk", mode="missao", profile="normal", abertura=False, now=0)
    linha = res["linhas"][0]
    novo = res["rolagem"]["inspiracao"]["depois"]
    assert linha.startswith(f"✨ Inspiração Heroica: d20 2 → {novo} ({novo - 2:+d})")
    assert res["rolagem"]["usado"] == novo and res["rolagem"]["bonusAplicado"]
    assert res["sheet"]["inspiracao"] is False
    assert res.get("semRodada") and not any("Lobo Cinzento ataca" in x for x in res["linhas"])


def test_item02_alvo_caido_nao_gasta_a_inspiracao():
    from app.engine.resolve import resolve_action

    caido = {**LOBO, "vida": 0}
    mundo = _mundo(inimigos=[caido], ultimaRolagem=_ataque_que_errou())
    res = resolve_action(character=_kong_inspirado(), world=json.loads(json.dumps(mundo)), action="Uso minha inspiração.",
                         intent={"tipo": "nenhum"}, seed="insp-atk2", mode="missao", profile="normal", abertura=False, now=0)
    assert "continua guardada" in res["linhas"][0] and res["sheet"]["inspiracao"] is True


# ---------------------------------------------------------------- item 3: marcos na ordem do evento
MARCOS = [{"id": "pistaCais", "rotulo": "Pista do cais", "tipo": "narrativo"},
          {"id": "pistaFarol", "rotulo": "Pista do farol", "tipo": "narrativo"},
          {"id": "guardiao", "rotulo": "Guardião superado", "tipo": "inimigo"},
          {"id": "escolha", "rotulo": "Destino decidido", "tipo": "final"}]


def _mundo_marcos(**progresso):
    return {"marcosConclusao": [dict(m) for m in MARCOS], "progressoConclusao": {m["id"]: False for m in MARCOS} | progresso,
            "turnoAtual": 3}


def test_item03_marcos_entram_na_ordem_do_evento_nao_na_do_roteiro():
    from app.story import apply_engine_updates

    mundo = _mundo_marcos()
    apply_engine_updates(mundo, {"marcos": {"pistaFarol": True}})
    mundo["turnoAtual"] = 5
    apply_engine_updates(mundo, {"marcos": {"pistaCais": True}})
    assert [m["id"] for m in mundo["marcosOrdem"]] == ["pistaFarol", "pistaCais"]
    assert [m["turno"] for m in mundo["marcosOrdem"]] == [3, 5]


def test_item03_chefe_vencido_com_passo_aberto_marca_o_passo_como_pulado_antes_do_chefe():
    from app.desfecho import foi_pulado
    from app.story import apply_engine_updates

    mundo = _mundo_marcos(pistaCais=True)
    mundo["marcosOrdem"] = [{"id": "pistaCais", "turno": 1, "estado": "cumprido"}]
    updates = {"marcos": {"guardiao": True}}
    apply_engine_updates(mundo, updates)
    assert foi_pulado(mundo["progressoConclusao"]["pistaFarol"])
    assert [(m["id"], m["estado"]) for m in mundo["marcosOrdem"]] == [
        ("pistaCais", "cumprido"), ("pistaFarol", "pulado"), ("guardiao", "cumprido")]
    assert updates["marcosPulados"] == ["pistaFarol"]


def test_item03_tela_lista_pela_ordem_e_mostra_pulado():
    # Cartão 375: os marcos do painel saem do componente único (static/missao-tela.js), nos dois modos.
    tela = Path("static/missao-tela.js").read_text(encoding="utf-8")
    assert "mundo.marcosOrdem" in tela and '...(m.pulado ? { pulado: "true" } : {})' in tela and '": pulado"' in tela


# ---------------------------------------------------------------- item 4: Diamantes com origem (Cartão 128: sem Diamante)
def test_item04_tela_de_fim_nao_mostra_diamante_nem_de_mundo_salvo_antes():
    # O item 4 pedia origem em todo Diamante da tela de fim. Desde o Cartão 128 a conclusão não paga Diamante:
    # nem um mundo salvo com o campo antigo faz a linha voltar.
    from app.turno_etapas import _ganhos_da_conclusao

    mundo = {"eventos": [{"titulo": "+40 XP (missão de rank E)"}], "runas": 90,
             "diamantesGanhos": {"valor": 5, "origem": "conclusão de missão", "saldo": 15}}
    _ganhos_da_conclusao(mundo, {"nivel": 1}, {"nivel": 1}, 0, {"runas": 40}, False)
    assert mundo["ganhosDaConclusao"] and not any("Diamante" in linha for linha in mundo["ganhosDaConclusao"])


def test_item04_sem_linha_nem_comemoracao_de_diamante_na_conclusao():
    import app.turno_etapas as etapas

    assert not hasattr(etapas, "linha_diamantes") and not hasattr(etapas, "ORIGEM_DIAMANTES")
    app_js = Path("static/app.js").read_text(encoding="utf-8")
    assert "diamantesGanhos" not in app_js and '" Diamantes", dg.origem' not in app_js


# ---------------------------------------------------------------- item 5: Treino e Arena com a ficha equipada
def _heroi_equipado(nivel=3):
    from app.story import Character

    sheet = {"classeId": "espadachim", "nivel": nivel, "racaId": "humano", "vidaMax": 31}
    attrs = {"forca": 16, "agilidade": 12, "vigor": 14, "percepcao": 10, "intelecto": 10, "essencia": 10}
    c = Character("h", "u", "Ilsa", "Porto", "Espadachim", "", attrs, sheet)
    c.satchel = {"equipados": {"arma": "Montante", "armadura": "Cota de malha"}}
    return c


def test_item05_treino_no_nivel_real_usa_pv_e_arma_da_ficha_sem_aviso():
    from app.engine.duel import aviso_de_nivelamento, profile_from_character

    perfil = profile_from_character(_heroi_equipado(3), 3)
    assert perfil["vidaMax"] == 31 and perfil.get("equipados") and aviso_de_nivelamento(perfil) == ""


def test_item05_arena_nivelada_mantem_a_arma_equipada_e_avisa():
    from app.engine.duel import aviso_de_nivelamento, profile_from_character

    heroi = _heroi_equipado(3)
    real = profile_from_character(heroi, 3)
    nivelado = profile_from_character(heroi, 5)
    assert nivelado["dado"] == real["dado"] and nivelado.get("equipados") == real.get("equipados")
    assert nivelado["ca"] >= real["ca"]  # a armadura vale; só o teto de CA segue o nível
    aviso = aviso_de_nivelamento(nivelado)
    assert "nivelado ao 5" in aviso and "nível real é 3" in aviso and "arma e a armadura" in aviso
    # Cartão 440: a Arena é turno a turno e o aviso sai na primeira linha da luta (antes ia no registro da simulação).
    from app.treino_patio import _resumo_da_arena

    arena = _resumo_da_arena({"nivel": 5, "dificuldade": "padrao", "oponente": "espelho", "nivelReal": 3},
                             {"nivel": 5}, {"nome": "Espelho", "nivel": 5})
    assert arena["avisoNivel"] == aviso


# ---------------------------------------------------------------- item 6: "2º ataque" com rolagem própria
def test_item06_treino_com_ataque_extra_rotula_cada_golpe_com_o_proprio_dado():
    import re

    from app.engine.duel import fight, make_profile

    heroi = make_profile("espadachim", {"forca": 16, "agilidade": 12, "vigor": 14, "percepcao": 10, "intelecto": 10,
                                        "essencia": 10}, 11, nome="Ilsa")
    alvo = make_profile("espadachim", {"forca": 10, "agilidade": 10, "vigor": 30, "percepcao": 10,
                                                                "intelecto": 10, "essencia": 10}, 11, nome="Saco")
    alvo["ca"] = 5
    res = fight(heroi, alvo, "item06")
    segundos = [linha for linha in res["linhas"] if linha.startswith("⚔️ Ilsa (2º ataque):")]
    primeiros = [linha for linha in res["linhas"] if linha.startswith("⚔️ Ilsa (1º ataque):")]
    assert segundos and primeiros
    assert all(re.search(r"🎲 \d+ \+ \d+ = \d+ vs defesa", linha) for linha in segundos)


def test_item06_missao_e_campanha_ja_rotulam_por_golpe():
    texto = Path("app/engine/acao_ataque.py").read_text(encoding="utf-8")
    assert 'f"{swing + 1}º ataque"' in texto


# ---------------------------------------------------------------- item 7: técnica não aprendida
def test_item07_tecnica_nao_aprendida_avisa_sem_gastar_a_vez_nem_pe():
    lobo = {**LOBO, "ativo": True}
    mundo = _mundo(inimigos=[lobo], iniciativa={"ativa": True, "ordem": [], "vez": "heroi", "rodada": 2})
    res = _turno("Uso Lança de Luz no Lobo Cinzento", {"tipo": "tecnica", "intencao": "tecnica", "alvo": "Lobo"}, mundo)
    assert res["linhas"] == ["Você não aprendeu Lança de Luz. Nada foi gasto e a vez continua sua."]
    assert res.get("semRodada") and res["mundo"]["pe"] == 6
    assert res["mundo"]["inimigos"][0]["vida"] == 30 and res["mundo"]["vida"] == 19


def test_item07_aprendida_fora_do_deck_continua_dizendo_que_nao_esta_preparada():
    from app.techniques import TECNICAS, escolher

    sheet = {"classeId": "punho_de_aura", "nivel": 2, "reserva": "plena", "viaId": "aura",
             "tecnicasConcedidas": ["aura_impacto", "aura_punho"], "deck": ["aura_punho"]}
    nome = TECNICAS["aura_impacto"]["nome"]
    assert escolher(sheet, f"uso {nome}", False)["erro"] == f"{nome} não está preparada no deck."


def test_item07_palavra_comum_minuscula_nao_vira_tecnica():
    from app.techniques import tecnica_nao_aprendida

    assert tecnica_nao_aprendida({}, "uso o breu para me esconder") == ""
    assert "Você não aprendeu Breu" in tecnica_nao_aprendida({}, "Uso Breu no corredor")


# ---------------------------------------------------------------- item 8: "Outras Vias" agrupa certo
MARCIAL_AURA = {"classeId": "guerreiro", "nivel": 3, "viaId": "aura", "reserva": "marcial"}


def test_item08_outras_vias_so_tem_tecnica_de_outra_via_agrupada_pela_via():
    from app.techniques import TECNICAS, estado_tecnicas

    estado = estado_tecnicas(MARCIAL_AURA, {"forca": 14})
    outras = estado["outrasVias"]
    assert outras and all(TECNICAS[t["id"]]["via"] not in {"aura", "*"} for t in outras)
    chaves = [(t["viaNome"], t["circulo"], t["nome"]) for t in outras]
    assert chaves == sorted(chaves)


def test_item08_descoberta_de_outra_via_vai_para_outras_vias_e_nao_para_a_grade():
    from app.techniques import estado_tecnicas

    sheet = {**MARCIAL_AURA, "tecnicasDescobertas": ["fe_lanca_luz"]}
    estado = estado_tecnicas(sheet, {"forca": 14})
    assert "fe_lanca_luz" not in {t["id"] for t in estado["tecnicas"]}
    assert "fe_lanca_luz" in {t["id"] for t in estado["outrasVias"]}


def test_item08_tela_mostra_um_rotulo_por_via():
    js = Path("static/tecnicas.js").read_text(encoding="utf-8")
    assert '"Outras Vias" + (viaAtual ? " · " + viaAtual : "")' in js


# ---------------------------------------------------------------- item 9: topo fresco e igual no lobby e na mesa
async def test_item09_topo_tem_saldos_xp_e_turnos_frescos_da_mesma_fonte(tmp_path):
    import httpx

    from app.config import Settings
    from app.factory import create_app

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "fase2_topo", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Caju Valente", "origem": "Porto", "arquetipo": "Errante", "conceito": "espadachim",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        antes = (await client.get(f"/api/topo?personagemId={pid}", headers=h)).json()
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid})).json()
        await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})
        await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"texto": "Olho em volta."})
        uid = store._db.execute("SELECT user_id FROM sagas WHERE id = ?", (saga["id"],)).fetchone()[0]
        heroi = store.get_character(uid, pid)
        heroi.sheet = {**(heroi.sheet or {}), "xp": 250}
        store.update_character_sheet(heroi)
        depois = (await client.get(f"/api/topo?personagemId={pid}", headers=h)).json()
        eu = (await client.get("/api/eu", headers=h)).json()
    store.close()
    assert depois["xp"] == 250 and depois["nivel"] >= 1 and "xpProximoNivel" in depois
    assert depois["cota"]["usados"] > antes["cota"]["usados"]
    assert depois["cota"]["usados"] == eu["turnosUsados"]  # mesma conta do lobby
    assert {"runas", "diamantes"} <= set(depois)


def test_item09_lobby_e_mesa_aplicam_o_mesmo_topo():
    js = Path("static/app.js").read_text(encoding="utf-8")
    assert "window.rpgTopoDaMesa = (topo) => aplicarTopo(topo);" in js
    assert 'api("/api/topo"' in js and "visibilitychange" in js
    grupo = Path("app/grupo_mesa.py").read_text(encoding="utf-8")
    assert "topo_do_jogador(" in grupo


# ---------------------------------------------------------------- item 10: decisão só credita com a escolha
def _farol():
    from app.missions import STARTER
    from app.story import Character, initial_world

    heroi = Character("c", "u", "Rizzo", "Porto", "Errante", "", {n: 10 for n in
                      ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}, {"nivel": 1})
    mundo = initial_world(heroi, STARTER)
    mundo["progressoConclusao"].update({"causaDescoberta": True, "guardiaoDerrotado": True})
    mundo["inimigos"][0].update({"vida": 0})
    return mundo


def test_item10_marco_de_decisao_nao_credita_sem_a_escolha_mesmo_com_teste_vencido():
    from app.story import validate_narrator_patch

    _p, updates = validate_narrator_patch(_farol(), {"marcos": {"escolhaFinal": True}}, "Observo a caixa com atenção",
                                          progresso={"testes": [{"tipo": "teste", "resultado": "sucesso"}], "inimigoCaiu": False})
    assert not (updates.get("marcos") or {}).get("escolhaFinal")
    _p, updates = validate_narrator_patch(_farol(), {"marcos": {"escolhaFinal": "entregue a Maíra"}},
                                          "Entrego a caixa a Maíra", progresso={"testes": [], "inimigoCaiu": False})
    assert updates["marcos"]["escolhaFinal"]


def test_item10_narrador_recebe_a_decisao_tomada_para_nao_perguntar_de_novo():
    from app.story import format_world

    mundo = _farol()
    mundo["progressoConclusao"]["escolhaFinal"] = "entregue a Maíra"
    texto = format_world(mundo)
    assert "DECISÕES JÁ TOMADAS" in texto and "Destino da caixa decidido: entregue a Maíra" in texto


# ---------------------------------------------------------------- item 11: painel de NPCs
def test_item11_mesma_pessoa_com_titulo_ou_acento_nao_duplica():
    from app.story import apply_patch

    mundo = {"npcs": [{"nome": "Zuleica", "papel": "barqueira", "presente": True}]}
    novo = apply_patch(mundo, {"npcs": [{"nome": "Mestra Zulêica", "papel": ""}, {"nome": "Severino", "papel": "guia"}]})
    nomes = [n["nome"] for n in novo["npcs"]]
    assert nomes.count("Zuleica") == 1 and "Mestra Zulêica" not in nomes and "Severino" in nomes


def test_item11_criatura_em_cena_aparece_no_painel_tambem_em_contrato():
    from app.engine.npcs import mundo_publico

    mundo = {"roteiroId": "contrato-x", "npcs": [{"nome": "o Guarda", "presente": True}],
             "inimigos": [{"id": "serpe", "nome": "Serpe da Prata", "vida": 20, "vidaMax": 20, "ativo": True},
                          {"id": "guarda", "nome": "Guarda", "vida": 9, "vidaMax": 9, "ativo": True}]}
    publico = mundo_publico(mundo)
    nomes = [n["nome"] for n in publico["npcs"]]
    assert "Serpe da Prata" in nomes and nomes.count("o Guarda") + nomes.count("Guarda") == 1
    serpe = next(n for n in publico["npcs"] if n["nome"] == "Serpe da Prata")
    assert serpe["criatura"] and serpe["presente"]


# ---------------------------------------------------------------- item 12: vazamentos de texto, mapa e filtro de rank
def test_item12_consequencia_nunca_vaza_dicionario_bruto():
    from app.story import apply_engine_updates, texto_plano, validate_narrator_patch

    assert texto_plano({"texto": "pegadas molhadas no cais", "peso": 2}) == "pegadas molhadas no cais"
    assert "{" not in texto_plano([{"descricao": "um selo"}, "uma corda"])
    mundo = {"pistas": []}
    _patch, updates = validate_narrator_patch(mundo, {"pistas": [{"texto": "o farol foi aceso por dentro"}]},
                                              "examino o farol", progresso={"testes": [{"tipo": "teste", "resultado": "sucesso"}]})
    apply_engine_updates(mundo, updates)
    assert all("{" not in p for p in mundo["pistas"])


def test_item12_narracao_sem_palavras_coladas():
    from app.story import separar_nomes_colados

    texto = separar_nomes_colados("Você chega à ponte.Severino acena,e a névoa sobe. Custa 1,5 moedas... Fim.", [])
    assert "ponte. Severino" in texto and "acena, e" in texto and "1,5" in texto and "..." in texto


def test_item12_mapa_e_filtro_de_rank_na_tela():
    # Cartão 375: sem mapa nesta peça, a bússola do componente fica vazia e escondida (nada do "2/3" velho).
    tela = Path("static/missao-tela.js").read_text(encoding="utf-8")
    assert 'bussola: mundo && mundo.mapa ? (mundo.mapa.nos || []).filter((n) => n.tipo === "objetivo" && n.estado === "concluido").length + "✓" : "",' in tela
    assert "bussola.hidden = !modelo.missao.bussola;" in tela
    # Aventuras por rank (20/12): o rank, já normalizado, corta a lista inteira, com o cartão aberto junto.
    aventuras = Path("static/aventuras.js").read_text(encoding="utf-8")
    assert "livres.filter((x) => x.rank === rank)" in aventuras and "rank: normalizarRank(m.rank)" in aventuras


# ---------------------------------------------------------------- item 13: registro ranqueado coerente
def test_item13_placar_do_golpe_soma_o_bonus_rolado_de_fato():
    """Com Bênção do Lume, o total somava o 1d4 e o placar mostrava só o bônus da arma (6 + 5 = 13)."""
    import re

    for seed in ("b1", "b2", "b3", "b4", "b5", "b6"):
        mundo = _mundo(inimigos=[{"id": "lobo", "nome": "Lobo", "vida": 40, "vidaMax": 40, "ca": 30, "ativo": True,
                                  "ataque": 0, "dano": 1}], bencao={"fonte": "Bênção do Lume", "dado": 4, "rodadas": 10})
        res = resolve_action(character=_kong(), world=mundo, action="Ataco o lobo.", seed=seed, mode="missao",
                             intent={"tipo": "ataque", "intencao": "atacar", "alvo": "Lobo"}, profile="normal",
                             abertura=False, now=0)
        rol = res["rolagem"]
        assert any("bênção +" in linha for linha in res["linhas"])
        assert rol["usado"] + rol["mod"] == rol["total"]
        linha = next(linha for linha in res["linhas"] if linha.startswith("⚔️ Ataque:"))
        m = re.match(r"⚔️ Ataque: (\d+) \+ (\d+) = (\d+)", linha)
        if m:
            assert int(m[1]) + int(m[2]) == int(m[3]) == rol["total"]


def test_item13_furia_tem_selo_soma_dois_itemizado_e_resistencia_com_a_conta():
    import random

    from app.engine.duel import _strike, make_profile

    furioso = make_profile("furioso", {"forca": 16, "agilidade": 12, "vigor": 14, "percepcao": 10, "intelecto": 8,
                                       "essencia": 10}, 3, nome="Brasa")
    alvo = make_profile("furioso", {"forca": 16, "agilidade": 12, "vigor": 14, "percepcao": 10, "intelecto": 8,
                                    "essencia": 10}, 3, nome="Cinza")
    assert furioso["danoFuria"] == 2
    furioso["ataque"], alvo["ca"] = 40, 1  # sempre acerta: o teste olha a conta do dano
    _d, linha = _strike(random.Random(3), furioso, alvo, half_damage=False)
    assert "+ fúria 2" in linha
    m = re.search(r"= (\d+) · (\d+) → (\d+) \(resistência\)", linha)
    assert m and m[1] == m[2] and int(m[3]) == max(1, int(m[2]) // 2)
    assert "metade:" not in linha
    tela = Path("static/duelo-tela.js").read_text(encoding="utf-8")
    # O mesmo selo do placar da mesa de grupo, sem o emoji de fogo (auditoria de UX de 23/12, A04).
    assert '" · Em Fúria"' in tela and "🔥" not in tela


def test_item13_heroi_contra_alvo_resistente_mostra_a_conta():
    mundo = _mundo(inimigos=[{"id": "golem", "nome": "Golem", "vida": 80, "vidaMax": 80, "ca": 1, "ativo": True,
                              "ataque": 0, "dano": 1, "resistencias": ["contundente", "cortante", "perfurante"]}])
    res = resolve_action(character=_kong(), world=mundo, action="Ataco o golem.", seed="r1", mode="missao",
                         intent={"tipo": "ataque", "intencao": "atacar", "alvo": "Golem"}, profile="normal",
                         abertura=False, now=0)
    texto = "\n".join(res["linhas"])
    m = re.search(r"resiste a [\wé]+: (\d+) → (\d+) \(resistência\)", texto)
    assert m and int(m[2]) == int(m[1]) // 2, texto


def test_item13_narracao_com_numero_em_branco_cai_na_reserva():
    from app.memory import mecanica_na_prosa
    from app.pvp import conferir_narracao_do_duelo

    for frase in ("A vida dela cai para  PV.", "Ela fica com /24.", "O golpe causa  de dano.", "Um total de , e passa."):
        assert mecanica_na_prosa(frase, {}), frase
    assert not mecanica_na_prosa("Você corre com cuidado para o centro da arena.", {})
    errou = {"rolagem": {"tipo": "ataque", "resultado": "falha", "usado": 6, "total": 11, "cd": 15},
             "linhas": ["⚔️ Ataque: 6 + 5 = 11 vs CA 15 — errou"],
             "mundo": {"vida": 30, "inimigos": [{"id": "oponente", "nome": "Bruna", "vida": 24, "vidaMax": 24, "ativo": True}]}}
    texto = conferir_narracao_do_duelo("Bruna recua e fica com  PV.", errou, errou["mundo"], "Ataco a Bruna.")
    assert "  PV" not in texto


def test_item13_placar_final_bate_com_o_desfecho():
    from app.engine.duel import fight, make_profile

    attrs = {"forca": 16, "agilidade": 12, "vigor": 14, "percepcao": 10, "intelecto": 8, "essencia": 10}
    for seed in range(12):
        a, b = make_profile("furioso", attrs, 3, nome="Brasa"), make_profile("espadachim", attrs, 3, nome="Bruna")
        r = fight(a, b, seed=str(seed))
        fim = r["linhas"][-1]
        assert f"Brasa: {r['vida']}/" in fim and f"Bruna: {r['vidaOponente']}/" in fim
        assert (r["vencedor"] == "jogador") == (r["vidaOponente"] == 0 < r["vida"])
        assert (r["vencedor"] == "oponente") == (r["vida"] == 0)


# ---------------------------------------------------------------- item 14: Prova da Guilda (caixa, cartão, boneco)
def test_item14_dano_mod_zero_declarado_nao_vira_dois():
    """O `or 2` do ataque dos inimigos trocava o danoMod 0 do Boneco (nível 1) por +2: d4+2 contra 7 a 9 PV."""
    from app.engine.acao_inimigos import _dano_mod

    assert _dano_mod({"danoMod": 0}) == 0 and _dano_mod({}) == 2 and _dano_mod({"danoMod": 3}) == 3


def test_item14_boneco_nao_tem_critico_e_o_heroi_nao_termina_a_prova_por_um_fio():
    from app.catalog import ensure_level_one_marks
    from app.engine import prova
    from app.engine.resolve import parse_intent
    from app.engine.sheet import apply_sheet_traits, blank_sheet
    from app.missions import STARTER
    from app.story import Character, initial_world

    assert prova.boneco(1)["semCritico"] and prova.boneco(1)["danoMod"] == 0
    attrs = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}
    intent = parse_intent(json.dumps({"intencao": "atacar", "teste": {"tipo": "ataque"}}))
    fracoes, quedas = [], 0
    for classe in ("grimorista", "devoto", "espadachim"):
        for s in range(20):
            sheet = ensure_level_one_marks(apply_sheet_traits(blank_sheet(classe, attrs, level=1), attrs))
            heroi = Character("c", "u", "R", "P", classe, "", attrs, sheet, {"inventario": [], "equipados": {}})
            mundo = prova.preparar(initial_world(heroi, STARTER), heroi.sheet)
            mundo["prova"]["etapa"] = "combate"
            for i in range(10):
                res = resolve_action(character=heroi, world=mundo, action="Ataco o boneco.", seed=f"{classe}{s}|{i}",
                                     mode="missao", intent=intent, profile="normal", abertura=False, now=0)
                mundo = res["mundo"]
                prova.depois(mundo, res)
                assert "crítico" not in " ".join(linha for linha in res["linhas"] if "Boneco" in linha and "ataca" in linha)
                if mundo["prova"]["etapa"] != "combate":
                    break
            quedas += mundo["prova"]["resultados"].get("combate") == "caiu"
            fracoes.append(mundo["vida"] / mundo["vidaMax"])
    assert sum(fracoes) / len(fracoes) >= 0.5
    assert quedas <= 4  # de 60 provas; antes da correção, ~1 em 6 dos frágeis caía


def test_item14_cartao_diz_dois_ataques_e_caixa_compacta_no_notebook():
    js = Path("static/app.js").read_text(encoding="utf-8")
    assert '" ataques"' in js and "Number(inimigo.ataques) > 1" in js
    tela = Path("static/duelo-tela.js").read_text(encoding="utf-8")
    assert "Number(f.ataques) > 1" in tela
    css = Path("static/celular.css").read_text(encoding="utf-8")
    assert "@media (min-width: 60rem) and (max-height: 50rem)" in css and "max-height: 18dvh" in css
    html = Path("static/index.html").read_text(encoding="utf-8")
    assert 'celular.css?v=3" media="print" data-tardio' in html  # entra tarde: não pesa na primeira tela (pin v=3 desde a fatia F3 do celular.css)
    assert "[1366, 768]" in Path("scripts/ux/checar-combate-celular.mjs").read_text(encoding="utf-8")


def test_item14_oponente_do_duelo_com_ataque_extra_leva_o_numero_de_ataques():
    from app.pvp import fighter_snapshot
    from app.story import Character

    attrs = {"forca": 16, "agilidade": 12, "vigor": 14, "percepcao": 10, "intelecto": 8, "essencia": 10}
    heroi = Character("c1", "u1", "Bruna", "Porto", "Errante", "", attrs,
                      {"classeId": "espadachim", "racaId": "humano", "nivel": 5, "vidaMax": 44},
                      {"inventario": [], "equipados": {}})
    assert fighter_snapshot(heroi, 5)["ataques"] == 2


def test_item13_furia_no_duelo_soma_no_primeiro_golpe_e_o_balanceamento_segue_na_faixa():
    """O +2 da Fúria entra no 1º golpe da rodada (como o golpe oculto); com ele em todos, o Furioso saía da faixa de
    35–65% do balanceamento (scripts/balanceamento.py, que roda no CI)."""
    from app.engine.duel import fight, make_profile

    attrs = {"forca": 18, "agilidade": 12, "vigor": 16, "percepcao": 10, "intelecto": 8, "essencia": 10}
    furioso = make_profile("furioso", attrs, 11, nome="Brasa")
    outro = make_profile("espadachim", attrs, 11, nome="Lume")
    linhas = [linha for s in range(6) for linha in fight(dict(furioso), dict(outro), f"f{s}")["linhas"]]
    segundos = [linha for linha in linhas if linha.startswith("⚔️ Brasa (2º ataque)")]
    primeiros = [linha for linha in linhas if linha.startswith("⚔️ Brasa (1º ataque)") and "dano" in linha]
    assert segundos and primeiros
    assert all("fúria" not in linha for linha in segundos)
    assert all("+ fúria 3" in linha for linha in primeiros)  # nível 11: +3
