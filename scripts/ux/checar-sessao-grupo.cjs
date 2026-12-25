const fs = require("fs"),
  { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch({ executablePath: process.env.CHROMIUM });
  try {
    const p = await b.newPage();
    await p.setContent(fs.readFileSync("static/index.html", "utf8").replace(/<script[\s\S]*?<\/script>/g, ""));
    for (const file of ["styles", "gravura", "ux", "hud-missao"])
      await p.addStyleTag({ path: "static/" + file + ".css" });
    for (const file of ["grupo", "hud-missao"]) await p.addScriptTag({ path: "static/" + file + ".js" });
    await p.evaluate(() => {
      window.api = async (path) => ({
        id: path.split("/").pop(),
        estado: "ativo",
        minhaAcao: { texto: "", pronto: false },
        jogadores: [],
        mensagens: [],
        titulo: "O sinal do farol",
        objetivo: "Levar a caixa lacrada de volta à Guilda.",
        marcos: [],
        inimigos: [],
        rodada: 1,
      });
      window.say = () => {};
    });
    for (const [width, height] of [
      [360, 640],
      [412, 892],
      [1366, 768],
    ]) {
      await p.setViewportSize({ width, height });
      await p.evaluate(async () => {
        const c = document.querySelector("#saguao-chat-texto");
        await rpgGrupo.abrir("a");
        c.value = "segredo";
        await rpgGrupo.abrir("a");
        if (!c.value) throw Error("mesma sala");
        const hud = (id, vida) => rpgHudMissao.atualizar({ chave: id, vida, vidaMax: 9, xp: 25, xpProximoNivel: 300 });
        hud("a", 9);
        hud("a", 7);
        if (!document.querySelector("#hud-anuncio").textContent.includes("perdeu")) throw Error("PV");
        const normal = window.api;
        let soltar;
        window.api = (path) => (path.endsWith("/acao") ? new Promise((resolve) => (soltar = resolve)) : normal(path));
        document.querySelector("#grupo-texto").value = "Vou ao cais";
        document.querySelector("#grupo-acao").requestSubmit();
        await rpgGrupo.abrir("b");
        soltar({ ...(await normal("/a")), estado: "encerrado" });
        await new Promise((resolve) => setTimeout(resolve, 10));
        window.api = normal;
        if (!document.querySelector("#grupo-texto").getClientRects().length) throw Error("ação sumiu");
        hud("b", 9);
        if (
          c.value ||
          document.querySelector("#hud-anuncio").textContent ||
          document.querySelector(".hud-delta[data-mostra]")
        )
          throw Error("vazou");
      });
    }
  } finally {
    await b.close();
  }
})();
