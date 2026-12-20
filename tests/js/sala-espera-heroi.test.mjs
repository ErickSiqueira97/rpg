// Sala de espera da mesa (20/12): o toque num herói abre a ficha dele, só com o que a mesa e o perfil público já mostram.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";
import { criarDocumento } from "./dom-minimo.mjs";

const fonte = readFileSync(new URL("../../static/perfis.js", import.meta.url), "utf8");
const PERFIL = { id: "h1", nome: "Rin", arquetipo: "Errante", subclasse: "", nivel: 3, conceito: "segue o farol",
  guilda: { rank: "D" }, estatisticas: { missoesConcluidas: 4, semLuta: 1, duelos: 2, vitorias: 1, derrotas: 1, vitoriasRanqueadas: 0 } };

function montar(personagens, erro) {
  const document = criarDocumento();
  document.querySelector = () => document.createElement("div");  // os diálogos do perfil não entram neste teste
  const pedidos = [], avisos = [];
  let aberta = null;
  const rpgFolha = { abrir(o) {
    const d = document.createElement("dialog"), sub = document.createElement("p");
    sub.className = "folha-baixo-sub"; sub.textContent = o.subtitulo;
    d.append(sub, ...o.corpo.filter(Boolean));
    d._descendentes().forEach((e) => { e.isConnected = true; });
    aberta = { ...o, d, sub };
    return d;
  } };
  const window = { rpgFolha };
  vm.runInNewContext(fonte, { document, window, rpgFolha, encodeURIComponent, say: (t) => avisos.push(t),
    api: async (url) => { pedidos.push(url); if (erro) throw new Error(erro); return url.startsWith("/api/perfil/") ? { personagens } : PERFIL; } });
  return { abrir: window.rpgPerfis.heroiDaMesa, pedidos, avisos, document, folha: () => aberta };
}
const J = { usuario: "sasa", nome: "Rin", classe: "Arauto", personagemId: null, racaId: "humano", corpo: "" };

test("mostra nome, classe, nível, conceito e registro, com as ações embaixo", async () => {
  const t = montar([{ id: "h1", nome: "Rin" }, { id: "h2", nome: "Outro" }]);
  const remover = t.document.createElement("button");
  await t.abrir(J, "anfitrião", [remover]);
  const f = t.folha();
  assert.equal(f.titulo, "Rin");
  assert.equal(f.classe, "folha-heroi");
  assert.equal(f.sub.textContent, "Arauto · nível 3");
  assert.equal(f.d.querySelectorAll(".stat-tile").length, 4);
  assert.match(f.d.textContent, /Jogador: sasa · anfitrião/);
  assert.match(f.d.textContent, /segue o farol/);
  assert.equal(f.d.querySelector(".saguao-botoes").children[0], remover);
  assert.deepEqual(t.pedidos, ["/api/perfil/sasa", "/api/personagens/h1/perfil"]);  // só as rotas públicas
});

test("dois heróis com o mesmo nome: não arrisca mostrar o registro do errado", async () => {
  const t = montar([{ id: "h1", nome: "Rin" }, { id: "h2", nome: "Rin" }]);
  await t.abrir(J, "", []);
  assert.deepEqual(t.pedidos, ["/api/perfil/sasa"]);
  assert.equal(t.folha().sub.textContent, "Arauto");
});

test("o próprio herói é achado pelo id, mesmo com nome repetido", async () => {
  const t = montar([{ id: "h2", nome: "Rin" }, { id: "h1", nome: "Rin" }]);
  await t.abrir({ ...J, personagemId: "h1" }, "você", []);
  assert.equal(t.pedidos[1], "/api/personagens/h1/perfil");
});

test("sem rede, a ficha abre com o que a mesa já sabe e avisa", async () => {
  const t = montar([], "Sem conexão.");
  await t.abrir(J, "", []);
  assert.equal(t.folha().titulo, "Rin");
  assert.deepEqual(t.avisos, ["Sem conexão."]);
});
