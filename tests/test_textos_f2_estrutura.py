"""Frente anti-"cara de IA", F2c + F2d + F2e (plano de 23/12): estrutura, inglês e plural no texto do jogador.

F2c: "o protagonista" e "turno de IA" não chegam à tela (o narrador continua lendo o roteiro como antes).
F2d: "dungeon", "feedback", "bug" e "login" saem do texto de tela.
F2e: "{n} rodadas" e "(s)" viram plural de verdade.
"""

from __future__ import annotations

import re
from pathlib import Path

from app.missions import CATALOG
from app.rotina import ROTINAS
from app.sagas import ATOS, SAGAS

RAIZ = Path(__file__).resolve().parents[1]
# Nome próprio do chefe do Ato 5 das Seis Eras: renomear é decisão criativa (fica com o Erick).
_NOME_PROPRIO = "Eco do Protagonista"


def _ler(caminho: str) -> str:
    return (RAIZ / caminho).read_text(encoding="utf-8")


def _textos_do_jogador() -> list[tuple[str, str]]:
    """O que das missões e sagas chega à tela: objetivo, título, marcos, pistas, saídas e o que a saga mostra.
    Roteiro (beats), abertura, Bíblia, notas e segredos dos atores ficam de fora: só o narrador lê."""
    saida: list[tuple[str, str]] = []
    for s in {**CATALOG, **ROTINAS, **ATOS}.values():
        saida += [(f"{s.id}.title", s.title), (f"{s.id}.place", s.place), (f"{s.id}.objective", s.objective)]
        saida += [(f"{s.id}.marker.{k}", rotulo) for k, rotulo, _tipo in s.markers]
        for ator in s.atores:
            saida.append((f"{s.id}.{ator.get('id')}.nomePublico", str(ator.get("nomePublico") or "")))
            saida += [(f"{s.id}.{ator.get('id')}.pista", str(p.get("texto") or "")) for p in ator.get("pistas") or []]
        for chave, dados in s.marcos_extras:
            saida.append((f"{s.id}.{chave}.como", str(dados.get("como") or "")))
            saida += [(f"{s.id}.{chave}.opcao", str(o)) for o in dados.get("opcoes") or []]
        for ponto in s.pontos:
            saida += [(f"{s.id}.ponto.{k}", str(ponto.get(k) or "")) for k in ("rotulo", "entrega", "dica")]
    for saga in SAGAS.values():
        saida += [(f"{saga.id}.titulo", saga.titulo), (f"{saga.id}.premissa", saga.premissa)]
        for ato in saga.atos:
            onde = f"{saga.id}.ato{ato.numero}"
            saida += [(f"{onde}.{k}", getattr(ato, k)) for k in ("titulo", "resumo", "revelacao", "evento_global")]
            saida += [(f"{onde}.marca.{m['id']}", m["descricao"]) for m in ato.marcas]
            saida += [(f"{onde}.entrada", e["texto"]) for regra in ato.entrada for e in regra["efeitos"] if e["tipo"] == "pista"]
    return saida


def test_f2c_saga_e_missao_falam_com_o_jogador_e_nao_do_protagonista():
    achados = [(onde, texto[:90]) for onde, texto in _textos_do_jogador()
               if re.search(r"protagonista", texto.replace(_NOME_PROPRIO, ""), re.I)]
    assert not achados, achados


def test_f2c_marca_e_pista_em_segunda_pessoa():
    """A decisão do ato vai para o Diário como "Ato N: …": quem lê é o jogador."""
    from app.sagas import CICATRIZ

    marcas = {m["id"]: m["descricao"] for ato in CICATRIZ.atos for m in ato.marcas}
    assert marcas["caderno_com_protagonista"] == "Você ficou com o caderno de Horácia."
    assert marcas["horacia_resgatada"] == "Horácia Vau saiu do Poço com você."


def test_f2c_roteiro_do_narrador_nao_mudou():
    """Os beats seguem escritos para "o protagonista": a regra é mexer só no que o jogador lê."""
    from app.sagas import ATO_1

    assert any("protagonista" in beat for beat in ATO_1.beats)


def test_f2c_turno_com_narrador_e_nao_turno_de_ia():
    for arquivo in ("static/aventuras.js", "static/duelo-tela.js", "static/cota.js", "app/treino_patio.py"):
        fonte = _ler(arquivo)
        assert "turno com IA" not in fonte and "turno de IA" not in fonte, arquivo
    assert "A abertura não gasta turno com narrador: os turnos contam a partir da sua primeira ação." in _ler("static/aventuras.js")


def test_f2d_sem_dungeon_no_texto_do_jogador():
    achados = [(onde, texto[:90]) for onde, texto in _textos_do_jogador() if re.search(r"dungeon", texto, re.I)]
    assert not achados, achados
    assert "dungeons do Rasgo" not in _ler("app/engine/equipment.py")


def test_f2d_fale_com_a_gente_sem_feedback_bug_nem_login():
    html = _ler("static/index.html")
    dialogo = html[html.index('<dialog id="feedback-dialog"'):]
    dialogo = dialogo[:dialogo.index("</dialog>")]
    visivel = " ".join(re.findall(r">([^<>]+)<", dialogo) + re.findall(r'aria-label="([^"]+)"', dialogo))
    assert not re.search(r"\b(feedback|bug)\b", visivel, re.I), visivel
    assert 'aria-label="Fale com a gente">Fale com a gente</button>' in html
    assert '<option value="bug" data-curto="Erro">Erro (algo deu errado)</option>' in dialogo  # o valor da API fica
    for arquivo in ("app/rotas_comum.py", "app/rotas_conta.py"):
        fonte = _ler(arquivo)
        assert "Faça login" not in fonte and "Escolha bug" not in fonte, arquivo
    assert "no login, lobby" not in _ler("static/changelog.html")


def test_f2e_rodadas_no_plural_certo():
    from app.frases import plural

    assert plural(1, "rodada", "rodadas") == "1 rodada" and plural(3, "rodada", "rodadas") == "3 rodadas"
    for caminho in sorted((RAIZ / "app").rglob("*.py")):
        fonte = caminho.read_text(encoding="utf-8")
        assert not re.search(r"\{[^{}\n]+\} rodadas", fonte), caminho.relative_to(RAIZ)


def test_f2e_sem_parentese_de_plural_nas_telas():
    for arquivo in ("static/app.js", "static/arvore.js", "static/duelos.js", "app/echo.py", "app/guilda.py"):
        literais = re.findall(r'"([^"\n]*)"', "\n".join(
            linha for linha in _ler(arquivo).splitlines() if not linha.strip().startswith(("//", "#", "*"))))
        achados = [t for t in literais if re.search(r"\w\((s|is|a|es)\)", t)]
        assert not achados, (arquivo, achados)


def test_f2e_pontos_de_afericao_e_dias_com_plural():
    from app import guilda

    fonte = _ler("app/guilda.py")
    assert "} Pontos de Aferição" not in fonte
    assert "'Ponto de Aferição', 'Pontos de Aferição'" in fonte
    assert guilda.plural(1, "dia", "dias") == "1 dia"
