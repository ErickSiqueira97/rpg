// Forja do herói (cartão 122, Missão 34 do Astra): a evolução da arma e as pedras da conta, na aba Mochila do hub.
// O servidor é o juiz (GET/POST /api/personagens/{id}/evolucao, app/rotas_evolucao.py): travas de nível e rank,
// custo, saldos e o motivo de não poder chegam prontos. Aqui só se desenha e se pede. Nenhum caminho fala de
// Diamante: a evolução se ganha jogando (Pedra de Evolução em missão concluída) e se paga com Runas e pedras.
// Baixado só com o herói aberto (fora da primeira tela); o CSS (static/evolucao.css) vem junto, aqui.
//   montar(host, personagemId, aoMudar) → Promise

const rotuloRunas = (n) => n + (Number(n) === 1 ? " Runa" : " Runas");
const rotuloPedras = (n) => n + (Number(n) === 1 ? " Pedra de Evolução" : " Pedras de Evolução");
const comSinal = (n) => (n >= 0 ? "+" : "−") + Math.abs(n);

function h(tag, props, filhos) {
  const el = Object.assign(document.createElement(tag), props || {});
  (filhos || []).forEach((f) => f && el.append(f));
  return el;
}

function marcar(el, nome, valor) {
  el.setAttribute(nome, valor);
  return el;
}

let cssPronto = null;
function carregarCss() {
  cssPronto = cssPronto || new Promise((pronto, falhou) => {
    const link = h("link", { rel: "stylesheet", href: "/static/evolucao.css?v=1" });
    link.onload = pronto;
    link.onerror = () => { cssPronto = null; link.remove(); falhou(new Error("A forja não abriu agora.")); };
    document.head.append(link);
  });
  return cssPronto;
}

function pedir(caminho, corpo) {
  return window.api(caminho, corpo ? { method: "POST", body: JSON.stringify(corpo) } : undefined);
}

function linhaDasPedras(dados) {
  const pedras = dados.pedras;
  const dia = pedras.doDia
    ? "A de hoje já caiu: a próxima pode cair amanhã."
    : "A de hoje ainda pode cair numa missão concluída.";
  const topo = h("p", { className: "forja-pedra" }, [
    marcar(h("span", { className: "forja-gema", textContent: "◆" }), "aria-hidden", "true"),
    h("strong", { textContent: rotuloPedras(pedras.evolucao) }),
    h("span", { className: "forja-dia", textContent: dia }),
  ]);
  const elementais = marcar(h("ul", { className: "forja-elementais" },
    pedras.elementais.map((p) => h("li", { className: p.quantidade ? "" : "forja-sem", textContent: p.nome + " " + p.quantidade }))),
  "aria-label", "Pedras elementais da conta");
  return [topo, elementais];
}

function barra(passos, total) {
  const el = h("div", { className: "forja-barra" });
  el.setAttribute("role", "meter");
  el.setAttribute("aria-valuemin", "0");
  el.setAttribute("aria-valuemax", String(total));
  el.setAttribute("aria-valuenow", String(passos));
  el.setAttribute("aria-label", passos + " de " + total + " passos de evolução");
  el.style.setProperty("--forja-feito", String(passos / total));
  return el;
}

function comparar(arma) {
  const a = arma.antes;
  const d = arma.depois;
  const dl = h("dl", { className: "forja-comparar" });
  const linha = (rotulo, antes, depois) => dl.append(h("div", {}, [
    h("dt", { textContent: rotulo }), h("dd", { textContent: antes }),
    h("dd", { className: "forja-depois", textContent: depois == null ? "" : "→ " + depois }),
  ]));
  linha("Ataque", comSinal(a.ataque), d ? comSinal(d.ataque) : null);
  linha("Dano", comSinal(a.dano), d ? comSinal(d.dano) : null);
  if (d && d.nome !== a.nome) linha("Nome", a.nome, d.nome);
  if (d && d.vagas > arma.vagas) linha("Encaixes", String(arma.vagas), String(d.vagas));
  return dl;
}

function blocoEncaixes(arma, dados, agir) {
  if (!arma.vagas) return null;
  const tem = (dados.pedras.elementais || []).filter((p) => p.quantidade > 0);
  const lista = h("ul", { className: "forja-encaixes" });
  for (let vaga = 0; vaga < arma.vagas; vaga++) {
    const atual = arma.encaixes[vaga];
    const usados = arma.encaixes.filter((e, i) => i !== vaga).map((e) => e.elemento);
    const opcoes = tem.filter((p) => p.id !== (atual && atual.elemento) && !usados.includes(p.id));
    const item = h("li", {}, [h("span", { className: "forja-vaga", textContent: atual ? "Pedra de " + atual.nome + ": +1d4 no acerto" : "Encaixe vazio" })]);
    opcoes.forEach((p) => {
      const b = h("button", { type: "button", className: "botao-contorno", textContent: (atual ? "Trocar por " : "Encaixar ") + p.nome + " · " + rotuloRunas(dados.custoEncaixe) });
      b.addEventListener("click", () => agir("encaixe", { arma: arma.id, elemento: p.id, vaga }, {
        titulo: (atual ? "Trocar a pedra de " + atual.nome + "?" : "Encaixar a pedra de " + p.nome + "?"),
        texto: (atual ? "A pedra de " + atual.nome + " se desfaz na troca. " : "") + "Custa " + rotuloRunas(dados.custoEncaixe) + " e a pedra.",
        confirmar: (atual ? "Trocar" : "Encaixar") + " · " + rotuloRunas(dados.custoEncaixe),
      }, b));
      item.append(b);
    });
    if (!atual && !opcoes.length) item.append(h("span", { className: "forja-nota", textContent: "Pedra elemental cai em missão longa ou de chefe." }));
    lista.append(item);
  }
  return lista;
}

function cartaoDaArma(arma, dados, agir) {
  const a = arma.antes;
  const selo = h("span", { className: "forja-selo", textContent: a.rotulo });
  if (a.nivel >= 2 || a.grau > 1) selo.dataset.conquista = "";
  const partes = [
    h("header", { className: "forja-arma-topo" }, [h("h5", { textContent: a.nome }), selo]),
    barra((a.grau - 1) * 4 + a.nivel - 1, 19),
    comparar(arma),
  ];
  if (a.marcas && a.marcas.length) partes.push(h("p", { className: "forja-nota", textContent: a.marcas.join(" · ") }));
  if (arma.teto) {
    partes.push(h("p", { className: "forja-nota", textContent: arma.motivo }));
  } else {
    const custo = arma.custo;
    partes.push(h("p", { className: "forja-custo", textContent: "Próximo passo (" + arma.depois.rotulo + "): " + rotuloRunas(custo.runas) + " e " + rotuloPedras(custo.pedras) + ". Você tem " + rotuloRunas(arma.saldo.runas) + " e " + rotuloPedras(arma.saldo.pedras) + "." }));
    if (arma.podeEvoluir && !dados.emMissao) {
      const b = h("button", { type: "button", className: "botao-selo", textContent: "Evoluir · " + rotuloRunas(custo.runas) });
      b.addEventListener("click", () => agir("arma", { arma: arma.id }, {
        titulo: "Evoluir " + a.nome + "?",
        texto: a.rotulo + " → " + arma.depois.rotulo + ". Custa " + rotuloRunas(custo.runas) + " e " + rotuloPedras(custo.pedras) + ". A evolução não se desfaz.",
        confirmar: "Evoluir · " + rotuloRunas(custo.runas),
      }, b));
      partes.push(b);
    } else {
      partes.push(h("p", { className: "forja-falta", textContent: dados.emMissao ? "A forja fica na cidade: termine a missão em andamento para evoluir." : arma.motivo }));
    }
  }
  const encaixes = blocoEncaixes(arma, dados, agir);
  if (encaixes) partes.push(encaixes);
  const cartao = h("article", { className: "forja-arma" }, partes);
  if (arma.equipada) cartao.dataset.equipada = "";
  return cartao;
}

function desenhar(host, dados, agir) {
  const titulo = h("h4", { id: "forja-titulo", textContent: "Forja" });
  const aviso = marcar(h("p", { className: "forja-aviso" }), "role", "status");
  const armas = dados.armas.length
    ? dados.armas.map((arma) => cartaoDaArma(arma, dados, agir))
    : [h("p", { className: "forja-nota", textContent: "Sem arma na Mochila: a forja evolui a arma do herói." })];
  host.replaceChildren(titulo, ...linhaDasPedras(dados), ...armas, aviso);
  host.setAttribute("aria-labelledby", "forja-titulo");
  host.hidden = false;
}

export async function montar(host, personagemId, aoMudar) {
  if (!host) return;
  if (!personagemId) { host.hidden = true; return; }
  host.dataset.heroi = personagemId;
  const [dados] = await Promise.all([pedir("/api/personagens/" + personagemId + "/evolucao"), carregarCss()]);
  if (host.dataset.heroi !== personagemId) return; // trocou de herói no meio
  const agir = async (tipo, corpo, confirmacao, botao) => {
    if (window.rpgConfirmar && !(await window.rpgConfirmar(confirmacao))) return;
    botao.disabled = true;
    try {
      const r = await pedir("/api/personagens/" + personagemId + "/evolucao/" + tipo, { ...corpo, chave: tipo + "-" + Date.now() });
      desenhar(host, r.evolucao, agir);
      host.querySelector(".forja-aviso").textContent = (r.linhas || []).join(" ");
      if (aoMudar) aoMudar();
    } catch (erro) {
      botao.disabled = false;
      const aviso = host.querySelector(".forja-aviso");
      if (aviso) aviso.textContent = erro.message;
    }
  };
  desenhar(host, dados, agir);
}
