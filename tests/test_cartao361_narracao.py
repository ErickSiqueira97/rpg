"""Cartão 361 · Nota 91, frente Narração: prosa limpa e fiel ao estado do motor.

- item 2: morto não recua nem foge na prosa; o herói não desfere "três golpes" quando o motor rolou um.
- item 4: a tela recebe a prosa uma vez, já conferida; a cena reescrita não troca o que o jogador já leu.
"""

import sys
from pathlib import Path

import pytest

from app.memory import conferir_alvo_e_atores, conferir_golpes_contados

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_narrador import _mesa  # noqa: E402
from test_cartao290_narrador_fio import Provedor, _gateway  # noqa: E402
from test_narrador_v99 import _sse  # noqa: E402


# ------------------------------------------------------------------ item 2: prosa contra o estado


def test_inimigo_caido_nao_recua_nem_foge():
    mundo = {"inimigos": [{"id": "croc", "nome": "Crocodilo", "vida": 0, "vidaMax": 8, "ativo": False}]}
    resolved = {"linhas": [], "rolagem": {}}
    assert any(p.startswith("ATORES:") for p in conferir_alvo_e_atores("O Crocodilo recua para a água.", mundo, resolved))
    assert any(p.startswith("ATORES:") for p in conferir_alvo_e_atores("O Crocodilo foge pela margem.", mundo, resolved))
    assert conferir_alvo_e_atores("O Crocodilo não se levanta mais.", mundo, resolved) == []


def test_golpes_da_prosa_nao_passam_dos_rolados():
    um = {"rolagem": {"tipo": "ataque"}}
    assert conferir_golpes_contados("Você desfere três golpes rápidos no Crocodilo.", um)
    assert conferir_golpes_contados("Você golpeia o Crocodilo duas vezes.", um)
    assert conferir_golpes_contados("Você desfere um golpe firme no Crocodilo.", um) == []
    dois = {"rolagem": {"tipo": "ataque", "golpes": [{}, {}]}}
    assert conferir_golpes_contados("Você desfere dois golpes no Crocodilo.", dois) == []  # Ataque Extra
    assert conferir_golpes_contados("Você conta três golpes no tronco.", {"rolagem": {"tipo": "teste"}}) == []


# ------------------------------------------------------------------ item 4: texto transmitido não muda


@pytest.mark.asyncio
@pytest.mark.parametrize("unica", [False, True])
async def test_cena_reescrita_chega_uma_vez_so_na_tela(tmp_path, unica):
    provedor = Provedor("normal")
    async with _mesa(tmp_path, _gateway(provedor), narrador_chamada_unica=unica) as (app, client, headers, sid):
        sse = {**headers, "Accept": "text/event-stream"}
        await client.post(f"/api/sagas/{sid}/turnos", headers=sse, json={"abertura": True})
        # A mesma prosa da abertura: o validador "repete a abertura" recusa a cena e o servidor a troca.
        eventos = _sse(await client.post(f"/api/sagas/{sid}/turnos", headers=sse,
                                         json={"texto": "Olho a escada do farol.", "idTurno": "c361"}))
        assert "done" in eventos, eventos.get("erro")
        assert len(eventos.get("token", [])) == 1
        assert [t for t in eventos.get("troca", []) if not t.get("rascunho")] == []
        assert eventos["token"][0]["texto"].strip() in eventos["done"][0]["narrativa"]


# ------------------------------------------------------------------ item 6: a escolha final da Prova é decisão


def test_escolha_final_da_prova_chega_ao_narrador_como_decisao():
    import copy

    from app.desfecho import linhas_narrador
    from app.engine import prova
    from app.memory import narrativa_de_reserva
    from tests.test_guilda_prova import _mundo

    world, sheet = _mundo()
    world["marcosConclusao"] = [{"id": i, "rotulo": r, "tipo": t} for i, r, t in prova.PROVA.markers]  # como no jogo
    world["prova"]["etapa"] = "decisao"
    antes = copy.deepcopy(world)
    # Antes de decidir (chamada única: o narrador escreve antes do motor), o aviso é condicional.
    assert any(linha.startswith("DECISÃO FINAL: se a ação") for linha in linhas_narrador(antes))
    res = prova.antes(None, world, sheet, "Protejo o recruta e deixo o selo.", "s")
    depois = res["mundo"]
    linhas = linhas_narrador(depois)
    assert any(linha.startswith("DECISÃO FINAL TOMADA NESTE TURNO («Terceira prova: decisão»)") for linha in linhas)
    assert all("pergunte o que ele faz" not in linha or "não abra" in linha for linha in linhas)
    reserva = narrativa_de_reserva({"rolagem": None, "mundo": depois}, antes, "Protejo o recruta e deixo o selo.")
    assert "O que você faz agora?" not in reserva and reserva.endswith("não há como voltar atrás.")
    # Um turno comum da Prova continua com a pergunta.
    comum, _ = _mundo()
    assert narrativa_de_reserva({"rolagem": None, "mundo": comum}, comum, "olho o salão").endswith("O que você faz agora?")


# ------------------------------------------------------------------ item 3: pessoa fixa em "você"


def test_prosa_que_troca_de_pessoa_pede_reescrita():
    from app.prosa_limpa import troca_de_pessoa

    assert troca_de_pessoa("Você ergue a lanterna. Brisa avança pelo corredor.", "Brisa Costa")
    assert troca_de_pessoa("Você ergue a lanterna. Brisa se esconde atrás da porta.", "Brisa")
    assert troca_de_pessoa("Você respira fundo; o protagonista sente o frio.", "")
    # Falas, vocativo, nome inteiro e o nome como objeto não são troca de pessoa.
    assert not troca_de_pessoa("Você ergue a lanterna. “Brisa avança sem medo”, diz Quitéria.", "Brisa")
    assert not troca_de_pessoa("— Brisa entra primeiro — avisa Quitéria.\nVocê assente.", "Brisa")
    assert not troca_de_pessoa("Quitéria sorri: Brisa, você chegou cedo.", "Brisa")
    assert not troca_de_pessoa("Você sente a capa de Brisa balançar ao vento.", "Brisa")
    assert not troca_de_pessoa("Você é Brisa Costa e ninguém esquece.", "Brisa Costa")
    # Sem "você", a cena não troca (o motor de mesa narra em terceira pessoa).
    assert not troca_de_pessoa("Brisa avança pelo corredor.", "Brisa")


def test_conferencia_da_cena_marca_a_troca_de_pessoa():
    from app.story import parse_narration
    from app.turno_etapas import ConferenciaCena

    conf = ConferenciaCena(resolved={"linhas": [], "rolagem": {}}, world={}, abertura=True, texto_jogador="",
                           progresso={}, conhecimento=None, certezas=None, abertura_gravada="", vida_antes=0,
                           personagem="Brisa")
    cena = parse_narration("<narrativa>Você ergue a lanterna. Brisa avança pelo corredor.</narrativa>")
    assert conf.problemas(cena).get("pessoa") is True
    # Sem reescrita boa, a cena fica como veio (não vira a narração segura do motor).
    assert conf.corrigir(cena, {"pessoa": True}, reescrita_ok=False)[0].narrative == cena.narrative
