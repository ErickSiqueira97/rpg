"""Bug 13 do playtest de 15/12 (noite): nomes grudados no texto e NPC que fala sem entrar no painel."""
from types import SimpleNamespace

from app.story import falantes_da_cena, nomes_da_cena, separar_nomes_colados
from app.turno_etapas import com_falantes


def test_bug13_lugar_novo_tambem_e_separado():
    antes = {"local": "Cais de Véspera", "npcs": [], "inimigos": []}
    depois = {"local": "Galeria da lanterna", "npcs": [], "inimigos": []}
    texto = "Você vai atéGaleria da lanterna e para."
    assert separar_nomes_colados(texto, nomes_da_cena(antes, depois)) == "Você vai até Galeria da lanterna e para."


def test_bug13_quem_fala_na_cena_entra_no_painel():
    narrativa = "Maíra aperta a caixa contra o peito. — Não abra aqui — diz Maíra, olhando o farol."
    assert falantes_da_cena(narrativa, "Falo com Maíra sobre a caixa", ["Rizzo"]) == ["Maíra"]
    parsed = SimpleNamespace(narrative=narrativa, patch={"beat": "x"})
    patch = com_falantes(parsed, {"npcs": [{"nome": "Tácito", "presente": True}], "inimigos": []}, "Falo com Maíra", "Rizzo")
    assert [n["nome"] for n in patch["npcs"]] == ["Tácito", "Maíra"]


def test_bug13_heroi_e_inimigo_nao_viram_npc():
    narrativa = "Rizzo responde com um grito. O Guardião avisa que ninguém passa."
    assert falantes_da_cena(narrativa, "", ["Rizzo", "Guardião do Farol de Véspera"]) == []


def test_bug13_palavra_de_inicio_de_frase_nao_vira_npc():
    assert falantes_da_cena("Então diz o vento que a noite cai. Depois responde o mar.", "", []) == []
