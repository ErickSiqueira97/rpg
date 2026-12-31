"""Fase B (plano de 14/12): as cores fixas de gravura.css e ux.css viraram tokens --fixo-* em styles.css.

Um hex solto nesses dois arquivos só pode diminuir (catraca): cor nova entra como token de tema (--papel,
--tinta, --ouro...) ou, se não muda com o tema, como --fixo-* na paleta de styles.css.
"""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"
# Hex que ainda sobram (cores usadas uma vez só). Baixe ao trocar alguma por token; nunca suba.
TETO_HEX = {"gravura.css": 49, "ux.css": 15}
NEUTROS = {"#000", "#fff", "#000000", "#ffffff"}


def _hex_soltos(nome: str) -> list[str]:
    achados = []
    for linha in (STATIC / nome).read_text(encoding="utf-8").splitlines():
        if linha.strip().startswith("--"):  # declaração de token (ex.: o bloco que fixa o tema claro)
            continue
        achados += [h for h in re.findall(r"#[0-9a-fA-F]{3,8}\b", linha) if h.lower() not in NEUTROS]
    return achados


def _paleta() -> dict[str, str]:
    css = (STATIC / "styles.css").read_text(encoding="utf-8")
    return dict(re.findall(r"--(fixo-[a-z-]+):\s*(#[0-9a-f]{6});", css))


def test_hex_soltos_so_diminuem():
    for nome, teto in TETO_HEX.items():
        achados = _hex_soltos(nome)
        assert len(achados) <= teto, f"{nome}: {len(achados)} cores em hex (teto {teto}); use um token"
        repetidas = {h.lower() for h in achados if sum(x.lower() == h.lower() for x in achados) > 1}
        assert not repetidas, f"{nome}: cor repetida sem token: {sorted(repetidas)}"
        paleta = set(_paleta().values())
        assert not paleta & {h.lower() for h in achados}, f"{nome}: cor que já tem token --fixo-*"


def test_todo_token_fixo_usado_existe_e_toda_a_paleta_e_usada():
    paleta = _paleta()
    # 37 desde 24/12: --fixo-violeta, --fixo-anil e --fixo-anil-escuro saíram com zero uso (migração dos roxos).
    assert len(paleta) >= 37 and len(set(paleta.values())) == len(paleta)
    usados = set()
    for nome in ("gravura.css", "ux.css"):
        usados |= set(re.findall(r"var\(--(fixo-[a-z-]+)\)", (STATIC / nome).read_text(encoding="utf-8")))
    assert usados <= set(paleta), f"token sem definição: {sorted(usados - set(paleta))}"
    assert set(paleta) <= usados, f"token da paleta sem uso: {sorted(set(paleta) - usados)}"
