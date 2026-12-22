"""Reteste de 10/12/2026: os chips do HUD (Diamantes, Runas, Turnos) se sobrepunham no celular, porque o botão das
moedas podia encolher abaixo da largura dos chips. Só tela: nenhuma regra, cota ou narração muda. A medida real
(getBoundingClientRect em 320, 360, 390, 412 e 1440 px) é feita por scripts/ux/checar-hud.mjs."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
UX = (RAIZ / "static" / "ux.css").read_text(encoding="utf-8")
BLOCO = UX[UX.index("Reteste de 10/12 — HUD sem chips sobrepostos"):]


def test_chips_nao_encolhem_e_so_o_nome_do_heroi_cede():
    assert "body > .barra-superior > :is(.menu-conta, .hud-moedas, .hud-turnos, .avisos) { flex: none; min-width: max-content;" in BLOCO
    assert "body > .barra-superior .hud-heroi { flex: 0 1 auto; min-width: 0; overflow: hidden; }" in BLOCO
    assert "max-width: 35%" in BLOCO


def test_tela_estreita_leva_os_turnos_para_o_menu_do_avatar():
    assert "@media (max-width: 21rem) {\n  body > .barra-superior .hud-turnos { display: none; }" in BLOCO
    # O menu do avatar já mostra a linha dos turnos do dia.
    assert 'document.querySelector("#menu-conta-plano").textContent = texto;' in (RAIZ / "static" / "app.js").read_text(encoding="utf-8")


def test_um_hud_so_no_lobby_no_saguao_e_na_aventura():
    assert "body:has(#menu-conta:not([hidden])) > .barra-superior { display: flex; flex-wrap: nowrap;" in BLOCO
    assert "body:has(#menu-conta:not([hidden])) > .barra-superior > .aparencia { margin-left: 0; }" in BLOCO
    assert "body > .barra-superior .hud-moedas { margin-left: auto; }" in BLOCO
    # Na aventura a barra continua baixa: a altura conta para o campo de texto no celular.
    assert "body:has(#jogo:not([hidden])) > .barra-superior { min-height: 2.5rem; }" in BLOCO


def test_checagem_de_sobreposicao_cobre_as_larguras_do_celular():
    js = (RAIZ / "scripts" / "ux" / "checar-hud.mjs").read_text(encoding="utf-8")
    assert "[320, 360, 390, 412, 1366, 1440]" in js
    assert '"9999"' in js and '"99999"' in js and '"40/40"' in js
    assert "getBoundingClientRect" in js and '"lobby", "saguao", "jogo"' in js


def test_moedas_aparecem_antes_das_preferencias_da_conta():
    # 21/12 (relato do Erick): as moedas sumiam no desktop. O botão nasce hidden e só o mostrarJogador o mostra; ele vinha
    # depois de cota, tinta, som e voz, e uma falha em qualquer um deles deixava o HUD todo escondido.
    app = (RAIZ / "static" / "app.js").read_text(encoding="utf-8")
    corpo = app[app.index("function mostrarJogador(jogador) {"):]
    corpo = corpo[:corpo.index("\n}\n")]
    mostrar = corpo.index('document.querySelector("#abrir-loja").hidden = false;')
    for depois in ("mostrarCota(", "carregarHudDiamantes(", "rpgTema.aplicarTinta", "mostrarBotaoSom(", "aplicarPrefsVoz("):
        assert mostrar < corpo.index(depois), depois
    assert corpo.index('document.querySelector("#menu-conta").hidden = false;') < corpo.index("mostrarCota(")
    assert corpo.count('document.querySelector("#abrir-loja").hidden = false;') == 1


def test_chips_das_moedas_maiores_no_celular_e_no_computador():
    # 21/12: "estão muito pequenos" e, às 23:19, "ainda estão em botões no desktop, e pequenas". Computador: chip de
    # 42 px, texto de ~18 px em negrito e ícone de 24 px; celular fica como estava: 30 px, 14 px e ícone de 17 px.
    # O botão segue com o toque de 44 px e a barra com 3.5rem.
    assert "gap: 0.45rem; height: 2.625rem; margin: 0; padding: 0 0.85rem;" in UX
    assert "font: 700 var(--fs-lg)/1 var(--texto);" in UX[UX.index(".hud-chip { display: inline-flex;"):]
    assert ".hud-icone { flex: none; width: 1.5rem; height: 1.5rem;" in UX
    assert "  .hud-chip { height: 1.875rem; padding: 0 0.15rem; border-color: transparent; background: none; }" in UX
    assert "  .hud-icone { width: 1.05rem; height: 1.05rem; }" in BLOCO
    assert "body > .barra-superior .hud-moedas { display: inline-flex; align-items: center; gap: 0.3rem; min-height: var(--toque);" in UX


def test_moedas_com_placa_de_hud_e_nao_botao_de_formulario():
    # 21/12 23:19: as moedas levam à Loja, então se apresentam como moeda de jogo: placa de canto curto (não a pílula
    # 999px de botão), fundo e borda na cor de cada moeda e o ícone dos Diamantes pelo token --mitico (vale nos dois
    # temas). Os Turnos usam o mesmo .hud-chip, então dividem altura, raio e tipo com as moedas.
    assert "border-radius: 0.55rem;" in UX[UX.index(".hud-chip { display: inline-flex;"):]
    assert '.hud-chip[data-moeda="diamantes"] { border-color: color-mix(in srgb, var(--mitico) 55%, var(--filete));' in UX
    assert '.hud-chip[data-moeda="runas"] { border-color: color-mix(in srgb, var(--ouro) 55%, var(--filete));' in UX
    assert '.hud-chip[data-moeda="diamantes"] .hud-icone { color: var(--mitico); }' in UX
    # No celular a placa some (só ícone e número, como decidido na Fase 5 dos Rankings) — inclusive a cor por moeda.
    assert "  .hud-chip[data-moeda] { border-color: transparent; background: none; }" in UX
