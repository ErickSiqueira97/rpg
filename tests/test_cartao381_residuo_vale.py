"""Cartão 381 (Auditoria 108, resíduo do Vale): o molde "decidir o destino de…", a máquina na tela e o plural fixo.

O estilo RPGMultiverso do Vale (scripts/anti-ia/vale) pegava "decida/decide o destino", mas não o infinitivo
"decidir o destino", que sobrou nos objetivos finais de quase todo o catálogo: o "pendente" dos mapas
(data/mapas), as campanhas em grupo (app.mapas.OBJETIVOS_SEM_MAPA), os moldes de rotina e o objetivo das missões.
Aqui a régua é a do portão do importador (scripts/gerador/portao.py), sobre o texto que chega à tela.

Os rótulos de marco feito ("Destino da caixa decidido") e o roteiro do narrador ficam de fora: são travas dos
Lotes 1 e 2 da Voz dos Objetivos (o desfecho lê o objeto do rótulo).
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import pytest

from app.grupo_historias import HISTORIAS
from app.mapas import OBJETIVOS_SEM_MAPA
from app.missions import CATALOG
from app.rotina import ROTINAS
from app.sagas import ATOS

RAIZ = Path(__file__).resolve().parents[1]
MOLDE = re.compile(r"\bdecid\w* o destino\b", re.IGNORECASE)  # a mesma régua de scripts/gerador/portao.py
# MaquinaAparece do Vale (scripts/anti-ia/vale/styles/RPGMultiverso/MaquinaAparece.yml), no texto de tela.
MAQUINA = re.compile(r"\bmotor\b|intelig[êe]ncia artificial|\bIA\b|algoritmo|modelo de linguagem|\bLLM\b|\bprompt\b|"
                     r"\btokens?\b|calculad[oa] pelo (?:sistema|jogo|servidor)|gerad[oa] (?:automaticamente|pelo sistema)|"
                     r"o protagonista|personagem do jogador|narrador autom[áa]tico|\bprovedor(?:es)?\b", re.IGNORECASE)
NOME_PROPRIO = "Eco do Protagonista"  # chefe do Ato 5 das Seis Eras: renomear é decisão do Erick (test_textos_f2)


def _roteiros():
    grupo = {ato.script.id: ato.script for h in HISTORIAS.values() for ato in h.atos}
    return {**CATALOG, **ROTINAS, **ATOS, **grupo}


def _objetivos_dos_mapas() -> list[tuple[str, str, str]]:
    """(onde, marco, texto) de cada objetivo antes de cumprido: o arquivo do mapa e as campanhas em grupo."""
    saida = []
    for arquivo in sorted((RAIZ / "data" / "mapas").glob("missao-*.json")):
        for obj in json.loads(arquivo.read_text(encoding="utf-8")).get("objetivos") or []:
            for campo in ("pendente", "pendenteRevelado"):
                if isinstance(obj.get(campo), str):
                    saida.append((f"{arquivo.name}.{campo}", str(obj.get("marco")), obj[campo]))
    saida += [(f"OBJETIVOS_SEM_MAPA.{r}", marco, texto) for (r, marco), texto in OBJETIVOS_SEM_MAPA.items()]
    from app.rotina import MODELO_CACADA, MODELOS

    for modelo in (*MODELOS, MODELO_CACADA):
        saida += [(f"rotina.{modelo[0]}", m[0], p) for m, p in zip(modelo[4], modelo[5]) if m[2] == "final"]
    return saida


def _textos_de_tela() -> list[tuple[str, str]]:
    saida = [(f"{s.id}.objective", s.objective) for s in _roteiros().values()]
    saida += [(onde, texto) for onde, _marco, texto in _objetivos_dos_mapas()]
    for arquivo in sorted((RAIZ / "data" / "missoes").glob("*.json")):
        saida.append((arquivo.name, str(json.loads(arquivo.read_text(encoding="utf-8")).get("objetivo") or "")))
    return saida


def _finais() -> list[tuple[str, str]]:
    """O objetivo do marco final de cada missão, como o mapa mostra antes da escolha."""
    finais = {(rid, m[0]) for rid, s in _roteiros().items() for m in s.markers if m[2] == "final"}
    saida = []
    for onde, marco, texto in _objetivos_dos_mapas():
        rid = onde.split(".")[1] if onde.startswith("OBJETIVOS") else onde.removeprefix("missao-").split(".json")[0]
        if (rid, marco) in finais or onde.startswith("rotina."):
            saida.append((onde, texto))
    return saida


def test_nenhum_objetivo_de_tela_usa_o_molde_decidir_o_destino():
    achados = [(onde, texto[:100]) for onde, texto in _textos_de_tela() if MOLDE.search(texto)]
    assert not achados, f"{len(achados)} com o molde: {achados[:10]}"


def test_os_textos_do_importador_batem_com_os_dados():
    """A entrada YAML do importador e o que ele gravou falam igual (gerar de novo não traz o molde de volta)."""
    for arquivo in sorted((RAIZ / "scripts" / "gerador" / "entradas").glob("*.yaml")):
        assert not MOLDE.search(arquivo.read_text(encoding="utf-8")), arquivo.name


def test_nenhum_molde_novo_domina_os_objetivos_finais():
    """O conserto não troca um molde por outro: nenhum começo de frase passa de um quarto dos objetivos finais."""
    finais = _finais()
    assert len(finais) > 150
    começos = Counter(" ".join(texto.split()[:3]) for _onde, texto in finais)
    mais, vezes = começos.most_common(1)[0]
    assert vezes <= len(finais) // 4, (mais, vezes, len(finais))


def _fold(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto.lower()) if not unicodedata.combining(c))


@pytest.mark.parametrize("onde,texto", [(o, t) for o, t in _finais() if re.match(r"\w+(?:ar|er|ir|or)\b", _fold(t))])
def test_objetivo_final_nao_toma_a_decisao_nem_vira_viagem(onde, texto):
    """O botão do mapa manda "Sigo para <lugar> para <objetivo>.": o verbo do objetivo final não é de andar (senão o
    marco passa a contar como chegada) nem de decisão (senão quem só copia o objetivo decide o fim). O que não começa
    por verbo é a névoa de propósito ("A Pedra do Sino, no fim da noite") e fica de fora."""
    from app.marco_acao import _INFINITIVO_DE_IR
    from app.story_progresso import _DECISAO_WORDS

    primeiro = _fold(texto).split()[0]
    assert not re.fullmatch(_INFINITIVO_DE_IR, primeiro), (onde, texto)
    assert not re.fullmatch(_DECISAO_WORDS, primeiro), (onde, texto)


def test_a_maquina_nao_aparece_nos_objetivos_de_tela():
    achados = [(onde, texto[:100]) for onde, texto in _textos_de_tela()
               if MAQUINA.search(texto.replace(NOME_PROPRIO, ""))]
    assert not achados, achados


# --------------------------------------------------------------- plural de verdade (A11)


def test_divida_de_um_diamante_no_singular():
    from app.carteira_store import CarteiraStoreMixin
    from app.wallet import WalletError

    class Loja:
        _sem_divida = CarteiraStoreMixin._sem_divida

        def __init__(self, divida):
            self.divida = divida

        def _divida(self, _db, _user_id):
            return self.divida

    with pytest.raises(WalletError) as um:
        Loja(1)._sem_divida(None, "u")
    assert "Sua conta deve 1 Diamante por uma compra estornada." in str(um.value)
    with pytest.raises(WalletError) as varios:
        Loja(3)._sem_divida(None, "u")
    assert "Sua conta deve 3 Diamantes por uma compra estornada." in str(varios.value)


def test_desafio_com_uma_tentativa_sem_parentese_de_plural():
    from app.story import _challenge_lines

    world = {"desafios": {"a": {"nome": "Porta", "teste": "Atletismo", "cd": 12, "tentativas": 1},
                          "b": {"nome": "Grade", "teste": "Força", "cd": 14, "tentativas": 2}}}
    assert _challenge_lines(world) == ["Porta (Atletismo, CD 12): 1 tentativa sem sucesso",
                                       "Grade (Força, CD 14): 2 tentativas sem sucesso"]


@pytest.mark.parametrize("ouvidos,esperado", [(1, "1 plano"), (2, "2 planos")])
def test_ouvinte_conta_os_planos_no_plural_certo(ouvidos, esperado):
    from app.engine.sagas_motor import preparar_ato

    notas = preparar_ato({}, {"contadores": {"planosOuvidos": ouvidos}}, {"zonaOuvida": True})
    nota = next(n for n in notas if n.startswith("O Ouvinte"))
    assert f"já ouviu {esperado} do protagonista" in nota and "(s)" not in nota
