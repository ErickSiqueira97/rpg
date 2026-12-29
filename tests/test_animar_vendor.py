"""Anime.js PR 1 (cartão 135): o bundle vendorizado é o build provado na bancada, e só baixa quando Aventuras ou a
missão abrem (fora da primeira tela, que tem teto de 240 KB em test_peso_do_front.py)."""

import hashlib
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"
ANIME = STATIC / "vendor" / "anime.umd.min.js"


def test_anime_vendorizado_e_o_build_provado():
    corpo = ANIME.read_bytes()
    assert len(corpo) == 131263
    assert hashlib.sha256(corpo).hexdigest() == "9df840054841d06180fd6c745210647316baaef08b63b066497c38c4590defd2"
    assert b"@version v5.1.0" in corpo[:200] and b"@license MIT" in corpo[:200]


def test_anime_e_ajudante_fora_da_primeira_tela_e_sem_cdn():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert "anime" not in html and "animar.js" not in html
    animar = (STATIC / "animar.js").read_text(encoding="utf-8")
    assert '"/static/vendor/anime.umd.min.js?v=' in animar and "http" not in animar
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    assert 'const ANIMAR_JS = "/static/animar.js?v=' in app
