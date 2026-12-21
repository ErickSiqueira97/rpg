"""Fase 1d, item 7: um formatador só de rank, aviso de ato acima do nível antes de entrar e o pós-partida da Liga
uma vez só, no fim."""

from pathlib import Path

from app.guilda import rotulo_rank
from app.sagas import aviso_de_nivel

STATIC = Path(__file__).resolve().parent.parent / "static"


def test_um_formatador_so_de_rank():
    assert rotulo_rank("E") == "Rank E" and rotulo_rank(None) == "Sem rank"
    for nome in ("rotas_personagens.py", "mapas.py"):
        texto = (STATIC.parent / "app" / nome).read_text(encoding="utf-8")
        assert "rotulo_rank(" in texto and "Rank da Guilda: {" not in texto and "Rank {rank} da Guilda" not in texto


def test_ato_acima_do_nivel_avisa_no_cartao_antes_de_entrar():
    assert aviso_de_nivel(5, {"nivel": 2})["avisoNivel"].startswith("Acima do seu nível: ato para o nível 5")
    assert aviso_de_nivel(3, {"nivel": 3}) == {} and aviso_de_nivel(5, None) == {}
    # Aventuras por rank (20/12): o aviso do ato da vez está nos fatos do detalhe, acima do "Iniciar".
    assert "proximo && proximo.avisoNivel]" in (STATIC / "aventuras.js").read_text(encoding="utf-8")


def test_pos_partida_da_liga_uma_vez_e_so_no_fim():
    tela = (STATIC / "duelo-tela.js").read_text(encoding="utf-8")
    assert "posPartidaDoDuelo !== d.id" in tela  # uma vez por duelo, no fim (renderizarFimDuelo)
    pos = (STATIC / "pos-partida.js").read_text(encoding="utf-8")
    assert "jaMostradas.has(p.id)" in pos
