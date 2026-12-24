// A história do herói em partes (item 19 do Samuel; docs/fases/fase-lore-em-partes.md).
// O texto é do jogador: aqui só se decide onde ele respira, nenhuma palavra muda.
(function (raiz) {
  "use strict";
  const BLOCO = 240; // letras por bloco quando o texto vem corrido (umas 6 linhas no celular)
  const ABREVIADO = /(?:^|\s)(?:Sr|Sra|Srta|Dr|Dra|Prof|Profa|D|St|Sto|Sta)\.$/;
  const ROTULO = /^([A-ZÀ-Ý][^\s:.!?,;]*(?: [^\s:.!?,;]+){0,2}): +(?=[^\s"“«'‘—–-])/;

  function frases(texto) {
    const saida = [];
    let inicio = 0;
    const fim = /[.!?…]+["”»')\]]* +(?=["“«'‘(—–]*[A-ZÀ-Ý0-9])/g;
    let m;
    while ((m = fim.exec(texto))) {
      const pedaco = texto.slice(inicio, fim.lastIndex).trim();
      if (ABREVIADO.test(pedaco)) continue;
      saida.push(pedaco);
      inicio = fim.lastIndex;
    }
    saida.push(texto.slice(inicio).trim());
    return saida.filter(Boolean);
  }

  // Texto corrido vira blocos de frases inteiras; frase nenhuma é cortada ao meio.
  function blocos(texto) {
    const saida = [];
    frases(texto).forEach((frase) => {
      const ultimo = saida.length - 1;
      if (ultimo >= 0 && saida[ultimo].length + 1 + frase.length <= BLOCO) saida[ultimo] += " " + frase;
      else saida.push(frase);
    });
    return saida;
  }

  // Linha que é só um título: "## Infância", "**Infância**" ou "Infância:".
  function tituloDaLinha(linha) {
    const m = /^#{1,6}\s+(.+?)\s*#*$/.exec(linha) || /^\*\*([^*]+)\*\*:?$/.exec(linha) || /^([^:.!?]{1,40}):$/.exec(linha);
    return m ? m[1].replace(/:$/, "").trim() : "";
  }

  // [{ titulo, paragrafos }]: subtítulo só quando o texto traz a marca; senão, parágrafos e blocos.
  function partes(texto) {
    const linhas = String(texto == null ? "" : texto).split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
    // "Infância: … Guerra: …" só conta como marca se aparecer duas vezes ou mais: um rótulo solto pode ser só uma frase.
    const porFrases = linhas.map((linha) => (tituloDaLinha(linha) ? [linha] : frases(linha)));
    const rotulado = porFrases.reduce((n, fs) => n + fs.filter((f) => ROTULO.test(f)).length, 0) >= 2;
    const saida = [];
    const abrir = (titulo) => { saida.push({ titulo, paragrafos: [] }); };
    const por = (trecho) => {
      if (!trecho) return;
      if (!saida.length) abrir("");
      saida[saida.length - 1].paragrafos.push(...blocos(trecho));
    };
    linhas.forEach((linha, i) => {
      const titulo = tituloDaLinha(linha);
      if (titulo && i < linhas.length - 1) return abrir(titulo);
      if (!rotulado) return por(linha);
      let corrido = [];
      porFrases[i].forEach((frase) => {
        const m = ROTULO.exec(frase);
        if (m) {
          por(corrido.join(" "));
          corrido = [];
          abrir(m[1]);
          frase = frase.slice(m[0].length);
        }
        corrido.push(frase);
      });
      por(corrido.join(" "));
    });
    return saida;
  }

  function no(tag, texto, classe) {
    const el = document.createElement(tag);
    if (texto) el.textContent = texto;
    if (classe) el.className = classe;
    return el;
  }

  function item(entrada) {
    const li = no("li");
    if (!entrada || typeof entrada !== "object") { li.textContent = String(entrada); return li; }
    const nome = entrada.titulo || entrada.nome || entrada.descricao || "Acontecimento";
    const detalhe = entrada.titulo && entrada.descricao ? entrada.descricao : "";
    const quando = [entrada.quando, entrada.local].filter(Boolean).join(" · ");
    li.append(detalhe ? no("strong", nome) : document.createTextNode(nome));
    if (detalhe) li.append(no("span", detalhe));
    if (quando) li.append(no("small", quando));
    return li;
  }

  // secoes: [{ titulo, texto }] ou [{ titulo, itens }]. Seção vazia não aparece. Devolve quantas entraram.
  function desenhar(alvo, secoes) {
    alvo.replaceChildren();
    secoes.forEach((secao) => {
      const itens = (secao.itens || []).filter(Boolean);
      const trechos = secao.texto ? partes(secao.texto) : [];
      if (!itens.length && !trechos.length) return;
      const parte = no("div", "", "lore-parte");
      parte.append(no("h4", secao.titulo));
      trechos.forEach((trecho) => {
        if (trecho.titulo) parte.append(no("h5", trecho.titulo));
        trecho.paragrafos.forEach((p) => parte.append(no("p", p)));
      });
      if (itens.length) {
        const lista = no("ul");
        itens.forEach((entrada) => lista.append(item(entrada)));
        parte.append(lista);
      }
      alvo.append(parte);
    });
    alvo.hidden = !alvo.childElementCount;
    return alvo.childElementCount;
  }

  raiz.rpgLore = { partes, desenhar };
})(typeof window !== "undefined" ? window : globalThis);
