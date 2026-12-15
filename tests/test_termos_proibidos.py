"""Nenhum termo protegido (docs/referencias/README.md) em texto do jogo."""

import json
import pathlib

from app.termos import termos_proibidos

RAIZ = pathlib.Path(__file__).resolve().parent.parent
EXTENSOES = {".py", ".json", ".js", ".html", ".css"}
# Palavra-chave de busca, nunca exibida: "santuario" escolhe o banner de ruína.
# Catálogo do SRD 5.2.1 (data/srd52/ATRIBUICAO.md): referência, não texto do jogo. A tradução comunitária chama a
# magia Sanctuary de "Santuário"; o nome muda se ela for adaptada para o jogo.
PERMITIDOS = {("app/banners.py", "Santuário")} | {
    (f"data/srd52/pt-BR/{tipo}.json", "Santuário")
    for tipo in ("features", "levels", "magic-items", "monsters", "spells", "subclasses")
} | {("data/srd52/filtro.json", "Santuário")}


def _texto_sem_aliases(caminho: pathlib.Path) -> str:
    """Os aliases dos arquétipos servem só para a busca de personagem e nunca são exibidos."""
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    for item in dados:
        item.pop("aliases", None)
    return json.dumps(dados, ensure_ascii=False)


def test_detector_acha_termo_sem_acento_e_sem_caixa():
    assert termos_proibidos("ele usou o CHAKRA todo") == ["chakra"]
    assert termos_proibidos("um pokemon selvagem") == ["Pokémon"]
    assert termos_proibidos("a magia dele era forte") == []


def test_jogo_sem_termos_protegidos():
    achados = []
    for base in ("app", "data", "static"):
        for caminho in (RAIZ / base).rglob("*"):
            if caminho.suffix not in EXTENSOES or "__pycache__" in caminho.parts or caminho.name == "termos.py":
                continue
            relativo = caminho.relative_to(RAIZ).as_posix()
            if relativo == "data/arquetipos.json":
                texto = _texto_sem_aliases(caminho)
            else:
                texto = caminho.read_text(encoding="utf-8", errors="ignore")
            for numero, linha in enumerate(texto.splitlines(), 1):
                for termo in termos_proibidos(linha):
                    if (relativo, termo) not in PERMITIDOS:
                        achados.append(f"{relativo}:{numero}: {termo}")
    assert achados == []
