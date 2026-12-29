"""UX5-03 (auditoria de UX de 09/12/2026): ícones, contadores, barra de baixo, avatares e o × único.
Só tela: nenhuma regra muda. Os dois campos novos da API (racaId e corpo do herói) só desenham o avatar."""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"


def _ler(nome: str) -> str:
    return (STATIC / nome).read_text(encoding="utf-8")


def _icone(html: str, tela: str) -> str:
    m = re.search(r'id="tela-tab-' + tela + r'"[^>]*><svg class="lobby-aba-icone" viewBox="0 0 24 24"[^>]*>(.*?)</svg>', html)
    assert m, tela
    return m.group(1)


def test_cinco_icones_na_grade_de_24_com_cabecas_em_circle():
    html = _ler("index.html")
    # Fase 4.1: a aba Saga saiu (as sagas moram em Aventuras). Fase 4.2+4.4: a aba Campanha também.
    assert 'id="tela-tab-saga"' not in html and 'id="tela-tab-grupo"' not in html
    for tela in ("herois", "aventuras", "duelos", "amigos", "rankings"):
        corpo = _icone(html, tela)
        assert not re.search(r"a[\d.]+ [\d.]+ 0 1 0 0\.01 0", corpo), tela  # nada de cabeça em arco
    assert _icone(html, "herois").count("<circle") == 1
    assert _icone(html, "amigos").count("<circle") == 1
    ux = _ler("ux.css")
    assert ".lobby-aba-icone { stroke-width: 1.75; }" in ux
    assert "swords" in (RAIZ / "LICENSES-ASSETS.md").read_text(encoding="utf-8")


def test_contadores_redondos_cheios_ou_ponto():
    ux = _ler("ux.css")
    bloco = ux[ux.index("/* I1 — Contadores"):ux.index("/* I3 — Ícones")]
    assert "border-radius: 999px; background: var(--carmim)" in bloco
    assert '.contador:not([data-urgente="true"])' in bloco and "font-size: 0" in bloco
    # Cartão 106 (M20-D4): cheio só para convite esperando resposta (duelo, amizade, mesa) e o sino.
    duelos = _ler("duelos.js")
    assert 'span.dataset.urgente = urgente && valor ? "true" : "false";' in duelos
    assert "convites.length > 0);" in duelos and "dataset.urgente = \"true\"" not in duelos
    assert 'cont.dataset.urgente = "true"' in _ler("grupo.js") and 'cont.dataset.urgente = "true"' in _ler("amigos.js")
    assert 'id="avisos-contador" data-urgente="true"' in _ler("index.html")


def test_aba_ativa_e_um_fundo_de_56_por_32():
    ux = _ler("ux.css")
    bloco = ux[ux.index("/* I2 — Barra de baixo"):ux.index("/* I4 — Avatar")]
    assert "width: 1.5rem; height: 1.5rem; padding: var(--espaco-minimo) var(--espaco-amplo); border-radius: var(--raio);" in bloco  # 24+32 × 24+8 = 56×32
    assert "border-top: 0" in bloco and '[aria-selected="true"] { color: var(--carmim); }' in bloco


def test_avatar_redondo_com_status_em_amigos_saguao_e_chamar_o_grupo():
    retrato = _ler("retrato.js")
    assert "function avatar(heroi, status)" in retrato and "avatar: avatar" in retrato
    assert "rpgRetrato.avatar(a.heroi, a.status)" in _ler("amigos.js")
    grupo = _ler("grupo.js")
    assert grupo.count("rpgRetrato.avatar(") == 2  # assentos do saguão e "Chamar o grupo"
    ux = _ler("ux.css")
    assert ".avatar { position: relative; display: inline-block; flex: none; width: 2.5rem; height: 2.5rem; }" in ux
    for status in ("online", "ocupado", "offline"):
        assert f'.avatar-status[data-status="{status}"]' in ux
    assert '"racaId": str(sheet.get("racaId") or "")' in (RAIZ / "app" / "amigos.py").read_text(encoding="utf-8")
    # A mesa em grupo foi dividida em módulos (plano de 15/12, item 4): a tela da mesa fica em app/grupo_mesa.py.
    assert '"racaId": str((ficha.sheet or {}).get("racaId") or "")' in (RAIZ / "app" / "grupo_mesa.py").read_text(encoding="utf-8")


def test_um_so_fechar_em_todos_os_dialogos():
    html = _ler("index.html")
    for dialogo in ("retomar-dialog", "jogar-aviso-deck", "ficha-dialog", "feedback-dialog", "loja-dialog",
                    "perfil-dialog", "personagem-perfil-dialog", "ficha-aventura"):
        inicio = html.index(f'<dialog id="{dialogo}"')
        corpo = html[inicio:html.index("</dialog>", inicio)]
        assert re.search(r'<button type="button"[^>]*class="[^"]*fechar-x[^"]*"[^>]*aria-label="[^"]+"', corpo), dialogo
    assert "<span>Fechar loja</span>" not in html
    assert 'id="pp-fechar">Fechar<' not in html and 'aria-label="Fechar ficha">Fechar<' not in html
    mapa = _ler("mapa.js")
    assert '"mp-tela-fechar", "Fechar mapa"' not in mapa and 'h("button", "mp-tela-fechar fechar-x", "×")' in mapa
    assert 'h("button", "mp-fechar fechar-x", "×")' not in mapa  # o painel do ponto perdeu o X (21/12): um X só, o de fechar o mapa
    assert 'botao("", "fechar-detalhe fechar-x", acao)' in _ler("inventario.js")
    gravura = _ler("gravura.css")
    fechar = gravura.split(":is(body, #_ #_) .fechar-x.fechar-x {", 1)[1].split("}", 1)[0]
    assert "width: var(--toque); height: var(--toque);" in fechar
    assert "--toque: 2.75rem;" in _ler("styles.css")
    assert 'class="fechar-x" aria-label="Fechar fichas">×</button>' in _ler("admin.html")


def test_checkbox_do_admin_estilizado():
    admin = _ler("admin.css")  # o estilo do painel saiu do HTML (CSP)
    assert '.admin input[type="checkbox"] { appearance: none;' in admin
    assert '.admin input[type="checkbox"]:checked { background: var(--carmim);' in admin

