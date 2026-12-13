"""Rankings com cara de jogo (Fase 1): os 7 emblemas das ligas, em 3 tamanhos, leves e com fundo transparente."""

from pathlib import Path

from PIL import Image

from app.engine import liga as motor

PASTA = Path("static/emblemas")
LIGAS = [lid for lid, _nome, _div in motor.LIGAS] + [motor.TRONO[0]]


def test_um_emblema_por_liga_em_tres_tamanhos():
    assert LIGAS == ["recruta", "andarilho", "guardiao", "veterano", "mestre", "lendas", "trono"]
    for liga in LIGAS:
        for px in (512, 256, 96):
            im = Image.open(PASTA / f"{liga}-{px}.webp")
            assert im.size == (px, px) and im.mode == "RGBA", (liga, px)
            # Fundo transparente: os cantos não têm nada.
            assert all(im.getpixel(c)[3] == 0 for c in ((0, 0), (px - 1, 0), (0, px - 1), (px - 1, px - 1))), (liga, px)
    assert sorted(p.name for p in PASTA.iterdir()) == sorted(f"{l}-{px}.webp" for l in LIGAS for px in (512, 256, 96))


def test_emblemas_leves_e_fora_da_primeira_tela():
    assert sum(p.stat().st_size for p in PASTA.iterdir()) < 600_000
    assert "/static/emblemas/" not in Path("static/index.html").read_text(encoding="utf-8")
    js = Path("static/rankings.js").read_text(encoding="utf-8")
    assert '"/static/emblemas/" + id + "-"' in js  # só baixa quando o painel (carregado sob demanda) abre


def test_o_trono_e_o_maior_de_todos():
    # A escala cresce a cada liga: o Recruta está entre os menores e o Trono Vazio é o maior.
    def area(liga):
        a = Image.open(PASTA / f"{liga}-256.webp").split()[3]
        return a.point(lambda v: 255 if v > 128 else 0).histogram()[255]
    areas = [area(l) for l in LIGAS]
    assert areas[-1] == max(areas) and areas[0] in sorted(areas)[:2], areas
