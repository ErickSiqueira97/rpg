// O Pular (barra da mesa) nunca encosta no HUD preso no alto: pelo menos FOLGA_HUD px de folga.
import test from "node:test";
import assert from "node:assert/strict";

// Página falsa: o HUD ocupa 0..60 px; a barra fica em `topo - scrollY`.
const pagina = { scrollY: 100, topo: 160 };
globalThis.window = {
  innerHeight: 800,
  get scrollY() { return pagina.scrollY; },
  scrollBy(_x, y) { pagina.scrollY = Math.max(0, pagina.scrollY + y); },
  addEventListener() {}, removeEventListener() {},
};
globalThis.getComputedStyle = () => ({ overflowY: "visible" });
const caixa = (topo, altura) => ({
  parentElement: null, hidden: false, style: {}, isConnected: true,
  getBoundingClientRect: () => ({ top: topo() , bottom: topo() + altura, height: altura }),
});
const hud = caixa(() => 0, 60);
const barra = caixa(() => pagina.topo - pagina.scrollY, 40);
const lancar = caixa(() => pagina.topo + 300 - pagina.scrollY, 48);

const { folgaDoHud, margemDoHud, FOLGA_HUD } = await import("../../static/mesa/mesa-jogo.js");

test("barra colada no HUD volta para FOLGA_HUD px de folga", () => {
  pagina.scrollY = 100; // barra em 60: encostada
  folgaDoHud(barra, lancar, hud);
  assert.equal(barra.getBoundingClientRect().top - hud.getBoundingClientRect().bottom, FOLGA_HUD);
});

test("com o Lançar escondido (logo depois do clique) a folga continua garantida", () => {
  pagina.scrollY = 102; // −2 px, o caso relatado
  lancar.hidden = true;
  folgaDoHud(barra, lancar, hud);
  assert.ok(barra.getBoundingClientRect().top - hud.getBoundingClientRect().bottom >= FOLGA_HUD);
  lancar.hidden = false;
});

test("scrollIntoView da caixa para abaixo do HUD", () => {
  const c = caixa(() => 0, 10);
  margemDoHud(c, hud);
  assert.equal(c.style.scrollMarginTop, `${60 + FOLGA_HUD}px`);
});
