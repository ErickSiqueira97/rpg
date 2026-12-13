"""Rankings com cara de jogo (Fase 1): os 7 emblemas das ligas, em 3 tamanhos, leves e com fundo transparente."""

from pathlib import Path

from app.engine import liga as motor

PASTA = Path("static/emblemas")
LIGAS = [lid for lid, _nome, _div in motor.LIGAS] + [motor.TRONO[0]]


def _webp(caminho: Path) -> tuple[int, int, bool]:
    """Largura, altura e se tem transparência, lidos do cabeçalho VP8X do WebP (sem precisar do Pillow no CI)."""
    d = caminho.read_bytes()[:30]
    assert d[:4] == b"RIFF" and d[8:12] == b"WEBP" and d[12:16] == b"VP8X", caminho
    largura = 1 + int.from_bytes(d[24:27], "little")
    altura = 1 + int.from_bytes(d[27:30], "little")
    return largura, altura, bool(d[20] & 0x10)


def test_um_emblema_por_liga_em_tres_tamanhos():
    assert LIGAS == ["recruta", "andarilho", "guardiao", "veterano", "mestre", "lendas", "trono"]
    for liga in LIGAS:
        for px in (512, 256, 96):
            assert _webp(PASTA / f"{liga}-{px}.webp") == (px, px, True), (liga, px)
    assert sorted(p.name for p in PASTA.iterdir()) == sorted(f"{l}-{px}.webp" for l in LIGAS for px in (512, 256, 96))


def test_emblemas_leves_e_fora_da_primeira_tela():
    assert sum(p.stat().st_size for p in PASTA.iterdir()) < 600_000
    assert "/static/emblemas/" not in Path("static/index.html").read_text(encoding="utf-8")
    js = Path("static/rankings.js").read_text(encoding="utf-8")
    assert '"/static/emblemas/" + id + "-"' in js  # só baixa quando o painel (carregado sob demanda) abre

