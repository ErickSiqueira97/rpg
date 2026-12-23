"""Retrato do personagem: galeria própria (estilo gravura) ou imagem enviada pelo jogador.

Nada é baixado de fora. A galeria é desenhada no navegador a partir do id
(raça, classe ou neutro); o upload fica no mesmo volume do banco.
"""

from __future__ import annotations

import re
import uuid
from pathlib import Path

from app.catalog import CLASS_MILESTONES, RACES

MAX_BYTES = 2 * 1024 * 1024
FILE_NAME = re.compile(r"^[0-9a-f]{32}\.(png|jpg|webp)$")
MEDIA_TYPES = {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp"}
_RACE_IDS = {race["id"] for race in RACES}
_CLASS_IDS = set(CLASS_MILESTONES)


def is_gallery_id(value: str) -> bool:
    if value == "neutro":
        return True
    kind, _, key = value.partition(":")
    if kind == "raca":
        if key in _RACE_IDS:
            return True
        # A gravura do outro corpo vem com o sufixo que o cliente monta
        # (static/retrato.js: "humano-feminino") — a base precisa ser uma raça de verdade.
        base, _, corpo = key.rpartition("-")
        return corpo in ("masculino", "feminino") and base in _RACE_IDS
    if kind == "classe":
        return key in _CLASS_IDS
    return False


def gallery_portrait(value: str) -> dict:
    return {"tipo": "galeria", "id": value}


def image_extension(data: bytes) -> str | None:
    """Confere a assinatura do arquivo; o Content-Type do cliente não basta."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def portraits_dir(database_path: str) -> Path:
    base = Path(database_path).parent if database_path != ":memory:" else Path("data")
    return base / "retratos"


def save_upload(database_path: str, data: bytes) -> tuple[dict | None, str]:
    """Grava a imagem e devolve (retrato, erro)."""
    if not data:
        return None, "Envie uma imagem."
    if len(data) > MAX_BYTES:
        return None, "Imagem grande demais (máximo 2 MB)."
    ext = image_extension(data)
    if ext is None:
        return None, "Formato não aceito. Use PNG, JPG ou WEBP."
    folder = portraits_dir(database_path)
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{ext}"
    (folder / name).write_bytes(data)
    return {"tipo": "upload", "arquivo": name, "url": f"/api/retratos/{name}"}, ""


def remove_upload(database_path: str, portrait: dict | None) -> None:
    if not isinstance(portrait, dict) or portrait.get("tipo") != "upload":
        return
    name = str(portrait.get("arquivo") or "")
    if not FILE_NAME.match(name):
        return
    path = portraits_dir(database_path) / name
    try:
        path.unlink()
    except FileNotFoundError:
        pass
