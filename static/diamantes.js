// Compra de Diamantes com Pix (aba Diamantes da Loja). docs/pagamentos.md, passo 3.
//
// O navegador só escolhe o pacote e mostra o Pix. Preço, quantidade e aprovação vêm do servidor;
// o crédito só acontece quando o servidor confirma o pagamento com o Mercado Pago.
// API: window.rpgDiamantes.montar(host, { api, aoCreditar, avisar })
(function () {
  const reais = (cents) => (cents / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
  const FINAIS = { aprovado: true, recusado: true, cancelado: true, expirado: true, reembolsado: true, revisao: true };
  const estados = new WeakMap();

  function h(tag, classe, texto) {
    const n = document.createElement(tag);
    if (classe) n.className = classe;
    if (texto != null) n.textContent = texto;
    return n;
  }
  function botao(texto, classe, aoClicar) {
    const b = h("button", classe, texto);
    b.type = "button";
    b.addEventListener("click", aoClicar);
    return b;
  }
  function novaChave() {
    return (window.crypto && crypto.randomUUID) ? crypto.randomUUID() : String(Date.now()) + Math.random().toString(16).slice(2);
  }

  async function montar(host, op) {
    const est = estados.get(host) || { tela: "pacotes" };
    estados.set(host, est);
    est.op = op;
    if (!est.vitrine) {
      host.replaceChildren(h("p", "loja-nota", "Carregando os pacotes…"));
      try {
        est.vitrine = await op.api("/api/diamantes/pacotes");
      } catch (erro) {
        host.replaceChildren(h("p", "loja-nota", "Não foi possível carregar os pacotes agora."));
        return;
      }
    }
    desenhar(host);
  }

  function desenhar(host) {
    const est = estados.get(host);
    clearTimeout(est.timer);
    if (est.tela === "pix" && est.pedido) return telaPix(host, est);
    if (est.tela === "dados" && est.pacote) return telaDados(host, est);
    return telaPacotes(host, est);
  }

  // ------------------------------------------------------------------ pacotes
  function escolher(host, est, p) {
    est.pacote = p;
    est.tela = "dados";
    est.erro = "";
    desenhar(host);
  }

  function dataCurta(segundos) {
    return new Date(segundos * 1000).toLocaleDateString("pt-BR", { day: "2-digit", month: "long" });
  }

  // Ofertas especiais no topo: o Pro (30 dias, sem renovação automática) e o Pacote Inicial (uma vez).
  function destaques(host, est) {
    const v = est.vitrine;
    const conta = v.conta || {};
    const caixa = h("div", "dia-destaques");
    const pro = v.pacotes.find((p) => p.tipo === "pro");
    if (pro) {
      const card = h("section", "dia-destaque dia-pro");
      card.append(h("p", "dia-selo", "Plano Pro"), h("p", "dia-titulo", reais(pro.precoCents) + " por " + pro.proDias + " dias"));
      const lista = h("ul", "dia-beneficios");
      [pro.diamantes + " Diamantes na hora", "Turnos sem teto por dia", "Selo Pro no topo", "Apoia o desenvolvimento do jogo"]
        .forEach((b) => lista.append(h("li", null, b)));
      card.append(lista);
      if (conta.proAte) card.append(h("p", "dia-ativo", "Seu Pro vale até " + dataCurta(conta.proAte) + ". Renovar soma mais " + pro.proDias + " dias."));
      card.append(h("p", "dia-letra", "Pago no Pix, sem renovação automática: nada é cobrado sem você pedir."));
      const b = botao(conta.proAte ? "Renovar com Pix" : "Assinar 30 dias com Pix", "", () => escolher(host, est, pro));
      b.disabled = !v.ativo;
      card.append(b);
      caixa.append(card);
    }
    const inicial = v.pacotes.find((p) => p.tipo === "inicial");
    if (inicial && !conta.inicialComprado) {
      const card = h("section", "dia-destaque dia-inicial");
      card.append(h("p", "dia-selo", "Uma vez por conta"), h("p", "dia-titulo", inicial.nome + " · " + reais(inicial.precoCents)));
      const lista = h("ul", "dia-beneficios");
      [inicial.diamantes + " Diamantes", "Dados do Farol de Véspera (exclusivo: não se vendem por Diamantes)"]
        .forEach((b) => lista.append(h("li", null, b)));
      card.append(lista);
      const b = botao("Comprar com Pix", "", () => escolher(host, est, inicial));
      b.disabled = !v.ativo;
      card.append(b);
      caixa.append(card);
    }
    return caixa;
  }

  function telaPacotes(host, est) {
    const v = est.vitrine;
    const caixa = h("div", "dia");
    caixa.append(h("p", "loja-nota", "Diamantes só compram visuais: nenhum número do jogo. Também vêm jogando, em missões e atos de saga."));
    if (!v.ativo) {
      caixa.append(h("p", "dia-fechado", "A compra de Diamantes ainda não abriu. Por enquanto, eles vêm só jogando."));
    }
    caixa.append(destaques(host, est), h("p", "inv-bloco-titulo", "Diamantes avulsos"));
    const grade = h("ul", "dia-pacotes");
    v.pacotes.filter((p) => (p.tipo || "diamantes") === "diamantes").forEach((p) => {
      const li = h("li", "dia-pacote");
      const icone = document.createElement("img");
      icone.src = "/static/art/moeda-diamante.svg";
      icone.alt = "";
      icone.width = 44;
      icone.height = 44;
      li.append(icone, h("p", "dia-nome", p.nome), h("p", "dia-qtd", p.diamantes.toLocaleString("pt-BR") + " Diamantes"),
        h("p", "dia-preco", reais(p.precoCents)));
      const b = botao("Comprar com Pix", "botao-contorno", () => escolher(host, est, p));
      b.disabled = !v.ativo;
      b.setAttribute("aria-label", "Comprar " + p.nome + ", " + p.diamantes + " Diamantes, por " + reais(p.precoCents) + " com Pix");
      li.append(b);
      grade.append(li);
    });
    caixa.append(grade, h("p", "dia-letra", v.aviso || ""));
    host.replaceChildren(caixa);
  }

  // ------------------------------------------------------------------ e-mail e maioridade
  function telaDados(host, est) {
    const p = est.pacote;
    const form = h("form", "dia dia-form");
    form.append(h("p", "inv-bloco-titulo", p.nome + " · " + p.diamantes.toLocaleString("pt-BR") + " Diamantes · " + reais(p.precoCents)));
    const rotEmail = h("label", "dia-campo", "E-mail para o recibo (pedimos só na primeira compra)");
    const email = h("input");
    email.type = "email";
    email.autocomplete = "email";
    email.value = est.email || "";
    rotEmail.append(email);
    const rotIdade = h("label", "dia-check");
    const idade = h("input");
    idade.type = "checkbox";
    idade.checked = Boolean(est.maioridade);
    rotIdade.append(idade, document.createTextNode(" Tenho 18 anos ou mais, ou a autorização de um responsável."));
    const erro = h("p", "dia-erro", est.erro || "");
    erro.setAttribute("role", "alert");
    const enviar = h("button", "", "Gerar Pix");
    enviar.type = "submit";
    const voltar = botao("Voltar", "botao-secundario", () => { est.tela = "pacotes"; desenhar(host); });
    const acoes = h("div", "dia-acoes");
    acoes.append(enviar, voltar);
    form.append(rotEmail, rotIdade, erro, acoes);
    form.addEventListener("submit", async (evento) => {
      evento.preventDefault();
      est.email = email.value.trim();
      est.maioridade = idade.checked;
      est.chave = est.chave || novaChave(); // a mesma chave se o clique se repetir: nunca dois pedidos
      enviar.disabled = true;
      enviar.textContent = "Gerando…";
      try {
        est.pedido = await est.op.api("/api/diamantes/pedidos", {
          method: "POST",
          body: JSON.stringify({ pacote: p.id, metodo: "pix", chave: est.chave, email: est.email, maioridade: est.maioridade }),
        });
        est.tela = "pix";
        est.chave = "";
      } catch (e) {
        est.erro = e.message;
        if (e.status && e.status !== 503) est.chave = ""; // erro de dado: a próxima tentativa é outro pedido
      }
      desenhar(host);
    });
    host.replaceChildren(form);
    (est.erro && /mail/i.test(est.erro) ? email : (email.value ? idade : email)).focus();
  }

  // ------------------------------------------------------------------ Pix
  function telaPix(host, est) {
    const pedido = est.pedido;
    const caixa = h("div", "dia dia-pix");
    caixa.setAttribute("aria-live", "polite");
    caixa.append(h("p", "inv-bloco-titulo", pedido.pacote + " · " + pedido.diamantes.toLocaleString("pt-BR") + " Diamantes · " + reais(pedido.totalCents)));
    if (pedido.status === "aprovado") {
      const extra = { pro: " Seu Pro está ativo.", inicial: " Os Dados do Farol de Véspera estão na sua coleção (aba Dados)." }[pedido.tipo] || "";
      est.vitrine = null; // a vitrine muda (validade do Pro, Pacote Inicial já comprado)
      caixa.append(h("p", "dia-ok", "Pagamento confirmado! +" + pedido.diamantes.toLocaleString("pt-BR") + " Diamantes na sua conta." + extra),
        botao("Ver os visuais", "", () => { est.tela = "pacotes"; est.pedido = null; est.op.aoVerVisuais && est.op.aoVerVisuais(); montar(host, est.op); }));
      if (!est.creditado) { est.creditado = pedido.id; est.op.aoCreditar && est.op.aoCreditar(); }
      return host.replaceChildren(caixa);
    }
    if (FINAIS[pedido.status]) {
      const texto = {
        expirado: "O Pix venceu sem pagamento. Nada foi cobrado.",
        cancelado: "O pedido foi cancelado. Nada foi cobrado.",
        recusado: "O pagamento foi recusado. Nada foi cobrado.",
        revisao: "Recebemos o aviso do pagamento, mas ele precisa de uma conferência manual. Os Diamantes entram assim que for conferido.",
        reembolsado: "Este pagamento foi devolvido.",
      }[pedido.status];
      caixa.append(h("p", "dia-erro", texto), botao("Voltar aos pacotes", "botao-secundario", () => { est.tela = "pacotes"; est.pedido = null; desenhar(host); }));
      return host.replaceChildren(caixa);
    }
    const pix = pedido.pix || {};
    if (pix.qr && String(pix.qr).startsWith("data:image/")) {
      const img = document.createElement("img");
      img.className = "dia-qr";
      img.src = pix.qr;
      img.alt = "QR Code do Pix de " + reais(pedido.totalCents);
      caixa.append(img);
    }
    caixa.append(h("p", "dia-passo", "Abra o app do seu banco, escolha Pix e leia o QR Code ou cole o código abaixo."));
    if (pix.copiaECola) {
      const codigo = h("textarea", "dia-codigo");
      codigo.readOnly = true;
      codigo.rows = 3;
      codigo.value = pix.copiaECola;
      codigo.setAttribute("aria-label", "Código Pix copia e cola");
      const copiar = botao("Copiar código Pix", "", async () => {
        try { await navigator.clipboard.writeText(pix.copiaECola); copiar.textContent = "Copiado!"; }
        catch (e) { codigo.select(); document.execCommand && document.execCommand("copy"); copiar.textContent = "Copiado!"; }
        setTimeout(() => { copiar.textContent = "Copiar código Pix"; }, 2500);
      });
      caixa.append(codigo, copiar);
    }
    const restante = h("p", "dia-prazo");
    caixa.append(restante, h("p", "dia-espera", "Aguardando o pagamento… os Diamantes entram sozinhos quando o banco confirmar."),
      botao("Voltar aos pacotes", "botao-secundario", () => { est.tela = "pacotes"; est.pedido = null; desenhar(host); }));
    host.replaceChildren(caixa);
    const prazo = () => {
      const s = Math.max(0, Math.round(((pix.expiraEm || 0) * 1000 - Date.now()) / 1000));
      restante.textContent = pix.expiraEm ? "Vale por mais " + Math.floor(s / 60) + " min " + String(s % 60).padStart(2, "0") + " s." : "";
    };
    prazo();
    const relogio = setInterval(() => { if (!host.isConnected || est.tela !== "pix") return clearInterval(relogio); prazo(); }, 1000);
    // Pergunta ao NOSSO servidor a cada 5 s (ele consulta o Mercado Pago no máximo a cada 10 s).
    est.timer = setTimeout(async () => {
      clearInterval(relogio);
      if (!host.isConnected || est.tela !== "pix" || !est.pedido) return;
      try { est.pedido = await est.op.api("/api/diamantes/pedidos/" + encodeURIComponent(pedido.id)); } catch (e) { /* tenta de novo */ }
      desenhar(host);
    }, 5000);
  }

  window.rpgDiamantes = { montar };
})();
