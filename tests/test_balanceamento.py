"""Fase 4 (R): o relatório de balanceamento por rank e a catraca dele (scripts/balanceamento.py)."""

import importlib.util
import json
from pathlib import Path

from app.catalog import RACES
from app.engine.duel import fight, make_profile
from app.engine.sheet import CLASSES

RAIZ = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("balanceamento", RAIZ / "scripts" / "balanceamento.py")
bal = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bal)


def test_a_luta_conta_a_vida_dos_dois_lados():
    attrs = bal.atributos("espadachim")
    r = fight(make_profile("espadachim", attrs, 3, nome="a"), make_profile("sentinela", bal.atributos("sentinela"), 3, nome="b"), "t|1")
    assert "vida" in r and "vidaOponente" in r
    assert (r["vida"] == 0) or (r["vidaOponente"] == 0) or r["vencedor"] == "empate"


def test_atributos_padrao_na_ordem_da_classe():
    for classe in CLASSES:
        a = bal.atributos(classe)
        assert sorted(a.values(), reverse=True) == list(bal.VALORES) and len(a) == 6


def test_catraca_so_pega_o_que_se_afasta_de_50():
    base = {"classe|S|x": 60, "classe|S|y": 45}
    assert bal.piorou({"classe|S|x": 63, "classe|S|y": 42}, base) == []          # dentro da tolerância
    assert bal.piorou({"classe|S|x": 40, "classe|S|y": 52}, base) == []          # chegou mais perto de 50
    assert bal.piorou({"classe|S|x": 64, "classe|S|y": 45}, base) == ["classe|S|x: 60% para 64%"]
    assert bal.piorou({"classe|S|z": 50}, {}) == ["classe|S|z: 50% sem número na base (rode com --gravar)"]


def test_a_base_cobre_todas_as_classes_racas_e_ranks():
    base = json.loads((RAIZ / "docs" / "balanceamento.json").read_text(encoding="utf-8"))
    for rank in bal.NIVEIS:
        for classe in CLASSES:
            assert f"classe|{rank}|{classe}" in base
        for raca in RACES:
            if raca["id"] != "humano":
                assert f"raca|{rank}|{raca['id']}" in base


def test_a_faixa_derruba_o_ci_e_a_base_esta_toda_nela():
    """Plano de 15/12 (auditoria nota 90), item 1: toda classe e toda raça entre 35% e 65% em todos os ranks.
    A faixa deixou de ser só aviso: fora dela o script sai com 1 e o --gravar recusa gravar a base."""
    assert bal.LIMITES == {"classe": (35, 65), "raca": (35, 65)}
    base = json.loads((RAIZ / "docs" / "balanceamento.json").read_text(encoding="utf-8"))
    fora = {k: v for k, v in base.items() if not 35 <= v <= 65}
    assert fora == {}
    fonte = (RAIZ / "scripts" / "balanceamento.py").read_text(encoding="utf-8")
    assert 'return 1 if ruins or r["fora"] else 0' in fonte and "Base não gravada" in fonte


def test_main_falha_com_classe_fora_da_faixa(monkeypatch, tmp_path):
    base = json.loads((RAIZ / "docs" / "balanceamento.json").read_text(encoding="utf-8"))
    falso = {"classes": {}, "racas": {}, "fora": ["rank B: classe idolo vence 72% (faixa 35–65)"]}
    monkeypatch.setattr(bal, "relatorio", lambda lutas=40: falso)
    monkeypatch.setattr(bal, "markdown", lambda r: "")
    monkeypatch.setattr(bal, "taxas", lambda r: dict(base))
    monkeypatch.setattr("sys.argv", ["balanceamento.py", "--resumo", str(tmp_path / "r.md")])
    assert bal.main() == 1
    monkeypatch.setattr(bal, "BASE", tmp_path / "base.json")
    monkeypatch.setattr("sys.argv", ["balanceamento.py", "--gravar"])
    assert bal.main() == 1 and not (tmp_path / "base.json").exists()


def test_o_ci_roda_o_balanceamento():
    ci = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "python scripts/balanceamento.py" in ci


def test_o_ci_barra_cobertura_abaixo_de_90():
    """Plano de 14/12, Fase A: o passo falha sozinho (sem pipe, que esconderia o código de saída).
    Desde a otimização de 24/12 o portão mora no job `cobertura`, alimentado só pelas pernas
    3.12 (os dois grupos do split): é ele quem junta os dados das pernas e cobra os 90%."""
    ci = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    job = ci.split("\n  cobertura:\n", 1)[1].split("\n  balanceamento:", 1)[0]
    assert "needs: test" in job  # o portão só consome as pernas 3.12, como o `if` da matriz fazia
    passo = job.split("- name: portão de cobertura (90%)", 1)[1].split("\n\n", 1)[0]
    assert "run: coverage report --fail-under=90 --format=total" in passo and "|" not in passo.split("run:", 1)[1]
    assert "--cov=app" in ci


def test_o_ci_roda_os_testes_de_tela():
    """Fase 4 (S): o job do Playwright sobe o servidor em modo falso e roda scripts/ux/checar-ci.mjs."""
    ci = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    job = ci.split("  telas:\n", 1)[1].split("\n  lint:\n", 1)[0]
    assert "RPG_LLM_FAKE=1" in job and "node scripts/ux/checar-ci.mjs" in job and "--prefix /tmp/pw" in job
    script = (RAIZ / "scripts" / "ux" / "checar-ci.mjs").read_text(encoding="utf-8")
    assert "[[375, 812], [1280, 800]]" in script and '["light", "dark"]' in script


def test_o_ci_joga_um_duelo_ao_vivo():
    """Fase 4 (T): duas contas jogam um duelo inteiro; abrir a aba Duelos confere os convites na hora."""
    ci = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "node scripts/ux/checar-duelo-ao-vivo.mjs" in ci
    duelos = (RAIZ / "static" / "duelos.js").read_text(encoding="utf-8")
    assert 'document.querySelector("#tela-tab-duelos")?.addEventListener("click"' in duelos


def test_fontes_fora_do_head():
    """Fase 4 (V): o CSS das fontes não bloqueia a primeira pintura; o tema.js o insere por script. Desde o item 2
    do plano de 15/12 ele vem do próprio servidor, sem preconnect para o Google."""
    for pagina in ("index.html", "admin.html", "changelog.html"):
        html = (RAIZ / "static" / pagina).read_text(encoding="utf-8")
        assert "fonts.googleapis.com" not in html and "fonts.gstatic.com" not in html, pagina
        assert "/static/tema.js" in html and 'href="/static/fontes/fontes.css"' not in html, pagina
    tema = (RAIZ / "static" / "tema.js").read_text(encoding="utf-8")
    assert '"/static/fontes/fontes.css"' in tema and "document.head.appendChild(fontes)" in tema


def test_primeira_pintura_sem_bloqueio():
    """Fase 4 (W): scripts com defer, a gravura da entrada sem lazy, e mapa/mesa.css fora do caminho da primeira pintura."""
    import re

    html = (RAIZ / "static" / "index.html").read_text(encoding="utf-8")
    scripts = re.findall(r"<script[^>]*src=\"(/static/[^\"]+)\"[^>]*>", html)
    sem_defer = [s for s in re.findall(r"<script(?![^>]*defer)[^>]*src=\"(/static/[^\"]+)\"", html)]
    assert len(scripts) > 20 and [s.split("?")[0] for s in sem_defer] == ["/static/tema.js"]
    assert html.index("/static/app.js") < html.index("/static/duelos.js")  # a ordem de antes continua valendo
    farol = re.search(r"<img[^>]*farol-de-vespera[^>]*O farol de Véspera aceso[^>]*>", html).group(0)
    assert 'loading="lazy"' not in farol and 'fetchpriority="high"' in farol
    for css in ("/static/mapa.css", "/static/mesa/mesa.css"):
        link = re.search(r"<link[^>]*" + re.escape(css) + r"[^>]*>", html).group(0)
        assert 'media="print"' in link and "data-tardio" in link and "onload" not in link
    tema = (RAIZ / "static" / "tema.js").read_text(encoding="utf-8")
    assert 'link[data-tardio]' in tema and 'l.media = "all"' in tema


def test_arena_usa_o_golpe_principal_de_cada_classe():
    """Balanceamento, fase 2: técnica, fúria, golpe oculto e marcos entram na luta rápida."""
    from app.engine.duel import _cast, _tecnica_pagavel, _vale_esconder
    from app.engine.rng import roller

    grim = make_profile("grimorista", bal.atributos("grimorista"), 9, nome="g")
    assert grim["tecnicas"] and grim["pe"] > 0
    tecnica = _tecnica_pagavel(grim)
    assert tecnica and tecnica["dados"] >= 5  # círculo 3 ou mais no nível 9
    alvo = make_profile("sentinela", bal.atributos("sentinela"), 9, nome="s")
    pe_antes = grim["pe"]
    linha = _cast(roller("t|cast"), grim, alvo, tecnica, False)
    assert tecnica["nome"] in linha and grim["pe"] == pe_antes - tecnica["custo"]
    furioso = make_profile("furioso", bal.atributos("furioso"), 9, nome="f")
    assert furioso["furia"] and furioso["danoExtra"] == 2  # fase 4: Fúria sem bônus de dano; +2 do marco Fúria Afiada
    assert furioso["criticoMin"] == 20  # o marco do nível 9 agora é de perícia (Instinto da Fera)
    sombra = make_profile("sombra", bal.atributos("sombra"), 9, nome="o")
    assert sombra["golpeOculto"] == 5
    assert sombra["olhoNaBrecha"]  # meio golpe oculto todo turno: esconder perde a vez à toa
    assert not _vale_esconder({**sombra, "tecnicas": []})
    assert _vale_esconder({**sombra, "tecnicas": [], "olhoNaBrecha": False})  # sem a brecha, esconder e golpear rende mais
    assert not _vale_esconder({**sombra, "tecnicas": [], "olhoNaBrecha": False, "escondido": True})
    esp = make_profile("espadachim", bal.atributos("espadachim"), 5, nome="e")
    esp4 = make_profile("espadachim", bal.atributos("espadachim"), 4, nome="e")
    assert esp["ataque"] >= esp4["ataque"] + 1  # proficiência e marco Postura de Duelo
    assert make_profile("espadachim", bal.atributos("espadachim"), 9, nome="e")["danoExtra"] == 2  # Corte Decisivo no nível 9
    r = fight(grim, alvo, "t|2")
    assert any("✨ g:" in linha for linha in r["linhas"])


def test_o_ci_roda_o_axe_nas_telas():
    """Plano de 14/12, Fase B: axe-core em cada tela do Playwright; o que já falha fica em docs/acessibilidade.json."""
    import json

    ci = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "axe-core@4.14.1" in ci and "AXE=/tmp/pw/node_modules/axe-core/axe.min.js node scripts/ux/checar-ci.mjs" in ci
    script = (RAIZ / "scripts" / "ux" / "checar-ci.mjs").read_text(encoding="utf-8")
    assert '"wcag2a", "wcag2aa", "wcag21a", "wcag21aa"' in script and 'v.impact === "serious" || v.impact === "critical"' in script
    base = json.loads((RAIZ / "docs" / "acessibilidade.json").read_text(encoding="utf-8"))
    # Telas que já passam limpas continuam limpas: lista vazia não pode ganhar item sem revisão.
    assert base["login"] == [] and base["minha-vitrine"] == []
    assert sum(len(v) for v in base.values()) <= 17, "a lista de violações aceitas só pode diminuir"
