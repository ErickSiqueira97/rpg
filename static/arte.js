// Ingredientes comuns da arte (docs/arte/ART-BIBLE.md): luz do alto à esquerda, hachura só no lado da sombra
// e o ornamento único (frisão). Retratos, boneco e medalhões usam estes mesmos ingredientes.
(function () {
  var NS = "http://www.w3.org/2000/svg";
  var seq = 0;

  function el(nome, atributos, filhos) {
    var node = document.createElementNS(NS, nome);
    Object.keys(atributos || {}).forEach(function (chave) { node.setAttribute(chave, atributos[chave]); });
    (filhos || []).forEach(function (filho) { if (filho) node.appendChild(filho); });
    return node;
  }

  // Estilo pelo CSSOM (node.style), não pelo atributo style: a CSP (style-src-attr) barra o atributo.
  function comEstilo(node, css) {
    node.style.cssText = css;
    return node;
  }

  // <defs> com os ingredientes; os ids são únicos por desenho (vários SVGs na mesma página).
  function ingredientes(prefixo) {
    var uid = (prefixo || "a") + (++seq).toString(36);
    var ids = { luz: uid + "l", hachura: uid + "h", sombra: uid + "s", mascara: uid + "m", brilho: uid + "b" };
    var defs = el("defs", {}, [
      // Volume: claro no alto à esquerda, escuro embaixo à direita.
      el("linearGradient", { id: ids.luz, x1: "0", y1: "0", x2: "1", y2: "1" }, [
        el("stop", { offset: "0", "stop-color": "#fff", "stop-opacity": "0.30" }),
        el("stop", { offset: "0.42", "stop-color": "#fff", "stop-opacity": "0" }),
        el("stop", { offset: "0.58", "stop-color": "#000", "stop-opacity": "0" }),
        el("stop", { offset: "1", "stop-color": "#000", "stop-opacity": "0.34" }),
      ]),
      el("pattern", { id: ids.hachura, width: "3", height: "3", patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" }, [
        comEstilo(el("line", { x1: "0", y1: "0", x2: "0", y2: "3" }), "stroke:var(--tinta);stroke-width:0.6;opacity:0.5"),
      ]),
      // Máscara: a hachura só aparece na metade da sombra (embaixo à direita).
      el("linearGradient", { id: ids.sombra, x1: "0", y1: "0", x2: "1", y2: "1" }, [
        el("stop", { offset: "0.45", "stop-color": "#fff", "stop-opacity": "0" }),
        el("stop", { offset: "1", "stop-color": "#fff", "stop-opacity": "0.75" }),
      ]),
      el("mask", { id: ids.mascara, maskContentUnits: "objectBoundingBox" }, [
        el("rect", { x: "0", y: "0", width: "1", height: "1", fill: "url(#" + ids.sombra + ")" }),
      ]),
      el("radialGradient", { id: ids.brilho, cx: "0.35", cy: "0.3", r: "0.8" }, [
        el("stop", { offset: "0", "stop-color": "#fff", "stop-opacity": "0.22" }),
        el("stop", { offset: "1", "stop-color": "#fff", "stop-opacity": "0" }),
      ]),
    ]);
    return { defs: defs, ids: ids };
  }

  // Estilo pela CSSOM (el.style), não pelo atributo style: o Content-Security-Policy do jogo
  // bloqueia atributo style escrito como texto, mas deixa a CSSOM.
  function sobrepor(copia, id) {
    copia.removeAttribute("style");
    copia.style.fill = "url(#" + id + ")";
    copia.style.stroke = "none";
    copia.style.pointerEvents = "none";
  }

  // Dá volume a uma forma: por cima dela, a luz e a hachura da sombra (cópias sem contorno).
  // A cor de base continua vindo do CSS da forma; só as cópias têm estilo próprio.
  function volume(forma, ids) {
    var nome = forma.tagName.toLowerCase();
    if (!/^(path|circle|ellipse|rect|polygon)$/.test(nome)) return [forma];
    if (forma.getAttribute("data-plano") === "true") return [forma];
    var luz = forma.cloneNode(false);
    luz.removeAttribute("class");
    sobrepor(luz, ids.luz);
    var hachura = forma.cloneNode(false);
    hachura.removeAttribute("class");
    sobrepor(hachura, ids.hachura);
    hachura.setAttribute("mask", "url(#" + ids.mascara + ")");
    return [forma, luz, hachura];
  }

  // Aplica volume a todas as formas cheias de um grupo (linhas finas e traços ficam como estão).
  function darVolume(grupo, ids) {
    Array.prototype.slice.call(grupo.children).forEach(function (filho) {
      var nome = filho.tagName.toLowerCase();
      if (nome === "g") { darVolume(filho, ids); return; }
      if (nome === "title" || nome === "image") return;
      var classe = filho.getAttribute("class") || "";
      if (/\b(inv-fio|inv-corda|arte-linha|arte-sem-volume|inv-sombra)\b/.test(classe)) return;
      var partes = volume(filho, ids);
      var depois = filho.nextSibling;
      partes.slice(1).forEach(function (p) { grupo.insertBefore(p, depois); });
    });
  }

  // Imagem dentro de SVG só baixa quando chega perto da tela (o <image> não tem loading="lazy").
  // Sem IntersectionObserver, baixa na hora. Quem chama desenha um fundo de papel por baixo.
  var observador = null;
  function adiarImagem(imagem, href) {
    if (!("IntersectionObserver" in window)) { imagem.setAttribute("href", href); return imagem; }
    imagem.dataset.href = href;
    if (!observador) {
      observador = new IntersectionObserver(function (entradas) {
        entradas.forEach(function (e) {
          if (!e.isIntersecting) return;
          e.target.setAttribute("href", e.target.dataset.href);
          observador.unobserve(e.target);
        });
      }, { rootMargin: "300px" });
    }
    requestAnimationFrame(function () {
      if (imagem.isConnected) observador.observe(imagem);
      else imagem.setAttribute("href", href);
    });
    return imagem;
  }

  // <img> só baixa perto da tela. O loading="lazy" do navegador baixa tudo o que está até
  // ~1250 px da tela, o que dentro da loja (lista que rola) eram os 87 ícones de uma vez.
  // Um observador por área que rola (loja, mochila, página): o root precisa ser a própria área,
  // senão a margem de antecipação não vale para o que está escondido pela rolagem dela.
  // Painel fixo (folha de detalhe no celular): a área que rola por fora não é o bloco que o
  // contém, e o observador com ela de root nunca dispara (a imagem do detalhe ficava sem src).
  // Por isso, ao achar um ancestral fixo antes da área que rola, a imagem baixa na hora.
  var observadoresImg = new Map();
  var AGORA = {};
  function areaQueRola(el) {
    for (var p = el.parentElement; p && p !== document.body; p = p.parentElement) {
      var estilo = getComputedStyle(p);
      var o = estilo.overflowY;
      if ((o === "auto" || o === "scroll") && p.scrollHeight > p.clientHeight) return p;
      if (estilo.position === "fixed") return AGORA;
    }
    return null;
  }
  // Detalhe de item e painéis pequenos que acabaram de abrir: sem espera.
  var PAINEL_AGORA = ".inv-detalhes, .loja-detalhe, .inv-opcoes, .inv-det-opcoes";
  function carregarAgora(img) {
    if (img.dataset.srcset) img.srcset = img.dataset.srcset;
    if (img.dataset.src) img.src = img.dataset.src;
  }
  function adiarImg(img, src, srcset) {
    img.dataset.src = src;
    if (srcset) img.dataset.srcset = srcset;
    if (!("IntersectionObserver" in window)) { carregarAgora(img); return img; }
    requestAnimationFrame(function () {
      if (!img.isConnected || img.closest(PAINEL_AGORA)) { carregarAgora(img); return; }
      var root = areaQueRola(img);
      if (root === AGORA) { carregarAgora(img); return; }
      var obs = observadoresImg.get(root);
      if (!obs) {
        obs = new IntersectionObserver(function (entradas, quem) {
          entradas.forEach(function (e) {
            if (!e.isIntersecting) return;
            carregarAgora(e.target);
            quem.unobserve(e.target);
          });
        }, { root: root, rootMargin: "400px 0px" });
        observadoresImg.set(root, obs);
      }
      obs.observe(img);
    });
    return img;
  }

  // Versão da arte de IA (static/arte-ia.js): vai no ?v= e deixa o navegador guardar por um ano.
  function urlArte(caminho) {
    var v = window.rpgArteIA && window.rpgArteIA.versao;
    return v ? caminho + "?v=" + v : caminho;
  }

  window.rpgArte = { NS: NS, el: el, ingredientes: ingredientes, volume: volume, darVolume: darVolume, adiarImagem: adiarImagem, adiarImg: adiarImg, urlArte: urlArte };
})();
