// DOM mínimo para testar os componentes da tela (loja.js, inventario.js) no Node, sem navegador.
// Só o que os componentes usam: criar elementos, classes, atributos, filhos, eventos e busca simples
// por classe, tag ou atributo. Nada de layout.
class ListaDeClasses {
  constructor(el) { this.el = el; }
  get lista() { return this.el.className.split(/\s+/).filter(Boolean); }
  add(...c) { this.el.className = [...new Set([...this.lista, ...c])].join(" "); }
  remove(...c) { this.el.className = this.lista.filter((x) => !c.includes(x)).join(" "); }
  contains(c) { return this.lista.includes(c); }
  toggle(c, f) { const tem = this.contains(c); if (f === undefined ? tem : !f) this.remove(c); else this.add(c); return !tem; }
}

export class Elemento {
  constructor(doc, tag) {
    this.ownerDocument = doc;
    this.tagName = String(tag).toUpperCase();
    this.childNodes = [];
    this.parentNode = null;
    this.ouvintes = {};
    this.dataset = {};
    this.atributos = {};
    this.className = "";
    this.classList = new ListaDeClasses(this);
    this.hidden = false;
    this.disabled = false;
    this.open = false;
    this.value = "";
    this._texto = "";
    // Propriedades soltas (el.style.left) e as variáveis CSS do setProperty (mapa.js põe --mp-razao no contêiner).
    this.style = {
      setProperty(nome, valor) { this[nome] = String(valor); },
      getPropertyValue(nome) { return this[nome] || ""; },
      removeProperty(nome) { const v = this[nome] || ""; delete this[nome]; return v; },
    };
  }
  get children() { return this.childNodes.filter((n) => n instanceof Elemento); }
  get firstChild() { return this.childNodes[0] || null; }
  get childElementCount() { return this.children.length; }
  get textContent() { return this._texto + this.childNodes.map((n) => n.textContent).join(""); }
  set textContent(t) { this._texto = String(t); this.childNodes = []; }
  set id(v) { this.atributos.id = v; }
  get id() { return this.atributos.id || ""; }
  _adotar(nos) {
    return nos.map((n) => {
      const no = typeof n === "string" ? new Texto(n) : n;
      if (no.parentNode) no.parentNode.childNodes = no.parentNode.childNodes.filter((x) => x !== no);
      no.parentNode = this;
      return no;
    });
  }
  append(...nos) { this.childNodes.push(...this._adotar(nos)); }
  appendChild(no) { this.append(no); return no; }
  prepend(...nos) { this.childNodes.unshift(...this._adotar(nos)); }
  replaceChildren(...nos) { this.childNodes.forEach((n) => { n.parentNode = null; }); this.childNodes = []; this._texto = ""; this.append(...nos); }
  replaceWith(no) {
    const pai = this.parentNode;
    if (!pai) return;
    const i = pai.childNodes.indexOf(this);
    const [novo] = pai._adotar([no]);
    pai.childNodes.splice(pai.childNodes.indexOf(this), 1, novo);
    this.parentNode = null;
    void i;
  }
  remove() { if (this.parentNode) this.parentNode.childNodes = this.parentNode.childNodes.filter((x) => x !== this); this.parentNode = null; }
  setAttribute(nome, valor) { this.atributos[nome] = String(valor); if (nome === "class") this.className = String(valor); }
  getAttribute(nome) { return nome in this.atributos ? this.atributos[nome] : null; }
  hasAttribute(nome) { return nome in this.atributos; }
  removeAttribute(nome) { delete this.atributos[nome]; }
  addEventListener(tipo, fn) { (this.ouvintes[tipo] ||= []).push(fn); }
  removeEventListener(tipo, fn) { this.ouvintes[tipo] = (this.ouvintes[tipo] || []).filter((f) => f !== fn); }
  dispatch(tipo, extra = {}) {
    const evento = { type: tipo, target: this, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; }, stopPropagation() {}, ...extra };
    let no = this;
    while (no) { (no.ouvintes[tipo] || []).forEach((fn) => fn(evento)); no = no.parentNode; }
    return evento;
  }
  click() { if (!this.disabled) return this.dispatch("click"); return null; }
  focus() { this.ownerDocument.activeElement = this; }
  closest(sel) { let no = this; while (no) { if (no.casa && no.casa(sel)) return no; no = no.parentNode; } return null; }
  casa(sel) {
    return sel.split(",").map((s) => s.trim()).some((s) => {
      const m = s.match(/^([a-zA-Z0-9]*)((?:\.[\w-]+)*)((?:\[[^\]]+\])*)$/);
      if (!m) return false;
      const [, tag, classes, attrs] = m;
      if (tag && this.tagName !== tag.toUpperCase()) return false;
      for (const c of classes.split(".").filter(Boolean)) if (!this.classList.contains(c)) return false;
      for (const a of attrs.match(/\[[^\]]+\]/g) || []) {
        const [, nome, valor] = a.match(/^\[([\w-]+)(?:="([^"]*)")?\]$/) || [];
        const atual = nome.startsWith("data-") ? this.dataset[nome.slice(5).replace(/-(\w)/g, (_, l) => l.toUpperCase())] : this.getAttribute(nome);
        if (atual == null || (valor !== undefined && String(atual) !== valor)) return false;
      }
      return true;
    });
  }
  querySelectorAll(sel) {
    // Seletor descendente simples: "a b" (cada parte no formato tag.classe[atributo]).
    const partes = sel.trim().split(/\s+/);
    let atuais = [this];
    partes.forEach((parte) => {
      const achados = [];
      atuais.forEach((raiz) => raiz._descendentes().forEach((d) => { if (d.casa(parte) && !achados.includes(d)) achados.push(d); }));
      atuais = achados;
    });
    return atuais;
  }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  _descendentes() { const fora = []; this.children.forEach((c) => fora.push(c, ...c._descendentes())); return fora; }
  get texto() { return this.textContent; }
}

class Texto {
  constructor(t) { this.textContent = String(t); this.parentNode = null; }
}

export function criarDocumento() {
  const doc = {
    activeElement: null,
    createElement: (tag) => new Elemento(doc, tag),
    createElementNS: (_ns, tag) => new Elemento(doc, tag),
    createTextNode: (t) => new Texto(t),
    getElementById: (id) => doc.body._descendentes().find((e) => e.id === id) || null,
    // Avisos no documento (retrato.js manda "rpg-retrato" quando a foto do herói muda).
    ouvintes: {},
    addEventListener(tipo, fn) { (doc.ouvintes[tipo] ||= []).push(fn); },
    dispatchEvent(evento) { (doc.ouvintes[evento.type] || []).forEach((fn) => fn(evento)); return true; },
  };
  doc.body = new Elemento(doc, "body");
  return doc;
}

// Carrega os scripts da tela (IIFE que penduram em window) num "navegador" de mentira.
export function montarTela(require, arquivos) {
  const document = criarDocumento();
  const window = { document };
  globalThis.document = document;
  globalThis.window = window;
  arquivos.forEach((a) => { delete require.cache[require.resolve(a)]; require(a); });
  return { window, document };
}
