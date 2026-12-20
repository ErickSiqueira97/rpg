"""Fase 4.1 (Unificação): Aventuras é o painel único. Estrutura conferida aqui; a tela de verdade (vistas, seções,
contagens, busca, filtro, bloco da missão, "Preparar e iniciar" e caixas aninhadas em 360, 412 e 1366) é scripts/ux/checar-aventuras.mjs,
que roda no CI."""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
APP = (STATIC / "app.js").read_text(encoding="utf-8")
MOD = (STATIC / "aventuras.js").read_text(encoding="utf-8")
UX = (STATIC / "ux.css").read_text(encoding="utf-8")
GRUPO = (STATIC / "grupo.js").read_text(encoding="utf-8")


def _tela(nome: str) -> str:
    return HTML.split(f'id="tela-{nome}"')[1].split('<div role="tabpanel" id="tela-')[0]


def test_tres_vistas_e_tres_secoes_sem_caixa_resumo():
    aventuras = _tela("aventuras")
    for vista in ("jogar", "andamento", "historico"):
        assert f'id="aventuras-vista-{vista}"' in aventuras and f'id="aventuras-painel-{vista}"' in aventuras
    # Auditoria de 19/12: as caixas Missões, Guilda e Sagas do topo repetiam as seções logo abaixo. Saíram; a contagem
    # mora no título de cada seção.
    assert "aventura-porta" not in HTML + MOD + UX and "aventuras-filtro" not in HTML
    secoes = re.findall(r'<section id="(aventuras-\w+)" class="aventuras-secao', aventuras)
    assert secoes[:3] == ["aventuras-preparar", "aventuras-sagas", "aventuras-grupo"]
    assert 's.conta = no("small", "secao-conta");' in MOD
    jogar = aventuras.split('id="aventuras-painel-jogar"')[1].split('id="aventuras-painel-andamento"')[0]
    for id_ in ("cidade-preparacao", "prep-catalogo", "prep-iniciar", "saga-lista", "aventuras-campanhas", "prep-bloco"):
        assert f'id="{id_}"' in jogar, id_


def test_aba_saga_e_aba_missao_do_heroi_sairam():
    assert 'id="tela-tab-saga"' not in HTML and 'id="tela-saga"' not in HTML
    assert 'id="hub-tab-missao"' not in HTML and 'id="hub-painel-missao"' not in HTML
    assert 'irParaTela("saga")' not in APP and '"hub-tab-missao"' not in APP


def test_busca_por_nome_e_filtro_por_rank_em_cada_secao():
    assert 'return m && (m.contrato || m.rotina || m.sugerida || m.id === "prova-da-guilda") ? "guilda" : "missoes";' in APP
    # O filtro estreita o baralho antes de montar o carrossel, nas três seções.
    assert "var aventurasFiltro = { missoes: {}, sagas: {}, campanhas: {} };" in APP
    assert 'noFiltro("missoes", todos)' in APP and 'noFiltro("sagas", todos)' in APP and 'noFiltro("campanhas", todos)' in MOD
    # A busca vai direto ao cartão; se ele está fora do filtro, o filtro sai da frente.
    assert "Object.keys(SECOES).forEach(montarBusca);" in MOD
    ir = MOD.split("function irAoCartao(chave, id) {")[1].split("\n}\n")[0]
    assert "b.ir(i, true)" in ir and "aventurasFiltro[chave] = {};" in ir


def test_bloco_da_missao_na_ordem_pedida_sem_repetir_o_cartao():
    bloco = HTML.split('id="prep-bloco"')[1].split("</section>")[0]
    ordem = [bloco.index(f'id="{i}"') for i in ("prep-objetivo", "missao-detalhe", "prep-mapa", "prep-dificuldade", "prep-iniciar")]
    assert ordem == sorted(ordem)
    assert HTML.count('id="prep-iniciar"') == 1 and "acao-fixa" not in HTML + UX  # o botão fica no bloco, não solto na rolagem
    assert 'textContent = missao ? missao.objetivo : "";' in APP
    assert "nível sugerido \" + missao.nivelSugerido" not in APP
    assert "#prep-bloco :is(.mp-contador-g, .mp-rotulo, .mp-plaqueta) { display: none; }" in MOD


def test_licenca_srd_fora_da_tela_de_jogar():
    assert "body:has(#lobby:not([hidden]) #tela-aventuras:not([hidden])) > footer { display: none; }" in UX
    assert "<summary>Licença SRD</summary>" in HTML  # continua no rodapé das outras telas


def test_em_andamento_e_historico_separados():
    render = APP.split("function renderizarAventuras(todas) {")[1].split("\n}\n")[0]
    assert '(saga.objetivoStatus || "ativa") !== "concluida"' in render and 'saga.objetivoStatus === "concluida"' in render
    assert 'document.querySelector("#aventuras-historico")' in render


def test_historico_ocupa_a_mesma_largura_de_em_andamento():
    # Relato do Wendel (20/12): as duas listas têm a classe .cards (grade de colunas de 14rem). Sem sair dela, o
    # carrossel do Histórico inteiro cabia só na primeira coluna.
    ux = (STATIC / "ux.css").read_text(encoding="utf-8")
    assert "#lobby :is(#aventuras, #aventuras-historico) { display: block; min-width: 0; }" in ux
    assert "#lobby #tela-aventuras :is(#aventuras, #aventuras-historico) { display: block; max-width: none; width: 100%; }" in ux


def test_campanhas_vem_do_catalogo_de_aventuras_e_o_andamento_das_mesas():
    # Fase 4.2+4.4: a aba Campanha saiu; a lista vem de /api/aventuras e o andamento, das mesas da conta.
    assert 'new CustomEvent("rpg:mesas"' in GRUPO and "window.rpgGrupo = { carregar, personagens, abrir };" in GRUPO
    assert 'document.addEventListener("rpg:mesas"' in APP and 'api("/api/aventuras"' in MOD
    assert "export async function abrirMesa(id, titulo)" in MOD
    assert 'antes: "Campanha · "' in MOD and "rpgCarrossel.umaLinha(caixa, { bloco: detalhe })" in MOD


def test_painel_baixa_so_quando_abre():
    # A primeira tela é Heróis: o módulo das portas não entra no carregamento inicial.
    assert "aventuras.js" not in HTML
    assert 'import("/static/aventuras.js?v=1")' in APP


def test_ci_roda_o_painel():
    ci = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "node scripts/ux/checar-aventuras.mjs /tmp/telas-ci/aventuras" in ci
