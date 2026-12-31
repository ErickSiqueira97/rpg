from app.engine.chamado import OBJETIVOS
from app.engine.sheet import blank_sheet
from app.rotas_comum import _public_character
from app.story import Character
from app.voz_servidor import MOTORES, Vozes, limpar_texto


def test_nome_publico_nao_altera_o_heroi():
    nome = "🎲 Íris◆d’Água 👍🏽 ⓘ"
    a = dict(forca=14, agilidade=16, vigor=14, percepcao=12, intelecto=10, essencia=10)
    heroi = Character("id", "u", nome, "Porto", "cacador", "", a, blank_sheet("cacador", a))
    dados = _public_character(heroi)
    assert dados["nome"] == dados["detalhamento"]["identidade"]["nome"] == "Íris d’Água"
    assert heroi.name == nome


def test_sintese_nao_le_simbolos_nem_cola_palavras():
    assert limpar_texto("🎲 Íris◆fala 👍🏽 ⓘ! • ⟶ 2d6+3 − 1") == "Íris fala! 2d6+3 − 1"
    assert limpar_texto("⚙️ 1️⃣ 👨‍👩‍👧") == ""


def test_vozes_do_servidor_preservam_ids(tmp_path, monkeypatch):
    chave = "pt-BR-AntonioNeural"
    monkeypatch.setitem(MOTORES["edge"]["vozes"], chave, "🔊 Antônio")
    motor = next(m for m in Vozes(tmp_path).publico() if m["id"] == "edge")
    assert next(v for v in motor["vozes"] if v["id"] == chave)["nome"] == "Antônio"


def test_chamado_varia_a_abertura_sem_esconder_as_condicoes():
    assert len({texto.split()[0] for texto in OBJETIVOS.values()}) == len(OBJETIVOS)
    assert "sem perder PV" in OBJETIVOS["vencer_ileso"]
    assert all(p in OBJETIVOS["social"] for p in ("Persuasão", "Enganação", "Intimidação", "Atuação"))
