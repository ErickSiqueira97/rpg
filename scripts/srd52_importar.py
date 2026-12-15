"""Importa o catálogo do SRD 5.2.1 para data/srd52/ a partir de um clone do 5e-bits/5e-srd-api.

Uso: python scripts/srd52_importar.py CAMINHO_DO_CLONE

Copia os 25 tipos de `packages/5e-database/src/2024/en` (texto do SRD em inglês) e de `.../pt-BR`
(tradução comunitária, só os campos traduzidos), um registro por linha, sem mudar nenhum valor,
e regrava data/srd52/catalogo.json com o commit de origem e as contagens. Rode de novo para
atualizar o catálogo; o diff mostra o que a fonte mudou.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "data" / "srd52"
IDIOMAS = ("en", "pt-BR")
# Texto exigido pela seção Legal Information do SRD 5.2.1 (conferido no PDF oficial em 15/12/2026).
ATRIBUICAO = (
    "This work includes material from the System Reference Document 5.2.1 (\u201cSRD 5.2.1\u201d) by Wizards of "
    "the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative "
    "Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode."
)

# Nome do arquivo da fonte (sem o prefixo 5e-SRD-) -> rótulo em português.
TIPOS = {
    "ability-scores": "Atributos",
    "alignments": "Tendências",
    "backgrounds": "Antecedentes",
    "classes": "Classes",
    "conditions": "Condições",
    "damage-types": "Tipos de dano",
    "equipment-categories": "Categorias de equipamento",
    "equipment": "Equipamento",
    "feats": "Talentos",
    "features": "Características de classe",
    "languages": "Idiomas",
    "levels": "Progressão por nível",
    "magic-items": "Itens mágicos",
    "magic-schools": "Escolas de magia",
    "monsters": "Monstros e animais",
    "poisons": "Venenos",
    "proficiencies": "Proficiências",
    "skills": "Perícias",
    "species": "Espécies",
    "spells": "Magias",
    "subclasses": "Subclasses",
    "subspecies": "Linhagens de espécie",
    "traits": "Traços de espécie",
    "weapon-mastery-properties": "Maestrias de arma",
    "weapon-properties": "Propriedades de arma",
}


def gravar(caminho: Path, registros: list) -> None:
    linhas = [json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in registros]
    caminho.write_text("[\n" + ",\n".join(linhas) + "\n]\n", encoding="utf-8")


def main(clone: Path) -> None:
    fonte = clone / "packages" / "5e-database" / "src" / "2024"
    commit = subprocess.run(["git", "-C", str(clone), "rev-parse", "HEAD"], capture_output=True, text=True,
                            check=True).stdout.strip()
    contagens = {}
    for idioma in IDIOMAS:
        (DESTINO / idioma).mkdir(parents=True, exist_ok=True)
        for tipo in TIPOS:
            registros = json.loads(_achar(fonte / idioma, tipo).read_text(encoding="utf-8"))
            gravar(DESTINO / idioma / f"{tipo}.json", registros)
            if idioma == "en":
                contagens[tipo] = len(registros)
    manifesto = {
        "srd": "System Reference Document 5.2.1",
        "licenca": "CC-BY-4.0",
        "atribuicao": ATRIBUICAO,
        "atribuicao_detalhada": "ATRIBUICAO.md",
        "fonte": {
            "repositorio": "https://github.com/5e-bits/5e-srd-api",
            "caminho": "packages/5e-database/src/2024",
            "commit": commit,
            "licenca_da_estrutura": "MIT (LICENSE-5e-bits.txt)",
        },
        "idiomas": {"en": "texto do SRD 5.2.1 (referência)", "pt-BR": "tradução comunitária, só os campos traduzidos"},
        "tipos": {tipo: {"rotulo": rotulo, "registros": contagens[tipo]} for tipo, rotulo in TIPOS.items()},
    }
    (DESTINO / "catalogo.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _achar(pasta: Path, tipo: str) -> Path:
    """O arquivo da fonte é 5e-SRD-<Tipo-Com-Iniciais>.json; acha sem depender da caixa."""
    alvo = f"5e-srd-{tipo}.json"
    for arquivo in pasta.iterdir():
        if arquivo.name.lower() == alvo:
            return arquivo
    raise FileNotFoundError(f"{tipo} não está em {pasta}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
