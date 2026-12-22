"""Árvore de Habilidades, Lote A1, PR1: tabela gerada, flag e migração pura (brief §7, recorte do PR1)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from app import arvore
from app.arvore import (
    PORTAO_ATRIBUTO,
    TABELA_PATH,
    VALOR_PERGAMINHO,
    arvore_ligada,
    arvore_nova,
    caminho_ate,
    gerar_tabela,
    migrar,
    migrar_se_ligada,
    nos,
    pontos_retroativos,
    saldo,
    suspensao,
    tabela_em_texto,
    teto_heranca,
    utilizaveis,
)
from app.catalog import VIAS
from app.items import descrever, item_por_id
from app.shop import COMERCIANTES
from app.techniques import TECNICAS, aprendidas

RAIZ = Path(__file__).resolve().parent.parent
ATRIBUTO_DA_VIA = {v["id"]: v["atributo"] for v in VIAS}


def ficha(**extra):
    base = {"classeId": "grimorista", "nivel": 1, "reserva": "plena", "viaId": "grimorio", "peMax": 4}
    base.update(extra)
    return base


def pergaminhos_de(*vias, circulo_max=5):
    return [tid for tid, t in TECNICAS.items()
            if t["fonte"] == "pergaminho" and t["via"] in vias and int(t["circulo"]) <= circulo_max]


# ------------------------------------------------------------------ gerador


def test_tabela_versionada_e_a_que_o_gerador_produz_agora():
    assert TABELA_PATH.read_text(encoding="utf-8") == tabela_em_texto(gerar_tabela())
    saida = subprocess.run([sys.executable, "scripts/gerar_arvore.py", "--conferir"], cwd=RAIZ,
                           capture_output=True, text=True)
    assert saida.returncode == 0, saida.stdout + saida.stderr


def test_gerador_e_repetivel_e_acompanha_o_catalogo():
    assert gerar_tabela() == gerar_tabela()
    menor = {tid: t for tid, t in TECNICAS.items() if tid != "grimorio_relampago"}
    sem_um = gerar_tabela(menor)
    assert sem_um["total"] == len(TECNICAS) - 1
    assert "grimorio_relampago" not in {no["id"] for no in sem_um["nos"]}


def test_tabela_cobre_100_por_cento_do_catalogo():
    indice = nos()
    assert len(indice) == len(TECNICAS) == arvore.tabela()["total"]
    assert set(indice) == set(TECNICAS)
    for tid, no in indice.items():
        tecnica = TECNICAS[tid]
        assert no["tronco"] == tecnica["via"] and no["galho"] == tecnica["modo"]
        assert no["camada"] == int(tecnica["circulo"]) and no["custo"] == 1


def test_todo_no_tem_pre_requisito_valido():
    indice = nos()
    for tid, no in indice.items():
        pre = no["preRequisito"]
        mesmo_galho = [n for n in indice.values() if (n["tronco"], n["galho"]) == (no["tronco"], no["galho"])]
        abaixo = [n["camada"] for n in mesmo_galho if n["camada"] < no["camada"]]
        if pre is None:
            assert not abaixo, f"{tid}: tem nó abaixo no galho e ficou sem pré-requisito"
            continue
        anterior = indice[pre]
        assert (anterior["tronco"], anterior["galho"]) == (no["tronco"], no["galho"]), tid
        assert anterior["camada"] == max(abaixo), f"{tid}: pré-requisito fora da camada de baixo mais próxima"
        assert tid not in caminho_ate(tid, indice)  # sem ciclo
    # Irmãos da mesma camada não se travam.
    assert all(indice[no["preRequisito"]]["camada"] < no["camada"] for no in indice.values() if no["preRequisito"])


def test_portoes_por_camada():
    assert PORTAO_ATRIBUTO == {2: 12, 3: 14, 4: 15, 5: 16}
    for tid, no in nos().items():
        if no["camada"] <= 1:
            assert no["portao"] is None, tid
            continue
        assert no["portao"]["minimo"] == PORTAO_ATRIBUTO[no["camada"]], tid
        esperado = {"*": arvore.ATRIBUTO_DA_VIA_DO_HEROI, "": arvore.ATRIBUTO_SEM_VIA}.get(no["tronco"])
        assert no["portao"]["atributo"] == (esperado or ATRIBUTO_DA_VIA[no["tronco"]]), tid


# ------------------------------------------------------------------ flag e compatibilidade


def test_flag_desligada_nao_muda_nada(monkeypatch):
    # Desde a virada (PR6), desligar é explícito: sem a variável, a Árvore está ligada.
    monkeypatch.setenv("FEATURE_ARVORE", "0")
    sheet, satchel = ficha(nivel=5), {"inventario": ["Poção de Cura"]}
    copia = json.loads(json.dumps(sheet))
    assert arvore_ligada() is False
    saida = migrar_se_ligada(sheet, satchel)
    assert saida["sheet"] is sheet and saida["satchel"] is satchel and saida["relatorio"] is None
    assert sheet == copia and "arvore" not in sheet


def test_flag_ligada_por_padrao_desde_a_virada(monkeypatch):
    monkeypatch.delenv("FEATURE_ARVORE", raising=False)
    assert arvore_ligada() is True
    assert migrar_se_ligada(ficha(), {})["relatorio"]["usaTecnicas"] is True


def test_flag_ligada_pelo_ambiente_ou_pelas_configuracoes(monkeypatch):
    monkeypatch.setenv("FEATURE_ARVORE", "1")
    assert arvore_ligada() is True
    assert migrar_se_ligada(ficha(), {})["relatorio"]["usaTecnicas"] is True

    class Config:
        feature_arvore = False

    assert arvore_ligada(Config()) is False


def test_ficha_sem_arvore_usa_o_aprendidas_de_hoje():
    for sheet in (ficha(), ficha(nivel=9, tecnicasAprendidas=["grimorio_relampago"]), ficha(viaId="", reserva="nenhuma"),
                  ficha(traco="nulo"), {}):
        assert utilizaveis(sheet) == aprendidas(sheet)


# ------------------------------------------------------------------ pontos


@pytest.mark.parametrize(("nivel", "rank", "pontos"), [(15, "A", 19), (20, "S", 25), (1, None, 1), (1, "E", 1),
                                                       (4, "D", 5), (11, "B", 14)])
def test_pontos_retroativos(nivel, rank, pontos):
    sheet = ficha(nivel=nivel, guilda={"rank": rank} if rank else {})
    assert pontos_retroativos(sheet) == pontos


def test_heroi_novo_nasce_com_arvore_apagada_e_o_ponto_do_nivel_1():
    sheet = ficha(arvore=arvore_nova())
    assert sheet["arvore"]["nos"] == {} and saldo(sheet) == 1
    assert aprendidas(ficha())  # hoje: o kit da Via entraria sozinho
    assert utilizaveis(sheet) == []  # com a Árvore: nada aceso de graça


def test_saldo_nunca_negativo():
    sheet = ficha(nivel=3, arvore={**arvore_nova(), "gastos": 9})
    assert saldo(sheet) == 0


# ------------------------------------------------------------------ migração


def _confere_caminhos(sheet):
    acesos = sheet["arvore"]["nos"]
    for tid in acesos:
        assert all(passo in acesos for passo in caminho_ate(tid)), tid


def test_migracao_mantem_o_mesmo_conjunto_utilizavel():
    sheet = ficha(nivel=9, guilda={"rank": "C"},
                  tecnicasAprendidas=["grimorio_relampago", "magia_area_fogo", "magia_ler_oculto"],
                  tecnicasConcedidas=["fe_lanca_luz", "sangue_garra"], deck=["grimorio_centelha"])
    original = json.loads(json.dumps(sheet))
    saida = migrar(sheet, {"inventario": []}, agora=1)
    nova, rel = saida["sheet"], saida["relatorio"]
    assert sheet == original  # função pura
    assert set(utilizaveis(nova)) == set(aprendidas(sheet))
    assert rel["perdidas"] == [] and rel["pergaminhos"] == [] and rel["suspensas"] == []
    assert set(rel["heranca"]) == set(aprendidas(sheet))
    assert {"fe_lanca_luz", "sangue_garra", "magia_ler_oculto"} <= set(rel["heranca"])  # concedida e "*" também
    assert all(nova["arvore"]["nos"][tid]["origem"] == "caminho" for tid in rel["caminho"])
    assert rel["nosDeHeranca"] == len(rel["heranca"]) + len(rel["caminho"])
    _confere_caminhos(nova)
    # Herança não é cobrada: os pontos retroativos ficam inteiros.
    assert rel["pontosRetroativos"] == 11 and saldo(nova) == 11 and nova["arvore"]["gastos"] == 0
    assert nova["arvore"]["historico"] == [{"tipo": "migracao", "pontos": 11, "em": 1}]
    # Nada antigo é apagado.
    assert nova["deck"] == ["grimorio_centelha"] and nova["tecnicasAprendidas"] == sheet["tecnicasAprendidas"]


def test_caminho_de_heranca_acende_sem_virar_tecnica_nova():
    sheet = ficha(nivel=9, tecnicasAprendidas=["grimorio_relampago"])
    rel = migrar(sheet)["relatorio"]
    for tid in rel["caminho"]:
        assert tid not in aprendidas(sheet)
        assert tid not in utilizaveis(migrar(sheet)["sheet"])


def test_migracao_e_idempotente():
    nova = migrar(ficha(nivel=5))["sheet"]
    de_novo = migrar(nova)
    assert de_novo["sheet"] == nova and de_novo["relatorio"]["jaMigrada"] is True


def test_teto_de_heranca_nos_dois_lados_do_max():
    assert teto_heranca(1) == 14 and teto_heranca(3) == 14 and teto_heranca(4) == 15 and teto_heranca(25) == 36


def test_teto_pequeno_piso_14_excedente_vira_pergaminho_na_mochila():
    # Nível 1 (PR 1): teto 14. Kit da Via + todos os pergaminhos de círculo 1 do Grimório e de Qualquer Via.
    sheet = ficha(tecnicasAprendidas=pergaminhos_de("grimorio", "*", circulo_max=1))
    antes = aprendidas(sheet)
    assert len(antes) > 14
    saida = migrar(sheet, {"inventario": ["Poção de Cura"]})
    nova, mochila, rel = saida["sheet"], saida["satchel"], saida["relatorio"]
    assert rel["teto"] == 14 and rel["nosDeHeranca"] == 14 and len(nova["arvore"]["nos"]) == 14
    _confere_caminhos(nova)
    # Nada some: o que não coube está na mochila como pergaminho de herança, que ensina a mesma técnica.
    perdidas = set(rel["perdidas"])
    assert perdidas and perdidas == {p["id"] for p in rel["pergaminhos"]}
    assert set(utilizaveis(nova)) | perdidas == set(antes)
    assert mochila["inventario"][0] == "Poção de Cura"
    for pergaminho in rel["pergaminhos"]:
        assert pergaminho["destino"] == "mochila" and pergaminho["item"] in mochila["inventario"]
        definicao = item_por_id(descrever(pergaminho["item"])["id"])
        assert definicao["mecanica"] == {"ensina": pergaminho["id"], "heranca": True}


def test_teto_grande_pr_mais_11():
    # Nível 20 rank S (PR 25): teto 36. Concedidas de todas as Vias passam do teto; o excedente concedido continua
    # valendo pela fonte dele (não gera pergaminho repetido).
    sheet = ficha(nivel=20, guilda={"rank": "S"}, tecnicasConcedidas=list(TECNICAS))
    antes = aprendidas(sheet)
    assert len(antes) > 36
    saida = migrar(sheet)
    rel = saida["relatorio"]
    assert rel["teto"] == 36 and rel["nosDeHeranca"] == 36
    assert {p["destino"] for p in rel["pergaminhos"]} == {"concedida"}
    assert set(utilizaveis(saida["sheet"])) == set(antes) and rel["perdidas"] == []


def test_excedente_da_trilha_da_via_fica_guardado_na_arvore():
    indice = nos()
    # Um teto artificial de 1 nó: o resto da trilha da Via (sem item de pergaminho no catálogo) fica guardado.
    saida = arvore._acender(aprendidas(ficha()), indice, 1)
    _acesos, excedente, _ = saida
    destino = arvore._guardar_excedente(excedente, set(), arvore_nova() | {"pergaminhosGuardados": []}, {})
    assert excedente and all(d["destino"] == "guardado" for d in destino if TECNICAS[d["id"]]["fonte"] == "via")


# Casos OFICIAIS (A13, decisão do Erick 21/12 19:05): reproduções fiéis das fichas reais do dump de produção de
# 21/12 (apagado depois; só os números e a forma da ficha foram guardados). Regressão nomeada: não afrouxar.
WENDEL_HABILIDADES = ["contra_ataque", "golpe_carregado", "ataque_furtivo", "provocar", "comando", "combo",
                      "ler_adversario", "fuga", "labia", "deducao", "desfazer", "esquiva_instinto", "segundo_folego"]


def wendel_like():
    """Wendel (Cavaleiro Gigante): Furioso, sem Via, reserva nenhuma, nível 16, rank A. Zero técnicas de Árvore; o
    poder dele são 13 habilidades de classe/kit, fora da Árvore."""
    return {"classeId": "furioso", "nivel": 16, "reserva": "nenhuma", "viaId": "", "guilda": {"rank": "A"},
            "habilidades": list(WENDEL_HABILIDADES)}


def tizatto_like():
    """Tizatto (Invocador de Sombras): Grimório, nível 10, rank B. A trilha da Via (9 no dump + `grimorio_areia_relogio`,
    que entrou no catálogo depois e vem sozinha pelo legado), 7 pergaminhos estudados e 2 técnicas de Rancor
    concedidas; com o caminho, a herança é exatamente o teto (24)."""
    return {"classeId": "invocador", "nivel": 10, "reserva": "plena", "viaId": "grimorio", "guilda": {"rank": "B"},
            "tecnicasAprendidas": ["magia_agulha_mente", "magia_area_fogo", "magia_barreira", "magia_pernas_lebre",
                                   "magia_tranca_chave", "magia_veu_tinta", "magia_voz_prende"],
            "tecnicasConcedidas": ["rancor_escarnio", "rancor_mau_olhado"]}


def test_caso_oficial_wendel_nivel_16_rank_a_zero_tecnicas_13_habilidades_preservadas():
    from app.poderes_mundo import poderes_da_ficha

    sheet = wendel_like()
    assert aprendidas(sheet) == []  # zero técnicas de Árvore hoje
    saida = migrar(sheet)
    nova, rel = saida["sheet"], saida["relatorio"]
    assert rel["pontosRetroativos"] == 20 and rel["teto"] == 31
    assert rel["nosDeHeranca"] == 0 and rel["heranca"] == [] and rel["caminho"] == []
    assert rel["pergaminhos"] == [] and rel["perdidas"] == [] and rel["runas"] == 0
    assert nova["arvore"]["nos"] == {} and saldo(nova) == 20
    # As 13 habilidades de classe/kit ficam fora da Árvore e intactas.
    assert nova["habilidades"] == WENDEL_HABILIDADES
    assert poderes_da_ficha(nova)["habilidade"] == poderes_da_ficha(sheet)["habilidade"] == WENDEL_HABILIDADES
    assert not set(WENDEL_HABILIDADES) & set(TECNICAS)


def test_caso_oficial_tizatto_nivel_10_rank_b_24_nos_de_heranca_excesso_zero():
    sheet = tizatto_like()
    antes = aprendidas(sheet)
    assert len(antes) == 19
    saida = migrar(sheet)
    nova, rel = saida["sheet"], saida["relatorio"]
    assert rel["pontosRetroativos"] == 13 and rel["teto"] == 24
    assert rel["nosDeHeranca"] == 24 == len(nova["arvore"]["nos"])
    assert len(rel["heranca"]) == 19 and len(rel["caminho"]) == 5
    assert rel["pergaminhos"] == [] and nova["arvore"]["pergaminhosGuardados"] == []  # excesso 0
    assert rel["perdidas"] == [] and rel["utilizaveisDepois"] == rel["utilizaveisAntes"] == sorted(antes)
    assert saldo(nova) == 13
    _confere_caminhos(nova)


def test_tecnica_acima_da_camada_nasce_suspensa_e_des_suspende_ao_subir():
    # Meia reserva no nível 4: círculo 1. O Relâmpago (círculo 2) guardado na ficha hoje não é utilizável.
    sheet = ficha(classeId="artifice", reserva="meia", nivel=4, tecnicasAprendidas=["grimorio_relampago"])
    assert "grimorio_relampago" not in aprendidas(sheet)
    saida = migrar(sheet)
    nova, rel = saida["sheet"], saida["relatorio"]
    assert nova["arvore"]["nos"]["grimorio_relampago"]["origem"] == "heranca"
    assert rel["suspensas"] == [{"id": "grimorio_relampago",
                                 "motivo": "Você já sabe, falta fôlego: destrava no nível 5."}]
    assert "grimorio_relampago" not in utilizaveis(nova)
    nova["nivel"] = 5
    assert suspensao(nova, "grimorio_relampago") == ""
    assert "grimorio_relampago" in utilizaveis(nova)


def test_reserva_que_nunca_alcanca_o_circulo_diz_o_motivo():
    sheet = ficha(classeId="punho_de_aura", reserva="marcial", viaId="aura", nivel=8,
                  tecnicasConcedidas=["magia_area_fogo"])
    nova = migrar(sheet)["sheet"]
    assert "esta reserva não alcança" in suspensao(nova, "magia_area_fogo")


@pytest.mark.parametrize("sheet", [ficha(viaId="", reserva="nenhuma"), ficha(traco="nulo"), {"nivel": 3}, {}])
def test_heroi_sem_via_nem_reserva_nao_quebra(sheet):
    saida = migrar(sheet)
    assert saida["relatorio"]["usaTecnicas"] is False and saida["relatorio"]["nosDeHeranca"] == 0
    assert saida["sheet"]["arvore"]["nos"] == {} and utilizaveis(saida["sheet"]) == []


def test_energia_sem_via_migra_pelo_tronco_de_energia():
    sheet = {"classeId": "desperto", "nivel": 3, "reserva": "plena", "viaId": ""}
    antes = aprendidas(sheet)
    assert antes and all(TECNICAS[tid]["via"] == "" for tid in antes)
    rel = migrar(sheet)["relatorio"]
    assert rel["perdidas"] == [] and set(rel["heranca"]) == set(antes)


def test_tecnica_sem_no_vira_runas_pelo_valor_do_pergaminho():
    indice = {tid: no for tid, no in nos().items() if tid not in {"grimorio_relampago", "grimorio_raio_gelo"}}
    sheet = ficha(nivel=9, tecnicasAprendidas=["grimorio_relampago"])
    rel = migrar(sheet, indice=indice)["relatorio"]
    assert {(r["id"], r["runas"]) for r in rel["semNo"]} == {("grimorio_relampago", 250), ("grimorio_raio_gelo", 100)}
    assert rel["runas"] == 350


def test_valor_do_pergaminho_e_o_preco_de_hoje_na_loja():
    precos = {o["id"]: o["preco"] for loja in COMERCIANTES.values() for o in loja["ofertas"]
              if str(o["id"]).removeprefix("pergaminho_") in TECNICAS}  # fora o pergaminho em branco
    assert precos
    for item, preco in precos.items():
        assert VALOR_PERGAMINHO[int(TECNICAS[item.removeprefix("pergaminho_")]["circulo"])] == preco, item


def test_id_desconhecido_aparece_no_relatorio_e_fica_na_ficha():
    sheet = ficha(nivel=5, tecnicasAprendidas=["lanca_de_luz_antiga", "grimorio_relampago"])
    saida = migrar(sheet)
    assert saida["relatorio"]["desconhecidas"] == ["lanca_de_luz_antiga"]
    assert "lanca_de_luz_antiga" in saida["sheet"]["tecnicasAprendidas"]


def test_regras_fechadas_registradas():
    assert arvore.LOADOUT is None
    assert "Mestre" in arvore.REGRA_DIP["exige"] and "profundidade" in arvore.REGRA_DIP
