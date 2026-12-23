"""Da raiz, com Playwright e Chromium: python -m scripts.ux.checar_nomes_slots."""

import os
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

from app.engine.equipment import EQUIPMENT

static = Path("static")
nomes = sorted({item["nome"] for item in EQUIPMENT.values()}, key=lambda n: (-len(n), n))[:9]
casos = [
    nomes,
    [EQUIPMENT[k]["nome"] for k in ("manto_vidro_soprado", "aljava_matadora_gigante", "arco_longo_tempera_tripla")] * 3,
    ["W" * 100] * 9,
]

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROME"))
    for w, h in [(360, 640), (412, 892), (1366, 768)]:
        page = browser.new_page(viewport={"width": w, "height": h}, has_touch=w < 600)
        page.route("**/*", lambda r: r.fulfill(path=static / r.request.url.split("/static/")[-1].split("?")[0]))
        css = re.findall(r'href="(/static/[^"]+\.css[^"]*)"', (static / "index.html").read_text())
        page.set_content(
            '<base href="http://localhost/">'
            + "".join(f'<link rel="stylesheet" href="{s}">' for s in css)
            + '<section id="lobby" class="gravura"><section id="hub"><div id="hub-painel-mochila">'
            '<section id="cidade-inventario" class="inventario"></section></div></section></section>'
        )
        for script in ["arte-ia", "arte", "inventario"]:
            page.add_script_tag(path=static / f"{script}.js")
        page.evaluate("document.fonts.ready")
        medidas = None
        for lote in casos:
            page.evaluate(
                """nomes => {
              const espacos = rpgInventario.ESPACOS.map(({slot}, i) => ({slot, nome: slot, item: {slot, nome: nomes[i]}}));
              rpgInventario.renderizar(document.querySelector('#cidade-inventario'), {inventario: {espacos, mochila: []}, acoes: {}});
            }""",
                lote,
            )
            slots = page.locator('.inv-palco[data-boneco="pe"] .inv-espaco')
            assert slots.count() == 9
            erros = slots.evaluate_all("""slots => slots.filter(b => {
              const t = b.querySelector('.inv-espaco-rotulo'), s = getComputedStyle(t);
              const a = b.getBoundingClientRect(), r = t.getBoundingClientRect();
              return b.scrollWidth > b.clientWidth || b.scrollHeight > b.clientHeight ||
                s.webkitLineClamp !== '2' || s.overflow !== 'hidden' || r.height > 2 * parseFloat(s.lineHeight) + 1 ||
                r.left < a.left || r.right > a.right || r.top < a.top || r.bottom > a.bottom;
            }).map(b => b.dataset.slot)""")
            assert not erros, (w, erros)
            atual = slots.evaluate_all("bs => bs.map(b => [b.offsetWidth, b.offsetHeight])")
            if medidas is None:
                medidas = atual
            assert atual == medidas, (w, medidas, atual)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            for i, nome in enumerate(lote):
                slot = slots.nth(i)
                if w < 600:
                    slot.tap()
                else:
                    slot.click()
                detalhe = page.locator(".inv-detalhes .inv-det-nome")
                assert detalhe.is_visible() and detalhe.text_content() == page.evaluate("rpgInventario.pecas.rotulo", nome)
                assert detalhe.evaluate("e => e.scrollWidth <= e.clientWidth && e.scrollHeight <= e.clientHeight"), (
                    w,
                    nome,
                    detalhe.evaluate("e=>[e.scrollWidth,e.clientWidth,e.scrollHeight,e.clientHeight]"),
                )
        print(f"{w}×{h}: {len(casos) * 9} slots e detalhes sem vazamento")
        page.close()
    browser.close()
