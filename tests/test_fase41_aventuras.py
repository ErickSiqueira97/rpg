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


def test_quatro_visoes_e_seis_ranks_numa_lista_so():
    # Aventuras por rank (20/12): as seções por tipo saíram. Quatro visões, os ranks logo abaixo e uma lista.
    aventuras = _tela("aventuras")
    assert re.findall(r'role="tab" id="aventuras-vista-(\w+)"', aventuras) == ["jogar", "andamento", "historico", "salas"]
    assert re.findall(r'<button type="button" data-rank="(\w)"', aventuras) == list("EDCBAS")
    assert aventuras.index('id="aventuras-vistas"') < aventuras.index('id="aventuras-ranks"') < aventuras.index('id="aventuras-lista"')
    assert aventuras.count('role="tabpanel"') == 1 and "aventuras-secao" not in HTML + MOD
    # Auditoria de 19/12: sem as caixas-resumo do topo; a contagem mora em cada rank.
    assert "aventura-porta" not in HTML + MOD + UX and "aventuras-filtro" not in HTML
    assert 'id="aventuras-livro"' in aventuras.split('id="aventuras-rank"')[1].split("</section>")[0]


def test_aba_saga_e_aba_missao_do_heroi_sairam():
    assert 'id="tela-tab-saga"' not in HTML and 'id="tela-saga"' not in HTML
    assert 'id="hub-tab-missao"' not in HTML and 'id="hub-painel-missao"' not in HTML
    assert 'irParaTela("saga")' not in APP and '"hub-tab-missao"' not in APP


def test_busca_por_nome_so_dentro_do_rank_aberto():
    desenhar = MOD.split("function desenhar() {")[1].split("\n}\n")[0]
    # Decisão do Erick (21/12, 22:15): na vista dos cartões de rank não há lista para filtrar, então o campo
    # nem aparece; com um rank aberto, a busca filtra só a lista dele. Tocar num rank limpa a busca.
    assert "const livres = itens.filter((x) => !trancaDoRank(x.rank, vista));" in desenhar
    assert 'if (!rank) campoBusca.value = "";' in desenhar
    assert "const busca = achados(doRank, campoBusca.value);" in desenhar
    assert "const lista = busca || doRank;" in desenhar
    assert '$("#aventuras-achar").hidden = !rank || !doRank.length;' in desenhar
    toque = MOD.split('querySelectorAll("#aventuras-ranks > button").forEach((b) => b.addEventListener("click"')[1].split("}));")[0]
    assert 'campoBusca.value = "";' in toque and "if (tranca) { avisar(tranca); return; }" in toque
    assert "semAcento([x.titulo, ...eventos.map((e) => e.titulo)]" in MOD


def test_detalhe_na_ordem_pedida_sem_dificuldade():
    # Aventuras por rank (20/12): objetivo, mapa, objetivos e, por último, o botão (no rodapé da janela). A dificuldade saiu da tela.
    # Modo único (20/12): o aviso da queda vem logo antes do botão que começa uma partida nova.
    bloco = MOD.split("function detalhe(item, vista) {")[1].split("\n}\n")[0]
    ordem = [bloco.index(x) for x in ('"aventura-objetivo"', "blocoDosMapas(item)", "blocoDosObjetivos(item)", "blocoDaAcao(item, vista)",
                                      'queda.id = "prep-queda"', "if (acao) rodape.push(acao);")]
    assert ordem == sorted(ordem)
    assert MOD.count('principal.id = "prep-iniciar"') == 1 and 'id="prep-iniciar"' not in HTML and "acao-fixa" not in HTML + UX
    assert "prep-dificuldade" not in HTML + MOD + UX + APP
    assert "#lobby .aventura-mapas :is(.mp-contador-g, .mp-rotulo, .mp-plaqueta) { display: none; }" in MOD


def test_detalhe_abre_numa_janela_sobre_a_lista():
    # Correção do Erick (20/12, sobre o #322): o detalhe não abre mais no meio da lista, e sim num <dialog> modal por cima
    # dela. A tela de verdade (lista intacta, rolagem, foco, Esc, fundo, voltar) é conferida em checar-aventuras.mjs.
    assert "aventura-bloco" not in MOD + UX + HTML and "data-aberto" not in MOD + UX
    desenho = MOD.split("function desenhar() {")[1].split("\n}\n")[0]
    # Só cartões na lista; abrir ou fechar não entra na foto do desenho nem na do cartão (não redesenha nada).
    # Cartão 379 (R17): a lista passa pelo juntarTrancadas (as trancadas pelo mesmo motivo viram um bloco); o resto
    # segue cartão guardado, e o detalhe continua só na janela.
    assert "juntarTrancadas(lista, (x) => cartaoGuardado(x, vista, novos))" in desenho and "detalhe(" not in desenho
    assert "aberto" not in desenho.split("const foto = ")[1].split(";")[0]
    assert "aberto" not in MOD.split("function cartaoGuardado(")[1].split("\n}\n")[0]
    abrir = MOD.split("function abrirDetalhe(id) {")[1].split("\n}\n")[0]
    assert "desenhar(" not in abrir and "api(" not in abrir and "showModal()" in abrir and "history.pushState" in abrir
    fechar = MOD.split("function fecharDetalhe(como = {}) {")[1].split("\n}\n")[0]
    assert "desenhar(" not in fechar and "api(" not in fechar and "focus({ preventScroll: true })" in fechar
    janela = MOD.split("function montarJanela() {")[1].split("\n}\n")[0]
    assert 'setAttribute("aria-modal", "true")' in janela and '"aria-labelledby", "aventura-janela-titulo"' in janela
    assert '"cancel"' in janela and "fecharDetalhe()" in janela and '$("#tela-aventuras").append(dialogo)' in janela
    # As ações e o Abandonar ficam no rodapé da janela; quem sai da tela fecha a janela antes.
    assert 'sair.id = "prep-abandonar"' in MOD and "j.rodape.replaceChildren(" in MOD
    assert MOD.count(".then(saindo)") >= 3 and "saindo();" in MOD.split("async function iniciar(")[1].split("\n}\n")[0]
    assert "aria-haspopup" in MOD.split("function cartao(item, vista) {")[1].split("\n}\n")[0]


def test_licenca_srd_fora_da_tela_de_jogar():
    assert "credito-srd" not in HTML
    assert "<summary>Licença SRD</summary>" not in HTML
    creditos = (STATIC / "creditos.js").read_text(encoding="utf-8")
    assert "System Reference Document 5.2.1" in creditos
    assert "blocoSrd()" in creditos.split("pagina.append(", 1)[1]


def test_em_andamento_e_historico_separados():
    vista = MOD.split("function daVista(vista, todos) {")[1].split("\n}\n")[0]
    assert 'const aberta = vista === "andamento";' in vista and "x.partidas.filter((p) => p.aberta === aberta)" in vista
    partidas = MOD.split("function partidas() {")[1].split("\n}\n")[0]
    # Cartão 169: aberta é a não encerrada (o servidor diz em `encerrada`; a derrota também fecha), não só a não concluída.
    assert "aberta: soloAberta(s) }));" in partidas and 'm.estado !== "encerrado"' in partidas
    assert 'const ENCERRADA = new Set(["concluida", "falhou", "abandonada"]);' in MOD
    assert 'const soloAberta = (s) => !s.encerrada && !ENCERRADA.has(s.objetivoStatus || "ativa");' in MOD


def test_historico_ocupa_a_mesma_largura_de_em_andamento():
    # Relato do Wendel (20/12): as duas listas têm a classe .cards (grade de colunas de 14rem). Sem sair dela, o
    # carrossel do Histórico inteiro cabia só na primeira coluna. Aventuras por rank: não há mais lista própria do
    # Histórico; as quatro visões desenham a mesma lista, que tem grade própria e não está dentro de .cards.
    assert 'id="aventuras-historico"' not in HTML and HTML.count('id="aventuras-lista"') == 1
    assert '<ul id="aventuras-lista" class="aventuras-lista"></ul>' in HTML
    assert '$("#aventuras-lista").replaceChildren(...nos);' in MOD and MOD.count("#aventuras-lista\").replaceChildren") == 1
    assert "#lobby .aventuras-lista { display: grid;" in MOD
    assert "grid-template-columns: repeat(auto-fill, minmax(min(100%, 19rem), 1fr))" in MOD


def test_campanhas_vem_do_catalogo_de_aventuras_e_o_andamento_das_mesas():
    # Fase 4.2+4.4: a aba Campanha saiu; a lista vem de /api/aventuras e o andamento, das mesas da conta.
    assert 'new CustomEvent("rpg:mesas"' in GRUPO and "window.rpgGrupo = { carregar, personagens, abrir, abandonar, linha: cartao };" in GRUPO
    assert 'document.addEventListener("rpg:mesas"' in APP and 'api("/api/aventuras"' in MOD
    assert "async function abrirMesa(id, titulo)" in MOD and "painel.campanhas.map(daCampanha)" in MOD
    # Aventuras por rank (20/12): o cartão não diz o tipo.
    assert '"Campanha · "' not in MOD and "mesa: c.id" in MOD


def test_painel_baixa_so_quando_abre():
    # A primeira tela é Heróis: o módulo de Aventuras não entra no carregamento inicial.
    assert "aventuras.js" not in HTML
    assert 'import("/static/aventuras.js?v=9")' in APP


def test_ci_roda_o_painel():
    ci = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "node scripts/ux/checar-aventuras.mjs /tmp/telas-ci/aventuras" in ci


def test_abertura_espera_os_dados_e_nao_troca_na_frente_do_jogador():
    """Erick, 20/12: a tela abria com os banners antigos e piscava para os atuais. A prova quadro a quadro, com a rede lenta,
    está em scripts/ux/checar-aventuras.mjs."""
    desenhar = MOD.split("function desenhar() {")[1].split("\n}\n")[0]
    assert desenhar.strip().startswith("if (!pronto()) { desenharEspera(); return; }")
    pronto = MOD.split("const pronto = () =>")[1].split(";\n")[0]
    for carga in ("sagas", "mesas", "missoes", "campanhas", "progresso"):
        assert carga in pronto
    # Carga que falha também libera a tela; a volta da partida pede os dados antes de mostrar a lista.
    assert "aventurasCargas.campanhas =" in APP and 'chegou("sagas", true);\n    throw erro;' in APP and 'chegou("mesas", true); throw erro;' in GRUPO
    assert APP.count('aventurasDeNovo("sagas", "campanhas");') == 2 and 'aventurasDeNovo("mesas");' in GRUPO


def test_arte_do_cartao_em_cover_e_sem_gravura_de_espera():
    banner = (STATIC / "banner.js").read_text(encoding="utf-8")
    assert "return (b.imagem && !b.fechado ? pintura : gravura)(b, opcoes || {});" in banner
    regra = UX.split("#lobby .carta-capa > :is(.banner-pintura, .banner-svg) { display: block;")[1].split("}")[0]
    assert "width: 100%; height: 100%;" in regra and "object-fit: cover" in regra
