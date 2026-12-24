"""Raio único das bordas (sugestão nº 21 do Samuel). O olho nas telas é do scripts/ux/checar-raio.mjs; aqui, só a
fonte: nas folhas das telas principais, todo raio é o --raio, zero, herdado ou redondo de verdade, e as pílulas que
sobram são contadores, trilhos e alças (nenhuma é carta, painel, botão ou select)."""
import re
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "static"
FOLHAS = ("styles.css", "gravura.css", "ux.css", "hud-missao.css", "onboarding.css", "mesa/mesa.css", "mapa.css",
          "rankings.css", "pos-partida.css", "admin.css")
PADRAO = {"var(--raio)", "var(--botao-raio)", "var(--botao-raio, 0.5rem)", "var(--cartao-raio)", "0", "50%", "inherit",
          "var(--raio) var(--raio) 0 0", "var(--raio) 0 0 var(--raio)"}
# Pílula ou raio próprio de propósito: contador, trilho, alça, ponto, caixinha de marcar, foto em arco e barra fina.
EXCECOES = re.compile(r"contador|::after|slider|range|alca|trilho|arv-chip i|inv-qtd|retorno-diario li|hud-xp|"
                      r"hist-ato-caixa|marcos li|tec-retrato|tec-topo-retrato|arte-ia|novos-qtd|checkbox|grafico-reservas .barra")


def _regras(nome):
    css = re.sub(r"/\*.*?\*/", "", (STATIC / nome).read_text(encoding="utf-8"), flags=re.S)
    for seletor, corpo in re.findall(r"([^{};]*)\{([^{}]*)\}", css):
        for valor in re.findall(r"border-radius\s*:\s*([^;}]+)", corpo):
            yield " ".join(seletor.split()), valor.strip()


def test_um_token_so_de_raio():
    css = (STATIC / "styles.css").read_text(encoding="utf-8")
    assert "--raio: 8px;" in css and "--botao-raio: var(--raio);" in css and "--cartao-raio: var(--raio);" in css


def test_telas_principais_usam_o_token():
    fora = [f"{nome}: {s} = {v}" for nome in FOLHAS for s, v in _regras(nome) if v not in PADRAO and not EXCECOES.search(s)]
    assert not fora, "\n".join(fora)


def test_prototipo_da_mesa_repete_o_token():
    """A página não carrega o styles.css: sem a cópia do --raio, a mesa (mesa.css) ficaria de canto quadrado."""
    html = (STATIC / "mesa-prototipo.html").read_text(encoding="utf-8")
    assert "--raio: 8px;" in html and set(re.findall(r"border-radius:\s*([^;]+);", html)) == {"var(--raio)"}
