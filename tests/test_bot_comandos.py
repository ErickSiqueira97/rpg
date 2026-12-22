"""Comandos do chat do bot do Discord (bot-discord/comandos.py).

Prova viva de 22/12: "! narrar" (com espaço) era ignorado em silêncio e o dono achou que o bot estava
quebrado. O parser não importa o discord.py, então roda aqui sem as dependências do bot.
"""

import importlib.util
import sys
from pathlib import Path

import pytest

_CAMINHO = Path(__file__).resolve().parents[1] / "bot-discord" / "comandos.py"
_spec = importlib.util.spec_from_file_location("bot_discord_comandos", _CAMINHO)
comandos = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = comandos  # o @dataclass procura o módulo pelo nome
_spec.loader.exec_module(comandos)
Comando, interpretar, guia = comandos.Comando, comandos.interpretar, comandos.guia


@pytest.mark.parametrize("texto", ["!narrar", "! narrar", "!NARRAR", "!Narrar", "!  narrar  "])
def test_narrar_colado_com_espaco_e_maiusculas(texto):
    assert interpretar(texto) == Comando("narrar", "")


@pytest.mark.parametrize("texto", ["!narrar ABC123", "! narrar ABC123", "!NARRAR ABC123", "! Narrar   ABC123 "])
def test_narrar_com_o_codigo_da_sala(texto):
    assert interpretar(texto) == Comando("narrar", "ABC123")


def test_narrar_com_o_link_inteiro_mantem_o_argumento():
    link = "<https://rpgmultiverso.com.br/?sala=ABC123>"
    assert interpretar(f"! narrar {link}") == Comando("narrar", link)


@pytest.mark.parametrize("texto, nome", [
    ("!calar", "calar"), ("! calar", "calar"), ("!CALAR", "calar"),
    ("!status", "status"), ("! status", "status"), ("!Status", "status"),
])
def test_calar_e_status(texto, nome):
    assert interpretar(texto) == Comando(nome, "")


@pytest.mark.parametrize("texto", ["!narra", "!narrar2", "! narrador", "!xyz", "!ajuda"])
def test_comando_desconhecido_com_exclamacao(texto):
    assert interpretar(texto).nome is None


@pytest.mark.parametrize("texto", ["narrar", " !narrar", "oi pessoal", "", "!", "!!!", "! ", "!?", "!123"])
def test_fora_de_comando_o_bot_fica_calado(texto):
    assert interpretar(texto) is None


@pytest.mark.parametrize("texto", ["!narra", "!narrar2", "! narar"])
def test_guia_sugere_o_comando_parecido(texto):
    linha = guia(texto)
    assert "Você quis dizer !narrar?" in linha
    assert "\n" not in linha


def test_guia_de_status_e_calar():
    assert "Você quis dizer !status?" in guia("!statu")
    assert "Você quis dizer !calar?" in guia("! cala")


def test_guia_sem_parecido_lista_os_comandos_e_nao_repete_o_digitado():
    linha = guia("!ajuda @everyone")
    assert "@everyone" not in linha and "Você quis dizer" not in linha
    assert "!narrar" in linha and "!calar" in linha and "!status" in linha
