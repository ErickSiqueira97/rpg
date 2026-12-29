"""Peso da primeira tela (Fase 3 do plano de melhoria): o HTML, o CSS e o JS que o index.html carrega, como o
servidor manda em produção (minificados e com gzip). A meta do plano é 250 KB; o teto aqui é o número de hoje com
uma folga pequena, para o peso só cair. Baixe o teto quando o front ficar mais leve (docs/desempenho.md).

O CSS com media="print" e data-tardio (mapa, mesa e celular) não entra: ele não segura a primeira pintura, o tema.js o liga
depois que chega (Fase 4, W). Ele fica em TARDIO_KB, com teto próprio, para não engordar escondido."""

import gzip
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from app.estaticos import Versoes, minificado

STATIC = Path(__file__).resolve().parent.parent / "static"
TETO_KB = 240
TARDIO_KB = 10


def _tardios(html: bytes) -> set[bytes]:
    return set(re.findall(rb'<link rel="stylesheet" href="/static/([^"?]+\.css)[^"]*" media="print" data-tardio>', html))


def _primeira_tela(versoes: Versoes, *, tardios: bool = False) -> dict[str, int]:
    html = versoes.html("index.html")
    pesos = {} if tardios else {"index.html": len(gzip.compress(html, 9))}
    todos = set(re.findall(rb'(?:src|href)="/static/([^"?]+\.(?:js|css))', html))
    escolhidos = _tardios(html) if tardios else todos - _tardios(html)
    for caminho in sorted(escolhidos):
        corpo, _ = versoes.conteudo(STATIC / caminho.decode())
        pesos[caminho.decode()] = len(gzip.compress(corpo, 9))
    return pesos


def test_primeira_tela_nao_engorda():
    pesos = _primeira_tela(Versoes(STATIC, minificar=True))
    total = sum(pesos.values()) / 1024
    maiores = sorted(pesos.items(), key=lambda kv: -kv[1])[:5]
    assert total <= TETO_KB, f"primeira tela com {total:.0f} KB gzip (teto {TETO_KB}); maiores: {maiores}"


def test_css_tardio_nao_engorda():
    pesos = _primeira_tela(Versoes(STATIC, minificar=True), tardios=True)
    assert set(pesos) == {"mapa.css", "mesa/mesa.css", "celular.css"}
    total = sum(pesos.values()) / 1024
    assert total <= TARDIO_KB, f"CSS tardio com {total:.1f} KB gzip (teto {TARDIO_KB}): {pesos}"


def test_css_do_hub_de_tecnicas_fica_fora_da_primeira_tela():
    # Folga da primeira tela (docs/fases/fase-folga-primeira-tela.md): as regras do hub de Técnicas (classes .tec-*,
    # geradas só pelo tecnicas.js) moram em tecnicas.css, que o app.js baixa junto com o tecnicas.js. Voltar com elas
    # para o gravura.css ou o ux.css come ~5 KB do teto. tec-voltar fica de fora: o arvore.js também usa.
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert "tecnicas.css" not in html
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    assert '"/static/tecnicas.css?v=' in app and "Promise.all([tecnicasJsCarregando, tecnicasCssCarregando])" in app
    regra_do_hub = re.compile(r"(?m)^\s*(?![^{]*tec-voltar)\.gravura (?:\.tecnicas-hub )?\.tec-[\w-]+[^,{]*\{")
    for nome in ("gravura.css", "ux.css"):
        achadas = regra_do_hub.findall((STATIC / nome).read_text(encoding="utf-8"))
        assert not achadas, f"regra do hub de Técnicas no {nome} (vai para o tecnicas.css): {achadas[:3]}"
    assert len(regra_do_hub.findall((STATIC / "tecnicas.css").read_text(encoding="utf-8"))) > 200


def test_minificar_so_quando_ligado_e_sem_mexer_no_vendor():
    cru = Versoes(STATIC)
    mini = Versoes(STATIC, minificar=True)
    app_cru, _ = cru.conteudo(STATIC / "app.js")
    app_mini, _ = mini.conteudo(STATIC / "app.js")
    fonte = (STATIC / "app.js").read_bytes()
    assert abs(len(app_cru) - len(fonte)) < len(fonte) * 0.01  # só as versões (?v=) trocadas
    assert len(app_mini) < len(app_cru) * 0.8
    vendor = next((STATIC / "vendor").glob("*.js"))
    assert mini.conteudo(vendor)[0] == vendor.read_bytes()


@pytest.mark.skipif(shutil.which("node") is None, reason="sem node")
def test_todo_js_minificado_continua_valido(tmp_path):
    ruins = []
    for arquivo in sorted(STATIC.rglob("*.js")):
        if "vendor" in arquivo.parts:
            continue
        texto = minificado(arquivo, arquivo.read_text(encoding="utf-8"))
        modulo = "import " in texto and "export " in texto or arquivo.parent.name == "mesa"
        alvo = tmp_path / (arquivo.stem + (".mjs" if modulo else ".js"))
        alvo.write_text(texto, encoding="utf-8")
        r = subprocess.run(["node", "--check", str(alvo)], capture_output=True, text=True)
        if r.returncode:
            ruins.append(f"{arquivo.name}: {r.stderr.strip().splitlines()[:2]}")
    assert not ruins, ruins
