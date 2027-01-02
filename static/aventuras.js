// Aventuras por rank (20/12). Uma tela só, de cima para baixo:
// - as visões (Para jogar, Em andamento, Histórico, Salas) e os ranks E a S, sempre à vista. Salas (cartão 351) são as
//   mesas públicas do servidor esperando gente, no rank da aventura delas: tocar numa entra nela;
// - no rank tocado, UMA lista com todo o conteúdo dele. Missão, contrato, saga e campanha só existem nos dados: na tela
//   tudo é aventura daquele rank, com o mesmo cartão e sem rótulo de tipo;
// - cada conteúdo aparece uma vez por visão. Duas partidas da mesma aventura (outro herói, uma mesa) são um cartão só,
//   e o detalhe lista cada partida;
// - o detalhe abre numa janela por cima da lista (correção do Erick, 20/12): capa, nome, rank, objetivo, mapa, objetivos e,
//   no rodapé preso, as ações. A lista fica atrás, intacta: abrir e fechar a janela não redesenham nada nem pedem ao servidor.
// Este arquivo só baixa quando Aventuras abre. O servidor decide tudo (rank, o que está liberado pela régua do portão, o
// progresso). Sem banner da Prova (régua única, decisão do Erick de 20/12/2026): o cadeado e a sequência mostram o caminho.
// Usa do app.js: missoesCatalogo, missoesForaDoQuadro, missoesProgresso, sagasLista, sagasDasCampanhas, mesasDaConta, fichasAtuais,
// cidadePersonagemId, api, say, abrirSaga, criarMissao, descartarSaga, aventurasCargas, conferirDeck, rpgConfirmar,
// travarSemTurnos, restamTurnosHoje e cotaTurnosHoje.

// Auditoria de UX (A11): "1 Runa", "2 Runas" (antes saía "1 Runas").
function rotuloRunas(n) {
  return n + (Number(n) === 1 ? " Runa" : " Runas");
}

const ESTILO = `
#lobby .aventuras-achar { margin: 0 0 0.75rem; }
#lobby .aventuras-achar > input { width: 100%; margin: 0; min-height: var(--toque, 2.75rem); }
#lobby .aventuras-rank-topo { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.25rem 1rem; margin: 0 0 0.75rem; }
#lobby .aventuras-rank-topo > h3 { margin: 0; font: 400 var(--fs-2xl)/1.15 var(--titulo); }
#lobby .aventuras-rank-topo small { color: var(--tinta-suave); font: 600 var(--fs-md)/1 var(--texto); letter-spacing: 0; }
#lobby .aventuras-rank-topo > button { margin: 0; min-height: var(--toque, 2.75rem); padding-inline: 0.9rem; }
#lobby .aventuras-lista { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 19rem), 1fr)); gap: 1rem; margin: 0; padding: 0; list-style: none; }
#lobby .aventuras-lista > li { display: flex; min-width: 0; margin: 0; }
/* Com um cartão só na lista (ex.: Histórico com 1 concluída), ele ocupa a largura de uma coluna e fica centrado, não encostado na esquerda. */
@media (min-width: 700px) and (max-width: 989px) { #lobby .aventuras-lista:has(> li[data-conteudo]:only-child) > li { grid-column: 1 / -1; } #lobby .aventuras-lista:has(> li[data-conteudo]:only-child) .carta-carrossel { flex: none; margin-inline: auto; width: calc((100% - 1rem) / 2); } }
@media (min-width: 990px) and (max-width: 1309px) { #lobby .aventuras-lista:has(> li[data-conteudo]:only-child) > li { grid-column: 1 / -1; } #lobby .aventuras-lista:has(> li[data-conteudo]:only-child) .carta-carrossel { flex: none; margin-inline: auto; width: calc((100% - 2rem) / 3); } }
@media (min-width: 1310px) { #lobby .aventuras-lista:has(> li[data-conteudo]:only-child) > li { grid-column: 1 / -1; } #lobby .aventuras-lista:has(> li[data-conteudo]:only-child) .carta-carrossel { flex: none; margin-inline: auto; width: calc((100% - 3rem) / 4); } }
#lobby .aventuras-lista .carta-capa { cursor: pointer; }
#lobby .carta-evento {
  position: absolute; z-index: 2; inset-inline: var(--espaco-grupo); bottom: var(--espaco-grupo);
  width: fit-content; margin-inline: auto; padding: var(--espaco-compacto) var(--espaco);
  color: var(--fixo-nata); background: color-mix(in srgb, var(--fixo-breu) 82%, transparent);
  border-radius: var(--raio); text-align: center; font: 600 var(--fs-md)/1.3 var(--texto); pointer-events: none;
}
/* O detalhe é uma janela por cima da lista (correção do Erick, 20/12): cabeçalho com o nome e o ×, corpo que rola sozinho
   e rodapé preso com as ações, sempre na zona do polegar. A janela é a única moldura: dentro dela nada tem caixa. */
/* O fundo é da própria janela, declarado aqui: ela não pega o fundo emprestado do dialog.perfil (gravura.css).
   Quando a regra compartilhada não pinta — folha de estilo velha/divergente no cache, como no #388 — a janela
   ficava sem fundo nenhum e os cartões da lista apareciam por trás do texto (conferência de produção, 22/12). */
#aventura-janela[open] { display: flex; flex-direction: column; box-sizing: border-box; width: min(46rem, calc(100vw - 2rem)); max-width: none;
  height: auto; max-height: calc(100dvh - 3rem); margin: auto; padding: 0; overflow: hidden;
  background-color: var(--papel); background-image: var(--grao); color: var(--tinta); }
#aventura-janela .aventura-janela-topo { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: 0.5rem; flex: none;
  padding: 0.6rem 0.75rem 0.6rem 1.25rem; border-bottom: 1px solid var(--filete); }
#aventura-janela .aventura-janela-topo h2 { margin: 0; min-width: 0; font: 400 var(--fs-2xl)/1.15 var(--titulo); overflow-wrap: break-word; }
#aventura-janela .aventura-janela-topo small { display: block; color: var(--tinta-suave); font: 600 var(--fs-md)/1.3 var(--texto); letter-spacing: 0; }
/* max-content: com a janela mais baixa que o conteúdo, nenhuma linha encolhe (a capa e o mapa escondem o que transborda e
   encolheriam até zero); o corpo rola. */
#aventura-janela .aventura-janela-corpo { display: grid; grid-auto-rows: max-content; align-content: start; gap: 0.75rem; flex: 1 1 auto; min-height: 0; margin: 0; padding: 0 1.25rem 1.25rem;
  overflow-x: hidden; overflow-y: auto; overscroll-behavior: contain; }
#aventura-janela .aventura-janela-corpo > * { margin: 0; min-width: 0; max-width: none; }
#aventura-janela .aventura-janela-corpo > .carta-capa { margin-inline: -1.25rem; height: auto; aspect-ratio: 3 / 1; }
#aventura-janela .aventura-janela-corpo h3 { margin: 0; font: 400 var(--fs-xl)/1.2 var(--titulo); text-transform: none; letter-spacing: 0; }
#aventura-janela .aventura-janela-rodape { flex: none; margin: 0; padding: 0.75rem 1.25rem calc(0.75rem + env(safe-area-inset-bottom)); border-top: 1px solid var(--filete); }
#aventura-janela .aventura-janela-rodape[hidden] { display: none; }
#aventura-janela .aventura-trava { display: grid; gap: 0.25rem; color: var(--tinta-suave); }
#aventura-janela .aventura-trava > * { margin: 0; }
#aventura-janela .aventura-trava > strong { display: flex; align-items: center; gap: 0.4rem; color: var(--tinta); }
#aventura-janela .aventura-trava ul { margin: 0; padding-left: 1.2rem; }
/* A janela nasce como a mochila (adendo do Erick, 20/12): a mesma curva da folha da mochila e do painel do jogo (220 ms,
   ease-out), subindo de leve e crescendo até o lugar, com o fundo escurecendo junto. Ela entra inteira, de uma vez: o
   conteúdo já está montado quando abre, e nada dentro dela entra depois nem fica atrás de um clique. Fechar é seco. */
#aventura-janela[open] { animation: aventura-janela-entra 220ms ease-out; box-shadow: 0 1rem 2.5rem rgb(0 0 0 / 35%); }
#aventura-janela[open]::backdrop { background: rgb(27 18 10 / 65%); animation: aventura-fundo-entra 220ms ease-out; }
/* Cartão 328 (antes 172): a janela nasce opaca e só se move; com opacidade, a lista vazava pelo texto ao abrir. */
@keyframes aventura-janela-entra { from { transform: translateY(1rem) scale(0.96); } to { transform: none; } }
@keyframes aventura-fundo-entra { from { opacity: 0; } to { opacity: 1; } }
@media (prefers-reduced-motion: reduce) { #aventura-janela[open], #aventura-janela[open]::backdrop { animation: none; } }
#aventura-janela .saga-sabido > ul { margin: 0.4rem 0 0; padding-left: 1.2rem; }
/* Celular: a janela ocupa quase a tela toda; a fresta à volta é só o fundo para tocar e fechar. O véu fica quase opaco
   (cartão 194): a 65% as abas da lista vazavam cortadas no meio acima da janela. */
@media (max-width: 40rem) {
  #aventura-janela[open] { position: fixed; inset: 0; width: calc(100vw - 1rem); height: calc(100dvh - 1rem); max-height: none; margin: auto;
    border: 1px solid var(--filete); }
  #aventura-janela[open]::backdrop { background: rgb(27 18 10 / 94%); }
  #aventura-janela .aventura-janela-topo { padding-left: 1rem; }
  #aventura-janela .aventura-janela-corpo { padding-inline: 1rem; }
  #aventura-janela .aventura-janela-corpo > .carta-capa { margin-inline: -1rem; }
  #aventura-janela .aventura-janela-rodape { padding-inline: 1rem; }
}
#lobby .aventura-objetivo { font: italic var(--fs-lg)/1.45 var(--titulo-italico); }
#lobby .aventura-mapas { display: grid; gap: 0.75rem; }
#lobby .aventura-mapas .prep-mapa { max-width: none; margin: 0; }
#lobby .aventura-mapas .mp-quadro { box-shadow: none; }
#lobby .aventura-mapas :is(.mp-contador-g, .mp-rotulo, .mp-plaqueta) { display: none; }
/* A prévia é um botão só (cartão 194): tocar nela abre o mapa; "Abrir mapa" fica dentro dela, no canto, e o número dos
   pontos sob a névoa (o nome acessível "Terra incógnita N") não aparece na miniatura. */
#lobby .aventura-mapa { position: relative; }
#lobby .aventura-mapa > .prep-mapa { cursor: pointer; }
#lobby .aventura-mapas .mp-num { display: none; }
#lobby .aventura-mapas .mp-abrir { position: absolute; right: 0.5rem; bottom: 0.5rem; margin: 0; }
/* Objetivos como trilha da aventura (cartão 194): um marco por objetivo ligado ao próximo, sem número nem fio de formulário.
   O número segue no leitor de tela. Cumprido: o marco cheio em ouro. */
#lobby .aventura-etapas { display: grid; margin: 0; padding: 0; list-style: none; }
#lobby .aventura-etapas > li { position: relative; display: grid; gap: 0.15rem; margin: 0; padding: 0 0 0.85rem 1.6rem; }
#lobby .aventura-etapas > li:last-child { padding-bottom: 0; }
#lobby .aventura-etapas > li::before { content: ""; position: absolute; left: 0.15rem; top: 0.38em; box-sizing: border-box; width: 0.75rem; height: 0.75rem;
  border: 2px solid var(--ouro-texto, var(--ouro)); border-radius: 50%; background: var(--papel); }
#lobby .aventura-etapas > li:not(:last-child)::after { content: ""; position: absolute; left: calc(0.525rem - 1px); top: calc(0.38em + 0.75rem); bottom: 0;
  border-left: 2px solid color-mix(in srgb, var(--filete) 45%, transparent); }
#lobby .aventura-etapas > li[data-estado="feita"]::before { background: var(--ouro); border-color: var(--ouro); }
#lobby .aventura-etapas > li > .etapa-numero { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
#lobby .aventura-etapas > li > strong { font: 600 var(--fs-md)/1.35 var(--texto); }
#lobby .aventura-etapas p { margin: 0; color: var(--tinta-suave); }
/* Recompensa como os prêmios da aventura (cartão 194): um título e cada prêmio por si, sem o "+" de texto corrido. */
#aventura-janela .aventura-recompensa { display: grid; gap: 0.4rem; }
#lobby .aventura-premios { display: flex; flex-wrap: wrap; gap: 0.35rem 1.25rem; margin: 0; padding: 0; list-style: none; }
#lobby .aventura-premios > li { display: flex; align-items: baseline; gap: 0.4rem; margin: 0; font: 400 var(--fs-md)/1.35 var(--texto); }
#lobby .aventura-premios > li::before { content: ""; flex: none; align-self: center; width: 0.4rem; height: 0.4rem; border-radius: 50%; background: var(--ouro-texto, var(--ouro)); }
#lobby .aventura-premios strong { font-weight: 600; }
#lobby .aventura-etapas > li[data-estado="feita"] > strong { color: var(--tinta-suave); font-weight: 400; text-decoration: line-through; }
#lobby .aventura-etapas > li[data-estado="travada"] > strong { color: var(--tinta-suave); font-weight: 400; }
#lobby .prep-acao { display: flex; flex-wrap: wrap; gap: 0.6rem; }
#lobby .prep-acao > button { flex: 1 1 0; margin: 0; min-height: var(--toque, 2.75rem); padding-inline: 0.5rem; }
#lobby #prep-queda { font-size: var(--fs-base); }
@media (min-width: 48rem) {
  #lobby .prep-acao > button { flex: 0 0 auto; min-width: 12rem; padding-inline: 1.4rem; }
  #lobby .prep-acao > #prep-abandonar { margin-left: auto; min-width: 0; }
  #lobby .aventuras-achar { max-width: 24rem; }
}
#aventura-janela .aventura-partidas { display: grid; gap: 0.25rem; }
#lobby .mesas-lista { display: grid; margin: 0; padding: 0; list-style: none; }
#aventura-janela .mesas-lista > .mesa-linha:last-child { border-bottom: 0; padding-bottom: 0; }
#aventura-janela .aventura-janela-corpo > section:last-child { border-bottom: 0; padding-bottom: 0; }
@media (min-width: 40.01rem) { #aventura-janela .mesa-linha-acoes > * { flex: 0 0 9.5rem; } }
#lobby .mesa-linha { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem 1rem; margin: 0; padding: 0.75rem 0; border-bottom: 1px solid var(--filete); }
#lobby .mesa-linha-info { flex: 1 1 14rem; min-width: 0; }
#lobby .mesa-linha-info > * { margin: 0; overflow-wrap: anywhere; }
#lobby .mesa-linha-acoes { display: flex; flex-wrap: wrap; gap: 0.5rem; }
#lobby .mesa-linha-acoes > * { flex: 1 1 auto; margin: 0; min-height: 2.75rem; }
@media (max-width: 40rem) { #lobby .mesa-linha-acoes { flex: 1 1 100%; } }
#lobby .mesa-erro { margin: 0 0 0.75rem; color: var(--carmim-texto, var(--carmim)); text-align: center; }
#lobby .mesa-erro[hidden] { display: none; }
#lobby .mesa-erro p { margin: 0 0 0.5rem; }
`;
if (!document.querySelector("#aventuras-estilo")) {
  const tag = document.createElement("style");
  tag.id = "aventuras-estilo";
  tag.textContent = ESTILO;
  document.head.append(tag);
}

const $ = (sel) => document.querySelector(sel);
const RANKS = rpgCarrossel.RANKS;
const FALTA_PROVA = "fazer a Prova da Guilda";
// Modo único (20/12): a regra da queda, antes de começar uma aventura sozinho.
const QUEDA = "Cair é perigoso: jogando sozinho, os inimigos seguem atacando você no chão, e cair costuma virar derrota.";
const ROTULO_PARTIDA = { ativa: "Em andamento", desviada: "Em andamento", concluida: "Concluída", falhou: "Derrota" };
// Fechada se o status é de fim ou se o servidor diz `encerrada` (derrota e morte já chegam como "falhou", cartão 169).
const ENCERRADA = new Set(["concluida", "falhou", "abandonada"]);
const soloAberta = (s) => !s.encerrada && !ENCERRADA.has(s.objetivoStatus || "ativa");
const VAZIO = { jogar: "Nada novo para jogar", andamento: "Nada em andamento", historico: "Nada concluído" };
const TITULO_DA_VISTA = { andamento: "Em andamento", historico: "Histórico", salas: "Salas abertas" };

let painel = { itens: [], campanhas: [] }; // /api/aventuras: o índice de tudo e as campanhas, com o que o rank abre
let chaveDaCarga = null; // herói e rank da última carga
let painelDe = null; // herói e rank do índice que está em mãos
const rankDaVista = {}; // visão -> rank tocado
let aberto = null; // id do conteúdo com a janela de detalhe aberta
let desenhado = ""; // o que o último desenho mostrava: só desenha de novo quando muda
const mapasDaCampanha = {}; // id -> mapas das noites, pedidos só quando o detalhe abre

function no(tag, classe, texto) {
  const n = document.createElement(tag);
  if (classe) n.className = classe;
  if (texto != null) n.textContent = texto;
  return n;
}
function botao(classe, texto, aoClicar) {
  const b = no("button", classe, texto);
  b.type = "button";
  b.addEventListener("click", () => Promise.resolve(aoClicar()).catch((erro) => say(erro.message)));
  return b;
}
const semAcento = (texto) => String(texto || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const normalizarRank = (rank) => { const r = String(rank || "").toUpperCase().replace(/^RANK\s*/, "").trim(); return RANKS.includes(r) ? r : "E"; };
// "Rotina E: Caçada…" traz o tipo e o rank no título: o rank já é o selo e o tipo não aparece na tela.
const semTipo = (titulo) => String(titulo || "").replace(/^Rotina [EDCBAS]: /, "");
const dia = (segundos) => (segundos ? new Date(segundos * 1000).toLocaleDateString("pt-BR") : "");
const plural = (n, um, varios) => n + " " + (n === 1 ? um : varios);
// Missão 31, D1 (Erick, 23/12): antes do fim, nada de total de etapas ("2/5" conta o tamanho do arco); só os feitos.
const etapasFeitas = (n) => (n > 0 ? plural(n, "etapa feita", "etapas feitas") : "");
const vistaAtual = () => $("#aventuras-vistas [aria-selected=true]").id.replace("aventuras-vista-", "");
const heroiAtual = () => (fichasAtuais || []).find((f) => f.id === cidadePersonagemId) || null;

// ------------------------------------------------------------------ partidas: o que já foi começado, por conteúdo
// Uma partida é uma aventura do herói ou uma mesa. { solo | mesa, quando, aberta, urgente }. A abandonada não conta: ela
// saiu da lista e a aventura voltou para Para jogar, do começo.
function partidas() {
  const solo = (sagasLista || []).filter((s) => s.objetivoStatus !== "abandonada").map((s) => ({ solo: s, roteiro: s.roteiroId, titulo: semTipo(s.titulo), quando: s.atualizadaEm || 0,
    aberta: soloAberta(s) }));
  const mesas = (mesasDaConta || []).map((m) => ({ mesa: m, roteiro: m.historiaId, titulo: semTipo(m.titulo), quando: m.atualizada || 0,
    aberta: m.estado !== "encerrado", urgente: m.meuEstado === "convidado" || Boolean(m.anfitriaoPassou) || (m.estado === "ativo" && m.suaVez && !m.pausada) }));
  // A que espera você, depois a mais recente; a sem nenhum turno fica por último.
  const peso = (p) => (p.urgente ? 2 : 0) - (p.solo && p.solo.vazia ? 1 : 0);
  return [...solo, ...mesas].sort((a, b) => peso(b) - peso(a) || b.quando - a.quando);
}
// Cartão 147: quem abre a sala nasce convidado dela e aceita o próprio convite no saguão. Essa sala já é a mesa dele
// (Ir para a sala, Abandonar); convite, com escolha do herói aqui no detalhe, é só o de outra pessoa.
const conviteDeOutro = (m) => m.meuEstado === "convidado" && !m.anfitriao;
const naMesa = (m) => m.meuEstado === "aceito" || (m.meuEstado === "convidado" && Boolean(m.anfitriao));
// As do herói escolhido, que valem para o estado do cartão em Para jogar e Todas (convite ainda não aceito não conta).
// A mesa conta só para o herói que sentou nela: com dois heróis, a do outro deixava o Farol "Concluída" para quem
// não o fez (cartões 153/156).
const doHeroi = (p) => (p.mesa ? naMesa(p.mesa) && p.mesa.personagemId === cidadePersonagemId
  : p.solo.personagemId === cidadePersonagemId);

// ------------------------------------------------------------------ o catálogo, num formato só
const etapaFeita = (roteiro, marco) => ((missoesProgresso[roteiro] || {}).feitos || []).includes(marco);

function textoRecompensa(r, soItens) {
  const itens = ((r || {}).itens || []).filter(Boolean);
  return (soItens ? itens : [r && r.xp ? r.xp + " XP" : "", r && r.runas ? rotuloRunas(r.runas) : "", ...itens]).filter(Boolean).join(" + ");
}

function avisoRotina(m) {
  const limite = m.rotinaLimite ?? 3;
  if (!m.rotinaRestantesHoje) return "Você já recebeu pelas " + limite + " rotinas de hoje. Esta partida não paga XP nem Runas.";
  return "Rotinas pagas restantes hoje: " + m.rotinaRestantesHoje + " de " + limite + ". O limite vale para todas as rotinas deste herói.";
}

// A última vaga paga pode ter sido usada em outra aba ou mesa desde a abertura do quadro.
async function conferirRotina(id, heroi) {
  if (!id.startsWith("rotina-")) return "";
  try {
    const quadro = await api("/api/missoes?personagemId=" + encodeURIComponent(heroi));
    if (heroi !== cidadePersonagemId) return null;
    const atual = quadro.missoes.find((m) => m.id === id);
    if (atual) return avisoRotina(atual);
    erroDaMesa("Este contrato saiu do quadro do dia. Escolha outra rotina.");
  } catch (erro) {
    erroDaMesa(erro.message || "Não foi possível conferir as rotinas pagas.");
  }
  return null;
}

function daMissao(m) {
  return { id: m.id, tipoDaTrava: "Missão", titulo: semTipo(m.titulo), rank: normalizarRank(m.rank), nivel: m.nivelSugerido, banner: m.banner, antes: m.lugar,
    liberada: m.liberada !== false, faltam: m.faltam || [], rankMinimo: m.rankMinimo, sugerida: Boolean(m.sugerida),
    eventoNoAr: m.eventoNoAr, sigla: m.sigla || null, // missão de evento: o losango mostra a sigla (ES) no lugar da letra do rank
    texto: m.objetivo, fatos: [m.duracao ? "Duração: " + m.duracao : "", m.avisoNivel], recompensa: m.recompensa, custo: m.turnosEstimados || null,
    rotina: Boolean(m.rotina),
    aviso: m.rotina ? avisoRotina(m) : "",
    mapas: m.mapa ? [((missoesProgresso[m.id] || {}).mapa) || m.mapa] : [], iniciar: m.id, mesa: m.lugares >= 2 ? m.id : null, refaz: true,
    etapas: (m.objetivos || []).map((o) => { const feita = etapaFeita(m.id, o.id);
      const rotulos = missoesProgresso[m.id]?.rotulos || {};
      return { titulo: (feita && rotulos[o.id]) || o.objetivo || "Por descobrir.", estado: feita ? "feita" : "" }; }) };
}

function daSaga(s) {
  const atos = s.atos || [];
  // O ato da vez: o que o herói já começou ou o próximo da ordem. O rank pode travar mesmo com a ordem cumprida.
  const proximo = atos.find((a) => a.estado === "disponivel") || null;
  const travado = Boolean(proximo && proximo.liberada === false);
  const primeiro = atos[0] || {};
  return { id: s.id, tipoDaTrava: "Saga", titulo: s.titulo, rank: normalizarRank(s.rank || primeiro.rank), banner: s.banner, antes: s.genero,
    nivel: (proximo || atos[atos.length - 1] || {}).nivelSugerido, liberada: s.liberada !== false && !travado,
    faltam: (travado ? proximo.faltam : s.faltam) || [], rankMinimo: (travado && proximo.rankMinimo) || s.rankMinimo || primeiro.rankMinimo,
    texto: s.premissa, fatos: [proximo ? "Próximo: Ato " + proximo.numero + ", " + proximo.titulo : "", proximo && proximo.avisoNivel],
    mapas: s.mapa ? [s.mapa] : [], mapaJoga: true, feita: atos.length > 0 && atos.every((a) => a.estado === "concluido"),
    iniciar: proximo && proximo.roteiroId, mesa: proximo && proximo.roteiroId,
    tituloMesa: proximo ? s.titulo + ", Ato " + proximo.numero : s.titulo, saga: s,
    etapas: atos.map((a) => ({ titulo: a.titulo, estado: a.estado === "concluido" ? "feita" : a.estado === "disponivel" ? "" : "travada",
      resumo: a.estado === "disponivel" ? a.resumo : "" })) };
}

function daCampanha(c) {
  return { id: c.id, tipoDaTrava: "Campanha", titulo: c.titulo, rank: normalizarRank(c.rank), nivel: c.nivel, banner: c.banner, antes: c.lugar,
    liberada: c.liberada !== false, faltam: c.faltam || [], rankMinimo: c.rankMinimo, texto: c.objetivo, recompensa: c.recompensa,
    eventoNoAr: c.eventoNoAr, sigla: c.sigla || null, // campanha de evento (a mesa do Krampus): o losango mostra ES, como na missão solo
    fatos: [c.duracao ? "Duração: " + c.duracao : "", c.jogadores ? "Solo ou em grupo de " + c.jogadores.min + " a " + c.jogadores.max + " jogadores" : "",
      c.avisoNivel], // cartão 324: a régua de nível dos atos de saga vale para a campanha e a mesa do evento
    mapas: mapasDaCampanha[chaveMapas(c.id)] || null, iniciar: c.id, campanhaSolo: true, mesa: c.id, refaz: true,
    etapas: (c.listaAtos || []).map((a) => ({ titulo: a.titulo, estado: "", resumo: a.resumo })) };
}

// Tudo o que existe, uma vez cada: o catálogo do herói e o que só aparece nas partidas (um contrato de ontem, a Prova já
// feita). As partidas entram no conteúdo delas: a de um ato, na saga do ato.
function conteudos() {
  const todos = new Map();
  [...(missoesCatalogo || []).map(daMissao), ...(sagasDasCampanhas || []).map(daSaga), ...painel.campanhas.map(daCampanha)]
    .forEach((x) => { if (!todos.has(x.id)) todos.set(x.id, { ...x, partidas: [], catalogo: true }); });
  const indice = new Map();
  painel.itens.forEach((x) => { indice.set(x.id, x); if (x.tipo === "saga") x.atos.forEach((a) => indice.set(a.id, x)); });
  partidas().forEach((p) => {
    const dono = indice.get(p.roteiro) || { id: p.roteiro || p.titulo, titulo: p.titulo };
    if (!todos.has(dono.id)) {
      // Cartão 300: fora do quadro (a Prova feita, a rotina de ontem), o cartão vem do servidor sem o "Iniciar".
      const fora = missoesForaDoQuadro.find((m) => m.id === dono.id);
      todos.set(dono.id, fora ? { ...daMissao(fora), liberada: true, faltam: [], iniciar: null, mesa: null, partidas: [], catalogo: false }
        : { id: dono.id, titulo: semTipo(dono.titulo), rank: normalizarRank(dono.rank), liberada: true, faltam: [], fatos: [],
          mapas: [], etapas: [], partidas: [], catalogo: false });
    }
    todos.get(dono.id).partidas.push(p);
  });
  return [...todos.values()];
}

function estado(item, lista) {
  if (lista.some((p) => p.aberta)) return "andamento";
  if (!item.liberada) return "bloqueada";
  // Feita é a vencida: a derrota fecha a partida, mas a aventura volta a Para jogar, como na mesa.
  const feita = item.feita != null ? item.feita : lista.some((p) => (p.solo ? p.solo.objetivoStatus === "concluida" : p.mesa.resultado === "vitoria"));
  return feita ? "concluida" : "disponivel";
}

// Os itens de uma visão, com as partidas que contam nela, já na ordem da lista.
function daVista(vista, todos) {
  if (vista === "andamento" || vista === "historico") {
    const aberta = vista === "andamento";
    return todos.map((x) => ({ ...x, partidas: x.partidas.filter((p) => p.aberta === aberta) })).filter((x) => x.partidas.length)
      .map((x) => ({ ...x, status: aberta ? "andamento" : "concluida" }))
      .sort((a, b) => Boolean(b.partidas[0].urgente) - Boolean(a.partidas[0].urgente) || b.partidas[0].quando - a.partidas[0].quando);
  }
  const itens = todos.filter((x) => x.catalogo).map((x) => {
    const minhas = x.partidas.filter(doHeroi);
    return { ...x, partidas: minhas, status: estado(x, minhas) };
  }).filter((x) => x.status !== "concluida");
  return rpgCarrossel.ordenar(itens).sort((a, b) => Boolean(b.sugerida) - Boolean(a.sugerida));
}

// ------------------------------------------------------------------ ranks
// Cadeado por rank: quem decide é o servidor, em /api/aventuras, campo "ranks": { "D": { "liberado": false, "motivo": "..." } }.
// Sem o campo (o servidor de hoje), tudo liberado. O rank E nunca tranca. Em andamento e Histórico não trancam: o que já
// foi começado ou concluído continua ao alcance.
function trancaDoRank(rank, vista) {
  const r = (painel.ranks || {})[rank];
  if (rank === "E" || !r || r.liberado !== false || vista === "andamento" || vista === "historico" || vista === "salas") return null;
  return r.motivo || "O rank " + rank + " ainda está bloqueado para este herói.";
}

function rankEscolhido(vista, itens) {
  const r = rankDaVista[vista];
  if (r && !trancaDoRank(r, vista)) return r;
  // Em andamento e Histórico já abrem no rank da aventura mais recente; nas outras, quem escolhe é o toque.
  return (vista === "andamento" || vista === "historico" || vista === "salas") && itens.length ? itens[0].rank : null;
}

function legendaDaContagem(vista, itens, encontrados) {
  if (encontrados !== null) return "Busca: " + encontrados + " de " + itens.length + " aventuras deste rank. A busca omite as bloqueadas.";
  if (vista === "andamento" || vista === "historico") return "Cada aventura conta uma vez, mesmo com várias partidas ou heróis.";
  if (vista !== "jogar") return "";
  const bloqueadas = itens.filter((x) => x.status === "bloqueada").length;
  const rotinas = itens.filter((x) => x.rotina).length;
  return ["As concluídas ficam no Histórico.", bloqueadas ? plural(bloqueadas, "bloqueada", "bloqueadas") + " no total." : "",
    rotinas ? plural(rotinas, "contrato do dia", "contratos do dia") + " no total." : ""].filter(Boolean).join(" ");
}

function desenharRanks(vista, itens, escolhido) {
  document.querySelectorAll("#aventuras-ranks > button").forEach((b) => {
    const rank = b.dataset.rank;
    const tranca = trancaDoRank(rank, vista);
    const n = itens.filter((x) => x.rank === rank).length;
    b.setAttribute("aria-pressed", String(rank === escolhido));
    b.toggleAttribute("data-bloqueado", Boolean(tranca));
    if (tranca) b.setAttribute("aria-disabled", "true"); else b.removeAttribute("aria-disabled");
    const conta = b.querySelector(".rank-conta");
    if (tranca) conta.replaceChildren(rpgCarrossel.cadeado(), no("span", "", "Bloqueado"));
    else conta.replaceChildren(String(n), no("span", "visually-hidden", vista === "salas" ? (n === 1 ? " sala" : " salas") : n === 1 ? " aventura" : " aventuras"));
  });
}

document.querySelectorAll("#aventuras-ranks > button").forEach((b) => b.addEventListener("click", () => {
  const vista = vistaAtual();
  const tranca = trancaDoRank(b.dataset.rank, vista);
  if (tranca) { avisar(tranca); return; }
  rankDaVista[vista] = b.dataset.rank;
  campoBusca.value = "";
  saindo();
  desenhar();
  const topo = $("#aventuras-rank");
  if (!topo.hidden && topo.getBoundingClientRect().top > window.innerHeight * 0.6) topo.scrollIntoView({ block: "start", behavior: "smooth" });
}));

function avisar(texto) { $("#aventuras-aviso").textContent = texto || ""; }

// ------------------------------------------------------------------ ações
function irAMesa(id) {
  return rpgGrupo.abrir(id).then(saindo).catch((erro) => say(erro.message));
}

// O que o botão de uma partida faz. Convite: escolher o herói e aceitar é no detalhe (a linha vem de grupo.js).
function acaoDaPartida(p) {
  if (p.mesa) {
    const m = p.mesa;
    if (conviteDeOutro(m)) return null;
    return { texto: !p.aberta ? "Rever" : m.solo ? "Continuar" : m.estado === "lobby" ? "Ir para a sala" : p.urgente ? "Sua ação" : "Entrar na mesa", aoClicar: () => irAMesa(m.id) };
  }
  const s = p.solo;
  if (!p.aberta) return { texto: "Rever", aoClicar: () => Promise.resolve(abrirSaga(s.id)).then(saindo) };
  return { texto: "Continuar", aoClicar: () => Promise.resolve(abrirSaga(s.id, { retomando: true })).then(saindo) };
}

// Abandonar: a faxina da lista. Só a partida aberta, e nunca um convite (esse se recusa na linha dele).
function podeAbandonar(p) {
  return Boolean(p && p.aberta && !(p.mesa && p.mesa.meuEstado === "convidado" && !p.mesa.anfitriao));
}
async function abandonar(p) {
  if (p.mesa) { await rpgGrupo.abandonar(p.mesa); return; }
  const ok = await rpgConfirmar({
    titulo: "Abandonar a partida solo?", // cartão 194: não se confunde com o "Fechar a sala?" da mesa da mesma aventura
    texto: "O progresso de " + (p.solo.personagemNome || "seu herói") + " em " + p.titulo + " é descartado e a aventura volta para Para jogar. Não custa nada e não conta contra o herói.",
    confirmar: "Abandonar",
    cancelar: "Voltar",
  });
  if (!ok) return;
  await descartarSaga(p.solo.id);
  say("Aventura abandonada. Ela está de novo em Para jogar.");
}

function seloDaPartida(p) {
  if (p.solo) return p.solo.vazia ? "Sem turnos" : ROTULO_PARTIDA[p.solo.objetivoStatus || "ativa"] || "Em andamento";
  const m = p.mesa;
  if (conviteDeOutro(m)) return "Convite de " + m.anfitriaoNome;
  if (m.estado === "lobby") return "Na sala de espera";
  // A anfitriã saiu no meio e a mesa passou para você: o aviso fica aqui até você abrir a mesa (Bambu, cartão 11).
  if (m.anfitriaoPassou) return "Agora você é o anfitrião";
  if (m.estado === "encerrado") return m.resultado === "vitoria" ? "Concluída" : m.resultado === "derrota" ? "Derrota" : "Encerrada";
  return m.pausada ? "Pausada" : m.suaVez ? "Sua vez" : "Em andamento";
}

// Começar a narração não gasta turno (válvula 2, #612): confere o deck e os turnos do dia e pergunta antes. Um clique basta: o botão
// mostra que está preparando e não aceita o segundo.
async function iniciar(roteiroId, b, campanhaSolo) {
  if (b.dataset.ocupado === "true" || !(await conferirDeck(cidadePersonagemId))) return;
  if (window.rpgCota.esgotado(cotaTurnosHoje)) {
    await rpgConfirmar({ titulo: "Turnos de hoje acabaram", texto: window.rpgCota.textoEsgotado(cotaTurnosHoje), confirmar: "Entendi", soAviso: true });
    return;
  }
  const heroi = cidadePersonagemId;
  const aviso = await conferirRotina(roteiroId, heroi);
  if (aviso === null) return;
  const ok = await rpgConfirmar({
    titulo: "Começar agora?",
    texto: campanhaSolo ? "Você vai jogar sozinho com o herói selecionado." : (aviso ? aviso + " " : "") + "A abertura não gasta turno com narrador: os turnos contam a partir da sua primeira ação." + restamTurnosHoje(),
    confirmar: "Começar a aventura",
    cancelar: "Agora não",
  });
  if (!ok) return;
  if (heroi !== cidadePersonagemId) return;
  const rotulo = b.textContent;
  b.dataset.ocupado = "true";
  b.setAttribute("aria-busy", "true");
  b.textContent = "Preparando a aventura…";
  try {
    if (campanhaSolo) {
      const d = await api("/api/grupos", { method: "POST", body: JSON.stringify({
        historiaId: roteiroId, personagemId: cidadePersonagemId, solo: true,
      }) });
      await irAMesa(d.id);
      return;
    }
    await criarMissao(cidadePersonagemId, roteiroId);
    saindo();
  } catch (erro) {
    erroDaMesa(erro.message);
  } finally {
    b.dataset.ocupado = "false";
    b.removeAttribute("aria-busy");
    b.textContent = rotulo;
  }
}

// ------------------------------------------------------------------ cartão
function ganhosDoHistorico(ganhos) {
  const linhas = [];
  for (const [chave, nome] of [["xp", "XP"], ["runas", "Runas"], ["diamantes", "Diamantes"]]) {
    const valor = ganhos?.[chave];
    if (Number.isInteger(valor)) linhas.push(nome + " " + (valor >= 0 ? "+" : "") + valor.toLocaleString("pt-BR"));
  }
  return linhas;
}

function cartao(item, vista) {
  const p = item.partidas[0] || null;
  const partida = item.status === "andamento" || vista === "historico" ? p : null; // o cartão fala da partida ou do conteúdo
  let antes = item.antes, numeros, linhas, rotulo;
  if (partida) {
    rotulo = seloDaPartida(partida);
    if (partida.solo) {
      const marcos = Object.values(partida.solo.marcos || {});
      antes = [partida.solo.personagemNome || "Personagem", dia(partida.quando)].filter(Boolean).join(" · ");
      numeros = [etapasFeitas(marcos.filter(Boolean).length),
        partida.solo.vida != null && partida.solo.vidaMax ? "Vida " + partida.solo.vida + "/" + partida.solo.vidaMax : ""];
      if (vista === "historico") numeros.push(...ganhosDoHistorico(partida.solo.ganhos));
    } else {
      const m = partida.mesa;
      // Cartão 379 (R22): o mesmo formato da partida solo, "herói · data"; os outros da mesa viram "e mais N"
      // (antes: "Taro, um herói", com o genérico de quem ainda não sentou).
      const nomes = m.jogadores.map((j) => j.nome).filter(Boolean);
      const outros = m.jogadores.length - 1;
      antes = [(nomes[0] || "Seu herói") + (outros > 0 ? " e mais " + outros : ""), dia(partida.quando)].filter(Boolean).join(" · ");
      numeros = [m.ato && m.ato.total > 1 ? etapasFeitas(m.ato.numero - 1) : "", m.rodada ? "Rodada " + m.rodada : ""];
    }
    linhas = [partida.titulo !== item.titulo ? partida.titulo : "", item.partidas.length > 1 ? "Mais " + plural(item.partidas.length - 1, "partida", "partidas") + " nos detalhes." : ""];
  } else {
    const feitas = item.etapas.filter((e) => e.estado === "feita").length;
    const soItens = item.status === "concluida";
    const recompensa = textoRecompensa(item.recompensa, soItens);
    numeros = [item.nivel ? "Nível " + item.nivel : "", soItens && item.etapas.length ? "Etapas " + item.etapas.length + "/" + item.etapas.length : etapasFeitas(feitas)];
    linhas = [item.sugerida ? "Comece por aqui." : "", item.aviso,
      [recompensa ? (soItens ? "Você ganhou: " : "Recompensa: ") + recompensa : "", (item.recompensa || {}).epicoTexto].filter(Boolean).join(" · ")];
  }
  const acao = partida && acaoDaPartida(partida);
  const ver = item.status === "bloqueada" ? null : () => abrirDetalhe(item.id);
  const carta = rpgCarrossel.carta({
    titulo: item.titulo, antes, banner: item.banner, status: item.status, rotuloStatus: rotulo,
    eventoNoAr: item.eventoNoAr, rank: item.rank, selo: item.sigla || null, rankMinimo: item.rankMinimo, tipo: item.tipoDaTrava, faltam: item.faltam, desbloquear: null, // sem banner da Prova (emenda de 20/12 19:04): o cadeado e a sequência do portão mostram o caminho
    numeros, linhas, acao: acao && { texto: acao.texto, aoClicar: () => Promise.resolve(acao.aoClicar()).catch((erro) => say(erro.message)) },
    detalhes: ver, detalhesId: "aventura-janela",
    abandonar: partida && podeAbandonar(partida) ? () => abandonar(partida).catch((erro) => say(erro.message)) : null,
  });
  if (vista === "historico" && partida?.solo?.ganhos) carta.classList.add("historico-ganhos");
  if (ver) carta.querySelector(".carta-capa").addEventListener("click", ver);
  const detalhes = carta.querySelector(".carta-detalhes");
  detalhes?.removeAttribute("aria-expanded"); // abre uma janela, não expande nada no lugar
  detalhes?.setAttribute("aria-haspopup", "dialog");
  const li = no("li");
  li.dataset.conteudo = item.id;
  li.append(carta);
  return li;
}

// ------------------------------------------------------------------ detalhe: objetivo, mapa, objetivos e, no rodapé, a ação
// Os mapas das noites de uma campanha, uma vez por campanha (dois pedidos ao mesmo tempo viram um).
const buscandoMapas = {};
const chaveMapas = (id) => JSON.stringify([cidadePersonagemId, id]);
function buscarMapas(id) {
  const chave = chaveMapas(id);
  const ficha = cidadePersonagemId ? "?personagemId=" + encodeURIComponent(cidadePersonagemId) : "";
  buscandoMapas[chave] = buscandoMapas[chave] || api("/api/aventuras/" + encodeURIComponent(id) + "/mapas" + ficha)
    .then((d) => { mapasDaCampanha[chave] = d.mapas; return d.mapas; })
    .finally(() => { delete buscandoMapas[chave]; });
  return buscandoMapas[chave];
}

function blocoDosMapas(item) {
  const caixa = no("div", "aventura-mapas");
  const reduzir = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const montar = (mapas) => caixa.replaceChildren(...mapas.map((mapa, i) => {
    const bloco = no("div", "aventura-mapa");
    const alvo = no("div", "prep-mapa");
    alvo.setAttribute("aria-label", "Prévia do mapa" + (mapas.length > 1 ? " " + (i + 1) : ""));
    alvo.setAttribute("role", "group");
    rpgMapa.montar({ alvo, dados: mapa, somenteLeitura: true, reduzirMovimento: true });
    const abrirMapa = () => rpgMapa.abrir({ dados: mapa, reduzirMovimento: reduzir,
      onAcao: item.mapaJoga ? (acao) => { rpgMapa.fechar(); if (acao.id === item.iniciar) $("#prep-iniciar")?.click(); } : undefined });
    // A miniatura não tem pontos para tocar um a um: tocar nela abre o mapa inteiro (cartão 194).
    alvo.addEventListener("click", abrirMapa);
    bloco.append(alvo, botao("botao-contorno mp-abrir", mapas.length > 1 ? "Abrir mapa " + (i + 1) : "Abrir mapa", abrirMapa));
    return bloco;
  }));
  if (item.mapas) montar(item.mapas);
  else {
    // Só quando o mapa demorou mais que a espera da abertura (abrirDetalhe): ele entra assim que chegar.
    caixa.append(no("p", "muted", "Abrindo o mapa…"));
    buscarMapas(item.id).then(montar).catch(() => caixa.remove());
  }
  return caixa;
}

function blocoDosObjetivos(item) {
  const caixa = no("section", "aventura-objetivos");
  const lista = no("ol", "aventura-etapas");
  lista.setAttribute("aria-label", "Objetivos");
  const tudoFeito = item.status === "concluida" && item.feita == null; // a de atos diz ato por ato
  item.etapas.forEach((e, i) => {
    const li = no("li");
    const feita = tudoFeito || e.estado === "feita";
    // Concluída, o passo que a prévia guarda (o chefe, a decisão final) diz só que foi cumprido (cartão 279).
    const guardada = feita && e.titulo === "Por descobrir.";
    li.dataset.estado = feita ? "feita" : e.estado;
    li.append(no("span", "etapa-numero", feita ? "✓" : String(i + 1)), no("strong", "", guardada ? "Etapa cumprida" : e.titulo));
    if (feita && !guardada) li.append(no("span", "visually-hidden", " (cumprido)"));
    if (e.resumo && !feita) li.append(no("p", "", e.resumo));
    lista.append(li);
  });
  caixa.append(no("h3", "", "Objetivos"), lista);
  return caixa;
}

// A recompensa como os prêmios da aventura (cartão 194): "Recompensa" (ou "Você ganhou") e cada prêmio por si.
function blocoDaRecompensa(item) {
  const r = item.recompensa || {};
  const soItens = item.status === "concluida";
  const premios = [];
  const numero = (valor, unidade) => { const li = no("li"); li.append(no("strong", "", String(valor)), document.createTextNode(" " + unidade)); return li; };
  if (!soItens && r.xp) premios.push(numero(r.xp, "XP"));
  if (!soItens && r.runas) premios.push(numero(r.runas, Number(r.runas) === 1 ? "Runa" : "Runas"));
  (r.itens || []).filter(Boolean).forEach((t) => premios.push(no("li", "", t)));
  if (!premios.length && !r.epicoTexto && !r.motivo) return null;
  const caixa = no("section", "aventura-recompensa");
  caixa.append(no("h3", "", soItens ? "Itens da aventura" : "Recompensa estimada"));
  if (!soItens && r.motivo) caixa.append(no("p", "muted", r.motivo));
  if (!soItens && (r.xp || r.runas)) caixa.append(no("p", "muted", "O valor final depende das etapas, dos turnos e dos limites do dia."));
  if (premios.length) { const ul = no("ul", "aventura-premios"); ul.append(...premios); caixa.append(ul); }
  if (!soItens && r.epicoTexto) caixa.append(no("p", "muted", r.epicoTexto));
  return caixa;
}

// Com mais de uma partida (ou um convite), cada uma tem a sua linha com as ações dela: o rodapé não repete nenhuma.
const listaDePartidas = (item) => item.partidas.length > 1 || Boolean(item.partidas[0] && item.partidas[0].mesa && conviteDeOutro(item.partidas[0].mesa));
// O botão de sair diz o que acontece: a sala fecha, você sai da sala ou da mesa; a partida solo se abandona.
const rotuloSair = (p) => (p.mesa ? rpgGrupo.rotuloSair(p.mesa) : "Abandonar");

function blocoDaAcao(item, vista) {
  const acoes = no("div", "prep-acao");
  const p = item.status === "andamento" || vista === "historico" ? item.partidas[0] : null;
  const daPartida = p && !listaDePartidas(item) && acaoDaPartida(p);
  const comHeroi = Boolean(cidadePersonagemId);
  // Cartão 351: a visão Todas saiu; refazer o que já terminou fica no Histórico ("Jogar de novo", com o Rever ao lado).
  const refazer = vista === "historico" && item.catalogo && item.refaz && item.liberada && comHeroi;
  let principal = null;
  if (daPartida && !refazer) {
    principal = botao("botao-selo", daPartida.texto, daPartida.aoClicar);
  } else if ((!p || refazer) && item.status !== "bloqueada" && item.iniciar && comHeroi && (item.status !== "concluida" || item.refaz)) {
    principal = botao("botao-selo", item.status === "concluida" ? "Jogar de novo" : "Jogar solo", () => iniciar(item.iniciar, principal, item.campanhaSolo));
    principal.dataset.gastaTurno = "";
    travarSemTurnos(principal);
  }
  if (principal) { principal.id = "prep-iniciar"; acoes.append(principal); }
  if (refazer && daPartida) acoes.append(botao(principal ? "botao-contorno" : "botao-selo", daPartida.texto, daPartida.aoClicar));
  if (vista === "jogar" && item.mesa && item.liberada && comHeroi && !(p && p.mesa) && (item.status !== "concluida" || item.refaz)) {
    const mesa = botao(principal ? "botao-contorno" : "botao-selo", "Abrir mesa", () => abrirMesa(item.mesa, item.tituloMesa || item.titulo));
    mesa.id = "prep-mesa";
    acoes.append(mesa);
  }
  // Abandonar a partida do botão de cima, ao lado dele. Com várias partidas, cada linha tem o seu.
  if (p && item.partidas.length === 1 && podeAbandonar(p)) {
    const sair = botao("botao-contorno", rotuloSair(p), () => abandonar(p));
    sair.id = "prep-abandonar";
    sair.setAttribute("aria-label", rotuloSair(p) + ": " + p.titulo);
    acoes.append(sair);
  }
  return acoes.childElementCount ? acoes : null;
}

// Uma linha por partida: só quando o botão de cima não dá conta (mais de uma, ou convite). A linha se chama pelo que ela é
// (mesa em grupo ou partida solo) quando o nome seria o mesmo do topo da janela (cartão 194).
function linhaDaPartida(p, titulo) {
  const nome = p.titulo !== titulo ? p.titulo : p.mesa && !p.mesa.solo ? "Mesa em grupo" : "Partida solo";
  const sair = podeAbandonar(p) ? botao("botao-contorno", rotuloSair(p), () => abandonar(p)) : null;
  if (sair) sair.setAttribute("aria-label", rotuloSair(p) + ": " + nome);
  if (p.mesa) {
    const linha = rpgGrupo.linha(p.mesa);
    linha.querySelector(".mesa-linha-info > strong").textContent = nome;
    if (sair) linha.querySelector(".mesa-linha-acoes").append(sair);
    return linha;
  }
  // A partida solo na mesma forma da linha da mesa: o nome, o estado e o herói (sem data nem rótulo de sistema).
  const li = no("li", "mesa-linha");
  const info = no("div", "mesa-linha-info");
  info.append(no("strong", "", nome), no("p", "muted", p.solo.vazia ? "Ainda não começou" : seloDaPartida(p)),
    no("p", "grupo-jogadores", p.solo.personagemNome || "Seu herói"));
  const acoes = no("div", "mesa-linha-acoes");
  const acao = acaoDaPartida(p);
  const b = botao("botao-selo", acao.texto, acao.aoClicar);
  b.setAttribute("aria-label", acao.texto + ": " + nome);
  acoes.append(b);
  if (sair) acoes.append(sair);
  li.append(info, acoes);
  return li;
}

// O que a campanha de atos já contou: vínculos, reputação, revelações e decisões.
function blocoDoQueSeSabe(saga) {
  const vinculos = [...(saga.relacoes || []).map((r) => r.nome + " · " + r.relacao), ...(saga.reputacao || []).map((r) => r.grupo + " · " + r.estado)];
  const sabido = [...(saga.revelacoes || []), ...(saga.eventosGlobais || [])];
  const nos = [];
  if (vinculos.length) { const d = no("div", "saga-vinculos"); d.append(...vinculos.map((t) => no("p", "saga-vinculo", t))); nos.push(d); }
  if (sabido.length) {
    // Aberto de uma vez, como o resto da janela: nada de "clique para ver".
    const d = no("section", "saga-sabido"), ul = no("ul");
    ul.append(...[...sabido, ...(saga.decisoes || [])].map((t) => no("li", "", t)));
    d.append(no("h3", "", "O que se sabe até agora"), ul);
    nos.push(d);
  }
  return nos;
}

// O que o cartão diz da trava (o rank em que libera e o que falta) e da recompensa, repetido na janela.
function blocoDaTrava(item) {
  const caixa = no("div", "aventura-trava");
  const titulo = no("strong");
  const motivo = rpgCarrossel.motivoDaTrava(item.rank, item.rankMinimo, item.tipoDaTrava, item.faltam);
  titulo.append(rpgCarrossel.cadeado(), document.createTextNode(motivo.titulo));
  caixa.append(titulo);
  if (motivo.faltam.length) { const ul = no("ul"); ul.append(...motivo.faltam.map((f) => no("li", "", f))); caixa.append(ul); }
  return caixa;
}

// O corpo da janela: capa, objetivo, trava, mapa, objetivos, recompensa, as partidas e o que se sabe. A ação vai à parte, no
// rodapé preso.
function detalhe(item, vista) {
  const nos = [];
  const capa = no("div", "carta-capa");
  if (window.rpgBanner && item.banner) capa.append(window.rpgBanner.desenhar(item.banner, { titulo: item.titulo }));
  if (item.eventoNoAr) rpgCarrossel.avisoEvento(capa);
  if (capa.childElementCount) nos.push(capa);
  // Cartão 72: o custo estimado contra o que resta hoje, escrito na hora de abrir (o saldo é o do momento).
  const fatos = [...item.fatos, window.rpgCota.textoCustoMissao(item.custo, cotaTurnosHoje)].filter(Boolean);
  nos.push(no("p", "aventura-objetivo", item.texto || "Esta aventura saiu do quadro. O que você jogou continua aqui."));
  if (fatos.length) nos.push(no("p", "muted", fatos.map((f) => f.replace(/\.$/, "")).join(". ") + "."));
  if (item.aviso) nos.push(no("p", "muted", item.aviso));
  if (item.status === "bloqueada") nos.push(blocoDaTrava(item));
  if (!item.mapas || item.mapas.length) nos.push(blocoDosMapas(item));
  if (item.etapas.length) nos.push(blocoDosObjetivos(item));
  const premios = vista === "historico" ? null : blocoDaRecompensa(item);
  if (premios) nos.push(premios);
  const acao = blocoDaAcao(item, vista);
  const rodape = [];
  // Modo único (20/12): só quando o botão começa uma partida nova (Iniciar ou Jogar de novo), o aviso da queda vai
  // no rodapé, logo antes dele; continuar ou bloqueada não repete o aviso.
  if (acao && acao.querySelector("#prep-iniciar[data-gasta-turno]")) {
    const queda = no("p", "muted", QUEDA);
    queda.id = "prep-queda";
    rodape.push(queda);
  }
  if (acao) rodape.push(acao);
  if (listaDePartidas(item)) {
    const secao = no("section", "aventura-partidas");
    const ul = no("ul", "mesas-lista");
    ul.setAttribute("aria-label", "Partidas desta aventura");
    ul.append(...item.partidas.map((p) => linhaDaPartida(p, item.titulo)));
    secao.append(no("h3", "", item.partidas.length > 1 ? "Suas partidas" : "Seu convite"), ul);
    nos.push(secao);
  }
  if (item.saga) nos.push(...blocoDoQueSeSabe(item.saga));
  return { corpo: nos, acao: rodape };
}

// ------------------------------------------------------------------ a janela do detalhe
// Um <dialog> só, aberto com showModal(): fica na camada de cima, o fundo fica inerte, o Esc fecha e o foco-modal.js prende o
// Tab dentro dela. Mora no fim de #tela-aventuras para o estilo "#lobby …" (mapa, linhas de mesa, #prep-iniciar) valer.
let janela = null;
let janelaFoto = ""; // o item que a janela mostra: ela só remonta quando ele muda
function montarJanela() {
  const dialogo = no("dialog", "gravura perfil aventura-janela");
  dialogo.id = "aventura-janela";
  dialogo.setAttribute("aria-labelledby", "aventura-janela-titulo");
  dialogo.setAttribute("aria-modal", "true");
  const topo = no("header", "aventura-janela-topo");
  const nome = no("div");
  const rank = no("small");
  const titulo = no("h2");
  titulo.id = "aventura-janela-titulo";
  nome.append(rank, titulo);
  const fechar = botao("fechar-dialogo fechar-x", "×", () => fecharDetalhe());
  fechar.setAttribute("aria-label", "Fechar os detalhes e voltar à lista");
  topo.append(nome, fechar);
  const corpo = no("div", "aventura-janela-corpo");
  const rodape = no("footer", "aventura-janela-rodape");
  dialogo.append(topo, corpo, rodape);
  // Toque no fundo escuro (fora da janela) fecha. O clique dentro dela tem outro alvo ou cai dentro do retângulo.
  dialogo.addEventListener("click", (evento) => {
    if (evento.target !== dialogo) return;
    const r = dialogo.getBoundingClientRect();
    if (evento.clientX < r.left || evento.clientX > r.right || evento.clientY < r.top || evento.clientY > r.bottom) fecharDetalhe();
  });
  dialogo.addEventListener("cancel", (evento) => { evento.preventDefault(); fecharDetalhe(); }); // Esc
  // O "close" chega numa tarefa depois do close(): se a janela já reabriu com outro conteúdo nesse meio (fechar e abrir na
  // mesma tarefa), ele é do fechamento anterior e não fecha a nova (cartão 337). Só conta com a janela de fato fechada.
  dialogo.addEventListener("close", () => { if (aberto && !dialogo.open) fecharDetalhe(); });
  $("#tela-aventuras").append(dialogo);
  // Um modal aberto numa tela escondida deixaria o resto do app inerte: se Aventuras sai de cena, a janela fecha.
  const vigia = new MutationObserver(() => { if (dialogo.open && !dialogo.checkVisibility()) fecharDetalhe({ semFoco: true }); });
  ["#lobby", "#tela-aventuras"].forEach((s) => vigia.observe($(s), { attributes: true, attributeFilter: ["hidden"] }));
  janela = { dialogo, rank, titulo, corpo, rodape };
  return janela;
}

// Põe o item na janela. Na remontagem (o item mudou com ela aberta), a rolagem do corpo e o foco ficam onde estavam.
function preencherJanela(item, vista) {
  const j = janela || montarJanela();
  const rolagem = j.corpo.scrollTop;
  const focado = j.dialogo.contains(document.activeElement) && document.activeElement.id;
  j.dialogo.querySelectorAll(".prep-mapa").forEach((m) => rpgMapa.destruir(m));
  const d = detalhe(item, vista);
  j.rank.textContent = item.sigla ? item.sigla + " · Especial" : "Rank " + item.rank;
  if (item.sigla) j.rank.dataset.selo = item.sigla; else delete j.rank.dataset.selo; // "ES · Especial" na cor de evento
  j.titulo.textContent = item.titulo;
  j.dialogo.dataset.conteudo = item.id;
  j.dialogo.dataset.status = item.status;
  j.corpo.replaceChildren(...d.corpo);
  j.rodape.replaceChildren(...d.acao);
  j.rodape.hidden = !d.acao.length;
  j.corpo.scrollTop = rolagem;
  if (focado && document.getElementById(focado)) document.getElementById(focado).focus({ preventScroll: true });
  janelaFoto = JSON.stringify([vista, item, window.rpgCota.esgotado(cotaTurnosHoje)]);
}

const itemDaVista = (id) => daVista(vistaAtual(), conteudos()).find((x) => x.id === id && x.status !== "bloqueada") || null;

// Abre a janela de um conteúdo da visão atual. Não toca na lista: nem redesenho, nem rolagem, nem pedido ao servidor (fora
// o mapa de uma campanha, na primeira vez que ela abre).
let voltarDoHistorico = null;
let voltaPendente = null; // o history.back() de um fechamento, até o popstate dele chegar
let abrindo = 0; // o último pedido de abertura: um toque em outro cartão durante a espera do mapa vence
const ESPERA_DO_MAPA = 2500; // ms: depois disso a janela abre e o mapa entra quando chegar
async function abrirDetalhe(id) {
  let item = itemDaVista(id);
  if (!item) return;
  // A janela nasce completa (adendo do Erick): o mapa de uma campanha baixa na primeira vez e a janela espera por ele, em
  // vez de abrir com "Abrindo o mapa…" e crescer depois.
  if (item.mapas == null && !(janela && janela.dialogo.open)) {
    const pedido = ++abrindo;
    await Promise.race([buscarMapas(id).catch(() => null), new Promise((pronto) => setTimeout(pronto, ESPERA_DO_MAPA))]);
    if (pedido !== abrindo) return;
    item = itemDaVista(id);
    if (!item) return;
  } else abrindo++;
  aberto = id;
  preencherJanela(item, vistaAtual());
  if (!janela.dialogo.open) {
    janela.dialogo.showModal();
    // Voltar do celular fecha a janela em vez de sair da tela: um passo no histórico enquanto ela está aberta.
    const empilhar = () => {
      if (!aberto || !janela.dialogo.open || voltarDoHistorico) return; // fechou antes, ou o passo já está lá
      history.pushState({ rpgAventura: aberto }, "");
      // O mapa em tela cheia, aberto da janela, tem o passo dele por cima: voltar dele fecha só o mapa.
      voltarDoHistorico = () => { if (!(history.state && history.state.rpgAventura)) fecharDetalhe({ peloVoltar: true }); };
      window.addEventListener("popstate", voltarDoHistorico);
    };
    // O history.back() do fechamento anterior ainda não chegou (cartão 337): o navegador já escolheu voltar à página, e
    // empilhar agora deixaria o popstate dele fechar esta janela. Empilha quando ele chegar (o desenho do mapa.js, #674).
    if (window.history && history.pushState) { if (voltaPendente) voltaPendente.then(empilhar); else empilhar(); }
  }
  // Depois do showModal: com a janela fechada o corpo não é desenhado e o zero não pega; ela reabriria rolada onde a
  // anterior ficou, com a capa e o objetivo escondidos em cima.
  janela.corpo.scrollTop = 0;
  janela.dialogo.querySelector(".fechar-x").focus({ preventScroll: true });
}

// Fecha e devolve o foco ao "Detalhes" do cartão que abriu, sem rolar a lista.
function fecharDetalhe(como = {}) {
  const id = aberto;
  aberto = null;
  janelaFoto = "";
  if (voltarDoHistorico) {
    window.removeEventListener("popstate", voltarDoHistorico);
    voltarDoHistorico = null;
    if (!como.peloVoltar && history.state && history.state.rpgAventura) {
      // Teto de 3 s caso o popstate nunca venha: uma abertura nunca fica presa esperando por ele.
      const volta = new Promise((pronto) => { window.addEventListener("popstate", pronto, { once: true }); setTimeout(pronto, 3000); })
        .then(() => { if (voltaPendente === volta) voltaPendente = null; });
      voltaPendente = volta;
      history.back();
    }
  }
  if (!janela) return;
  if (janela.dialogo.open) janela.dialogo.close();
  janela.dialogo.querySelectorAll(".prep-mapa").forEach((m) => rpgMapa.destruir(m));
  if (como.semFoco || id == null) return;
  const li = [...document.querySelectorAll("#aventuras-lista > li")].find((x) => x.dataset.conteudo === id);
  // O cartão saiu da lista (Abandonar em Em andamento): o foco vai ao rank escolhido.
  const volta = (li && li.querySelector(".carta-detalhes")) || $("#aventuras-ranks > [aria-pressed=true]");
  if (volta) volta.focus({ preventScroll: true });
}

// Depois de um desenho da lista: a janela aberta acompanha o item (uma mesa que mudou, o fim de um Abandonar) e fecha se
// ele saiu da visão.
function acompanharJanela() {
  if (!aberto || !janela || !janela.dialogo.open) return;
  const item = itemDaVista(aberto);
  if (!item) { fecharDetalhe(); return; }
  if (JSON.stringify([vistaAtual(), item, window.rpgCota.esgotado(cotaTurnosHoje)]) !== janelaFoto) preencherJanela(item, vistaAtual());
}

// Quem sai da tela pela janela (Continuar, Iniciar, entrar na mesa) fecha a janela antes.
function saindo() { abrindo++; if (aberto) fecharDetalhe({ semFoco: true }); } // abrindo++: uma abertura à espera do mapa desiste

// ------------------------------------------------------------------ a tela
const campoBusca = no("input");
campoBusca.type = "search";
campoBusca.placeholder = "Buscar pelo nome";
campoBusca.setAttribute("aria-label", "Buscar aventura pelo nome no rank aberto");
campoBusca.autocomplete = "off";
campoBusca.enterKeyHint = "search";
let espera = null;
campoBusca.addEventListener("input", () => { clearTimeout(espera); espera = setTimeout(() => { saindo(); desenhar(); }, 200); });
campoBusca.addEventListener("keydown", (evento) => { if (evento.key === "Enter") { evento.preventDefault(); campoBusca.blur(); } });
$("#aventuras-achar").append(campoBusca);

function achados(itens, texto) {
  const palavras = semAcento(texto).split(/\s+/).filter(Boolean);
  if (!palavras.length) return null;
  return itens.filter((x) => {
    if (x.status === "bloqueada") return false;
    const eventos = (window.rpgEventosNoAr || []).filter((e) =>
      e.missaoId === x.id || (e.missoes || []).some((m) => m.id === x.id));
    const nome = semAcento([x.titulo, ...eventos.map((e) => e.titulo)].join(" "));
    return palavras.every((p) => nome.includes(p));
  });
}

// Abertura limpa: enquanto falta uma resposta do servidor para o herói escolhido, a tela diz que está abrindo e não mostra
// cartão nem contagem. Desenhar com o que já tinha chegado fazia a lista trocar na frente do jogador a cada resposta.
const chaveDoHeroi = () => {
  const ficha = heroiAtual();
  return JSON.stringify([ficha ? ficha.id : "", ficha ? ficha.guilda || (ficha.ficha && ficha.ficha.guilda) || null : null]);
};
const pronto = () => Boolean(aventurasCargas.sagas && aventurasCargas.mesas) && painelDe === chaveDoHeroi()
  && ["missoes", "campanhas", "progresso"].every((c) => aventurasCargas[c] === (cidadePersonagemId || ""));
let aoFicarPronto = [];
const esperarPronto = () => new Promise((seguir) => { if (pronto()) seguir(); else aoFicarPronto.push(seguir); });

function desenharEspera() {
  if (desenhado === "espera") return;
  desenhado = "espera";
  $("#aventuras-painel").setAttribute("aria-busy", "true");
  $("#aventuras-andamento-conta").textContent = "";
  $("#aventuras-ranks").hidden = vistaAtual() !== "jogar";
  document.querySelectorAll("#aventuras-ranks > button").forEach((b) => {
    b.removeAttribute("data-bloqueado");
    b.removeAttribute("aria-disabled");
    b.setAttribute("aria-pressed", "false");
    b.querySelector(".rank-conta").replaceChildren("…");
  });
  ["#jogar-vazio", "#aventuras-achar", "#aventuras-rank", "#aventuras-vazio", "#historico-vazio", "#aventuras-mesas", "#aventuras-salas"]
    .forEach((s) => { $(s).hidden = true; });
  avisar("Abrindo as aventuras…");
}

// Cartão 379 (R17): as aventuras trancadas pelo MESMO motivo viram um bloco só ("Mais 8 aventuras do rank E abrem quando
// você concluir a primeira missão"), no lugar de 8 cartas iguais de névoa. A trancada sozinha no motivo segue como carta.
// O título fica sob a névoa como na carta (cartão 131: nada de spoiler). O motivo vem do mesmo cálculo da carta: com o
// cartão 365, o rpgCarrossel.motivoDaTrava; antes dele, o textoDaTrava e o "faltam" do servidor.
const juntarLista = (xs) => (xs.length > 1 ? xs.slice(0, -1).join(", ") + " e " + xs[xs.length - 1] : xs[0] || "");
function motivoDaTrava(x) {
  const c = window.rpgCarrossel;
  return c.motivoDaTrava ? c.motivoDaTrava(x.rank, x.rankMinimo, x.tipoDaTrava, x.faltam)
    : { titulo: c.textoDaTrava(x.rank, x.rankMinimo, x.tipoDaTrava), faltam: x.faltam || [] };
}
function blocoDeTrancadas(grupo, comAbertas) {
  const x = grupo[0];
  const motivo = motivoDaTrava(x);
  const li = no("li", "aventuras-trancadas");
  li.dataset.trancadas = String(grupo.length);
  li.dataset.rank = x.rank;
  li.dataset.conteudos = grupo.map((g) => g.id).join(" "); // quais aventuras o bloco guarda (os checadores contam por aqui)
  const topo = no("p", "aventuras-trancadas-titulo");
  topo.append(rpgCarrossel.cadeado(), document.createTextNode((comAbertas ? "Mais " : "") + plural(grupo.length, "aventura", "aventuras") + " do rank " + x.rank));
  const faltam = (x.faltam || []).filter(Boolean);
  li.append(topo, no("p", "aventuras-trancadas-motivo", faltam.length ? "Abrem quando você " + juntarLista(faltam) + "." : motivo.titulo + "."));
  return li;
}
function juntarTrancadas(lista, cartaDe) {
  const grupos = new Map();
  lista.filter((x) => x.status === "bloqueada").forEach((x) => {
    const chave = JSON.stringify([x.rank, x.rankMinimo, x.faltam || [], motivoDaTrava(x).titulo]);
    grupos.set(chave, [...(grupos.get(chave) || []), x]);
  });
  const juntas = new Set([...grupos.values()].filter((g) => g.length > 1).flat());
  const comAbertas = lista.some((x) => x.status !== "bloqueada");
  const nos = lista.filter((x) => !juntas.has(x)).map(cartaDe);
  grupos.forEach((g) => { if (g.length > 1) nos.push(blocoDeTrancadas(g, comAbertas)); });
  return nos;
}

// O cartão que não mudou é o mesmo elemento no desenho seguinte: a arte dele não recarrega nem pisca.
let cartoes = new Map();
function cartaoGuardado(item, vista, novos) {
  const foto = JSON.stringify([vista, item]);
  const antes = cartoes.get(item.id);
  const vale = antes && antes.foto === foto ? antes : { foto, li: cartao(item, vista) };
  novos.set(item.id, vale);
  return vale.li;
}

// Anime.js PR 1 (cartão 135): as cartas entram em cascata quando um rank abre pela primeira vez e a cada troca de
// rank (static/animar.js). Reentrar na aba, buscar ou recarregar os dados no mesmo rank não repete. A cascata parte
// do CSS normal e volta a ele: sem o Anime.js, ou com movimento reduzido, as cartas só aparecem.
let cascataFeita = ""; // vista e rank da última cascata
function cascataDoRank(vista, rank, nos, secao) {
  const chave = vista + "|" + rank;
  if (!rank || !nos.length || chave === cascataFeita || !secao.getClientRects().length) return;
  cascataFeita = chave;
  if (window.rpgAnimar) window.rpgAnimar.cascata(nos);
}

function desenhar() {
  if (!pronto()) { desenharEspera(); return; }
  const vista = vistaAtual();
  const semHeroi = !cidadePersonagemId || !(fichasAtuais || []).some((f) => !f.adormecido);
  if (vista === "salas") { desenharSalas(); return; }
  $("#aventuras-salas").hidden = true;
  const doCatalogo = vista === "jogar";
  const todos = conteudos();
  const naVista = daVista(vista, todos);
  const itens = semHeroi && doCatalogo ? [] : naVista;
  const livres = itens.filter((x) => !trancaDoRank(x.rank, vista));
  // Cartão 379 (R18): a grade E–S é só de "Para jogar". Em andamento e Histórico mostram a lista direta, com o selo de
  // rank em cada cartão (a grade repetia seis contas, cinco delas "0").
  const grade = doCatalogo;
  const rank = grade ? rankEscolhido(vista, itens) : null;
  // A busca só existe dentro de um rank aberto (decisão do Erick, 21/12 22:15): na vista dos cartões de rank
  // não há lista para filtrar, então o campo nem aparece — e, com o rank aberto, filtra só a lista dele.
  if (!rank) campoBusca.value = "";
  const doRank = grade ? livres.filter((x) => x.rank === rank) : itens;
  const busca = achados(doRank, campoBusca.value);
  const lista = busca || doRank;
  const andamento = vista === "andamento" ? itens.length : daVista("andamento", todos).length;

  const foto = JSON.stringify([vista, rank, semHeroi, campoBusca.value, andamento, painel.ranks, window.rpgCota.esgotado(cotaTurnosHoje),
    itens.map((x) => [x.id, x.rank, x.eventoNoAr, x.status, x.faltam, x.aviso, x.recompensa, x.etapas.map((e) => e.estado), x.partidas.map((p) => p.mesa || p.solo)])]);
  if (foto === desenhado) return;
  desenhado = foto;
  $("#aventuras-painel").removeAttribute("aria-busy");

  $("#aventuras-andamento-conta").textContent = andamento || "";
  $("#aventuras-ranks").hidden = !grade;
  if (grade) desenharRanks(vista, itens, rank);
  // Fora da grade não há rank a escolher: a legenda da vista vale para a lista inteira.
  avisar(semHeroi && doCatalogo ? "" : rank || (!grade && itens.length) ? legendaDaContagem(vista, doRank, busca ? busca.length : null)
    : grade && livres.length ? "Escolha um rank para ver as aventuras dele." : "");
  $("#jogar-vazio").hidden = !(semHeroi && doCatalogo);
  $("#aventuras-achar").hidden = !rank || !doRank.length;

  const secao = $("#aventuras-rank");
  secao.hidden = grade ? !rank : !lista.length;
  const titulo = $("#aventuras-rank-titulo");
  // Fora da grade, o título repetiria a aba ("Em andamento 3"): fica só para o leitor de tela.
  titulo.replaceChildren(grade ? "Rank " + rank : TITULO_DA_VISTA[vista], " ",
    no("small", "secao-conta", busca ? lista.length + " de " + doRank.length : String(lista.length)));
  titulo.classList.toggle("visually-hidden", !grade);
  const livro = $("#aventuras-livro");
  livro.hidden = Boolean(busca) || semHeroi || !grade;
  livro.onclick = () => import("/static/achados.js?v=3").then((m) => m.abrir(api, cidadePersonagemId, rank)).catch((erro) => say(erro.message));
  const novos = new Map();
  const nos = juntarTrancadas(lista, (x) => cartaoGuardado(x, vista, novos)); // só cartões: o detalhe mora na janela
  cartoes = novos;
  $("#aventuras-lista").replaceChildren(...nos);
  cascataDoRank(vista, rank || vista, nos, secao);
  const vazia = $("#aventuras-lista-vazia");
  vazia.hidden = lista.length > 0;
  vazia.textContent = busca ? "Nenhuma aventura com esse nome no rank " + rank + "." : VAZIO[vista] + " no rank " + rank + ".";

  const nada = !itens.length && !doCatalogo;
  $("#aventuras-vazio").hidden = !(nada && vista === "andamento");
  const criar = !(fichasAtuais || []).length;
  const ver = $("#aventuras-vazio button");
  ver.dataset.vazioAcao = criar ? "criar" : "aventuras";
  ver.textContent = criar ? "Criar herói" : "Ver aventuras";
  $("#historico-vazio").hidden = !(nada && vista === "historico");
  $("#aventuras-mesas").hidden = true; // a dica da mesa mora em Salas (cartão 379, R22)
  acompanharJanela();
  const esperando = aoFicarPronto;
  aoFicarPronto = [];
  esperando.forEach((seguir) => seguir());
}

document.querySelectorAll("#aventuras-vistas > [role=tab]").forEach((tab) => tab.addEventListener("click", () => {
  saindo();
  campoBusca.value = "";
  desenhar();
  if (tab.id === "aventuras-vista-salas") carregarSalas();
}));

// ------------------------------------------------------------------ Salas (cartão 351)
// As mesas públicas do servidor que esperam gente (o servidor já tira a cheia, a que começou e a privada), no rank da
// aventura delas. Cada linha: a missão, o anfitrião e as vagas; tocar entra direto, sem link e sem pedido.
let salas = null; // null: ainda não chegou
let pedidoSalas = 0;
function carregarSalas(quieta) {
  const pedido = ++pedidoSalas;
  return api("/api/grupos/salas").then((d) => {
    if (pedido !== pedidoSalas) return;
    salas = (d.salas || []).map((s) => ({ ...s, rank: normalizarRank(s.rank), titulo: semTipo(s.titulo) }));
    if (salas.length && !salas.some((s) => s.rank === rankDaVista.salas)) rankDaVista.salas = salas[0].rank;
    desenhar();
  }).catch((erro) => {
    if (quieta || pedido !== pedidoSalas || vistaAtual() !== "salas") return; // a releitura de fundo tenta de novo sozinha
    avisar("Não foi possível atualizar as salas. Toque em Salas para tentar de novo.");
    say(erro.message);
  });
}

// 446: a lista era a foto do toque em Salas, e quem já estava nela quando uma mesa virou pública lia 0. Com a vista
// na tela, ela se relê sozinha: a sala nova aparece e a que encheu, começou ou fechou sai, sem tocar de novo.
const SALAS_A_CADA = 5000;
function vigiarSalas() {
  if (!document.hidden && vistaAtual() === "salas" && $("#aventuras-painel").getClientRects().length) carregarSalas(true);
}
setInterval(vigiarSalas, SALAS_A_CADA);
document.addEventListener("visibilitychange", vigiarSalas);

async function atalhoDaMesa(erro) {
  let atalho = null;
  if (erro.data && erro.data.codigo === "mesas_abertas") {
    // Uma mesa ativa por vez: em vez de travar, leva para a mesa atual (a sala dele, em jogo ou pausada).
    await rpgGrupo.carregar().catch(() => {});
    const minha = mesasDaConta.find((m) => m.estado !== "encerrado" && (m.meuEstado === "aceito" || (m.meuEstado === "convidado" && m.anfitriao)));
    if (minha) atalho = { texto: minha.estado === "lobby" && minha.anfitriao ? "Ir para minha sala aberta" : "Ir para a mesa atual", aoClicar: () => irAMesa(minha.id) };
  }
  return atalho;
}

async function entrarNaSala(s, botaoEntrar) {
  const rotulo = botaoEntrar.textContent;
  botaoEntrar.disabled = true;
  botaoEntrar.textContent = "Entrando…";
  erroDaMesa("");
  try {
    const d = s.minha ? { id: s.id } : await api("/api/grupos/" + s.id + "/entrar", { method: "POST", body: "{}" });
    saindo();
    await rpgGrupo.abrir(d.id);
    if (!s.minha) say("Você entrou na sala." + (d.meuEstado === "aceito" ? " Dá para trocar o herói até começar." : " Escolha o herói."));
  } catch (erro) {
    erroDaMesa(erro.message || "Não deu para entrar na sala.", await atalhoDaMesa(erro));
    await carregarSalas(); // a sala encheu, começou ou fechou: a lista acompanha
  } finally {
    botaoEntrar.disabled = false;
    botaoEntrar.textContent = rotulo;
  }
}

// Cartão 379 (R20): a sala é um cartão como o da aventura: a capa da campanha, "Sala de espera", quantos estão na mesa, o
// nível e, se o herói ainda não pode jogá-la, a mesma trava do catálogo com o motivo (sem o "Entrar"). O servidor ainda
// confere tudo ao sentar; a tela só não oferece o que vai dar erro.
const itemDaSala = (s) => conteudos().find((x) => x.catalogo && (x.mesa === s.historiaId || x.id === s.historiaId)) || null;
function cartaoDaSala(s) {
  const item = itemDaSala(s);
  const trancada = Boolean(item && !item.liberada && !s.minha);
  const entrar = trancada ? null : { texto: s.minha ? "Ir para a sala" : "Entrar", aoClicar: (e) => entrarNaSala(s, e.currentTarget) };
  const carta = rpgCarrossel.carta({
    titulo: s.titulo, antes: "Anfitrião: " + s.anfitriaoNome, banner: item ? item.banner : null, status: "disponivel",
    rotuloStatus: "Sala de espera", rank: s.rank, selo: (item && item.sigla) || null,
    numeros: [s.naMesa + " de " + s.lugares + " na mesa", item && item.nivel ? "Nível " + item.nivel : ""], linhas: [], acao: entrar,
  });
  const botaoEntrar = carta.querySelector(".carta-acao");
  if (botaoEntrar) botaoEntrar.setAttribute("aria-label", (s.minha ? "Ir para a sala: " : "Entrar na sala: ") + s.titulo);
  if (trancada) {
    const motivo = motivoDaTrava(item);
    const trava = no("div", "carta-trava");
    const titulo = no("p", "carta-trava-titulo");
    titulo.append(rpgCarrossel.cadeado(), document.createTextNode(motivo.titulo));
    trava.append(titulo);
    if (motivo.faltam.length) { const ul = no("ul", "carta-faltam"); ul.append(...motivo.faltam.map((f) => no("li", "", f))); trava.append(ul); }
    carta.querySelector(".carta-acoes").before(trava);
  }
  const li = no("li");
  li.dataset.sala = s.id;
  li.append(carta);
  return li;
}

// Cartão 379 (R18): sem a grade de ranks; todas as salas abertas, cada cartão com o losango do rank dela.
function desenharSalas() {
  const lista = salas || [];
  const andamento = daVista("andamento", conteudos()).length;
  const atual = (mesasDaConta || []).find((m) => naMesa(m) && (m.estado === "lobby" || m.estado === "ativo"));
  const foto = JSON.stringify(["salas", salas, andamento, atual?.id, conteudos().map((x) => [x.id, x.liberada])]);
  if (foto === desenhado) return;
  desenhado = foto;
  $("#aventuras-painel").removeAttribute("aria-busy");
  $("#aventuras-andamento-conta").textContent = andamento || "";
  ["#jogar-vazio", "#aventuras-achar", "#aventuras-rank", "#aventuras-vazio", "#historico-vazio", "#aventuras-ranks"].forEach((x) => { $(x).hidden = true; });
  avisar(salas === null ? "Abrindo as salas…" : "");
  const secao = $("#aventuras-salas");
  secao.hidden = salas === null;
  $("#salas-titulo").replaceChildren(TITULO_DA_VISTA.salas, " ", no("small", "secao-conta", String(lista.length)));
  $("#salas-lista").replaceChildren(...lista.map(cartaoDaSala));
  const vazia = $("#salas-vazia");
  vazia.hidden = lista.length > 0;
  // Cartão 379 (R22): a dica da mesa em grupo mora em Salas, não no fim de Em andamento.
  $("#aventuras-mesas").hidden = salas === null;
  if (!lista.length && atual) {
    vazia.replaceChildren("Nenhuma sala pública disponível. ", botao("botao-contorno", "Voltar à minha mesa", () => irAMesa(atual.id)));
    return;
  }
  vazia.textContent = "Nenhuma sala aberta agora. Abra a mesa de uma aventura e, no saguão, deixe a sala pública: ela aparece aqui para todo mundo.";
}

// A tela não escolhe herói: o catálogo e o progresso são do herói ativo, que o topo mostra (foto, nome e
// nível). A linha "Jogando com" saiu daqui por ordem do Erick (21/12) — trocar de herói é na lista de Heróis.

// Tudo o que depende dos dados: o app.js chama a cada carga.
export function atualizar() {
  desenhar();
  carregarPainel();
  if (vistaAtual() === "salas") carregarSalas();
}

// Troca de herói ou de rank (a Prova, por exemplo) pede a lista de novo; o resto das cargas reaproveita.
function carregarPainel() {
  const ficha = heroiAtual();
  const chave = chaveDoHeroi();
  if (chave === chaveDaCarga) return;
  chaveDaCarga = chave;
  api("/api/aventuras" + (ficha ? "?personagemId=" + encodeURIComponent(ficha.id) : "")).then((d) => {
    if (chave !== chaveDaCarga) return; // trocou de herói enquanto a resposta viajava
    painel = { itens: d.itens || [], campanhas: d.campanhas || [], ranks: d.ranks };
    // Evento sazonal do catálogo da Guilda (app/eventos.py): o mesmo campo alimenta o portal no mapa-múndi
    // (o nó "portal" da resposta, intocado) e o aviso no sininho do topo (a lista do painel dele).
    if (window.rpgMostrarEvento) window.rpgMostrarEvento(d.evento);
    painelDe = chave;
    desenhar();
  }).catch((erro) => {
    say(erro.message);
    if (chave !== chaveDaCarga) return;
    chaveDaCarga = null; // a próxima atualização tenta de novo
    painelDe = chave; // e, até lá, a tela mostra o que tem
    desenhar();
  });
}

// Abre o detalhe de um conteúdo, no rank dele.
export async function abrirConteudo(id) {
  await esperarPronto();
  const vista = vistaAtual();
  const todos = conteudos();
  let item = daVista(vista, todos).find((x) => x.id === id);
  // O portal continua no sino depois da conclusão, mas a missão saiu de Para jogar.
  if (!item && vista === "jogar") {
    item = daVista("historico", todos).find((x) => x.id === id && x.partidas.some(doHeroi));
    if (item) $("#aventuras-vista-historico").click();
  }
  if (!item || item.status === "bloqueada" || trancaDoRank(item.rank, vistaAtual())) {
    erroDaMesa("Esta aventura não está disponível para este herói.");
    return;
  }
  erroDaMesa("");
  campoBusca.value = "";
  rankDaVista[vistaAtual()] = item.rank;
  desenhar(); // a lista atrás da janela é a do rank do conteúdo, com o cartão dele à vista
  const li = [...document.querySelectorAll("#aventuras-lista > li")].find((x) => x.dataset.conteudo === id);
  if (li) li.scrollIntoView({ block: "nearest" });
  return abrirDetalhe(id);
}

// A Prova (herói sem rank) ou o primeiro contrato liberado e ainda não feito.
export async function abrirGuilda() {
  await esperarPronto();
  const livres = (missoesCatalogo || []).filter((m) => m.liberada !== false);
  const novos = new Set(daVista("jogar", conteudos()).filter((x) => x.status === "disponivel").map((x) => x.id));
  const alvo = livres.find((m) => m.sugerida) || livres.find((m) => m.contrato && novos.has(m.id));
  return alvo ? abrirConteudo(alvo.id) : undefined;
}

// ------------------------------------------------------------------ abrir mesa
// A mesa aberta (sala de espera ou em jogo) desta conta para um roteiro, se houver.
function mesaAberta(id) {
  return (mesasDaConta || []).find((m) => m.historiaId === id && naMesa(m) && (m.estado === "lobby" || m.estado === "ativo")) || null;
}

// O erro aparece na página, no meio da tela: a linha de status do topo fica fora da vista de quem rolou.
// Com a janela aberta, o erro aparece nela, em cima das ações: a lista atrás não rola.
function erroDaMesa(texto, atalho) {
  const naJanela = Boolean(aberto && janela && janela.dialogo.open);
  let caixa = $("#mesa-erro");
  if (naJanela) {
    caixa = janela.rodape.querySelector(".mesa-erro");
    if (!caixa) { caixa = no("div", "mesa-erro"); caixa.setAttribute("role", "alert"); janela.rodape.prepend(caixa); }
  }
  caixa.replaceChildren(no("p", "", texto));
  if (atalho) caixa.append(botao("botao-contorno", atalho.texto, atalho.aoClicar));
  caixa.hidden = !texto;
  if (!texto) return;
  say(texto);
  if (!naJanela) caixa.scrollIntoView({ block: "center" });
}

// Abre a sala de espera; o convite é feito lá dentro (amigos ou o link da sala).
async function abrirMesa(id, titulo) {
  erroDaMesa("");
  const aberta = mesaAberta(id);
  if (aberta) { await irAMesa(aberta.id); return; }
  const heroi = cidadePersonagemId;
  const aviso = await conferirRotina(id, heroi);
  if (aviso === null) return;
  const ok = await rpgConfirmar({
    titulo: "Abrir esta mesa?",
    texto: (aviso ? aviso + " " : "") + "“" + titulo + "”. Na sala você chama amigos com 1 clique ou manda o link da sala. Sala sem ninguém por 30 minutos fecha sozinha.",
    confirmar: "Abrir a mesa",
    cancelar: "Voltar",
  });
  if (!ok || heroi !== cidadePersonagemId) return;
  try {
    const d = await api("/api/grupos", { method: "POST", body: JSON.stringify({ historiaId: id, personagemId: cidadePersonagemId, convidados: [] }) });
    // Fechar a janela volta um passo no histórico, e o navegador devolveria a rolagem da lista por cima da sala:
    // a sala abre no topo, com o link de convite à vista (21/12).
    const rolagem = history.scrollRestoration;
    history.scrollRestoration = "manual";
    saindo();
    await rpgGrupo.abrir(d.id);
    setTimeout(() => { history.scrollRestoration = rolagem; }, 1500);
    say("Sala aberta. Mande o link ou chame os amigos.");
  } catch (erro) {
    erroDaMesa(erro.message || "Não deu para abrir a mesa. Tente de novo.", await atalhoDaMesa(erro));
  }
}
