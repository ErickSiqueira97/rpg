// Cartão 375 (decisão do Erick, 30/12 21:54; desenho de 22:13): o componente ÚNICO da tela de missão.
// Solo e sala usam ESTE componente; a sala só acrescenta a PRESENÇA dos jogadores (a lista fechada PRESENCA abaixo).
// Fora dela, qualquer diferença solo × grupo é defeito (docs/componente-missao-inventario.md).
//
// O padrão que ele materializa é o da missão-modelo aprovada:
// - Cartão 318, tela pelo tempo: Cena = presente (narração, UMA linha de direção Objetivo·Falta, PV/PE, chips
//   Ação · Bônus · Reação e, em combate, os golpes), Missão = futuro ("O que fazer agora", objetivo, marcos, mapa),
//   Diário = passado (pergunta, pessoas, pistas, linha do tempo).
// - Cartões 348 + 360, barra de técnicas acima de Agir: selecionar → AGIR (o toque só põe a técnica no campo; quem
//   envia é Agir), 6 medalhões à vista. A arte da Árvore entra pela dependência `tecnicas` (static/tela-jogo.js,
//   barraDeTecnicas), para este arquivo não importar nada por caminho absoluto e rodar no Node dos testes.
// - Cartão 327: ideia é rascunho, nunca ordem — o toque preenche o campo; o envio é do Agir (ou do Pronto, na sala).
// - Regra 10: nada de caixa dentro de caixa; borda só no elemento folha (os botões). O componente reusa as classes que
//   a missão-modelo já tem (atalho, hud-medidor, turno-recurso, golpe-tecnica, diario-folha...).
//
// Entrada (o CONTRATO DE DADOS): o mesmo `mundo_publico` que o servidor manda no solo (app/rotas_sagas.py) e na mesa
// (app/grupo_mesa.py, meuMundo), mais os marcos de conclusão do cartão 359 — o contrato que o portão do importador
// valida em app/validar_historias.py (exatamente um marco final, ele por último, citando o objeto da decisão).

// ------------------------------------------------------------------ contrato

// Campos do mundo que o componente lê. Tudo vem do motor; a tela só mostra.
export const CONTRATO = Object.freeze({
  missao: ["objetivo", "objetivoStatus", "local", "marcosConclusao", "progressoConclusao", "dicaPendente", "decisaoFinal"],
  cena: ["vida", "vidaMax", "vidaTemp", "pe", "peMax", "condicoes", "inimigos", "turno", "concentracao", "tatica"],
  opcoes: ["opcoesCombate", "ideiasDaCena", "escolhaAberta", "opcoesRepeticao", "fuga", "golpe", "mapa", "viagemNavio", "ofertaInspiracao", "ultimaRolagem"],
  diario: ["npcs", "pistas", "pergunta"],
});

// A lista FECHADA do que só a sala tem (classes a e b do inventário). Nada fora dela pode diferir do solo.
export const PRESENCA = Object.freeze([
  "jogadores",      // (a) faixa de presença: nome, anfitrião, PV, pronto/escrevendo, vez, selo
  "faltam",         // (a) "Faltam N de M"
  "pronto",         // (b) o Agir de quem joga junto: a rodada só fecha com todos
  "votacao",        // (b) com mais de um herói, a escolha consequente é voto
  "ordemPorAssento",// (b) cada herói age na ordem dos assentos (o motor não rola iniciativa com heroiChave)
  "frente",         // (b) herói em outro lugar na mesma rodada
  "rodada",         // (b) o ritmo por rodada
  "pausa",          // (a) Pausar / Retomar
  "sozinho",        // (a) os outros saíram: continuar ou encerrar
  "narrarAgora",    // (a) o anfitrião fecha a rodada
  "encerrarParaTodos", // (a)
  "sair",           // (a) Sair da mesa
  "avisos",         // (a) troca de anfitrião, quem está sem turnos hoje
  "amigosNoFim",    // (a) "Jogaram com você" no fim
  "solo",           // (a) campanha/evento solo pelo motor de mesas (#773): sem lista nem "Faltam", Agir e "Encerrar partida"
  "ativa",          // (a) a rodada está aberta (no fim, cada herói está só "Na mesa")
  "narrando",       // (b) a rodada fechou com todos e o mestre narra: o Pronto espera a cena
]);

const ENCERRADA = new Set(["concluida", "falhou", "abandonada"]);

export function missaoEncerrada(mundo) {
  if (!mundo) return false;
  return ENCERRADA.has(String(mundo.objetivoStatus || "").toLowerCase()) || Boolean(mundo.derrota) || Boolean(mundo.morto);
}

// Espelho no cliente da regra do cartão 359 (app/validar_historias._contrato_de_conclusao): marcos presentes, um
// final só e ele por último. A etapa 4 confere o catálogo inteiro no servidor; aqui o componente se recusa a
// inventar uma tela para um dado fora do contrato e diz o porquê.
export function conferirContrato(mundo) {
  const erros = [];
  if (!mundo) return ["sem mundo"];
  if (!String(mundo.objetivo || "").trim()) erros.push("sem objetivo");
  const marcos = Array.isArray(mundo.marcosConclusao) ? mundo.marcosConclusao : [];
  if (!marcos.length) return [...erros, "sem marcos de conclusão"];
  const finais = marcos.filter((m) => m && m.tipo === "final");
  if (finais.length !== 1) erros.push("precisa de exatamente um marco final");
  else if (marcos[marcos.length - 1] !== finais[0]) erros.push("o marco final não é o último");
  const ids = marcos.map((m) => m && m.id);
  if (new Set(ids).size !== ids.length) erros.push("marcos repetidos");
  return erros;
}

// ------------------------------------------------------------------ modelo (puro, sem DOM)

const ROTULO_OBJETIVO = { concluida: "Objetivo cumprido", falhou: "Objetivo não cumprido", abandonada: "Objetivo deixado para trás", desviada: "Novo objetivo" };

export function inimigosEmCombate(mundo) {
  return ((mundo && mundo.inimigos) || []).filter((i) => {
    const vida = Number(i.vida || 0);
    // O critério do servidor (app/engine/acao_comum._active_enemy): quem recuou saiu da luta, mesmo ferido.
    if (vida <= 0 || i.superado || i.recuou) return false;
    return i.ativo !== false || vida < Number(i.vidaMax || vida);
  });
}

export function comArtigo(inimigo) {
  const nome = String((inimigo && inimigo.nome) || "inimigo").trim();
  const partes = nome.split(" ");
  if (partes.length > 1 && ["o", "a"].includes(partes[0].toLowerCase())) return partes[0].toLowerCase() + " " + partes.slice(1).join(" ");
  return (String((inimigo && inimigo.genero) || "").toLowerCase().startsWith("f") ? "a " : "o ") + nome;
}

// Cartão 318: UMA linha de direção. Com passo pendente, o que falta (decisão final ou dica do marco, 1ª frase); sem
// ele, o objetivo com o status. Igual no solo e na sala (antes a sala mostrava o objetivo cru: C1 do inventário).
export function linhaDeDirecao(mundo, { desfecho } = {}) {
  if (!mundo) return { tipo: "objetivo", texto: "" };
  const status = String(mundo.objetivoStatus || "");
  const objetivo = mundo.objetivo ? (ROTULO_OBJETIVO[status] || "Objetivo") + ": " + mundo.objetivo : "";
  if (missaoEncerrada(mundo)) return { tipo: "objetivo", texto: objetivo };
  const aviso = desfecho && typeof desfecho.aviso === "function" ? desfecho.aviso(mundo) : "";
  const falta = String(aviso || (mundo.dicaPendente && mundo.dicaPendente.texto) || "").trim();
  if (!falta) return { tipo: "objetivo", texto: objetivo };
  const frase = falta.match(/^.+?[.!?](?=\s|$)/);
  return { tipo: "falta", texto: frase ? frase[0] : falta };
}

export function lugarDaCena(mundo) {
  if (!mundo) return "";
  const lugar = mundo.local || mundo.lugar || "Lugar desconhecido";
  const runas = mundo.runas ? mundo.runas + (Number(mundo.runas) === 1 ? " Runa" : " Runas") : "";
  const extras = [mundo.quando && mundo.quando !== "depois" ? mundo.quando : "", mundo.procurado ? "procurado " + mundo.procurado + "★" : "", runas].filter(Boolean);
  return lugar + (extras.length ? " · " + extras.join(" · ") : "");
}

// PV/PE/XP. Missão encerrada: o herói sai com a vida cheia (servidor, restaurar_vida), também na sala (C4).
export function vitaisDaCena(mundo, { xp } = {}) {
  if (!mundo) return null;
  const encerrada = missaoEncerrada(mundo);
  const vidaMax = Math.max(1, Number(mundo.vidaMax || 1));
  const vida = encerrada ? vidaMax : Number(mundo.vida || 0);
  return {
    vida, vidaMax, vidaTemp: Number(mundo.vidaTemp || 0), encerrada,
    critico: !encerrada && vida <= Math.ceil(vidaMax / 4),
    pe: mundo.peMax ? Number(mundo.pe ?? mundo.energia ?? 0) : null, peMax: Number(mundo.peMax || 0),
    xp: xp && xp.xpProximoNivel != null ? { xp: Number(xp.xp || 0), proximo: Number(xp.xpProximoNivel), nivel: xp.nivelSeguinte || null } : null,
    condicoes: [...(mundo.condicoes || [])],
  };
}

const DICAS_DO_TURNO = {
  acao: { nome: "Ação", dica: "Sua ação principal da rodada: atacar, técnica, teste ou fugir." },
  // Nota 91: a dica citava Fúria e Retomar Fôlego (do Furioso e do Espadachim) para qualquer classe, e o Sentinela
  // lia habilidades que não tem. A poção na luta é ação bônus para todo herói (app/engine/pocao_texto.py).
  bonus: { nome: "Bônus", dica: "Sua ação bônus da rodada, além da principal (ex.: beber uma poção na luta ou uma habilidade de bônus da sua classe)." },
  reacao: { nome: "Reação", dica: "Dispara sozinha no turno do inimigo, uma por rodada." },
};

// Chips Ação · Bônus · Reação, só em combate e nos DOIS modos (C5: a sala não os tinha).
export function recursosDoTurno(mundo) {
  if (!mundo || !inimigosEmCombate(mundo).length || !mundo.turno) return [];
  return ["acao", "bonus", "reacao"].filter((id) => mundo.turno[id]).map((id) => {
    const r = mundo.turno[id];
    const { nome, dica } = DICAS_DO_TURNO[id];
    return { id, nome, usada: Boolean(r.usada), estado: r.usada ? "usada" : "livre",
      dica: dica + (r.usada ? " Usada" + (r.em ? " em " + r.em : "") + "; volta na próxima rodada." : " Livre nesta rodada.") };
  });
}

const NOTAS_DE_COMBATE = { atacar: "rolagem de ataque", tecnica: "custa PE · rolagem", pocao: "abre a Mochila",
  fugir: "teste com CD · a luta pode acabar", negociar: "teste com CD · o inimigo pode aceitar",
  cobertura: "sem gastar a ação · +defesa", luz: "sem gastar a ação · mira melhor, mas expõe", esquivar: "+defesa" };

// As opções da cena, as MESMAS no solo e na sala (A4). Cada uma diz onde mora (318): em combate, "cena" (os golpes,
// acima do campo); fora dele, "missao" ("O que fazer agora", no painel). Tipos: rascunho (preenche o campo), mochila
// (abre a Mochila), encerrar, rumo, viagem (anda no mapa) e voto (só com presença: a escolha consequente).
// `heroi`: { arma, via, nulo, inspiracao } da ficha; `extras`: ideias que outros módulos põem na frente
// (sombras, Restaurar do Poço, "Pedir um rumo"), já no formato { rotulo, nota, texto }.
export function opcoesDaCena(mundo, { desfecho, heroi = {}, extras = [], presenca = null } = {}) {
  if (!mundo || missaoEncerrada(mundo)) return { lugar: "missao", opcoes: [] };
  const inimigos = inimigosEmCombate(mundo);
  const emCombate = inimigos.length > 0;
  const opcoes = [];
  const rascunho = (o) => opcoes.push({ tipo: "rascunho", ...o });
  const golpe = mundo.golpe && mundo.golpe.texto ? mundo.golpe.texto : (heroi.arma ? "com " + heroi.arma : "com os punhos");
  const votacao = presenca && presenca.votacao;
  if (!emCombate && desfecho && typeof desfecho.ideias === "function" && desfecho.ideias(mundo).length) {
    desfecho.ideias(mundo).forEach((i) => rascunho({ rotulo: i.rotulo, nota: i.nota || "decisão final", texto: i.texto, desfecho: true }));
    if (typeof desfecho.podeEncerrar === "function" && desfecho.podeEncerrar(mundo)) {
      opcoes.push({ tipo: "encerrar", rotulo: "Encerrar a missão agora", nota: "sem gastar turno · sem XP extra" });
    }
  } else if (!emCombate && votacao) {
    // (b) Com mais de um herói, a escolha é voto: as mesmas opções, o toque vota.
    // Cartão 378 (R36): a balança da casa diz "tem consequência"; a legenda em minúsculas de sistema saiu.
    votacao.opcoes.forEach((o) => opcoes.push({ tipo: "voto", id: o.id, rotulo: o.rotulo, consequencia: true, marcado: votacao.meuVoto === o.id }));
  } else if (!emCombate && mundo.escolhaAberta && Array.isArray(mundo.escolhaAberta.opcoes)) {
    // Cartão 378 (R24): a escolha consequente mora na Cena, logo abaixo da narração que termina na pergunta, e não
    // na folha Missão (onde ficava escondida no celular). Com a balança no lugar da legenda (R36).
    mundo.escolhaAberta.opcoes.forEach((o) => rascunho({ rotulo: o.rotulo, texto: o.texto, consequencia: true, naCena: true }));
  } else if (emCombate && Array.isArray(mundo.opcoesCombate) && mundo.opcoesCombate.length) {
    mundo.opcoesCombate.forEach((o) => {
      if (o.id === "tecnica" && heroi.nulo) return;
      const nota = o.nota || NOTAS_DE_COMBATE[o.id] || "o Mestre decide se há teste";
      if (o.id === "pocao") return opcoes.push({ tipo: "mochila", rotulo: o.rotulo, nota });
      rascunho({ rotulo: o.id === "tecnica" && heroi.via ? "Técnica de " + heroi.via : o.rotulo, nota, generica: o.id === "tecnica",
        texto: o.id === "atacar" ? "Ataco " + comArtigo(inimigos[0]) + " " + golpe + "." : o.texto });
    });
  } else if (emCombate) {
    const alvo = comArtigo(inimigos[0]);
    rascunho({ rotulo: "Atacar " + alvo, nota: "rolagem de ataque", texto: "Ataco " + alvo + " " + golpe + "." });
    if (heroi.inspiracao) rascunho({ rotulo: "Atacar com Inspiração", nota: "rerrola se errar", texto: "Ataco " + alvo + " " + golpe + " usando minha inspiração." });
    if (mundo.peMax && Number(mundo.pe ?? mundo.energia ?? 0) > 0 && !heroi.nulo) {
      rascunho({ generica: true, rotulo: heroi.via ? "Técnica de " + heroi.via : "Usar técnica", nota: "custa PE · rolagem",
        texto: "Uso uma técnica" + (heroi.via ? " de " + heroi.via : "") + " contra " + alvo + "." });
    }
    rascunho({ rotulo: "Esconder-me", nota: "teste de Furtividade", texto: "Tento me esconder " + alvo.replace(/^o /, "do ").replace(/^a /, "da ") + "." });
  } else if (Array.isArray(mundo.opcoesRepeticao) && mundo.opcoesRepeticao.length) {
    mundo.opcoesRepeticao.forEach((o) => rascunho({ rotulo: o.rotulo, nota: o.nota || "outro caminho", texto: o.texto }));
  } else {
    // A13: as ideias vêm da cena (app/engine/acao_fontes.ideias_da_cena); sem contexto, nenhuma genérica.
    const daCena = Array.isArray(mundo.ideiasDaCena) ? mundo.ideiasDaCena
      : (mundo.npcs || []).filter((n) => n && n.nome && n.presente !== false && n.apresentado !== false).slice(0, 1)
        .map((n) => ({ rotulo: "Falar com " + n.nome, nota: "conversa · o Mestre decide se há teste", texto: "Falo com " + n.nome + "." }));
    daCena.forEach((i) => rascunho({ rotulo: i.rotulo, nota: i.nota, texto: i.texto }));
  }
  if (!emCombate && mundo.fuga && Array.isArray(mundo.fuga.acoes)) opcoes.unshift(...mundo.fuga.acoes.map((a) => ({ tipo: "rascunho", ...a })));
  // Oferta de Inspiração do motor: rerrolar ou manter, nos dois modos.
  const oferta = mundo.ofertaInspiracao;
  const daOferta = oferta && Array.isArray(oferta.botoes) ? oferta.botoes : (presenca && presenca.podeRerrolar
    ? [{ rotulo: "Rerrolar com Inspiração", nota: "novo d20, vale mesmo se pior · não gasta turno", texto: "Uso minha inspiração." },
      { rotulo: "Manter o resultado", nota: "guarda a Inspiração · não gasta turno", texto: "Mantenho o resultado e guardo a inspiração." }] : []);
  opcoes.unshift(...extras.map((e) => ({ tipo: e.rumo ? "rumo" : "rascunho", ...e })), ...daOferta.map((b) => ({ tipo: "rascunho", ...b })));
  // Viagens pelo mapa ("Ir:", "Seguir", navio): moram no painel Missão, fora de combate.
  if (!emCombate) {
    const navio = mundo.viagemNavio;
    if (navio && !navio.chegou) opcoes.push({ tipo: "viagem", rotulo: `Seguir viagem (dia ${navio.dia} de ${navio.dias})`, texto: navio.texto || "Seguimos viagem.",
      acao: { tipo: "navio" }, aria: `Seguir viagem até ${navio.destino}, dia ${navio.dia} de ${navio.dias}` });
    ((mundo.mapa && mundo.mapa.nos) || []).filter((n) => n.acao && ["irPara", "seguir"].includes(n.acao.tipo))
      .forEach((n) => opcoes.push({ tipo: "viagem", rotulo: (n.acao.tipo === "seguir" ? "" : "Ir: ") + n.titulo, texto: n.acao.texto, acao: n.acao,
        aria: (n.acao.tipo === "seguir" ? "Seguir para " : "Ir para ") + n.titulo }));
  }
  opcoes.forEach((o) => { o.custaPe = /\bPE\b/.test(o.nota || ""); });
  return { lugar: emCombate ? "cena" : "missao", opcoes };
}

// Marcos de conclusão no painel Missão: os feitos na ordem em que aconteceram (marcosOrdem), os que faltam na do
// roteiro; pulado diz "pulado" (fail-forward, cartão 312). A mesa manda o "falta" já calculado por marco.
// Save antigo (sem marcosConclusao): os três marcos do farol pelo nome legado.
const MARCOS_LEGADOS = { causa_descoberta: ["causaDescoberta", "Causa do farol descoberta", "Investigar o farol"],
  guardiao_derrotado: ["guardiaoDerrotado", "Guardião superado", "Passar pelo Guardião"], escolha_final: ["escolhaFinal", "Escolha final", "Decidir o destino da caixa"] };

// O texto de cada marco é o da missão-modelo (solo): feito no passado (com o "como", se o motor guardou), pulado diz
// "pulado", o aberto diz o que falta (desfecho: "Falta: rótulo — como"; sala: o "falta" do marco) ou o objetivo.
export function marcosDaMissao(mundo, faltas = null, desfecho = null) {
  const progresso = (mundo && mundo.progressoConclusao) || {};
  const ordem = ((mundo && mundo.marcosOrdem) || []).map((m) => m.id);
  const pos = (m) => (progresso[m.id] && ordem.includes(m.id) ? ordem.indexOf(m.id) : (progresso[m.id] ? ordem.length : ordem.length + 1));
  const porRotulo = new Map((faltas || []).map((f) => [f.rotulo, f]));
  const lista = mundo && mundo.marcosConclusao && mundo.marcosConclusao.length ? mundo.marcosConclusao
    : ((mundo && mundo.marcosConclusaoRequeridos) || []).filter((c) => MARCOS_LEGADOS[c]).map((c) => {
      const [id, rotulo, objetivo] = MARCOS_LEGADOS[c];
      return { id, rotulo, objetivo };
    });
  const dica = mundo && mundo.dicaPendente;
  return lista.slice().sort((a, b) => pos(a) - pos(b)).map((m) => {
    const valor = progresso[m.id];
    const feito = Boolean(valor);
    const rotulo = m.rotulo || m.id;
    const pulado = feito && typeof valor === "string" && valor.startsWith("pulado");
    const faltaDoDesfecho = !feito && desfecho && typeof desfecho.faltaDoMarco === "function" ? desfecho.faltaDoMarco(mundo, m) : "";
    const daSala = feito ? "" : String((porRotulo.get(m.rotulo) || {}).falta || "");
    let texto = pulado ? (m.objetivo || rotulo) + ": pulado" // cartão 365: o pulado pelo objetivo, não pelo resultado
      : feito ? rotulo + (typeof valor === "string" && valor ? ": " + valor : "")
        : faltaDoDesfecho || (daSala ? rotulo + " · Falta: " + daSala : m.objetivo || "A cumprir: " + rotulo);
    if (!feito && !faltaDoDesfecho && !daSala && dica && dica.marco === m.id) texto += ". " + dica.texto;
    return { id: m.id, rotulo, final: m.tipo === "final", feito, pulado, falta: daSala, texto };
  });
}

// As pistas antigas podem vir com o rótulo do registro ou com pontuação diferente.
function chaveDaPista(texto) {
  return String(texto ?? "").trim().normalize("NFC").toLowerCase().replace(/\s+/g, " ")
    .replace(/^(?:🔎 )?(?:nova )?pista:\s*/, "").replace(/[.!?…]+$/, "").trim();
}

// Diário (passado): o mesmo nos dois modos (D1 — antes a sala não tinha a linha do tempo e o solo não tinha Pessoas).
export function diarioDaMissao(mundo, { linhaDoTempo = [], ecos = [] } = {}) {
  const npcs = ((mundo && mundo.npcs) || []).filter((n) => n && n.nome && n.conhecido !== false && (n.apresentado !== false || n.recorrente));
  const secoes = [];
  // Cartão 319 (Diário-livro): as primeiras páginas são a biografia da criação (app/biografia.py, nos dois modos).
  const biografia = ((mundo && mundo.biografia) || []).map(String).filter(Boolean);
  if (biografia.length) secoes.push({ id: "biografia", titulo: "Quem sou", itens: biografia });
  // A grande pergunta da história: a da sala vem em `pergunta`, a do solo no gancho (app/ganchos.py).
  const pergunta = mundo && (mundo.pergunta || (mundo.gancho && mundo.gancho.pergunta));
  if (pergunta) secoes.push({ id: "pergunta", titulo: "A pergunta desta história", itens: [String(pergunta)] });
  // Cartão 319: o Diário guarda todas as decisões, boas e ruins (o atalho pago também), como o motor as registrou
  // no Diário da Guilda (solo: a campanha inteira; mesa: as da mesa, app/grupo_mesa.py).
  const decisoes = ((mundo && mundo.diarioGuilda) || []).filter((e) => e && e.tipo === "decisao" && e.texto).map((e) => String(e.texto));
  secoes.push({ id: "decisoes", titulo: "Decisões", vazio: "Nenhuma decisão ainda.", itens: decisoes });
  secoes.push({ id: "pessoas", titulo: "Pessoas", vazio: "Ninguém conhecido ainda.",
    itens: npcs.map((n) => n.nome + (n.papel ? " · " + n.papel : "") + (n.presente === false || n.apresentado === false ? "" : " · na cena")) });
  const pistas = new Map();
  for (const texto of mundo?.pistas || []) {
    const chave = chaveDaPista(texto);
    if (chave && !pistas.has(chave)) pistas.set(chave, String(texto).trim());
  }
  secoes.push({ id: "pistas", titulo: "Pistas achadas", vazio: "Nenhuma pista ainda.", itens: [...pistas.values()] });
  if (ecos.length) secoes.push({ id: "ecos", titulo: "Seus Ecos", itens: ecos.map((e) => "Eco de " + e.nome + ": " + e.como) });
  secoes.push({ id: "linha", titulo: "Linha do tempo", vazio: "O diário ainda está em branco.", itens: linhaDoTempo.map(String).filter((t) => !pistas.has(chaveDaPista(t))) });
  return secoes;
}

// O fim da missão a partir do mundo (o motor diz como acabou). Na sala, o texto vem da sala (`fim.texto`) e a
// recompensa de cada herói vem nas mensagens; o resto (status, cerimônia) é o mesmo.
export function fimDaMissao(mundo) {
  const status = String((mundo && mundo.objetivoStatus) || "").toLowerCase();
  // Cartão 106: a Prova concluída vira a cerimônia do rank (recompensa.js e recompensa.css), sem "Missão concluída.".
  const prova = status === "concluida" && mundo.conviteGuilda ? mundo.conviteGuilda : null;
  let texto = "Missão encerrada.";
  if (mundo && mundo.morto) texto = "Seu herói caiu. A crônica desta missão termina aqui.";
  else if (mundo && mundo.derrota) texto = "Derrota. A missão terminou sem que o objetivo fosse cumprido. Você pode recomeçá-la do início, com a vida cheia.";
  else if (status === "concluida") texto = prova ? "" : "Missão concluída.";
  else if (status === "falhou") texto = "A missão falhou. Volte à cidade para preparar a próxima.";
  else if (status === "abandonada") texto = "Missão abandonada.";
  // Fase 2, Frente C: com a revelação, as linhas de XP, Runas, Diamantes, itens, nível e eco saem do texto e entram
  // animadas no cartão; o resto (Chamado do Poço, rank) fica no texto.
  const recompensa = status === "concluida" && mundo.recompensa ? mundo.recompensa : null;
  const cobertas = /^(\+\d|▲|Achado|Na mochila|Porque você)/;
  const ganhos = status === "concluida" ? ((mundo && mundo.ganhosDaConclusao) || []).map(String).filter((l) => !recompensa || !cobertas.test(l)) : [];
  return { texto, ganhos, recompensa, prova,
    // Derrota, falha ou abandono: a mesma missão recomeça do zero com a vida cheia; herói morto (brutal) não recomeça.
    recomecar: !(mundo && mundo.morto) && status !== "concluida",
    status: (mundo && (mundo.morto || mundo.derrota)) || status === "falhou" ? "ruim" : status === "concluida" ? "bom" : "neutro",
    gancho: status === "concluida" && !(mundo && mundo.morto) ? (mundo.gancho || null) : null };
}

export const PISTAS_ULTIMAS = 3;

// Frase da folha do Diário: termina em ponto (o texto do servidor não muda; só a pontuação final da página).
export function frase(texto) {
  const t = String(texto || "").trim();
  return !t || /[.!?…]$/.test(t) ? t : t + ".";
}

// Cartão 365: o painel é fiel à cena: só quem a narração já apresentou. O recorrente ainda não narrado (elenco da saga,
// gente de outra noite da mesa) fica no Diário (Pessoas), não no painel como se estivesse ali.
export function npcsDoPainel(mundo) {
  return ((mundo && mundo.npcs) || []).filter((n) => n && n.nome && n.apresentado !== false).map((n) => {
    const fora = n.presente === false;
    return { nome: String(n.nome), notas: String(n.notas || ""), fora, falar: !fora && n.apresentado !== false };
  });
}

// Quem está sem turnos hoje: a rodada segue sem a ação dessa pessoa.
function semTurnos(d) {
  if (d.estado !== "ativo" || d.narrando || d.pausa) return "";
  const nomes = (d.jogadores || []).filter((j) => j.estado === "aceito" && j.limiteIa && !j.voce).map((j) => j.nome || "um herói");
  if (!nomes.length) return "";
  const varios = nomes.length > 1;
  return nomes.join(", ") + (varios ? " estão" : " está") + " sem turnos hoje: a rodada segue sem " + (varios ? "eles" : "essa ação")
    + (d.anfitriao ? ". Se preferirem esperar, pausem a partida." : ".");
}

// A camada de presença a partir da resposta da sala (GET /api/grupos/{id}). Só chaves da lista PRESENCA.
// `nomeDe(j)`: o nome do herói na ficção (a sala distingue homônimos pelo assento).
export function presencaDaSala(d, { pronto, nomeDe } = {}) {
  if (!d) return null;
  const nome = (j) => (nomeDe ? nomeDe(j) : j.nome || "Um herói");
  const aceitos = (d.jogadores || []).filter((j) => j.estado === "aceito");
  const ativa = d.estado === "ativo" && !d.narrando;
  // Quem a mesa espera nesta rodada: sem ação pronta, com turnos e de pé.
  const falta = (j) => !j.pronto && !j.limiteIa && (j.vida == null || j.vida > 0);
  return {
    // Sala fechada: ninguém está "Na mesa"; só o fim aparece (regra do Erick, 21/12).
    jogadores: d.estado === "cancelado" || d.solo ? [] : (d.jogadores || []).map((j) => ({ nome: nome(j), voce: Boolean(j.voce), anfitriao: Boolean(j.anfitriao),
      convidado: j.estado === "convidado", pronto: Boolean(j.pronto), vez: ativa && j.estado === "aceito" && falta(j), selo: j.selo || "",
      vida: j.vida, vidaMax: j.vidaMax, vidaTemp: Number(j.vidaTemp || 0), furia: Boolean(j.furia), frente: j.frenteNome || "" })),
    faltam: d.solo ? [] : aceitos.filter(falta).map((j) => (j.voce ? "você" : nome(j).replace(/^Um herói$/, "um herói"))),
    // A ação sai pelo Agir, como no solo (Erick, 31/12); depois de agir, o mesmo botão desmarca até a rodada fechar.
    pronto: { marcado: Boolean(d.minhaAcao && d.minhaAcao.pronto), ...(pronto || { rotulo: d.minhaAcao && d.minhaAcao.pronto ? "Desmarcar pronto" : "Agir", habilitado: ativa, motivo: "" }) },
    votacao: d.estado === "ativo" && !d.pausa ? d.votacao || null : null,
    podeRerrolar: Boolean(d.podeRerrolar),
    ordemPorAssento: aceitos.map((j) => (j.voce ? "Você" : nome(j))),
    ativa: d.estado === "ativo",
    frente: d.frentes && d.frentes.length ? { opcoes: d.frentes, atual: ((d.jogadores || []).find((j) => j.voce) || {}).frente || d.frentes[0].id } : null,
    rodada: d.rodada || null,
    pausa: Boolean(d.pausa),
    sozinho: Boolean(d.estado === "ativo" && d.sozinho && !d.sozinhoDecidido),
    narrarAgora: Boolean(d.anfitriao && !d.narrando && aceitos.some((j) => j.pronto)),
    encerrarParaTodos: Boolean(d.estado === "ativo" && d.anfitriao && !d.narrando),
    sair: d.estado !== "encerrado" && d.estado !== "cancelado",
    avisos: [d.anfitriaoTroca ? d.anfitriaoTroca.de + " saiu da mesa. Agora " + (d.anfitriao ? "você é" : d.anfitriaoTroca.para + " é") + " o anfitrião." : "",
      d.estado === "ativo" && d.limiteIa ? d.limiteIa.mensagem + " A mesa segue sem a sua ação nas próximas rodadas." : "",
      semTurnos(d)].filter(Boolean),
    narrando: d.narrando ? (pronto && pronto.motivo) || "O mestre está narrando." : "",
    amigosNoFim: d.estado === "encerrado",
    solo: Boolean(d.solo),
  };
}

// O herói das opções (arma do golpe, Via da técnica, Nulo) a partir do detalhamento da ficha, nos dois modos.
export function heroiDaFicha(detalhamento) {
  const det = detalhamento || {};
  const equipados = (det.equipamento && det.equipamento.equipados) || [];
  const arma = equipados.find((item) => item.slot === "arma" || item.slot === "distancia");
  const identidade = det.identidade || {};
  return { arma: arma ? arma.nome : "", via: identidade.via && identidade.via !== "Nenhuma" ? identidade.via : "", nulo: String(identidade.traco || "") === "Nulo",
    inspiracao: Boolean(det.inspiracao && det.inspiracao.disponivel) };
}

// O modelo inteiro da tela. `presenca` null = solo. Nada do resto depende do modo.
export function modeloDaMissao({ titulo = "", mundo, desfecho = null, heroi = {}, extras = [], xp = null, faltas = null,
  linhaDoTempo = [], ecos = [], presenca = null, fim = null, pistasTodas = false, abertos = null, resumo = "" } = {}) {
  // `fim` ({ texto }) vem de quem sabe que a partida acabou (o motor no solo, a sala encerrada ou fechada na mesa).
  const encerrada = missaoEncerrada(mundo) || Boolean(fim);
  const { lugar, opcoes } = encerrada ? { lugar: "missao", opcoes: [] } : opcoesDaCena(mundo, { desfecho, heroi, extras, presenca });
  const marcos = marcosDaMissao(mundo, faltas, desfecho);
  const diario = diarioDaMissao(mundo, { linhaDoTempo, ecos });
  const pistas = new Set(diario.find((s) => s.id === "pistas").itens.map(chaveDaPista));
  return {
    titulo,
    encerrada,
    contrato: conferirContrato(mundo),
    // "Até aqui na missão": as linhas do resumo do motor (o solo manda o resumo da saga; a sala, nenhum).
    ateAqui: String(resumo || "").split("\n").map((l) => l.replace(/^\s*-\s*/, "").trim())
      .filter((l) => l && !pistas.has(chaveDaPista(l))),
    // Aviso do desfecho para leitor de tela (static/desfecho.js, aviso), nos dois modos.
    // Caído a 0 PV: o motor diz a próxima ação possível (teste contra a morte, levantar ou abandonar), acima do campo.
    avisoCaido: !encerrada && mundo && mundo.avisoCaido ? String(mundo.avisoCaido) : "",
    avisoDesfecho: !encerrada && desfecho && typeof desfecho.aviso === "function" ? String(desfecho.aviso(mundo) || "") : "",
    cena: {
      lugar: lugarDaCena(mundo),
      direcao: linhaDeDirecao(mundo, { desfecho }),
      vitais: vitaisDaCena(mundo, { xp }),
      recursos: recursosDoTurno(mundo),
      emCombate: inimigosEmCombate(mundo).length > 0,
      alvo: (() => { const i = inimigosEmCombate(mundo); return i.length ? comArtigo(i[0]) : ""; })(),
    },
    opcoes: { lugar, lista: opcoes },
    missao: { objetivo: String((mundo && mundo.objetivo) || ""), marcos, temMapa: Boolean(mundo && mundo.mapa),
      local: mundo && (mundo.local || mundo.lugar) ? "Você está em: " + (mundo.local || mundo.lugar) : "",
      // NPCs do painel: quem a narração já apresentou (o recorrente de outro ato aparece, sem Falar); fora de cena fica
      // apagado e sem Falar. A marca "presente" é do motor (a mesma lista de presentes que o narrador recebe).
      npcs: npcsDoPainel(mundo),
      // A bússola da Cena conta os objetivos feitos no mapa, sem o total (Missão 31, D1: o tamanho do arco é segredo).
      bussola: mundo && mundo.mapa ? (mundo.mapa.nos || []).filter((n) => n.tipo === "objetivo" && n.estado === "concluido").length + "✓" : "",
      // Com mapa, sob ele fica só o que falta no objetivo pendente (app/desfecho.py, expor_dica); sem mapa, os marcos.
      dica: mundo && mundo.mapa && mundo.dicaPendente ? String(mundo.dicaPendente.texto || "") : "",
      mapa: (mundo && mundo.mapa) || null },
    // Sala: o texto da sala e nada de Recomeçar/revelação (cada herói vê o seu ganho no fim); solo: o do motor.
    fim: fim ? { texto: String(fim.texto || ""), ganhos: [], recompensa: null, prova: null, recomecar: false, status: "neutro", gancho: null }
      : fimDaMissao(mundo),
    diario,
    // "Ver todas" das pistas (o Diário mostra as 3 mais novas primeiro) e os objetivos da história
    // (static/pontos.js, emAberto: { titulo, contagem, itens: [{ texto, estado }] }), nos dois modos.
    pistasTodas: Boolean(pistasTodas),
    abertos: abertos || { titulo: "", contagem: "", itens: [] },
    acao: presenca
      ? { rotulo: presenca.pronto.rotulo, habilitado: !encerrada && presenca.pronto.habilitado && !presenca.pausa, motivo: presenca.pronto.motivo || "", pronto: true }
      : { rotulo: "Agir", habilitado: !encerrada, motivo: "", pronto: false },
    presenca,
  };
}

// ------------------------------------------------------------------ marcação (uma só, solo e sala)

function fabrica(doc) {
  return function el(tag, props, filhos) {
    const n = doc.createElement(tag);
    const { dados, attrs, ...resto } = props || {};
    Object.assign(n, resto);
    Object.entries(dados || {}).forEach(([k, v]) => { n.dataset[k] = v; });
    Object.entries(attrs || {}).forEach(([k, v]) => n.setAttribute(k, v));
    (filhos || []).forEach((f) => f && n.append(f));
    return n;
  };
}

const ABAS = [["missao", "Missão"], ["inventario", "Mochila"], ["tecnicas", "Árvore"], ["diario", "Diário"]];
const LOJA = [["pocao_cura", "Poção de Cura (50)"], ["pocao_maior", "Poção de Cura Maior (200)"], ["tonico", "Tônico Instável (50)"],
  ["elixir_furia", "Elixir de Fúria (80)"], ["casa", "Casa, descanso seguro (100)"]];

// Monta (uma vez) a tela no host: a ÁRVORE DA MISSÃO-MODELO (o solo aprovado, 318 + 348), a mesma para os dois modos.
// Os ids são os do solo com um prefixo por instância (`prefixo`: "" no solo, "grupo-" na sala), porque as duas telas
// convivem no documento. Os nós de presença nascem com data-presenca e só existem na sala; todo o resto é idêntico.
// O host recebe a classe .missao-tela: o CSS prende nela (ou em #jogo), nunca em #grupo-mesa.
export function montarTelaMissao(host, { prefixo = "", sala = false } = {}) {
  const doc = host.ownerDocument;
  const el = fabrica(doc);
  const id = (nome) => prefixo + nome;
  const svg = (tag, attrs, filhos) => {
    const n = doc.createElementNS("http://www.w3.org/2000/svg", tag);
    Object.entries(attrs || {}).forEach(([k, v]) => n.setAttribute(k, v));
    (filhos || []).forEach((f) => n.append(f));
    return n;
  };
  const antiga = [...host.children].find((n) => n.classList.contains("mesa"));
  if (antiga) antiga.remove();
  host.classList.add("missao-tela", "tela-jogo");
  host.dataset.modo = sala ? "sala" : "solo";
  const folhas = el("nav", { className: "jogo-folhas", attrs: { "aria-label": "Painéis da missão" } },
    ABAS.map(([aba, rotulo]) => el("button", { type: "button", className: "jogo-folha-botao", textContent: rotulo, dados: { folhaAba: id("tab-" + aba) }, attrs: { "aria-controls": id("painel-" + aba) } })));
  const bussola = el("button", { type: "button", id: id("missao-bussola"), className: "mp-bussola", hidden: true, attrs: { "aria-label": "Abrir o mapa da missão" } }, [
    svg("svg", { viewBox: "0 0 24 24", "aria-hidden": "true", focusable: "false" }, [svg("circle", { cx: "12", cy: "12", r: "9" }),
      svg("path", { d: "M12 5 L14.5 12 L12 19 L9.5 12 Z" }), svg("path", { d: "M12 5 L14.5 12 L9.5 12 Z", fill: "currentColor" })]),
    el("span", { className: "mp-bussola-contador", textContent: "0✓" })]);
  const cena = el("section", { id: id("cena"), className: "cena mt-cena", attrs: { "aria-label": "Situação atual" } }, [
    el("p", { id: id("cena-local"), className: "cena-local mt-lugar" }),
    bussola,
    el("details", { id: id("ate-aqui"), className: "ate-aqui", hidden: true }, [el("summary", { textContent: "Até aqui na missão" }), el("ol", { id: id("ate-aqui-lista") })]),
  ]);
  const fim = el("div", { id: id("fim-missao"), className: "fim-missao mt-fim", hidden: true, attrs: { role: "status" } }, [
    el("p", { id: id("fim-missao-texto"), className: "mt-fim-texto" }),
    // O cartão da revelação da recompensa (static/recompensa.js) mora logo abaixo do texto; vazio, fica escondido.
    el("section", { id: id("fim-recompensa"), className: "fim-recompensa", hidden: true, attrs: { "aria-live": "polite" } }),
    ...(sala ? [el("div", { className: "grupo-fim-amigos mt-fim-amigos", hidden: true, dados: { presenca: "amigosNoFim" } })] : []),
    el("div", { className: "fim-missao-acoes mt-fim-acoes" }, [
      el("button", { type: "button", id: id("fim-recomecar"), className: "botao-selo", hidden: true, textContent: "Recomeçar a missão" }),
      el("button", { type: "button", id: id("fim-voltar"), className: "botao-selo mt-fim-voltar", textContent: "Voltar ao início" })]),
    el("section", { id: id("fim-gancho"), className: "fim-gancho", hidden: true, attrs: { "aria-labelledby": id("fim-gancho-titulo") } }, [
      el("h3", { id: id("fim-gancho-titulo"), textContent: "O que vem depois" }), el("p", { id: id("fim-gancho-frase") }),
      el("p", { id: id("fim-gancho-proximo"), className: "fim-gancho-proximo" })]),
  ]);
  const dicas = el("aside", { id: id("dicas-primeiro-turno"), className: "dicas-primeiro-turno", hidden: true, attrs: { "aria-labelledby": id("dicas-primeiro-turno-titulo") } }, [
    el("h3", { id: id("dicas-primeiro-turno-titulo"), textContent: "Como jogar um turno" }),
    el("ol", {}, ["Escreva o que você faz ou toque numa sugestão.",
      "Se houver risco, o Mestre decide o teste e rola o d20; na mesa, você só toca para ver o dado cair.",
      "O resultado muda a história."].map((t) => el("li", { textContent: t }))),
    el("button", { type: "button", id: id("dicas-primeiro-turno-ok"), className: "botao-selo", textContent: "Entendi" })]);
  const tutorial = el("aside", { id: id("tutorial-dica"), className: "dicas-primeiro-turno tutorial-dica", hidden: true, attrs: { "aria-labelledby": id("tutorial-dica-titulo"), "aria-live": "polite" } }, [
    el("h3", { id: id("tutorial-dica-titulo") }), el("p", { id: id("tutorial-dica-texto") }),
    el("div", { className: "tutorial-dica-botoes" }, [el("button", { type: "button", id: id("tutorial-dica-ok"), className: "botao-selo", textContent: "Entendi" }),
      el("button", { type: "button", id: id("tutorial-dica-pular"), className: "link", textContent: "Pular as dicas" })])]);
  const campo = el("textarea", { id: id("texto"), name: "texto", className: "mt-texto", rows: 1, maxLength: 1500, placeholder: "O que você faz?", attrs: { "aria-describedby": id("acao-dica") } });
  const status = (nome, classe, extra) => el("p", { id: id(nome), className: classe, hidden: true, attrs: { role: "status", "aria-live": "polite" }, ...(extra || {}) });
  const form = el("form", { id: id("acao"), className: "mt-acao" }, [
    status("aviso-desfecho", "aviso-desfecho visually-hidden"),
    status("acao-dado", "acao-dado"),
    el("div", { id: id("aviso-caido"), className: "aviso-caido", hidden: true, attrs: { role: "status", "aria-live": "polite" } }, [
      el("p", { className: "aviso-caido-texto" }), el("button", { type: "button", id: id("aviso-caido-abandonar"), className: "botao-secundario", textContent: "Abandonar missão" })]),
    status("acao-aviso", "acao-aviso mt-aviso"),
    // Cartão 161: o motivo do Agir e das ideias apagadas, escrito junto deles (o title não aparece no toque).
    status("acao-motivo", "acao-motivo mt-motivo"),
    el("p", { className: "mt-turno", hidden: true }),
    el("div", { id: id("golpes"), className: "golpes mt-golpes", hidden: true }, [el("div", { className: "golpes-lista", attrs: { role: "group", "aria-label": "Ações de combate" } })]),
    el("div", { id: id("tecnicas-cena"), className: "mt-tecnicas", attrs: { role: "group", "aria-label": "Técnicas disponíveis" } }),
    el("div", { className: "acao-campo" }, [
      el("label", { htmlFor: id("texto"), className: "visually-hidden", textContent: "Sua ação" }), campo,
      el("p", { id: id("acao-dica"), className: "acao-dica visually-hidden" }, [el("span", { className: "acao-dica-teclas", textContent: "Enter envia · Shift+Enter quebra a linha. " }),
        "Escreva como numa conversa (ex.: “Pergunto ao guarda o que ele viu”). O Mestre decide se há teste, rola os dados e conta o que aconteceu."]),
      // (b) Na sala o mesmo botão diz Agir e, depois de agir, Desmarcar pronto: o rótulo é da presença, o lugar e o envio não.
      el("button", { type: "submit", className: "mt-agir", textContent: "Agir", dados: { rotuloEnvio: "" } }),
    ]),
    el("div", { className: "acao-botoes" }, [el("button", { type: "button", id: id("comecar"), hidden: true, textContent: "Abrir a cena" })]),
  ]);
  const tablist = el("div", { attrs: { role: "tablist", "aria-label": "Informações da mesa" } });
  const paineis = ABAS.map(([aba, rotulo], i) => {
    tablist.append(el("button", { type: "button", id: id("tab-" + aba), textContent: rotulo, attrs: { role: "tab", "aria-controls": id("painel-" + aba), "aria-selected": String(!i) } }));
    return el("div", { id: id("painel-" + aba), className: "mt-painel-" + aba, hidden: i > 0, attrs: { role: "tabpanel", "aria-labelledby": id("tab-" + aba) } });
  });
  paineis[0].append(
    el("div", { id: id("painel-vitais"), className: "vitais", attrs: { "aria-live": "polite" } }),
    // Presença (só a sala): quem está na mesa mora no painel Missão, nunca no texto da Cena (Erick, 31/12).
    ...(sala ? [el("div", { className: "mt-presenca", dados: { presenca: "jogadores" }, attrs: { role: "list", "aria-label": "Quem está na mesa" } }),
      el("p", { className: "grupo-status mt-faltam", dados: { presenca: "faltam" }, attrs: { role: "status", "aria-live": "polite" } }),
      el("div", { className: "acao-botoes mt-sala-botoes", dados: { presenca: "narrarAgora" } })] : []),
    // Cartão 391 (Erick, 31/12): o "Falta: ..." é futuro, mora aqui e não na Cena; a frase inteira, sem corte.
    el("p", { id: id("missao-falta"), className: "mt-direcao", hidden: true, attrs: { role: "status", "aria-live": "polite" } }),
    el("h3", { className: "atalhos-titulo", id: id("atalhos-rotulo"), textContent: "O que fazer agora" }),
    el("div", { id: id("atalhos"), className: "atalhos mt-opcoes", hidden: true }, [el("div", { className: "atalhos-lista", attrs: { role: "group", "aria-labelledby": id("atalhos-rotulo") } })]),
    el("button", { type: "button", id: id("missao-ficha"), className: "botao-contorno", textContent: "Ficha do herói", attrs: { "aria-haspopup": "dialog" } }),
    el("p", { id: id("objetivo"), className: "mt-objetivo" }),
    el("p", { id: id("painel-local"), className: "muted mt-painel-local" }),
    el("p", { id: id("mundo") }),
    el("section", { id: id("missao-mapa"), className: "mt-mapa", attrs: { "aria-label": "Mapa da missão" } }),
    el("button", { type: "button", id: id("missao-mapa-tela"), className: "botao-contorno mp-abrir", textContent: "Ver em tela cheia" }),
    el("ul", { id: id("painel-marcos"), className: "marcos mt-marcos", attrs: { "aria-label": "Marcos da missão" } }),
    el("div", { id: id("loja-contexto"), hidden: true }, [el("h3", { textContent: "Loja" }), el("label", { htmlFor: id("loja-item"), textContent: "Item" }),
      el("select", { id: id("loja-item") }, LOJA.map(([v, t]) => el("option", { value: v, textContent: t }))),
      el("button", { type: "button", id: id("comprar"), textContent: "Comprar" })]),
    el("h3", { textContent: "NPCs" }),
    el("ul", { id: id("npcs"), className: "mt-npcs" }),
  );
  paineis[1].append(el("section", { id: id("inventario-missao"), className: "inventario", attrs: { "aria-label": "Mochila" } }));
  const folhaDiario = (nome, extra) => el("div", { id: id(nome), className: "diario-folha", ...(extra || {}) });
  // Cartão 319 (Diário-livro): a aba é um caderno; cada seção é uma página (a página é o elemento com borda, Regra 10).
  const pagina = (filhos, extra) => el("section", { className: "diario-pagina", ...(extra || {}) }, filhos);
  paineis[3].classList.add("diario-livro");
  paineis[3].append(
    pagina([el("h3", { id: id("painel-biografia-titulo"), hidden: true, dados: { secaoTitulo: "biografia" }, textContent: "Quem sou" }),
      folhaDiario("painel-biografia", { hidden: true, dados: { secao: "biografia" } })], { dados: { pagina: "biografia" } }),
    pagina([el("h3", { id: id("painel-pergunta-titulo"), hidden: true, dados: { secaoTitulo: "pergunta" }, textContent: "A pergunta desta história" }),
      el("p", { id: id("painel-pergunta"), className: "painel-pergunta", hidden: true, dados: { secao: "pergunta" } })]),
    pagina([el("h3", { textContent: "Decisões" }), folhaDiario("painel-decisoes", { dados: { secao: "decisoes" } })]),
    pagina([el("h3", { textContent: "Pessoas" }), folhaDiario("painel-pessoas", { dados: { secao: "pessoas" } })]),
    pagina([el("h3", { textContent: "Pistas achadas" }), folhaDiario("painel-pistas", { dados: { secao: "pistas" } }),
      el("button", { type: "button", id: id("painel-pistas-todas"), className: "botao-link mt-pistas-todas", hidden: true, textContent: "Ver todas" }),
      el("p", { id: id("painel-pistas-vazio"), className: "muted", dados: { secaoVazio: "pistas" }, textContent: "Nenhuma pista ainda." })]),
    pagina([el("h3", { id: id("painel-abertos-titulo"), className: "mt-abertos-titulo", hidden: true }), folhaDiario("painel-abertos", { hidden: true, className: "diario-folha mt-abertos" })]),
    pagina([el("div", { id: id("painel-guilda"), hidden: true })]),
    pagina([el("h3", { id: id("painel-perguntas-titulo"), hidden: true, textContent: "Perguntas em aberto" }), folhaDiario("painel-perguntas", { hidden: true })]),
    pagina([el("h3", { id: id("painel-ecos-titulo"), hidden: true, dados: { secaoTitulo: "ecos" }, textContent: "Seus Ecos" }), folhaDiario("painel-ecos", { hidden: true, dados: { secao: "ecos" } })]),
    pagina([el("h3", { textContent: "Linha do tempo" }), folhaDiario("diario", { dados: { secao: "linha" } }),
      el("p", { id: id("diario-vazio"), dados: { secaoVazio: "linha" }, textContent: "O diário ainda está em branco." })]),
  );
  const coluna = el("div", { className: "coluna-log" }, [folhas, cena,
    el("div", { id: id("cena-estado"), className: "cena-estado mt-estado", attrs: { "aria-live": "polite" } }),
    el("div", { id: id("cena-combate"), className: "cena-combate mt-combate", hidden: true, attrs: { "aria-live": "polite" } }),
    el("div", { id: id("bestiario-novidade"), className: "bestiario-novidade", hidden: true }),
    el("h2", { className: "visually-hidden", textContent: "Narração" }),
    el("div", { className: "log-moldura" }, [el("div", { id: id("log"), className: "mt-log", tabIndex: 0, attrs: { role: "log", "aria-label": "Narração da missão", "aria-live": "polite", "aria-relevant": "additions" } })]),
    fim, dicas, tutorial, form]);
  const painel = el("div", { id: id("coluna-painel"), className: "coluna-painel" }, [
    el("button", { type: "button", className: "folha-fechar fechar-x", textContent: "×", dados: { folhaFechar: "" }, attrs: { "aria-label": "Fechar o painel" } }), tablist, ...paineis]);
  host.append(el("div", { className: "mesa" }, [coluna, el("div", { className: "folha-fundo", hidden: true, dados: { folhaFechar: "" } }), painel]));
  return host;
}

function parte(raiz, classe) { return raiz.querySelector("." + classe); }

function medidor(el, tipo, rotulo, valor, maximo, extra) {
  const pct = Math.max(0, Math.min(100, (valor / Math.max(1, maximo)) * 100));
  const cheio = el("span");
  cheio.style.width = pct + "%";
  return el("div", { className: "hud-medidor", dados: { tipo } }, [
    el("span", { className: "barra-vida barra-pequena", attrs: { role: "meter", "aria-label": rotulo + " " + valor + " de " + maximo, "aria-valuemin": "0", "aria-valuemax": String(maximo), "aria-valuenow": String(valor) } }, [cheio]),
    el("p", { className: "hud-topo" }, [el("span", { className: "hud-rotulo", textContent: rotulo }), el("span", { className: "hud-valor", textContent: String(valor) }),
      el("span", { className: "hud-max", textContent: "/" + maximo + (extra ? " · " + extra : "") })]),
  ]);
}

// Cartão 161 (auditoria 141, B2): na vez do jogador, Agir e ideias apagados com o motivo só no title, que no celular
// não aparece. A linha .mt-motivo, junto do Agir, diz por quê; vazia, ela some. Solo e sala, pelo mesmo caminho.
export const MOTIVO_ENVIANDO = {
  solo: "Sua ação está a caminho. As ideias voltam quando a cena chegar.",
  sala: "Enviando a sua ação. As ideias voltam já.",
};
export function motivoDaAcao(modelo, ocupado = false) {
  if (!modelo || modelo.encerrada) return "";
  const sala = modelo.presenca;
  if (ocupado) return sala ? MOTIVO_ENVIANDO.sala : MOTIVO_ENVIANDO.solo;
  if (!modelo.acao.habilitado) return modelo.acao.motivo || (sala && sala.pausa ? "A partida está pausada. O Agir volta quando a mesa retomar." : "");
  if (sala && sala.pronto.marcado) return "Sua ação está pronta. Para mudar, toque em Desmarcar pronto.";
  return "";
}
export function mostrarMotivoDaAcao(raiz, texto) {
  const linha = raiz && raiz.querySelector(".mt-motivo");
  if (!linha) return;
  linha.textContent = texto || "";
  linha.hidden = !texto;
}

function botaoDeOpcao(el, o, travado, motivo) {
  const preso = Boolean(travado) && o.tipo !== "mochila";
  const nota = o.consequencia ? "escolha com consequência" : o.nota;
  const b = el("button", { type: "button", className: "atalho", title: preso && motivo ? motivo : o.rotulo + (nota ? " (" + nota + ")" : ""), disabled: preso,
    dados: { tipo: o.tipo }, attrs: { "aria-label": o.aria || o.rotulo } }, [
    ...(o.consequencia ? [el("span", { className: "atalho-balanca", textContent: "⚖︎", attrs: { "aria-hidden": "true" } })] : []),
    el("span", { textContent: o.rotulo }), ...(o.nota ? [el("small", { textContent: o.nota, attrs: { "aria-hidden": "true" } })] : [])]);
  if (o.consequencia) b.dataset.consequencia = "1";
  if (o.generica) b.dataset.generica = "1";
  if (o.custaPe) b.dataset.custaPe = "1";
  if (o.desfecho) b.classList.add("atalho-desfecho");
  if (o.tipo === "encerrar") b.classList.add("atalho-encerrar");
  if (o.tipo === "viagem") b.classList.add("atalho-viagem");
  // "Seguir" é a primeira escolha, com a seta (o CSS da missão lê o tipo do nó do mapa).
  if (o.tipo === "viagem" && o.acao) b.dataset.tipo = o.acao.tipo;
  if (o.tipo === "voto") b.setAttribute("aria-pressed", String(Boolean(o.marcado)));
  return b;
}

// Desenha o modelo. `eventos`: preencher(texto) [rascunho e técnica], enviar(texto) [Agir/Pronto], votar(id),
// abrirMochila(), encerrar(), rumo(), viajar(opcao), tecnicas(barra, campo) [a barra 348 da
// tela-jogo.js], ocupado() e as ações de presença: narrar(), pausar(), sair(), trocarFrente(id).
export function desenharTelaMissao(raiz, modelo, eventos = {}) {
  const el = fabrica(raiz.ownerDocument);
  const ocupado = typeof eventos.ocupado === "function" ? eventos.ocupado() : false;
  const campo = raiz.querySelector(".mt-texto");
  // Cena
  parte(raiz, "mt-lugar").textContent = modelo.cena.lugar;
  const direcao = parte(raiz, "mt-direcao");
  direcao.textContent = modelo.cena.direcao.texto;
  direcao.dataset.tipo = modelo.cena.direcao.tipo;
  // Sem passo pendente a linha seria o objetivo, que o painel já mostra logo abaixo (mt-objetivo).
  direcao.hidden = modelo.cena.direcao.tipo !== "falta" || !modelo.cena.direcao.texto;
  const v = modelo.cena.vitais;
  const estado = parte(raiz, "mt-estado");
  estado.dataset.critico = v && v.critico ? "true" : "false";
  // O medidor da casa (app.js, medidorHud: a mesma barra e o piscar de quando o número muda) entra por `eventos.medidor`;
  // sem ele (testes), o desenho plano daqui.
  const med = typeof eventos.medidor === "function" ? eventos.medidor : (tipo, rotulo, valor, maximo, extra) => medidor(el, tipo, rotulo, valor, maximo, extra);
  const vidaHud = v ? med("vida", "Vida", v.vida, v.vidaMax, v.encerrada ? "vida cheia ao sair" : (v.vidaTemp ? "+" + v.vidaTemp + " temp." : "")) : null;
  if (v && v.critico) vidaHud.append(el("span", { className: "hud-etiqueta", textContent: "Ferido", dados: { tipo: "ferido" } }));
  estado.replaceChildren(...(v ? [
    vidaHud,
    ...(v.peMax ? [med("pe", "PE", v.pe, v.peMax, "")] : []),
    ...(v.xp ? [med("xp", "XP", v.xp.xp, v.xp.proximo, v.xp.nivel ? "até o nível " + v.xp.nivel : "")] : []),
    ...(v.condicoes.length ? [el("ul", { className: "hud-condicoes", attrs: { "aria-label": "Condições" } }, v.condicoes.map((c) => el("li", { className: "cena-condicao", textContent: eventos.condicao ? eventos.condicao(c) : c })))] : []),
  ] : []));
  // Chips Ação · Bônus · Reação, junto da ação (hud-missao: sem caixa ao redor).
  const turno = parte(raiz, "mt-turno");
  turno.hidden = !modelo.cena.recursos.length;
  turno.replaceChildren(...(modelo.cena.recursos.length ? [el("ul", { className: "hud-turno turno-recursos", attrs: { "aria-label": "Ação, bônus e reação nesta rodada" } },
    modelo.cena.recursos.map((r) => el("li", { className: "cena-condicao turno-recurso", tabIndex: 0, dados: { usada: String(r.usada), dica: r.dica, recurso: r.id } },
      [r.nome, el("span", { className: "hud-turno-estado", textContent: r.estado })])))] : []));
  // Opções: em combate, golpes na Cena; fora, "O que fazer agora" no painel Missão (318).
  const golpes = parte(raiz, "mt-golpes");
  const listaGolpes = golpes.querySelector(".golpes-lista");
  const listaMissao = parte(raiz, "mt-opcoes").querySelector(".atalhos-lista");
  const naCena = modelo.opcoes.lugar === "cena";
  // Cartão 378 (R24): fora de combate, a escolha consequente vai para a Cena; o resto fica no painel Missão.
  const daCena = modelo.opcoes.lista.map((o) => naCena || Boolean(o.naCena));
  const botoes = modelo.opcoes.lista.map((o) => {
    // Na sala, com o pronto marcado o campo trava: o rascunho espera o Desmarcar (o voto segue livre).
    const marcado = Boolean(modelo.presenca && modelo.presenca.pronto.marcado);
    const bloqueado = (!modelo.acao.habilitado || marcado) && o.tipo === "rascunho";
    const b = botaoDeOpcao(el, o, ocupado || bloqueado, modelo.acao.motivo);
    if (modelo.presenca && ocupado && !bloqueado && b.disabled) b.dataset.aguardaEnvio = "1";
    b.addEventListener("click", () => {
      if (b.disabled) return;
      if (o.tipo === "mochila") return eventos.abrirMochila && eventos.abrirMochila();
      if (o.tipo === "voto") return eventos.votar && eventos.votar(o.id);
      if (o.tipo === "encerrar") return eventos.encerrar && eventos.encerrar();
      if (o.tipo === "rumo") return eventos.rumo && eventos.rumo();
      if (o.tipo === "viagem") return eventos.viajar && eventos.viajar(o);
      // Cartão 327: rascunho, não ordem.
      const texto = String(o.texto || "").replace(/[ \t]{2,}/g, " ").trimStart();
      if (texto.trim() && eventos.preencher) eventos.preencher(texto);
    });
    return b;
  });
  const naCenaBotoes = botoes.filter((_, i) => daCena[i]);
  const noPainel = botoes.filter((_, i) => !daCena[i]);
  listaGolpes.replaceChildren(...naCenaBotoes);
  golpes.hidden = !naCenaBotoes.length;
  golpes.dataset.escolha = String(!naCena && naCenaBotoes.length > 0);
  listaMissao.replaceChildren(...noPainel);
  // (b) Votação aberta: a pergunta fica junto das opções que viram voto.
  const votacao = modelo.presenca && modelo.presenca.votacao;
  if (!naCena && votacao && votacao.pergunta && noPainel.some((b) => b.dataset.tipo === "voto")) {
    listaMissao.prepend(el("p", { className: "mt-pergunta", textContent: votacao.pergunta, dados: { presenca: "votacao" } }));
  }
  // UX5-05 (E7): a que sobra sozinha na última linha ocupa a largura toda; cartão 105: 2 colunas com 3 ou mais.
  [naCenaBotoes, noPainel].forEach((lista) => lista.forEach((b, i) => b.classList.toggle("atalho-sobra", lista.length % 2 === 1 && i === lista.length - 1)));
  parte(raiz, "mt-opcoes").classList.toggle("atalhos-duas", !naCena && noPainel.length > 2);
  parte(raiz, "mt-opcoes").hidden = modelo.encerrada || naCena;
  if (!naCena && !botoes.length && !modelo.encerrada) {
    listaMissao.append(el("p", { className: "muted atalhos-vazio", textContent: "Sem ideias prontas nesta cena. Escreva o que você faz; elas surgem quando aparece alguém para conversar, um caminho ou um inimigo." }));
  }
  // Barra de técnicas (348/360) nos dois modos, sempre à vista (Erick); só some quando a missão acaba.
  // Cartão 391: o Agir travado (mestre narrando, pausa, limite de IA) não apaga a barra: a técnica só escreve o rascunho.
  const barra = parte(raiz, "mt-tecnicas");
  if (modelo.encerrada) barra.replaceChildren();
  else if (typeof eventos.tecnicas === "function") eventos.tecnicas(barra, campo);
  // Ação
  const form = parte(raiz, "mt-acao");
  form.hidden = modelo.encerrada;
  const agir = parte(raiz, "mt-agir");
  agir.textContent = modelo.acao.rotulo;
  agir.disabled = !modelo.acao.habilitado || ocupado;
  agir.title = modelo.acao.motivo;
  mostrarMotivoDaAcao(raiz, motivoDaAcao(modelo, ocupado));
  campo.disabled = Boolean(modelo.presenca && modelo.presenca.pronto.marcado);
  if (!form.dataset.ligado) {
    form.dataset.ligado = "1";
    // As ligações são feitas uma vez; os eventos podem mudar a cada desenho (o último vale).
    raiz.eventosDaTela = eventos;
    const ev = (nome, ...args) => { const fn = raiz.eventosDaTela[nome]; return typeof fn === "function" ? fn(...args) : undefined; };
    form.addEventListener("submit", (e) => { e.preventDefault(); if (!agir.disabled) ev("enviar", campo.value); });
    campo.addEventListener("keydown", (e) => {
      if (e.key !== "Enter" || e.shiftKey) return;
      e.preventDefault();
      if (!agir.disabled) ev("enviar", campo.value);
    });
    campo.addEventListener("input", () => ev("digitou"));
    parte(raiz, "mp-bussola").addEventListener("click", () => ev("abrirMapa"));
    parte(raiz, "mp-abrir").addEventListener("click", () => ev("abrirMapa"));
    parte(raiz, "mt-fim-voltar").addEventListener("click", () => ev("voltar"));
    raiz.querySelector(".aviso-caido button").addEventListener("click", () => ev("abandonar"));
    parte(raiz, "mt-pistas-todas").addEventListener("click", () => ev("verPistas"));
    raiz.querySelectorAll('.coluna-painel [role="tab"]').forEach((tab) => tab.addEventListener("click", () => ev("ativarAba", tab.id)));
  }
  raiz.eventosDaTela = eventos;
  const bussola = parte(raiz, "mp-bussola");
  bussola.hidden = !modelo.missao.bussola;
  bussola.querySelector(".mp-bussola-contador").textContent = modelo.missao.bussola || "0✓";
  const feitos = parseInt(modelo.missao.bussola, 10) || 0;
  bussola.setAttribute("aria-label", "Abrir o mapa da missão: " + feitos + (feitos === 1 ? " objetivo feito" : " objetivos feitos"));
  parte(raiz, "mp-abrir").hidden = !modelo.missao.temMapa;
  // Missão (futuro)
  parte(raiz, "mt-objetivo").textContent = modelo.missao.objetivo;
  parte(raiz, "mt-painel-local").textContent = modelo.missao.local;
  // Vida (e PE) no topo do painel Missão, com a barra.
  const vitais = parte(raiz, "vitais");
  if (v) {
    const cheio = el("span");
    cheio.style.width = Math.max(0, Math.min(100, (v.vida / v.vidaMax) * 100)) + "%";
    vitais.replaceChildren(el("p", { textContent: "Vida " + v.vida + "/" + v.vidaMax + (v.vidaTemp ? " (+" + v.vidaTemp + " temp.)" : "") + (v.peMax ? " · PE " + v.pe + "/" + v.peMax : "") }),
      el("div", { className: "barra-vida", attrs: { role: "meter", "aria-label": "Vida", "aria-valuemin": "0", "aria-valuemax": String(v.vidaMax), "aria-valuenow": String(v.vida) } }, [cheio]));
  } else vitais.replaceChildren();
  // NPCs: chip com a inicial, o nome e Falar (rascunho "Falo com X: ", cartão 327), igual nos dois modos.
  parte(raiz, "mt-npcs").replaceChildren(...(modelo.missao.npcs.length ? modelo.missao.npcs.map((n) => {
    const falar = n.falar ? el("button", { type: "button", className: "npc-falar", textContent: "Falar", attrs: { "aria-label": "Falar com " + n.nome } }) : null;
    if (falar) falar.addEventListener("click", () => { if (eventos.falar) eventos.falar(n.nome); else if (eventos.preencher) eventos.preencher("Falo com " + n.nome + ": "); });
    return el("li", { className: "npc-chip", dados: { presente: String(!n.fora) } }, [
      el("span", { className: "npc-avatar", textContent: n.nome.trim().charAt(0).toUpperCase(), attrs: { "aria-hidden": "true" } }),
      el("span", { className: "npc-nome", textContent: n.nome + (n.fora ? " (fora de cena)" : ""), ...(n.notas ? { title: n.notas } : {}) }), falar]);
  }) : [el("li", { className: "muted", textContent: "Nenhum NPC conhecido ainda. Quem você encontrar na história aparece aqui: explore e converse com quem estiver na cena." })]));
  const listaMarcos = parte(raiz, "mt-marcos");
  if (modelo.missao.temMapa) {
    listaMarcos.replaceChildren(...(modelo.missao.dica ? [el("li", { className: "marco-dica", textContent: modelo.missao.dica })] : []));
    listaMarcos.hidden = !modelo.missao.dica;
  } else {
    listaMarcos.hidden = false;
    listaMarcos.replaceChildren(...modelo.missao.marcos.map((m) => el("li", {
      dados: { feito: String(m.feito), ...(m.pulado ? { pulado: "true" } : {}), ...(m.final ? { final: "true" } : {}) },
      textContent: m.texto })));
  }
  // O mapa embutido é desenhado por quem tem o mapa da casa (static/mapa.js): eventos.mapa(alvo, dados, botão).
  // Sem mapa, o espaço fica reservado e diz isso (decisão do Erick, plano de 15/12); eventos.semMapa limpa o anterior.
  const alvoMapa = parte(raiz, "mt-mapa");
  if (modelo.missao.mapa) {
    if (alvoMapa.dataset.reservado) { delete alvoMapa.dataset.reservado; delete alvoMapa.dataset.modo; alvoMapa.replaceChildren(); }
    if (typeof eventos.mapa === "function") eventos.mapa(alvoMapa, modelo.missao.mapa, parte(raiz, "mp-abrir"));
  } else {
    if (typeof eventos.semMapa === "function") eventos.semMapa(alvoMapa);
    if (!alvoMapa.dataset.reservado) {
      alvoMapa.replaceChildren(el("p", { className: "tj-mapa-titulo", textContent: "Mapa" }),
        el("p", { className: "muted", textContent: "Esta missão ainda não tem mapa. O espaço fica reservado para ele." }));
      alvoMapa.dataset.reservado = "true";
      delete alvoMapa.dataset.modo;
    }
  }
  // Diário (passado)
  // Cada seção enche o seu nó da árvore-modelo; a que não veio fica escondida (pergunta, ecos) ou mostra o vazio.
  const porId = new Map(modelo.diario.map((s) => [s.id, s]));
  raiz.querySelectorAll(".mt-painel-diario [data-secao]").forEach((folha) => {
    const s = porId.get(folha.dataset.secao);
    let itens = s ? s.itens : [];
    // Pistas: as mais novas primeiro; sem "Ver todas", só as últimas.
    if (folha.dataset.secao === "pistas") itens = modelo.pistasTodas ? itens.slice().reverse() : itens.slice(-PISTAS_ULTIMAS).reverse();
    if (folha.dataset.secao === "pergunta") folha.textContent = itens.join(" ");
    else if (folha.dataset.secao === "linha") folha.replaceChildren(...itens.map((t, i) => el("p", { textContent: frase(t), dados: { passo: String(i + 1) } })));
    else if (["pistas", "decisoes"].includes(folha.dataset.secao)) folha.replaceChildren(...itens.map((t) => el("p", { textContent: frase(t) })));
    else folha.replaceChildren(...itens.map((t) => el("p", { textContent: t })));
    const opcional = ["pergunta", "ecos", "biografia"].includes(folha.dataset.secao);
    if (opcional) folha.hidden = !itens.length;
    const titulo = raiz.querySelector('[data-secao-titulo="' + folha.dataset.secao + '"]');
    if (titulo) titulo.hidden = !itens.length;
    const vazio = raiz.querySelector('[data-secao-vazio="' + folha.dataset.secao + '"]');
    if (vazio) vazio.hidden = Boolean(itens.length);
    if (!opcional && !itens.length && s && s.vazio && !vazio) folha.replaceChildren(el("p", { className: "muted", textContent: s.vazio }));
  });
  const pistas = porId.get("pistas");
  const totalPistas = pistas ? pistas.itens.length : 0;
  const verTodas = parte(raiz, "mt-pistas-todas");
  verTodas.hidden = totalPistas <= PISTAS_ULTIMAS;
  verTodas.textContent = modelo.pistasTodas ? "Ver só as últimas" : "Ver todas (" + totalPistas + ")";
  // Objetivos da história: o ✓ entra no começo da frase, como registro no livro (sem coluna de marcador).
  const abertos = modelo.abertos;
  const listaAbertos = parte(raiz, "mt-abertos");
  listaAbertos.replaceChildren(...abertos.itens.map((p) => el("p", { dados: { estado: p.estado } }, [
    ...(p.estado === "feito" ? [el("span", { className: "diario-feito", textContent: "✓ ", attrs: { "aria-hidden": "true" } }), el("span", { className: "visually-hidden", textContent: "Cumprido: " })] : []),
    p.texto])));
  listaAbertos.hidden = !abertos.itens.length;
  const tituloAbertos = parte(raiz, "mt-abertos-titulo");
  // O espaço vai no texto (cartão 293): só a margem deixava "Objetivos da história3 feitos" para quem lê o texto.
  tituloAbertos.replaceChildren(abertos.titulo, ...(abertos.contagem ? [" ", el("span", { className: "diario-feitos", textContent: abertos.contagem })] : []));
  tituloAbertos.hidden = !abertos.titulo;
  // Fim
  const ateAqui = parte(raiz, "ate-aqui");
  ateAqui.querySelector("ol").replaceChildren(...modelo.ateAqui.map((l) => el("li", { textContent: l })));
  ateAqui.hidden = !modelo.ateAqui.length;
  ateAqui.querySelector("summary").textContent = "Até aqui na missão (" + modelo.ateAqui.length + ")";
  const caido = parte(raiz, "aviso-caido");
  caido.hidden = !modelo.avisoCaido;
  parte(caido, "aviso-caido-texto").textContent = modelo.avisoCaido;
  // "Abandonar missão" só onde quem monta sabe abandonar (o solo); na sala a saída é o "Sair da mesa" do ⋯ do HUD.
  caido.querySelector("button").hidden = typeof eventos.abandonar !== "function";
  const aviso = parte(raiz, "aviso-desfecho");
  aviso.textContent = modelo.avisoDesfecho;
  aviso.hidden = !modelo.avisoDesfecho;
  const fim = parte(raiz, "mt-fim");
  fim.hidden = !modelo.encerrada;
  if (modelo.encerrada) desenharFim(raiz, el, fim, modelo.fim, eventos);
  // Presença (só a sala): a lista fechada PRESENCA.
  desenharPresenca(raiz, el, modelo.presenca, eventos);
  return raiz;
}

// O fim: o texto, os ganhos (uma linha cada), o cartão da revelação (eventos.revelar: static/recompensa.js), Recomeçar
// e o "O que vem depois" (eventos.gancho). `eventos.linha` limpa cada linha de ganho (o solo tira os emojis).
function desenharFim(raiz, el, fim, f, eventos) {
  const texto = parte(raiz, "mt-fim-texto");
  const linha = typeof eventos.linha === "function" ? eventos.linha : (t) => t;
  texto.replaceChildren(f.texto, ...f.ganhos.flatMap((l) => [el("br"), linha(l)]));
  fim.dataset.cerimonia = f.prova ? "prova" : "";
  fim.dataset.status = f.status;
  const host = parte(fim, "fim-recompensa");
  host.hidden = !f.recompensa;
  if (f.recompensa) {
    const chave = JSON.stringify(f.recompensa);
    if (host.dataset.chave !== chave) {
      host.dataset.chave = chave;
      delete host.dataset.revelado;
      if (typeof eventos.revelar === "function") eventos.revelar(host, f.recompensa, f.prova);
    }
  }
  parte(raiz, "mt-fim-acoes").querySelector("button").hidden = !f.recomecar;
  if (typeof eventos.gancho === "function") eventos.gancho(f.gancho);
}

function desenharPresenca(raiz, el, p, eventos) {
  const nos = raiz.querySelectorAll("[data-presenca]");
  nos.forEach((n) => { n.hidden = !p; });
  if (!p) return;
  const ev = (nome, ...args) => () => { const fn = eventos[nome]; if (typeof fn === "function") fn(...args); };
  const faixa = (j) => {
    // PV temporários e Fúria à vista (bug 7 do playtest de 15/12); o lacre de quem ficou pronto vem da Loja (eventos.selo).
    // Regra 10: a carta é a folha (a borda dela é a da vez); a barra de vida com borda ficaria caixa dentro de caixa.
    const vida = j.vidaMax ? j.vida + "/" + j.vidaMax + " PV" + (j.vidaTemp ? " +" + j.vidaTemp + " temp." : "") + (j.furia ? " · Em Fúria" : "") : "";
    const lacre = j.pronto && p.ativa && typeof eventos.selo === "function" ? eventos.selo(j.selo) : null;
    return el("div", { className: "grupo-heroi" + (j.voce ? " voce" : "") + (j.pronto ? " pronto" : "") + (j.vez ? " vez" : ""), attrs: { role: "listitem" } }, [
      el("p", { className: "grupo-heroi-nome", textContent: j.nome + (j.anfitriao ? " · anfitrião" : "") }),
      el("p", { className: "muted", textContent: [vida, j.frente].filter(Boolean).join(" · ") }),
      el("p", { className: "grupo-selo", textContent: j.convidado ? "Convidado" : (!p.ativa || p.pausa ? "Na mesa" : (j.pronto ? "Pronto" : "Escrevendo…")) }),
      lacre]);
  };
  const naCena = raiz.querySelector(".mt-presenca");
  if (naCena) {
    naCena.replaceChildren(...p.jogadores.map(faixa));
    // A vez na Mesa Viva (rpgAnimar.vez) anima a passagem DEPOIS do desenho: a classe .vez já vale no CSS.
    if (typeof eventos.depoisDaPresenca === "function") eventos.depoisDaPresenca(naCena);
  }
  const faltam = raiz.querySelector(".mt-faltam");
  if (faltam) {
    const v = p.votacao;
    const votos = v && v.faltam && v.faltam.length ? "Votação: faltam " + v.faltam.length + " de " + (v.faltam.length + (v.votaram || []).length) + "." : "";
    const rodada = p.pausa ? "A partida está pausada. Tudo ficou salvo: a mesma rodada, as fichas e o mapa."
      : p.sozinho ? "Os outros jogadores saíram. Você pode encerrar a partida aqui ou continuar sozinho: a mesa segue a cada ação sua."
        : p.narrando || (p.solo ? "" : p.faltam.length ? "Faltam " + p.faltam.length + " de " + p.jogadores.filter((j) => !j.convidado).length + ": " + p.faltam.join(", ") + "." : "Todos prontos.");
    faltam.textContent = [...p.avisos, rodada, votos].filter(Boolean).join(" ");
  }
  const botoes = raiz.querySelector(".mt-sala-botoes");
  if (botoes) {
    const b = (rotulo, fn, visivel, classe) => (visivel ? el("button", { type: "button", className: classe || "botao-contorno", textContent: rotulo, onclick: fn }) : null);
    const frente = p.frente ? el("select", { className: "grupo-frente", attrs: { "aria-label": "Sua frente" }, disabled: p.pronto.marcado || Boolean(p.narrando),
      onchange: (e) => eventos.trocarFrente && eventos.trocarFrente(e.target.value) }, p.frente.opcoes.map((f) => el("option", { value: f.id, textContent: f.nome, selected: f.id === p.frente.atual }))) : null;
    botoes.replaceChildren(...[frente,
      b("Continuar sozinho", ev("sozinho", "continuar"), p.sozinho, "botao-selo"), b("Encerrar a partida", ev("sozinho", "encerrar"), p.sozinho),
      b("Retomar de onde parou", ev("retomar"), p.pausa, "botao-selo"),
      b("Narrar agora", ev("narrar"), p.narrarAgora && !p.pausa),
      b("Encerrar a votação", ev("encerrarVotacao"), Boolean(p.votacao && p.votacao.podeEncerrar && p.votacao.faltam && p.votacao.faltam.length)),
      b("Pausar", ev("pausar"), p.encerrarParaTodos && !p.pausa && !p.sozinho),
      // "Sair da mesa" mora só no ⋯ do HUD (o mesmo lugar do Abandonar do solo), com a confirmação de sempre.
      b(p.solo ? "Encerrar partida" : "Encerrar para todos", ev("encerrarParaTodos"), p.encerrarParaTodos && !p.sozinho)].filter(Boolean));
  }
  const amigos = raiz.querySelector(".mt-fim-amigos");
  if (amigos) amigos.hidden = !p.amigosNoFim || !amigos.childNodes.length;
}
