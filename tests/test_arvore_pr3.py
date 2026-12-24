"""Árvore de Habilidades, Lote A1, PR3: ação de aprender, Mestres (taxa + investimento), A17 e pergaminhos de herança.

Decisões do Erick (21/12 19:05) que estes testes travam: Mestres nos portões de C2/C4/C5 com 3/6/9 nós próprios + taxa
em Runas; o 1º Mestre se conclui na formação (A12); o Mestre final é a passagem C4→C5 (A10); a contabilidade de pontos
credita cada promoção uma vez e preserva o maior degrau (A17)."""

import json

import pytest

from app import arvore
from app.arvore import (
    MESTRES,
    aprender_no,
    arvore_nova,
    concluir_mestre,
    estudar_heranca,
    item_pergaminho_heranca,
    materializar_pergaminhos,
    migrar,
    nos,
    nos_proprios,
    pontos_totais,
    saldo,
    troncos_proprios,
    utilizaveis,
)
from app.items import ITEMS, descrever
from app.techniques import TECNICAS, aprendidas, aprendidas_legado, estudar

ATRIBUTOS_ALTOS = {a: 16 for a in ("forca", "agilidade", "vigor", "intelecto", "percepcao", "essencia")}
# Grimório: C0 centelha e sopro_geada (aberturas); C1 raio_gelo (pede centelha) e vida_falsa; C2 relampago (pede raio_gelo).
FORMACAO_GRIMORIO = ["grimorio_centelha", "grimorio_sopro_geada", "grimorio_vida_falsa"]


@pytest.fixture
def ligada(monkeypatch):
    monkeypatch.setenv("FEATURE_ARVORE", "1")


@pytest.fixture
def desligada(monkeypatch):
    # Desde a virada (PR6), sem a variável a Árvore está ligada: desligada é com o valor explícito.
    monkeypatch.setenv("FEATURE_ARVORE", "0")


def heroi(nivel=1, rank=None, acesos=(), mestres=(), gastos=None, **extra):
    """Grimorista pleno com Árvore. `acesos` entram como `ponto` (gastos = quantos, salvo se dito)."""
    arv = arvore_nova()
    arv["nos"] = {tid: {"origem": "ponto"} for tid in acesos}
    arv["gastos"] = len(acesos) if gastos is None else gastos
    arv["mestres"] = {m: {"em": 0, "runas": 0} for m in mestres}
    base = {"classeId": "grimorista", "nivel": nivel, "reserva": "plena", "viaId": "grimorio", "arvore": arv}
    if rank:
        base["guilda"] = {"rank": rank}
    base.update(extra)
    return base


def copia(*objs):
    return json.loads(json.dumps(objs))


def falha_sem_mudar(sheet, satchel, *args, **kw):
    antes = copia(sheet, satchel)
    saida = aprender_no(sheet, satchel, *args, **kw)
    assert saida["ok"] is False and saida["linhas"][0]
    assert copia(sheet, satchel) == antes, "falha não pode gastar nada"
    return saida["linhas"][0]


# ------------------------------------------------------------------ A17: contabilidade de pontos


def test_a17_sobe_gasta_cai_de_rank_e_sobe_de_nivel_sem_divida(ligada):
    sheet = heroi(nivel=16, rank="A", gastos=20)
    assert pontos_totais(sheet) == 20 and saldo(sheet) == 0
    # Cai de rank (A → B): o ponto da promoção já creditada não some, e não vira dívida.
    sheet["guilda"] = {"rank": "B", "historico": [{"de": "A", "para": "B"}]}
    sheet["arvore"]["subidasCreditadas"] = 4
    assert pontos_totais(sheet) == 20 and saldo(sheet) == 0
    # Sobe de nível depois da queda: o ponto novo chega (antes do A17 ficava escondido na dívida).
    sheet["nivel"] = 17
    assert pontos_totais(sheet) == 21 and saldo(sheet) == 1


def test_a17_subir_cair_subir_nao_credita_duas_vezes():
    sheet = heroi(nivel=12, rank="B", guilda={"rank": "B", "historico": [
        {"de": None, "para": "C"}, {"de": "C", "para": "B"}, {"de": "B", "para": "C"}, {"de": "C", "para": "B"}]})
    assert pontos_totais(sheet) == 12 + 3


def test_a17_maior_degrau_vem_do_historico_da_guilda_mesmo_sem_a_arvore_ter_visto():
    sheet = heroi(nivel=16, guilda={"rank": "B", "historico": [{"de": "B", "para": "A"}, {"de": "A", "para": "B"}]})
    assert pontos_totais(sheet) == 20


def test_a17_maior_degrau_sobrevive_ao_historico_podado(ligada):
    sheet = heroi(nivel=16, rank="A", acesos=["grimorio_centelha"])
    aprender_no(sheet, {"runas": 0}, ATRIBUTOS_ALTOS, "grimorio_sopro_geada", agora=1)
    assert sheet["arvore"]["subidasCreditadas"] == 4  # a escrita da Árvore grava o degrau
    sheet["guilda"] = {"rank": "C"}  # histórico da Guilda podado/ausente
    assert pontos_totais(sheet) == 20


def test_a17_teto_25():
    assert pontos_totais(heroi(nivel=20, rank="S")) == 25
    assert pontos_totais(heroi(nivel=25, rank="S")) == 25  # guarda: nunca passa de 25


def test_a17_migracao_grava_o_degrau_conquistado():
    nova = migrar({**heroi(nivel=9, rank="C"), "arvore": None} | {"guilda": {"rank": "C"}})["sheet"]
    assert nova["arvore"]["subidasCreditadas"] == 2


# ------------------------------------------------------------------ aprender: caminho feliz


def test_aprender_caminho_feliz_gasta_ponto_marca_origem_e_historico(ligada):
    sheet, satchel = heroi(nivel=1), {"runas": 10}
    assert saldo(sheet) == 1
    saida = aprender_no(sheet, satchel, ATRIBUTOS_ALTOS, "grimorio_centelha", agora=7)
    assert saida["ok"] is True and saida["runasCobradas"] == 0 and saida["mestre"] is None
    assert sheet["arvore"]["nos"]["grimorio_centelha"] == {"origem": "ponto"}
    assert sheet["arvore"]["gastos"] == 1 and saldo(sheet) == 0 and satchel["runas"] == 10
    assert sheet["arvore"]["historico"][-1] == {"tipo": "aprender", "no": "grimorio_centelha", "pontos": 1,
                                                "runas": 0, "mestre": None, "em": 7}
    assert "grimorio_centelha" in utilizaveis(sheet) and "grimorio_centelha" in aprendidas(sheet)


def test_no_de_caminho_pode_ser_comprado_e_vira_utilizavel(ligada):
    sheet = heroi(nivel=3)
    sheet["arvore"]["nos"]["grimorio_centelha"] = {"origem": "caminho"}
    assert "grimorio_centelha" not in utilizaveis(sheet)
    assert aprender_no(sheet, {}, ATRIBUTOS_ALTOS, "grimorio_centelha")["ok"] is True
    assert sheet["arvore"]["nos"]["grimorio_centelha"]["origem"] == "ponto"


# ------------------------------------------------------------------ aprender: cada pré-condição falhando sem gastar


def test_flag_desligada_a_acao_nao_existe(desligada):
    sheet = heroi(nivel=5)
    assert "não está aberta" in falha_sem_mudar(sheet, {"runas": 999}, ATRIBUTOS_ALTOS, "grimorio_centelha")
    assert concluir_mestre(sheet, {"runas": 999}, "1")["ok"] is False


def test_flag_desligada_nada_muda_para_quem_ja_chama(desligada):
    for sheet in (heroi(nivel=5), {"classeId": "grimorista", "nivel": 5, "reserva": "plena", "viaId": "grimorio"}):
        assert aprendidas(sheet) == aprendidas_legado(sheet)


def test_ficha_sem_arvore_ou_sem_tecnicas(ligada):
    sem = {"classeId": "grimorista", "nivel": 5, "reserva": "plena", "viaId": "grimorio"}
    assert "ainda não tem Árvore" in falha_sem_mudar(sem, {}, ATRIBUTOS_ALTOS, "grimorio_centelha")
    nulo = heroi(nivel=5, traco="nulo")
    assert "não usa técnicas" in falha_sem_mudar(nulo, {}, ATRIBUTOS_ALTOS, "grimorio_centelha")


def test_no_inexistente(ligada):
    assert "não existe" in falha_sem_mudar(heroi(nivel=5), {}, ATRIBUTOS_ALTOS, "nao_existe")


def test_no_ja_aceso_ou_concedido(ligada):
    sheet = heroi(nivel=5, acesos=["grimorio_centelha"])
    assert "já está acesa" in falha_sem_mudar(sheet, {}, ATRIBUTOS_ALTOS, "grimorio_centelha")
    dada = heroi(nivel=5, tecnicasConcedidas=["aura_pele_ferro"])
    assert "kit" in falha_sem_mudar(dada, {}, ATRIBUTOS_ALTOS, "aura_pele_ferro")


def test_sem_saldo_de_pontos(ligada):
    sheet = heroi(nivel=1, acesos=["grimorio_centelha"])
    assert saldo(sheet) == 0
    assert "Sem pontos" in falha_sem_mudar(sheet, {}, ATRIBUTOS_ALTOS, "grimorio_sopro_geada")


def test_pre_requisito_apagado(ligada):
    assert nos()["grimorio_raio_gelo"]["preRequisito"] == "grimorio_centelha"
    motivo = falha_sem_mudar(heroi(nivel=3), {}, ATRIBUTOS_ALTOS, "grimorio_raio_gelo")
    assert motivo.startswith("Antes, acenda") and TECNICAS["grimorio_centelha"]["nome"] in motivo


def test_portao_de_atributo_permanente(ligada):
    sheet = heroi(nivel=5, acesos=[*FORMACAO_GRIMORIO, "grimorio_raio_gelo"], mestres=["1"])
    baixo = {**ATRIBUTOS_ALTOS, "intelecto": 11}
    assert falha_sem_mudar(sheet, {}, baixo, "grimorio_relampago") == (
        "A camada III (Maestria inicial) pede Intelecto 12; você tem 11.")
    assert aprender_no(sheet, {}, {**baixo, "intelecto": 12}, "grimorio_relampago")["ok"] is True


def test_camada_alem_do_alcance_nao_se_aprende_para_ficar_suspensa(ligada):
    # Pleno nível 2 alcança só o C1; o Relâmpago (C2) nasceria suspenso.
    sheet = heroi(nivel=2, acesos=[*FORMACAO_GRIMORIO, "grimorio_raio_gelo"], mestres=["1"], gastos=0)
    assert "destrava no nível" in falha_sem_mudar(sheet, {}, ATRIBUTOS_ALTOS, "grimorio_relampago")


# ------------------------------------------------------------------ Mestres


def test_mestres_registrados_como_decididos():
    assert [(m["camada"], m["nosProprios"], m["runas"]) for m in MESTRES] == [(2, 3, 75), (4, 6, 300), (5, 9, 750)]


def test_primeiro_mestre_cobrado_ao_cruzar_o_portao_uma_vez_so(ligada):
    sheet = heroi(nivel=5, rank="C", acesos=[*FORMACAO_GRIMORIO, "grimorio_raio_gelo"])
    satchel = {"runas": 100}
    saida = aprender_no(sheet, satchel, ATRIBUTOS_ALTOS, "grimorio_relampago", agora=5)
    assert saida["ok"] is True and saida["mestre"] == "1" and saida["runasCobradas"] == 75
    assert satchel["runas"] == 25 and "1" in sheet["arvore"]["mestres"]
    tipos = [h["tipo"] for h in sheet["arvore"]["historico"]]
    assert tipos == ["mestre", "aprender"]
    assert sheet["arvore"]["historico"][0] == {"tipo": "mestre", "mestre": "1", "runas": 75, "em": 5}
    # Outro nó de C2/C3: o Mestre já está concluído, não cobra de novo.
    sheet["arvore"]["nos"]["magia_raio_linha"] = {"origem": "caminho"}
    segunda = aprender_no(sheet, satchel, ATRIBUTOS_ALTOS, "magia_area_fogo")
    assert segunda["ok"] is True and segunda["runasCobradas"] == 0 and satchel["runas"] == 25


def test_mestre_sem_runas_e_atomico(ligada):
    sheet = heroi(nivel=5, acesos=[*FORMACAO_GRIMORIO, "grimorio_raio_gelo"])
    motivo = falha_sem_mudar(sheet, {"runas": 74}, ATRIBUTOS_ALTOS, "grimorio_relampago")
    assert motivo == "O 1º Mestre cobra 75 Runas; você tem 74."


def test_mestre_sem_investimento_na_propria_via(ligada):
    # Só 2 nós próprios (o raio_gelo é caminho e o universal não conta): o portão do C2 não abre.
    sheet = heroi(nivel=5, acesos=["grimorio_centelha", "grimorio_sopro_geada", "magia_golpe_certo"])
    sheet["arvore"]["nos"]["grimorio_raio_gelo"] = {"origem": "caminho"}
    assert nos_proprios(sheet) == ["grimorio_centelha", "grimorio_sopro_geada"]
    motivo = falha_sem_mudar(sheet, {"runas": 999}, ATRIBUTOS_ALTOS, "grimorio_relampago")
    assert "pede 3 técnicas da sua Via" in motivo and "você tem 2" in motivo


def test_a12_primeiro_mestre_concluivel_na_formacao_por_qualquer_reserva(ligada):
    # Marcial (preso no C1): conclui o 1º Mestre com 3 nós de C0–C1, sem camada nenhuma, e destrava o dip.
    sheet = heroi(nivel=8, classeId="punho_de_aura", reserva="marcial", viaId="aura",
                  acesos=["aura_punho", "aura_estalo", "aura_pele_ferro"])
    satchel = {"runas": 80}
    assert "só depois do 1º Mestre" in falha_sem_mudar(sheet, satchel, ATRIBUTOS_ALTOS, "trans_remendo")
    saida = concluir_mestre(sheet, satchel, "1", agora=3)
    assert saida["ok"] is True and saida["runasCobradas"] == 75 and satchel["runas"] == 5
    assert sheet["arvore"]["mestres"]["1"] == {"em": 3, "runas": 75}
    assert concluir_mestre(sheet, satchel, "1")["ok"] is False  # não cobra duas vezes
    assert aprender_no(sheet, satchel, ATRIBUTOS_ALTOS, "trans_remendo")["ok"] is True
    assert satchel["runas"] == 5


def test_concluir_mestre_sem_runas_ou_sem_investimento_nao_muda_nada(ligada):
    sheet = heroi(nivel=8, acesos=FORMACAO_GRIMORIO)
    antes = copia(sheet)
    assert concluir_mestre(sheet, {"runas": 10}, "1")["ok"] is False
    assert concluir_mestre(sheet, {"runas": 999}, "2")["linhas"] == ["Antes, conclua o 1º Mestre."]
    assert concluir_mestre(heroi(nivel=8, acesos=FORMACAO_GRIMORIO[:2]), {"runas": 999}, "1")["ok"] is False
    assert copia(sheet) == antes


def test_a10_mestre_final_e_a_passagem_de_c4_para_c5(ligada):
    # Nível 17 pleno (C5), Intelecto 16. O ápice do Grimório pede o caminho aceso, 9 nós próprios e o Mestre final.
    ate_c5 = arvore.caminho_ate("grimorio_cadeia_relampagos")
    proprios = [*dict.fromkeys([*FORMACAO_GRIMORIO, "grimorio_raio_gelo", "grimorio_relampago", *ate_c5])]
    sheet = heroi(nivel=17, rank="S", acesos=proprios[:8], mestres=["1", "2"])
    for tid in ate_c5:
        sheet["arvore"]["nos"].setdefault(tid, {"origem": "caminho"})
    assert len(nos_proprios(sheet)) == 8
    motivo = falha_sem_mudar(sheet, {"runas": 9999}, ATRIBUTOS_ALTOS, "grimorio_cadeia_relampagos")
    assert "pede 9 técnicas" in motivo
    sheet["arvore"]["nos"]["grimorio_muralha_gelo"] = {"origem": "heranca"}
    assert len(nos_proprios(sheet)) == 9
    assert "750 Runas" in falha_sem_mudar(sheet, {"runas": 749}, ATRIBUTOS_ALTOS, "grimorio_cadeia_relampagos")
    satchel = {"runas": 750}
    saida = aprender_no(sheet, satchel, ATRIBUTOS_ALTOS, "grimorio_cadeia_relampagos")
    assert saida["ok"] is True and saida["mestre"] == "3" and satchel["runas"] == 0


def test_mestres_em_ordem_c4_sem_o_primeiro_nao_abre(ligada):
    sheet = heroi(nivel=13, acesos=[*FORMACAO_GRIMORIO, "grimorio_raio_gelo", "grimorio_relampago",
                                    "magia_prender", "magia_parar_tempo"])
    assert falha_sem_mudar(sheet, {"runas": 9999}, ATRIBUTOS_ALTOS, "grimorio_muralha_gelo") == \
        "Antes, conclua o 1º Mestre."


def test_no_proprio_suspenso_nao_conta_como_investimento():
    sheet = heroi(nivel=1, acesos=["grimorio_centelha", "grimorio_sopro_geada", "grimorio_relampago"])
    assert "grimorio_relampago" not in nos_proprios(sheet)  # C2 suspenso no nível 1


def test_heroi_sem_via_conta_energia_e_qualquer_via_como_proprios():
    sem_via = {"classeId": "desperto", "nivel": 5, "reserva": "plena", "viaId": ""}
    assert troncos_proprios(sem_via) == {"", "*"}
    assert troncos_proprios(heroi()) == {"grimorio"}
    assert troncos_proprios({"classeId": "furioso", "reserva": "nenhuma", "viaId": ""}) == set()


# ------------------------------------------------------------------ dip


def _aberta_de_fora(camada):
    return next(no for no in nos().values() if no["camada"] == camada and no["preRequisito"] is None
                and no["tronco"] not in {"grimorio", "*", ""})


def test_dip_barrado_antes_do_mestre_e_liberado_depois(ligada):
    fora = _aberta_de_fora(1)
    sheet = heroi(nivel=5, acesos=FORMACAO_GRIMORIO)
    assert "só depois do 1º Mestre" in falha_sem_mudar(sheet, {"runas": 999}, ATRIBUTOS_ALTOS, fora["id"])
    sheet["arvore"]["mestres"] = {"1": {"em": 0, "runas": 75}}
    assert aprender_no(sheet, {"runas": 0}, ATRIBUTOS_ALTOS, fora["id"])["ok"] is True


LIMITE_FORA_NO_C1 = "Fora da sua Via, o limite é a camada II (Fundamento), a mais funda que você acendeu na sua."

def test_dip_nunca_mais_fundo_fora_do_que_dentro(ligada):
    fora = _aberta_de_fora(2)
    sheet = heroi(nivel=9, acesos=[*FORMACAO_GRIMORIO, "grimorio_raio_gelo"], mestres=["1"])
    assert falha_sem_mudar(sheet, {}, ATRIBUTOS_ALTOS, fora["id"]) == LIMITE_FORA_NO_C1
    # Acendeu um C2 na própria Via: o C2 de fora passa.
    sheet["arvore"]["nos"]["grimorio_relampago"] = {"origem": "ponto"}
    sheet["arvore"]["gastos"] += 1
    assert aprender_no(sheet, {}, ATRIBUTOS_ALTOS, fora["id"])["ok"] is True


def test_dip_nao_conta_concessao_nem_universal_para_a_profundidade(ligada):
    fora = _aberta_de_fora(2)
    sheet = heroi(nivel=9, acesos=[*FORMACAO_GRIMORIO, "magia_golpe_certo", "magia_adivinhacao", "magia_rastro_achado"],
                  mestres=["1"], gastos=0,
                  tecnicasConcedidas=["grimorio_relampago"])
    assert falha_sem_mudar(sheet, {}, ATRIBUTOS_ALTOS, fora["id"]) == LIMITE_FORA_NO_C1


def test_qualquer_via_nao_e_dip(ligada):
    sheet = heroi(nivel=3)
    assert nos()["magia_golpe_certo"]["tronco"] == "*"
    assert aprender_no(sheet, {}, ATRIBUTOS_ALTOS, "magia_golpe_certo")["ok"] is True


# ------------------------------------------------------------------ pergaminhos guardados


def _guardados(ids):
    sheet = heroi(nivel=5)
    sheet["arvore"]["pergaminhosGuardados"] = list(ids)
    return sheet


def test_toda_tecnica_tem_pergaminho_de_heranca_fora_da_loja():
    for tid in TECNICAS:
        info = descrever(item_pergaminho_heranca(tid))
        item = ITEMS[info["id"]]
        assert item["mecanica"] == {"ensina": tid, "heranca": True} and item["origem"] == ["heranca"]


def test_materializar_uma_vez_so(ligada):
    sheet, satchel = _guardados(["grimorio_centelha", "grimorio_raio_gelo"]), {"inventario": ["Poção de Cura"]}
    saida = materializar_pergaminhos(sheet, satchel)
    assert saida["itens"] == [item_pergaminho_heranca("grimorio_centelha"), item_pergaminho_heranca("grimorio_raio_gelo")]
    assert satchel["inventario"] == ["Poção de Cura", *saida["itens"]]
    assert sheet["arvore"]["pergaminhosGuardados"] == []
    assert sheet["arvore"]["pergaminhosMaterializados"] == ["grimorio_centelha", "grimorio_raio_gelo"]
    antes = copia(sheet, satchel)
    assert materializar_pergaminhos(sheet, satchel)["itens"] == []
    assert copia(sheet, satchel) == antes
    # Mesmo se o id voltar à lista por engano, não duplica.
    sheet["arvore"]["pergaminhosGuardados"] = ["grimorio_centelha"]
    assert materializar_pergaminhos(sheet, satchel)["itens"] == []
    assert satchel["inventario"].count(item_pergaminho_heranca("grimorio_centelha")) == 1


def test_materializar_com_flag_desligada_nao_faz_nada(desligada):
    sheet, satchel = _guardados(["grimorio_centelha"]), {"inventario": []}
    antes = copia(sheet, satchel)
    assert materializar_pergaminhos(sheet, satchel)["itens"] == []
    assert copia(sheet, satchel) == antes


def test_estudar_pergaminho_de_heranca_acende_o_no_sem_ponto(ligada):
    sheet, satchel = _guardados(["grimorio_raio_gelo"]), {"inventario": []}
    materializar_pergaminhos(sheet, satchel)
    item = item_pergaminho_heranca("grimorio_raio_gelo")
    saida = estudar(sheet, satchel, item)
    assert saida["ok"] is True
    assert sheet["arvore"]["nos"]["grimorio_raio_gelo"] == {"origem": "heranca"}
    assert sheet["arvore"]["nos"]["grimorio_centelha"] == {"origem": "caminho"}  # o caminho que faltava
    assert sheet["arvore"]["gastos"] == 0 and saldo(sheet) == 5
    assert item not in satchel["inventario"]
    assert "grimorio_raio_gelo" in utilizaveis(sheet)
    # Uma segunda cópia não acende de novo nem some da mochila.
    satchel["inventario"].append(item)
    assert estudar(sheet, satchel, item)["ok"] is False and item in satchel["inventario"]


def test_estudar_pergaminho_de_heranca_com_flag_desligada_nao_ensina_nem_some(desligada):
    sheet, satchel = heroi(nivel=5), {"inventario": [item_pergaminho_heranca("grimorio_centelha")]}
    antes = copia(sheet, satchel)
    assert estudar(sheet, satchel, satchel["inventario"][0])["ok"] is False
    assert copia(sheet, satchel) == antes


def test_estudar_heranca_acima_da_camada_acende_suspensa(ligada):
    sheet = heroi(nivel=1)
    assert estudar_heranca(sheet, "grimorio_relampago")["ok"] is True
    assert "grimorio_relampago" not in utilizaveis(sheet)
    sheet["nivel"] = 5
    assert "grimorio_relampago" in utilizaveis(sheet)


def test_migracao_e_materializacao_ponta_a_ponta(ligada):
    # Teto artificial: o excedente da trilha fica guardado, vira pergaminho e volta pela Árvore sem ponto.
    sheet = {"classeId": "grimorista", "nivel": 9, "reserva": "plena", "viaId": "grimorio"}
    indice = nos()
    acesos, excedente, _ = arvore._acender(aprendidas(sheet), indice, 1)
    arv = arvore_nova()
    arv["nos"] = acesos
    arvore._guardar_excedente(excedente, set(), arv, {})
    sheet["arvore"] = arv
    satchel = {"inventario": []}
    itens = materializar_pergaminhos(sheet, satchel)["itens"]
    assert itens and len(itens) == len(arv["pergaminhosMaterializados"])
    for item in itens:
        assert estudar(sheet, satchel, item)["ok"] is True
    assert set(utilizaveis(sheet)) == set(aprendidas_legado({k: v for k, v in sheet.items() if k != "arvore"}))
    assert sheet["arvore"]["gastos"] == 0 and satchel["inventario"] == []


# ------------------------------------------------------------------ casos oficiais seguem sem perda


def test_casos_oficiais_seguem_sem_perda_e_com_o_saldo_inteiro(ligada):
    from tests.test_arvore import tizatto_like, wendel_like

    w = migrar(wendel_like())["sheet"]
    assert saldo(w) == 20 and utilizaveis(w) == []
    t = migrar(tizatto_like())["sheet"]
    assert saldo(t) == 13 and set(utilizaveis(t)) == set(aprendidas_legado(tizatto_like()))
