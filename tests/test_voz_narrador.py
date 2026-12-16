"""Voz do narrador, Fase 0 (docs/voz-do-narrador.md): a voz do aparelho lê a narração.

O servidor só guarda a escolha (ligada, voz, velocidade e tom) nas preferências da conta; a fala é toda do
navegador. O módulo static/voz.js fica fora da primeira tela e o turno nunca depende dele."""

import re
from pathlib import Path

import pytest

from app.rotas_comum import validar_voz
from tests.test_feedback_jogadores import _cliente, _entrar

STATIC = Path(__file__).resolve().parent.parent / "static"
PADRAO = {"ligada": False, "voz": "", "velocidade": 1.0, "tom": 1.0, "fonte": "kokoro", "vozServidor": "santa_narrador",
          "vozFalas": "auto", "dramatizar": True}


def test_validar_voz():
    assert validar_voz({"ligada": True, "voz": " Luciana ", "velocidade": 1.2, "tom": 0.9}) == {
        **PADRAO, "ligada": True, "voz": "Luciana", "velocidade": 1.2, "tom": 0.9}
    assert validar_voz({"fonte": "kokoro", "vozServidor": "pf_dora"}) == {**PADRAO, "fonte": "kokoro", "vozServidor": "pf_dora"}
    assert validar_voz({"ligada": True}) == {**PADRAO, "ligada": True}
    for ruim in (None, "sim", {"ligada": "sim"}, {"velocidade": 2}, {"velocidade": 0.5}, {"tom": 1.6},
                 {"tom": True}, {"voz": 3}, {"voz": "x" * 121}, {"outra": 1}, {"fonte": "eleven"},
                 {"vozServidor": 3}, {"vozFalas": 3}, {"vozFalas": "x" * 61}, {"dramatizar": "sim"}):
        assert validar_voz(ruim) is None, ruim


@pytest.mark.asyncio
async def test_voz_fica_no_perfil(tmp_path):
    app, client = await _cliente(tmp_path)
    async with client:
        headers = await _entrar(client)
        assert (await client.get("/api/eu", headers=headers)).json()["preferencias"]["voz"] == PADRAO
        voz = {"ligada": True, "voz": "Google português do Brasil", "velocidade": 1.1, "tom": 0.8,
               "fonte": "edge", "vozServidor": "pt-BR-FranciscaNeural", "vozFalas": "pt-BR-AntonioNeural", "dramatizar": False}
        salvo = await client.post("/api/eu/preferencias", headers=headers, json={"voz": voz})
        assert salvo.status_code == 200 and salvo.json()["voz"] == voz
        login = await client.post("/api/entrar", json={"usuario": "lia", "senha": "segredo"})
        assert login.json()["jogador"]["preferencias"]["voz"] == voz
        # Outras preferências não mexem na voz.
        outra = await client.post("/api/eu/preferencias", headers=headers, json={"somMudo": True})
        assert outra.json()["voz"] == voz
        for ruim in ({"ligada": "sim"}, {"velocidade": 3}, {"tom": -1}, {"hack": True}, "ligada"):
            assert (await client.post("/api/eu/preferencias", headers=headers, json={"voz": ruim})).status_code == 400, ruim
    app.state.store.close()


def test_voz_fora_da_primeira_tela():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert "voz.js" not in html
    app_js = (STATIC / "app.js").read_text(encoding="utf-8")
    # Só por import() dinâmico, quando a voz liga ou os ajustes abrem.
    assert re.search(r'import\("/static/voz\.js\?v=\d+"\)', app_js)


def test_controles_da_voz_na_tela():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    for id_ in ("voz-alternar", "voz-faixa", "voz-pausar", "voz-parar", "voz-ajustes", "voz-escolha",
                "voz-velocidade", "voz-tom", "voz-exemplo", "voz-sem-pt"):
        assert f'id="{id_}"' in html, id_
    # Começa desligado, mas sempre à vista: em navegador sem voz (os de dentro do Discord ou do WhatsApp),
    # esconder o botão e a opção fazia parecer que a voz não existia.
    botao = re.search(r'<button[^>]*id="voz-alternar"[^>]*>', html).group(0)
    assert 'aria-pressed="false"' in botao and " hidden" not in botao
    ajustes = re.search(r'<fieldset[^>]*id="voz-ajustes"[^>]*>', html).group(0)
    assert " hidden" not in ajustes
    assert 'id="voz-ligada"' in html and "Ler a narração em voz alta" in html
    assert re.search(r'id="voz-sem-suporte"[^>]*hidden', html)
    assert re.search(r'id="voz-faixa"[^>]*hidden', html)
    assert 'min="0.8" max="1.3"' in html


def test_turno_chama_a_voz_sem_esperar_por_ela():
    app_js = (STATIC / "app.js").read_text(encoding="utf-8")
    leitura = app_js.split("async function lerEventos")[1].split("\n}\n")[0]
    assert 'voz("rascunho", atual.textContent)' in leitura
    assert 'voz("final",' in leitura
    assert leitura.count('voz("parar")') >= 2  # narrador recomeça e erro
    # A voz nunca é aguardada: o turno não trava por causa dela.
    assert "await voz" not in app_js and "await carregarVoz" not in app_js
    envio = app_js.split("async function enviarTurno")[1].split("\n}\n")[0]
    assert 'voz("parar")' in envio


def test_navegador_sem_voz_explica_em_vez_de_sumir():
    app_js = (STATIC / "app.js").read_text(encoding="utf-8")
    alternar = app_js.split("function alternarVoz")[1].split("\n}\n")[0]
    assert "if (!vozPossivel())" in alternar and "say(VOZ_SEM_SUPORTE)" in alternar
    mostrar = app_js.split("function mostrarBotaoVoz")[1].split("\n}\n")[0]
    assert "botao.hidden = false" in mostrar and "ajustes.hidden = false" in mostrar
    assert "abra o jogo no Chrome ou no Safari" in app_js


def test_voz_no_menu_da_conta():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    menu = html.split('id="menu-conta"')[1].split("</details>")[0]
    assert 'id="menu-voz">Voz do narrador</button>' in menu
    app_js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert 'closest("#menu-aparencia, #menu-voz")' in app_js  # o toque no menu não fecha o painel que abriu


def test_mesa_em_grupo_tambem_le_a_narracao():
    """Relato da Sasa (13/12): a voz do narrador não lia as salas de campanha. A mesa em grupo tem o próprio
    alto-falante e lê cada cena nova do mestre pela mesma voz (não a crônica antiga ao entrar)."""
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    mesa = html.split('id="grupo-mesa"')[1].split("</header>")[0]
    botao = re.search(r'<button[^>]*id="grupo-voz-alternar"[^>]*>', mesa).group(0)
    assert 'aria-pressed="false"' in botao and " hidden" not in botao
    app_js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert 'window.rpgVoz = { ler: (texto) => voz("final", texto), parar: () => voz("parar") };' in app_js
    assert app_js.count('"#voz-alternar, #grupo-voz-alternar, #duelo-voz-alternar"') == 2  # estado e clique nos três
    grupo_js = (STATIC / "grupo.js").read_text(encoding="utf-8")
    assert "cenas.push(m.texto);" in grupo_js
    assert 'if (lerCenas && cenas.length && window.rpgVoz) window.rpgVoz.ler(cenas.join("\\n\\n"));' in grupo_js
    abrir = grupo_js.split("async function abrir")[1].split("function agendar")[0]
    assert abrir.index("lerCenas = false") < abrir.index("renderizar(d)") < abrir.index("lerCenas = true")


def test_duelo_tambem_le_a_narracao():
    """Todos os modos seguem o padrão da missão: o duelo também tem o alto-falante e lê a narração nova
    (depois que os dados param), mas não a que já estava na tela ao abrir."""
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    topo = html.split('<section id="duelo"')[1].split("</header>")[0]
    botao = re.search(r'<button[^>]*id="duelo-voz-alternar"[^>]*>', topo).group(0)
    assert 'aria-pressed="false"' in botao and " hidden" not in botao
    duelos = "".join((STATIC / n).read_text(encoding="utf-8") for n in ("duelo-tela.js", "duelos.js", "perfis.js"))
    log = duelos.split("function renderizarLog")[1].split("\n  }\n")[0]
    assert "if (!opcoes.segurar && ultimaNarracao >= 0)" in log and "window.rpgVoz.ler(" in log
    abrir = duelos.split("async function abrir")[1].split("\n  }\n")[0]
    assert "vozChave = undefined" in abrir


def test_duelo_tem_ficha_e_mochila_do_seu_heroi():
    """Relato da Sasa (13/12): no ranqueado não dava para ver o equipamento nem as habilidades.
    Fase 0 (15/12): Ficha no topo; Mochila e Técnicas no mesmo painel da missão (static/tela-jogo.js)."""
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    topo = html.split('<section id="duelo"')[1].split("</header>")[0]
    assert '>Ficha</button>' in topo
    duelos = "".join((STATIC / n).read_text(encoding="utf-8") for n in ("duelo-tela.js", "duelos.js", "perfis.js"))
    assert "m.fichaDoDuelo(" in duelos and "m.painelDoDuelo(d, escreverJogada" in duelos
    modulo = (STATIC / "grupo-ferramentas.js").read_text(encoding="utf-8")
    assert "export async function painelDoDuelo(" in modulo and "export async function fichaDoDuelo(" in modulo
    assert '"/api/duelos/" + duelo.id + "/usar"' in modulo and "export async function abrirFichaDe(" in modulo
