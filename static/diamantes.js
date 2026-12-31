// Compra de Diamantes com Pix ou cartão (aba Diamantes da Loja). docs/pagamentos.md, passos 3 e 5.
//
// O navegador só escolhe o pacote e mostra o Pix. Preço, quantidade e aprovação vêm do servidor;
// o crédito só acontece quando o servidor confirma o pagamento com o Mercado Pago.
// Cartão: o formulário é o Card Payment Brick do próprio Mercado Pago; aqui só passa o token de uso único.
// API: window.rpgDiamantes.montar(host, { api, aoCreditar, avisar })
(function () {
  const reais = (cents) => (cents / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
  const FINAIS = { aprovado: true, recusado: true, cancelado: true, expirado: true, reembolsado: true, revisao: true, em_contestacao: true };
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
  // Clipboard moderno; se o navegador recusar, seleciona o texto e tenta o comando antigo.
  async function copiarTexto(texto, campo) {
    try {
      if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(texto); return true; }
    } catch (e) { /* cai no plano B */ }
    campo.focus();
    campo.select();
    campo.setSelectionRange(0, texto.length);
    try { return Boolean(document.execCommand && document.execCommand("copy")); } catch (e) { return false; }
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
    if (est.tela !== "cartao") desmontarBrick(est);
    if (est.tela === "pix" && est.pedido) return telaPix(host, est);
    if (est.tela === "cartao" && est.pacote) return telaCartao(host, est);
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

  // Benefícios do Pro que dependem da configuração do servidor (UX5-01): nada de promessa que a regra
  // não cumpre. O Pro tem o próprio limite de turnos com narrador (NARRADOR_TURNOS_IA_DIA_PRO, 0 = sem teto).
  function beneficiosDaRegra(regras) {
    const r = regras || {};
    const saida = [];
    const pro = Number(r.turnosIaDiaPro) || 0;
    const geral = Number(r.turnosIaDia) || 0;
    if (pro <= 0 && geral > 0) saida.push("Turnos com narrador sem limite diário");
    else if (pro > geral && geral > 0) saida.push(pro + " turnos com narrador por dia (no grátis, " + geral + ")");
    if (r.personagensPro > 1) saida.push("Até " + r.personagensPro + " heróis ativos ao mesmo tempo");
    return saida;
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
      [pro.diamantes + " Diamantes na hora", ...beneficiosDaRegra(v.regras), "Selo Pro no topo", "Apoia o desenvolvimento do jogo"]
        .forEach((b) => lista.append(h("li", null, b)));
      card.append(lista);
      const turnos = (v.regras || {}).turnosIaDia;
      const turnosPro = Number((v.regras || {}).turnosIaDiaPro) || 0;
      if (turnos > 0 && turnosPro > 0 && turnosPro <= turnos) card.append(h("p", "dia-letra", "O limite de " + turnosPro + " turnos com narrador por dia vale também no Pro."));
      if (conta.proAte) card.append(h("p", "dia-ativo", "Seu Pro vale até " + dataCurta(conta.proAte) + ". Renovar soma mais " + pro.proDias + " dias."));
      // Cartão 200 (R10): o "Pix ou cartão à vista" fica uma vez só, no pé da aba (aviso do servidor).
      card.append(h("p", "dia-letra", "Sem renovação automática: nada é cobrado sem você pedir."));
      const b = botao(conta.proAte ? "Comprar mais " + pro.proDias + " dias de Pro" : "Comprar " + pro.proDias + " dias de Pro", "botao-contorno", () => escolher(host, est, pro));
      b.disabled = !v.ativo;
      if (!v.ativo) b.setAttribute("aria-describedby", "dia-fechado"); // UX5-06: o motivo escrito ao lado
      card.append(b);
      caixa.append(card);
    }
    const inicial = v.pacotes.find((p) => p.tipo === "inicial");
    if (inicial && !conta.inicialComprado) {
      const card = h("section", "dia-destaque dia-inicial");
      // Cartão 204: o destaque do Inicial é a etiqueta de canto; o botão é o mesmo contorno do Pro e dos pacotes.
      card.append(h("span", "dia-etiqueta", "Inicial"), h("p", "dia-selo", "Uma vez por conta"), h("p", "dia-titulo", inicial.nome + " · " + reais(inicial.precoCents)));
      const lista = h("ul", "dia-beneficios");
      [inicial.diamantes + " Diamantes", "Dados do Farol de Véspera (exclusivo: não se vendem por Diamantes)"]
        .forEach((b) => lista.append(h("li", null, b)));
      card.append(lista);
      const b = botao("Comprar o " + inicial.nome, "botao-contorno", () => escolher(host, est, inicial));
      b.disabled = !v.ativo;
      if (!v.ativo) b.setAttribute("aria-describedby", "dia-fechado"); // UX5-06: o motivo escrito ao lado
      card.append(b);
      caixa.append(card);
    }
    return caixa;
  }

  function telaPacotes(host, est) {
    const v = est.vitrine;
    const caixa = h("div", "dia");
    const destino = h("aside", "dia-destino");
    destino.setAttribute("aria-label", "Para onde vai o dinheiro");
    destino.append(h("p", "dia-selo", "Para onde vai o seu dinheiro"),
      h("p", null, "Cada compra mantém a mesa acesa: o Mestre que narra suas aventuras e os servidores no ar."));
    caixa.append(destino);
    if (!v.ativo) {
      const fechado = h("p", "dia-fechado", "A compra de Diamantes ainda não abriu.");
      fechado.id = "dia-fechado";
      caixa.append(fechado);
    }
    const divida = (v.conta || {}).dividaDiamantes || 0;
    if (divida > 0) {
      const aviso = h("p", "dia-erro", "Uma compra sua foi estornada e a conta ficou devendo " + divida.toLocaleString("pt-BR")
        + " Diamantes. Os Diamantes de cada pacote pagam primeiro a dívida. O que sobrar entra no saldo. Até quitar a dívida, você não pode gastar Diamantes.");
      aviso.id = "dia-divida";
      aviso.setAttribute("role", "status");
      caixa.append(aviso);
    }
    caixa.append(destaques(host, est), h("p", "inv-bloco-titulo", "Diamantes avulsos"));
    const grade = h("ul", "dia-pacotes");
    const avulsos = v.pacotes.filter((p) => (p.tipo || "diamantes") === "diamantes");
    // Cartão 388 (Auditoria 108, R46): o cartão diz só Diamantes e preço; a conta "R$ x a cada 100" saiu.
    // O desconto que a tabela dá (app/pagamentos.py) vira um selo discreto, só no maior pacote.
    const maior = avulsos.reduce((m, p) => (!m || p.diamantes > m.diamantes ? p : m), null);
    avulsos.forEach((p) => {
      // Cartão (QA do Erick, 22/12): arte grande e de cantos arredondados, nome, quantidade e o botão É o preço.
      const li = h("li", "dia-pacote");
      const icone = document.createElement("img");
      icone.className = "dia-arte";
      // Arte própria de cada pacote (aprovada pelo Erick em 21/12): variante leve 256×256 do mesmo master.
      const arte = { punhado: "pacote-punhado", bolsa: "pacote-bolsa", bau: "pacote-bau", tesouro: "pacote-tesouro" }[p.id];
      icone.src = arte ? "/static/art/" + arte + "-256.webp" : "/static/art/moeda-diamante.svg";
      icone.alt = "";
      icone.width = 256;
      icone.height = 256;
      icone.decoding = "async";
      li.append(icone, h("p", "dia-nome", p.nome), h("p", "dia-qtd", p.diamantes.toLocaleString("pt-BR") + " Diamantes"));
      const desconto = p === maior && p.economiaPct > 0 ? p.economiaPct : 0;
      if (desconto) {
        const selo = h("span", "dia-desconto", desconto + "% a menos");
        selo.setAttribute("aria-hidden", "true"); // o botão já diz o desconto por extenso
        li.append(selo);
      }
      const b = botao(reais(p.precoCents), "botao-contorno dia-preco", () => escolher(host, est, p));
      b.disabled = !v.ativo;
      if (!v.ativo) b.setAttribute("aria-describedby", "dia-fechado"); // UX5-06: o motivo escrito ao lado
      b.setAttribute("aria-label", "Comprar " + p.nome + ", " + p.diamantes + " Diamantes, por " + reais(p.precoCents)
        + (desconto ? ", " + desconto + "% a menos por Diamante que o " + avulsos[0].nome : ""));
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
    const enviar = h("button", "botao-selo", "Gerar Pix");
    enviar.type = "submit";
    const cartao = est.vitrine.cartao || {};
    if (!cartao.ativo || !cartao.liberado) est.metodo = "pix";
    const metodos = h("fieldset", "dia-metodos");
    if (cartao.ativo) {
      metodos.append(h("legend", null, "Pagar com"));
      const opcao = (valor, texto, liberada) => {
        const rot = h("label", "dia-metodo");
        const radio = h("input");
        radio.type = "radio";
        radio.name = "dia-metodo";
        radio.value = valor;
        radio.disabled = !liberada;
        radio.checked = (est.metodo || "pix") === valor;
        radio.addEventListener("change", () => { est.metodo = valor; rotular(); });
        rot.append(radio, h("span", null, texto));
        return rot;
      };
      metodos.append(opcao("pix", "Pix", true), opcao("card", "Cartão de crédito (à vista)", cartao.liberado));
      if (!cartao.liberado) {
        metodos.append(h("p", "dia-letra", "Cartão liberado para contas com " + cartao.idadeMinDias + " dias ou mais. Por enquanto, use o Pix."));
      }
    }
    const rotular = () => { enviar.textContent = est.metodo === "card" ? "Pagar com cartão" : "Gerar Pix"; };
    rotular();
    const voltar = botao("Voltar", "botao-secundario", () => { est.tela = "pacotes"; desenhar(host); });
    const acoes = h("div", "dia-acoes");
    acoes.append(enviar, voltar);
    form.append(rotEmail, rotIdade);
    if (cartao.ativo) form.append(metodos);
    form.append(erro, acoes);
    form.addEventListener("submit", async (evento) => {
      evento.preventDefault();
      est.email = email.value.trim();
      est.maioridade = idade.checked;
      if (est.metodo === "card") {
        if (!idade.checked) { erro.textContent = "Confirme que você tem 18 anos ou autorização de um responsável."; return idade.focus(); }
        est.erro = "";
        est.tela = "cartao";
        return desenhar(host);
      }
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

  // ------------------------------------------------------------------ cartão
  let sdk = null;
  function carregarSdk() {
    if (window.MercadoPago) return Promise.resolve();
    if (!sdk) {
      sdk = new Promise((ok, falha) => {
        const s = document.createElement("script");
        s.src = "https://sdk.mercadopago.com/js/v2";
        s.onload = () => ok();
        s.onerror = () => { sdk = null; falha(new Error("sdk")); };
        document.head.append(s);
      });
    }
    return sdk;
  }

  function desmontarBrick(est) {
    if (est && est.brick) {
      try { est.brick.unmount(); } catch (e) { /* já saiu da tela */ }
      est.brick = null;
    }
  }

  // Manda ao NOSSO servidor só o token e a bandeira; o servidor cria a cobrança no Mercado Pago.
  async function enviarCartao(host, est, cartao) {
    const p = est.pacote;
    est.chave = est.chave || novaChave();
    try {
      est.pedido = await est.op.api("/api/diamantes/pedidos", {
        method: "POST",
        body: JSON.stringify({ pacote: p.id, metodo: "card", chave: est.chave, email: est.email, maioridade: est.maioridade, cartao }),
      });
      est.chave = "";
      est.erro = "";
      est.tela = "pix";
    } catch (e) {
      est.erro = e.message;
      if (e.status && e.status !== 503) est.chave = "";
      // O token do cartão vale uma vez: em erro, o formulário volta limpo para tentar de novo.
      est.tela = "cartao";
    }
    desmontarBrick(est);
    desenhar(host);
  }

  function telaCartao(host, est) {
    const p = est.pacote;
    const cartao = est.vitrine.cartao || {};
    const caixa = h("div", "dia dia-cartao");
    caixa.append(h("p", "inv-bloco-titulo", p.nome + " · " + p.diamantes.toLocaleString("pt-BR") + " Diamantes · " + reais(p.precoCents)),
      h("p", "dia-letra", "Cartão à vista, sem acréscimo. Os dados do cartão vão direto para o Mercado Pago: o jogo não vê nem guarda o número."));
    const erro = h("p", "dia-erro", est.erro || "");
    erro.setAttribute("role", "alert");
    const area = h("div", "dia-brick");
    area.id = "dia-brick-" + Math.random().toString(36).slice(2);
    const acoes = h("div", "dia-acoes");
    acoes.append(botao("Voltar", "botao-secundario", () => { est.erro = ""; est.tela = "dados"; desenhar(host); }));
    caixa.append(erro, area, acoes);
    host.replaceChildren(caixa);

    if (cartao.modo === "falso") {
      // Preview com o gateway falso: nenhum cartão de verdade, só o resultado escolhido.
      area.append(h("p", "dia-fechado", "Modo de teste: nenhum cartão real é cobrado."));
      const simular = h("div", "dia-acoes");
      const tentar = (token) => enviarCartao(host, est, { token, payment_method_id: "visa", tipo: "credit_card", installments: 1 });
      simular.append(botao("Simular cartão aprovado", "botao-selo", () => tentar("falso-aprovar")),
        botao("Simular cartão recusado", "botao-contorno", () => tentar("falso-recusar")));
      area.append(simular);
      return;
    }
    area.append(h("p", "loja-nota", "Carregando o formulário seguro do Mercado Pago…"));
    carregarSdk().then(async () => {
      if (!host.isConnected || est.tela !== "cartao" || !area.isConnected) return;
      const mp = new window.MercadoPago(cartao.publicKey, { locale: "pt-BR" });
      const escuro = document.documentElement.getAttribute("data-theme") === "dark";
      est.brick = await mp.bricks().create("cardPayment", area.id, {
        initialization: { amount: p.precoCents / 100, payer: { email: est.email || undefined } },
        customization: {
          visual: { style: { theme: escuro ? "dark" : "default" }, texts: { formSubmit: "Pagar " + reais(p.precoCents) } },
          paymentMethods: { minInstallments: 1, maxInstallments: 1 },
        },
        callbacks: {
          onReady: () => { const aviso = area.querySelector(".loja-nota"); if (aviso) aviso.remove(); },
          onSubmit: (dados, extra) => enviarCartao(host, est, {
            token: dados.token,
            payment_method_id: dados.payment_method_id,
            tipo: (extra && extra.paymentTypeId) || "credit_card",
            installments: dados.installments,
            identification: dados.payer && dados.payer.identification,
          }),
          onError: () => { erro.textContent = "O formulário do cartão teve um problema. Confira os dados ou use o Pix."; },
        },
      });
      if (!host.isConnected || est.tela !== "cartao") desmontarBrick(est);
    }).catch(() => {
      if (!area.isConnected) return;
      area.replaceChildren(h("p", "dia-erro", "Não foi possível abrir o formulário do cartão agora. Tente de novo ou use o Pix."));
    });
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
    const ehCartao = pedido.metodoId === "card";
    if (ehCartao && pedido.status === "recusado") {
      caixa.append(h("p", "dia-erro", "O cartão foi recusado. Nada foi cobrado. Tente outro cartão ou pague com Pix."));
      const acoes = h("div", "dia-acoes");
      acoes.append(botao("Tentar de novo", "botao-selo", () => { est.pedido = null; est.tela = "dados"; desenhar(host); }),
        botao("Voltar aos pacotes", "botao-secundario", () => { est.tela = "pacotes"; est.pedido = null; desenhar(host); }));
      caixa.append(acoes);
      return host.replaceChildren(caixa);
    }
    if (FINAIS[pedido.status]) {
      const texto = {
        expirado: "O Pix venceu sem pagamento. Nada foi cobrado.",
        cancelado: "O pedido foi cancelado. Nada foi cobrado.",
        recusado: "O pagamento foi recusado. Nada foi cobrado.",
        revisao: "Recebemos o aviso do pagamento, mas ele precisa de uma conferência manual. Os Diamantes entram assim que for conferido.",
        reembolsado: "Este pagamento foi devolvido, e os Diamantes dele saíram da conta.",
        em_contestacao: "Este pagamento foi contestado no banco. Os Diamantes dele saíram da conta até a contestação terminar.",
      }[pedido.status];
      caixa.append(h("p", "dia-erro", texto), botao("Voltar aos pacotes", "botao-secundario", () => { est.tela = "pacotes"; est.pedido = null; desenhar(host); }));
      return host.replaceChildren(caixa);
    }
    if (ehCartao) {
      // Cartão em análise: o banco ainda não respondeu. A tela consulta até sair o resultado.
      caixa.append(h("p", "dia-espera", "Confirmando o pagamento do cartão… pode levar alguns instantes."),
        h("p", "dia-letra", "Se o banco pedir uma análise, os Diamantes entram sozinhos quando ela terminar."));
      const acoes = h("div", "dia-acoes");
      acoes.append(botao("Voltar aos pacotes", "botao-secundario", () => { est.tela = "pacotes"; est.pedido = null; desenhar(host); }));
      caixa.append(acoes);
      host.replaceChildren(caixa);
      return acompanhar(host, est, pedido, null);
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
      // Tocar no código seleciona tudo, para copiar à mão se o botão não puder.
      codigo.addEventListener("focus", () => codigo.select());
      const aviso = h("p", "dia-copiado");
      aviso.setAttribute("role", "status");
      const copiar = botao("Copiar código Pix", "botao-selo", async () => {
        const ok = await copiarTexto(pix.copiaECola, codigo);
        aviso.textContent = ok ? "Código copiado. Agora cole no Pix copia e cola do seu banco."
          : "Não deu para copiar sozinho: o código ficou selecionado, use Copiar do seu aparelho.";
        copiar.textContent = ok ? "Copiado!" : "Copiar código Pix";
        clearTimeout(copiar.volta);
        copiar.volta = setTimeout(() => { copiar.textContent = "Copiar código Pix"; }, 2500);
      });
      caixa.append(codigo, copiar, aviso);
    }
    const restante = h("p", "dia-prazo");
    const acoes = h("div", "dia-acoes");
    acoes.append(botao("Voltar aos pacotes", "botao-secundario", () => { est.tela = "pacotes"; est.pedido = null; desenhar(host); }));
    caixa.append(restante, h("p", "dia-espera", "Aguardando o pagamento… os Diamantes entram sozinhos quando o banco confirmar."), acoes);
    host.replaceChildren(caixa);
    const prazo = () => {
      const s = Math.max(0, Math.round(((pix.expiraEm || 0) * 1000 - Date.now()) / 1000));
      restante.textContent = pix.expiraEm ? "Vale por mais " + Math.floor(s / 60) + " min " + String(s % 60).padStart(2, "0") + " s." : "";
    };
    prazo();
    const relogio = setInterval(() => { if (!host.isConnected || est.tela !== "pix") return clearInterval(relogio); prazo(); }, 1000);
    acompanhar(host, est, pedido, relogio);
  }

  // Pergunta ao NOSSO servidor a cada 5 s (ele consulta o Mercado Pago no máximo a cada 10 s).
  // Só redesenha quando o status muda: assim o "Copiado!" e a seleção do código não somem.
  function acompanhar(host, est, pedido, relogio) {
    const consultar = () => {
      est.timer = setTimeout(async () => {
        if (!host.isConnected || est.tela !== "pix" || est.pedido !== pedido) return clearInterval(relogio);
        let novo = pedido;
        try { novo = await est.op.api("/api/diamantes/pedidos/" + encodeURIComponent(pedido.id)); } catch (e) { /* tenta de novo */ }
        if (!host.isConnected || est.tela !== "pix" || est.pedido !== pedido) return clearInterval(relogio);
        if (novo.status === pedido.status) return consultar();
        clearInterval(relogio);
        est.pedido = novo;
        desenhar(host);
      }, 5000);
    };
    consultar();
  }

  window.rpgDiamantes = { montar };
})();
