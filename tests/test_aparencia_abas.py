"""Aparência em abas (Visual, Dados e som, Voz) e a escolha do estilo dos Rankings (roxo e dourado ou clássico).
Só tela: nada muda no servidor. A medida real (altura do painel por aba, painel centrado no celular, sem rolagem
de lado, o toque troca o estilo) é scripts/ux/checar-rankings.mjs."""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "static"
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
PAINEL = HTML.split('<div class="aparencia-painel">', 1)[1].split("</details>", 1)[0]
TEMA = (STATIC / "tema.js").read_text(encoding="utf-8")
RK = (STATIC / "rankings.css").read_text(encoding="utf-8")


def test_tres_abas_cada_uma_com_sua_parte():
    abas = re.findall(r'<button type="button" role="tab" id="aparencia-aba-(\w+)" aria-controls="aparencia-(\w+)"', PAINEL)
    assert abas == [("visual", "visual"), ("dados", "dados"), ("voz", "voz")]
    for nome in ("visual", "dados", "voz"):
        assert f'<section id="aparencia-{nome}" class="aparencia-secao" role="tabpanel" aria-labelledby="aparencia-aba-{nome}"' in PAINEL
    # Só a primeira aparece ao abrir; cada parte guarda os controles de sempre.
    assert PAINEL.count('role="tabpanel"') == 3 and PAINEL.count('role="tabpanel" aria-labelledby="aparencia-aba-visual" hidden') == 0
    visual = PAINEL.split('id="aparencia-visual"')[1].split("</section>")[0]
    dados = PAINEL.split('id="aparencia-dados"')[1].split("</section>")[0]
    voz = PAINEL.split('id="aparencia-voz"')[1].split("</section>")[0]
    assert all(i in visual for i in ('id="alternar-tema"', 'id="tinta"', 'id="rk-paleta"'))
    assert all(i in dados for i in ('id="mesa-qualidade"', 'id="mesa-volume"'))
    assert 'id="voz-ajustes"' in voz
    assert "function abaAparencia(nome, foco)" in TEMA
    assert "ArrowRight: 1" in TEMA and 'event.key === "Home"' in TEMA


def test_estilo_dos_rankings_salvo_e_aplicado_antes_de_pintar():
    assert re.findall(r'<option value="(\w+)" data-curto="([^"]+)"', PAINEL.split('id="rk-paleta"')[1].split("</select>")[0]) == [
        ("liga", "Roxo e dourado"), ("classica", "Clássico")]
    assert 'var CHAVE_PALETA = "rpg-paleta-rankings";' in TEMA
    assert 'raiz.setAttribute("data-rk-paleta", valor);' in TEMA
    # Toda regra da paleta roxa depende de o estilo não ser o clássico.
    bloco = RK[RK.index("/* ---------- Identidade única"):RK.index(".rk { display: grid;")]
    bloco = re.sub(r"/\*.*?\*/", "", bloco, flags=re.S).replace("@media (max-width: 40rem) {", "")
    seletores = [s.strip() for s in re.findall(r"([^{}]+)\{[^{}]*\}", bloco)]
    assert len(seletores) == 7 and all(s.startswith(':root:not([data-rk-paleta="classica"])') for s in seletores)


def test_voz_do_menu_da_conta_abre_na_aba_voz():
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    assert 'window.rpgTema.abaAparencia("voz")' in app
    # O painel é uma camada sobre a página (correção de 21/12/2026): nada de medir a altura dele
    # para empurrar o site para baixo; abrir só reacende os chips de cada select.
    assert "--aparencia-altura" not in app
    assert 'caixa.addEventListener("toggle", marcarChips);' in app
