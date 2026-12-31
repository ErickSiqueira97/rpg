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
  const extras = [mundo.quando && mundo.quando !== "depois" ? mundo.quando : "", mundo.procurado ? "procurado " + mundo.procurado + "★" : ""].filter(Boolean);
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
  bonus: { nome: "Bônus", dica: "Sua ação bônus da rodada, além da principal (ex.: Fúria, Retomar Fôlego)." },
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
    votacao.opcoes.forEach((o) => opcoes.push({ tipo: "voto", id: o.id, rotulo: o.rotulo, nota: "voto · tem consequência", marcado: votacao.meuVoto === o.id }));
  } else if (!emCombate && mundo.escolhaAberta && Array.isArray(mundo.escolhaAberta.opcoes)) {
    mundo.escolhaAberta.opcoes.forEach((o) => rascunho({ rotulo: o.rotulo, nota: "escolha · tem consequência", texto: o.texto }));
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
    if (navio && !navio.chegou) opcoes.push({ tipo: "viagem", rotulo: `Seguir viagem (dia ${navio.dia} de ${navio.dias})`, texto: navio.texto || "Seguimos viagem." });
    ((mundo.mapa && mundo.mapa.nos) || []).filter((n) => n.acao && ["irPara", "seguir"].includes(n.acao.tipo))
      .forEach((n) => opcoes.push({ tipo: "viagem", rotulo: (n.acao.tipo === "seguir" ? "" : "Ir: ") + n.titulo, texto: n.acao.texto, acao: n.acao }));
  }
  opcoes.forEach((o) => { o.custaPe = /\bPE\b/.test(o.nota || ""); });
  return { lugar: emCombate ? "cena" : "missao", opcoes };
}

// Marcos de conclusão no painel Missão: os feitos na ordem em que aconteceram (marcosOrdem), os que faltam na do
// roteiro; pulado diz "pulado" (fail-forward, cartão 312). A mesa manda o "falta" já calculado por marco.
export function marcosDaMissao(mundo, faltas = null) {
  const progresso = (mundo && mundo.progressoConclusao) || {};
  const ordem = ((mundo && mundo.marcosOrdem) || []).map((m) => m.id);
  const pos = (m) => (progresso[m.id] && ordem.includes(m.id) ? ordem.indexOf(m.id) : (progresso[m.id] ? ordem.length : ordem.length + 1));
  const porRotulo = new Map((faltas || []).map((f) => [f.rotulo, f]));
  return ((mundo && mundo.marcosConclusao) || []).slice().sort((a, b) => pos(a) - pos(b)).map((m) => {
    const feito = Boolean(progresso[m.id]);
    const extra = porRotulo.get(m.rotulo) || {};
    return { id: m.id, rotulo: m.rotulo || m.id, final: m.tipo === "final", feito,
      pulado: feito && typeof progresso[m.id] === "string" && progresso[m.id].startsWith("pulado"),
      falta: feito ? "" : String(extra.falta || "") };
  });
}

// Diário (passado): o mesmo nos dois modos (D1 — antes a sala não tinha a linha do tempo e o solo não tinha Pessoas).
export function diarioDaMissao(mundo, { linhaDoTempo = [], ecos = [] } = {}) {
  const npcs = ((mundo && mundo.npcs) || []).filter((n) => n && n.nome && n.conhecido !== false && (n.apresentado !== false || n.recorrente));
  const secoes = [];
  if (mundo && mundo.pergunta) secoes.push({ id: "pergunta", titulo: "A pergunta desta história", itens: [String(mundo.pergunta)] });
  secoes.push({ id: "pessoas", titulo: "Pessoas", vazio: "Ninguém conhecido ainda.",
    itens: npcs.map((n) => n.nome + (n.papel ? " · " + n.papel : "") + (n.presente === false || n.apresentado === false ? "" : " · na cena")) });
  secoes.push({ id: "pistas", titulo: "Pistas achadas", vazio: "Nenhuma pista ainda.", itens: ((mundo && mundo.pistas) || []).map(String) });
  if (ecos.length) secoes.push({ id: "ecos", titulo: "Seus Ecos", itens: ecos.map((e) => "Eco de " + e.nome + ": " + e.como) });
  secoes.push({ id: "linha", titulo: "Linha do tempo", vazio: "O diário ainda está em branco.", itens: linhaDoTempo.map(String) });
  return secoes;
}

// A camada de presença a partir da resposta da sala (GET /api/grupos/{id}). Só chaves da lista PRESENCA.
export function presencaDaSala(d, { pronto } = {}) {
  if (!d) return null;
  const aceitos = (d.jogadores || []).filter((j) => j.estado === "aceito");
  const ativa = d.estado === "ativo" && !d.narrando;
  const falta = (j) => !j.pronto && !j.limiteIa;
  return {
    jogadores: aceitos.map((j) => ({ nome: j.nome || "Um herói", voce: Boolean(j.voce), anfitriao: Boolean(j.anfitriao),
      pronto: Boolean(j.pronto), vez: ativa && falta(j), vida: j.vida, vidaMax: j.vidaMax, frente: j.frenteNome || "" })),
    faltam: aceitos.filter(falta).map((j) => (j.voce ? "você" : j.nome || "um herói")),
    pronto: { marcado: Boolean(d.minhaAcao && d.minhaAcao.pronto), ...(pronto || { rotulo: d.minhaAcao && d.minhaAcao.pronto ? "Desmarcar pronto" : "Marcar pronto", habilitado: ativa, motivo: "" }) },
    votacao: d.estado === "ativo" && !d.pausa ? d.votacao || null : null,
    podeRerrolar: Boolean(d.podeRerrolar),
    ordemPorAssento: aceitos.map((j) => (j.voce ? "Você" : j.nome || "Um herói")),
    frente: d.frentes && d.frentes.length ? { opcoes: d.frentes, atual: ((d.jogadores || []).find((j) => j.voce) || {}).frente || d.frentes[0].id } : null,
    rodada: d.rodada || null,
    pausa: Boolean(d.pausa),
    sozinho: Boolean(d.estado === "ativo" && d.sozinho && !d.sozinhoDecidido),
    narrarAgora: Boolean(d.anfitriao && !d.narrando && aceitos.some((j) => j.pronto)),
    encerrarParaTodos: Boolean(d.estado === "ativo" && d.anfitriao && !d.narrando),
    sair: d.estado !== "encerrado" && d.estado !== "cancelado",
    avisos: [d.anfitriaoTroca ? d.anfitriaoTroca.de + " saiu da mesa. Agora " + (d.anfitriao ? "você é" : d.anfitriaoTroca.para + " é") + " o anfitrião." : ""].filter(Boolean),
  };
}

// O modelo inteiro da tela. `presenca` null = solo. Nada do resto depende do modo.
export function modeloDaMissao({ titulo = "", mundo, desfecho = null, heroi = {}, extras = [], xp = null, faltas = null,
  linhaDoTempo = [], ecos = [], presenca = null } = {}) {
  const encerrada = missaoEncerrada(mundo);
  const { lugar, opcoes } = opcoesDaCena(mundo, { desfecho, heroi, extras, presenca });
  return {
    titulo,
    encerrada,
    contrato: conferirContrato(mundo),
    cena: {
      lugar: lugarDaCena(mundo),
      direcao: linhaDeDirecao(mundo, { desfecho }),
      vitais: vitaisDaCena(mundo, { xp }),
      recursos: recursosDoTurno(mundo),
      emCombate: inimigosEmCombate(mundo).length > 0,
      alvo: (() => { const i = inimigosEmCombate(mundo); return i.length ? comArtigo(i[0]) : ""; })(),
    },
    opcoes: { lugar, lista: opcoes },
    missao: { objetivo: String((mundo && mundo.objetivo) || ""), marcos: marcosDaMissao(mundo, faltas), temMapa: Boolean(mundo && mundo.mapa) },
    diario: diarioDaMissao(mundo, { linhaDoTempo, ecos }),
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

const ABAS = [["missao", "Missão"], ["mochila", "Mochila"], ["tecnicas", "Árvore"], ["diario", "Diário"]];

// Monta (uma vez) o esqueleto da tela no host. Os nós de presença nascem marcados com data-presenca e só existem na
// sala; todo o resto é idêntico. Os ids são por instância (`prefixo`), as classes são as do componente (mt-*) mais as
// que a missão-modelo já estiliza, para o CSS da etapa 3 prender em `.missao-tela`, nunca em #jogo/#grupo-mesa.
export function montarTelaMissao(host, { prefixo = "mt", sala = false } = {}) {
  const el = fabrica(host.ownerDocument);
  const id = (nome) => prefixo + "-" + nome;
  host.replaceChildren();
  host.classList.add("missao-tela", "tela-jogo");
  host.dataset.modo = sala ? "sala" : "solo";
  const folhas = el("nav", { className: "jogo-folhas", attrs: { "aria-label": "Painéis da missão" } },
    ABAS.map(([aba, rotulo]) => el("button", { type: "button", className: "jogo-folha-botao", textContent: rotulo, dados: { folhaAba: id("tab-" + aba) }, attrs: { "aria-controls": id("painel-" + aba) } })));
  const cena = el("section", { className: "cena mt-cena", attrs: { "aria-label": "Situação atual" } }, [
    el("p", { className: "cena-local mt-lugar" }),
    el("p", { className: "cena-objetivo mt-direcao", tabIndex: 0, attrs: { role: "button", title: "Ver a missão" } }),
  ]);
  const presencaCena = sala ? el("div", { className: "mt-presenca", dados: { presenca: "jogadores" }, attrs: { role: "list", "aria-label": "Quem está na mesa" } }) : null;
  const estado = el("div", { className: "cena-estado mt-estado", attrs: { "aria-live": "polite" } });
  const combate = el("div", { className: "cena-combate mt-combate", hidden: true, attrs: { "aria-live": "polite" } });
  const log = el("div", { className: "log-moldura" }, [el("div", { className: "mt-log", id: id("log"), tabIndex: 0, attrs: { role: "log", "aria-label": "Narração da missão", "aria-live": "polite" } })]);
  const fim = el("div", { className: "fim-missao mt-fim", hidden: true, attrs: { role: "status" } }, [el("p", { className: "mt-fim-texto" }), el("div", { className: "fim-missao-acoes mt-fim-acoes" })]);
  const campo = el("textarea", { id: id("texto"), className: "mt-texto", rows: 1, maxLength: 1500, placeholder: "O que você faz?", attrs: { "aria-describedby": id("dica") } });
  const form = el("form", { className: "mt-acao" }, [
    el("p", { className: "acao-aviso mt-aviso", hidden: true, attrs: { role: "status", "aria-live": "polite" } }),
    el("p", { className: "mt-turno", hidden: true }),
    el("div", { className: "golpes mt-golpes", hidden: true }, [el("div", { className: "golpes-lista", attrs: { role: "group", "aria-label": "Ações de combate" } })]),
    el("div", { className: "mt-tecnicas", id: id("tecnicas-cena"), attrs: { role: "group", "aria-label": "Técnicas disponíveis" } }),
    el("div", { className: "acao-campo" }, [
      el("label", { htmlFor: id("texto"), className: "visually-hidden", textContent: "Sua ação" }), campo,
      el("p", { id: id("dica"), className: "acao-dica visually-hidden", textContent: "Enter envia · Shift+Enter quebra a linha. Escreva como numa conversa; o Mestre decide se há teste." }),
      // (b) Na sala o mesmo botão diz Marcar pronto / Desmarcar: o rótulo é da presença, o lugar e o envio não.
      el("button", { type: "submit", className: "mt-agir", textContent: "Agir", dados: { rotuloEnvio: "" } }),
    ]),
    ...(sala ? [el("p", { className: "grupo-status mt-faltam", dados: { presenca: "faltam" }, attrs: { role: "status", "aria-live": "polite" } }),
      el("div", { className: "acao-botoes mt-sala-botoes", dados: { presenca: "narrarAgora" } })] : []),
  ]);
  const tablist = el("div", { attrs: { role: "tablist", "aria-label": "Painéis da missão" } });
  const paineis = ABAS.map(([aba, rotulo], i) => {
    tablist.append(el("button", { type: "button", id: id("tab-" + aba), textContent: rotulo, attrs: { role: "tab", "aria-controls": id("painel-" + aba), "aria-selected": String(!i) } }));
    return el("div", { id: id("painel-" + aba), className: "mt-painel-" + aba, hidden: i > 0, attrs: { role: "tabpanel", "aria-labelledby": id("tab-" + aba) } });
  });
  paineis[0].append(
    el("h3", { className: "atalhos-titulo", id: id("atalhos-rotulo"), textContent: "O que fazer agora" }),
    el("div", { className: "atalhos mt-opcoes" }, [el("div", { className: "atalhos-lista", attrs: { role: "group", "aria-labelledby": id("atalhos-rotulo") } })]),
    el("p", { className: "mt-objetivo" }),
    el("section", { className: "mt-mapa", attrs: { "aria-label": "Mapa da missão" } }),
    el("ul", { className: "marcos mt-marcos", attrs: { "aria-label": "Marcos da missão" } }),
  );
  const coluna = el("div", { className: "coluna-log" }, [folhas, cena, ...(presencaCena ? [presencaCena] : []), estado, combate, log, fim, form]);
  const painel = el("div", { className: "coluna-painel" }, [el("button", { type: "button", className: "folha-fechar fechar-x", textContent: "×", dados: { folhaFechar: "" }, attrs: { "aria-label": "Fechar o painel" } }), tablist, ...paineis]);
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

function botaoDeOpcao(el, o, travado) {
  const b = el("button", { type: "button", className: "atalho", title: o.rotulo + (o.nota ? " (" + o.nota + ")" : ""), disabled: Boolean(travado) && o.tipo !== "mochila",
    dados: { tipo: o.tipo }, attrs: { "aria-label": o.rotulo } }, [el("span", { textContent: o.rotulo }), ...(o.nota ? [el("small", { textContent: o.nota, attrs: { "aria-hidden": "true" } })] : [])]);
  if (o.generica) b.dataset.generica = "1";
  if (o.custaPe) b.dataset.custaPe = "1";
  if (o.desfecho) b.classList.add("atalho-desfecho");
  if (o.tipo === "encerrar") b.classList.add("atalho-encerrar");
  if (o.tipo === "viagem") b.classList.add("atalho-viagem");
  if (o.tipo === "voto") b.setAttribute("aria-pressed", String(Boolean(o.marcado)));
  return b;
}

// Desenha o modelo. `eventos`: preencher(texto) [rascunho e técnica], enviar(texto) [Agir/Pronto], votar(id),
// abrirMochila(), abrirMissao(), encerrar(), rumo(), viajar(opcao), tecnicas(barra, campo) [a barra 348 da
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
  const v = modelo.cena.vitais;
  const estado = parte(raiz, "mt-estado");
  estado.dataset.critico = v && v.critico ? "true" : "false";
  estado.replaceChildren(...(v ? [
    medidor(el, "vida", "Vida", v.vida, v.vidaMax, v.encerrada ? "vida cheia ao sair" : (v.vidaTemp ? "+" + v.vidaTemp + " temp." : "")),
    ...(v.peMax ? [medidor(el, "pe", "PE", v.pe, v.peMax)] : []),
    ...(v.xp ? [medidor(el, "xp", "XP", v.xp.xp, v.xp.proximo, v.xp.nivel ? "até o nível " + v.xp.nivel : "")] : []),
    ...(v.condicoes.length ? [el("ul", { className: "hud-condicoes", attrs: { "aria-label": "Condições" } }, v.condicoes.map((c) => el("li", { className: "cena-condicao", textContent: c })))] : []),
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
  const botoes = modelo.opcoes.lista.map((o) => {
    const b = botaoDeOpcao(el, o, ocupado || (o.tipo === "voto" ? false : !modelo.acao.habilitado && o.tipo === "rascunho"));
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
  listaGolpes.replaceChildren(...(naCena ? botoes : []));
  golpes.hidden = !naCena || !botoes.length;
  listaMissao.replaceChildren(...(naCena ? [] : botoes));
  if (!naCena && !botoes.length && !modelo.encerrada) {
    listaMissao.append(el("p", { className: "muted atalhos-vazio", textContent: "Sem ideias prontas nesta cena. Escreva o que você faz; elas surgem quando aparece alguém para conversar, um caminho ou um inimigo." }));
  }
  // Barra de técnicas (348/360) nos dois modos; some quando a missão acaba.
  const barra = parte(raiz, "mt-tecnicas");
  if (modelo.encerrada || !modelo.acao.habilitado) barra.replaceChildren();
  else if (typeof eventos.tecnicas === "function") eventos.tecnicas(barra, campo);
  // Ação
  const form = parte(raiz, "mt-acao");
  form.hidden = modelo.encerrada;
  const agir = parte(raiz, "mt-agir");
  agir.textContent = modelo.acao.rotulo;
  agir.disabled = !modelo.acao.habilitado || ocupado;
  agir.title = modelo.acao.motivo;
  campo.disabled = Boolean(modelo.presenca && modelo.presenca.pronto.marcado);
  if (!form.dataset.ligado) {
    form.dataset.ligado = "1";
    form.addEventListener("submit", (e) => { e.preventDefault(); if (!agir.disabled && eventos.enviar) eventos.enviar(campo.value); });
    direcao.addEventListener("click", () => eventos.abrirMissao && eventos.abrirMissao());
  }
  // Missão (futuro)
  parte(raiz, "mt-objetivo").textContent = modelo.missao.objetivo;
  parte(raiz, "mt-marcos").replaceChildren(...modelo.missao.marcos.map((m) => el("li", {
    dados: { feito: String(m.feito), ...(m.pulado ? { pulado: "true" } : {}), ...(m.final ? { final: "true" } : {}) },
    textContent: m.rotulo + (m.pulado ? ": pulado" : "") + (m.falta ? " · Falta: " + m.falta : "") })));
  // Diário (passado)
  const diario = parte(raiz, "mt-painel-diario");
  diario.replaceChildren(...modelo.diario.flatMap((s) => [el("h3", { textContent: s.titulo }),
    s.itens.length ? el("div", { className: "diario-folha", dados: { secao: s.id } }, s.itens.map((t) => el("p", { textContent: t }))) : el("p", { className: "muted", textContent: s.vazio || "" })]));
  // Fim
  const fim = parte(raiz, "mt-fim");
  fim.hidden = !modelo.encerrada;
  // Presença (só a sala): a lista fechada PRESENCA.
  desenharPresenca(raiz, el, modelo.presenca, eventos);
  return raiz;
}

function desenharPresenca(raiz, el, p, eventos) {
  const nos = raiz.querySelectorAll("[data-presenca]");
  nos.forEach((n) => { n.hidden = !p; });
  if (!p) return;
  const faixa = (j) => el("div", { className: "grupo-heroi" + (j.voce ? " voce" : "") + (j.pronto ? " pronto" : "") + (j.vez ? " vez" : ""), attrs: { role: "listitem" } }, [
    el("p", { className: "grupo-heroi-nome", textContent: (j.voce ? "Você" : j.nome) + (j.anfitriao ? " · anfitrião" : "") }),
    el("p", { className: "grupo-selo", textContent: p.pausa ? "Na mesa" : (j.pronto ? "Pronto" : "Escrevendo…") }),
    ...(j.vidaMax ? [el("p", { className: "muted", textContent: j.vida + "/" + j.vidaMax + " PV" + (j.frente ? " · " + j.frente : "") })] : []),
  ]);
  const naCena = raiz.querySelector(".mt-presenca");
  if (naCena) naCena.replaceChildren(...p.jogadores.map(faixa));
  const faltam = raiz.querySelector(".mt-faltam");
  if (faltam) {
    faltam.textContent = [...p.avisos, p.pausa ? "A partida está pausada. Tudo ficou salvo." : (p.faltam.length
      ? "Faltam " + p.faltam.length + " de " + p.jogadores.length + ": " + p.faltam.join(", ") + "." : "Todos prontos.")].join(" ");
  }
  const botoes = raiz.querySelector(".mt-sala-botoes");
  if (botoes) {
    const b = (rotulo, fn, visivel) => (visivel ? el("button", { type: "button", className: "botao-contorno", textContent: rotulo, onclick: () => fn && fn() }) : null);
    botoes.replaceChildren(...[b("Narrar agora", eventos.narrar, p.narrarAgora), b(p.pausa ? "Retomar" : "Pausar", eventos.pausar, p.encerrarParaTodos || p.pausa),
      b("Sair da mesa", eventos.sair, p.sair)].filter(Boolean));
  }
}
