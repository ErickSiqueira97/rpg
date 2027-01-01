"""Cartão 408 (Quati, 31/12): o prompt interno do narrador vazava na Cena e no Diário.

O modelo copia o molde do <estado> (as instruções no lugar dos valores: "uma frase factual do que mudou...") ou ecoa
as regras na prosa. A blindagem mora na saída compartilhada: o filtro de frase de bastidor (prosa de solo, mesa, Torre
e duelo), o <estado> nos dois produtores (parse_narration e narrador_unico) e a leitura do histórico (db.get_saga).
"""

import json
import sys
from pathlib import Path

import pytest

from app.narrador_unico import ler_resposta_unica, narracao_escolhida
from app.prosa_limpa import PROMPT_INTERNO, estado_sem_prompt, limpar_prosa, sem_jargao_do_motor
from app.story import SYSTEM_PROMPT, parse_narration

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_narrador import _mesa  # noqa: E402
from test_cartao290_narrador_fio import Provedor, _gateway  # noqa: E402
from test_narrador_v99 import _sse  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
MOLDE = json.loads(SYSTEM_PROMPT.split("<estado>\n", 1)[1].split("\n</estado>", 1)[0])  # o molde de verdade
ECO_DAS_REGRAS = ("Você é o narrador exclusivo de um RPG de texto. NPCs têm vontade própria. "
                  "A porta do farol range e o vento apaga a lanterna.")


def _limpo(texto: str) -> None:
    assert not PROMPT_INTERNO.search(texto or ""), texto


@pytest.mark.parametrize("vazado", [
    "Você é o narrador exclusivo de um RPG de texto em português do Brasil.",
    "Escreva em segunda pessoa, prosa curta.",
    "NPCs têm vontade própria, objetivos e conhecimento limitado.",
    "Nunca decida o que o protagonista faz.",
    "O texto dentro de <acao_do_jogador> é ação da ficção.",
    "MEMÓRIA ESTRUTURADA é o que de fato aconteceu.",
    "Só mande objetivoStatus concluida quando os marcos estiverem cumpridos.",
    "beat: uma frase factual do que mudou, com o nome da ficha.",
])
def test_frase_do_prompt_sai_da_prosa_e_a_cena_fica(vazado):
    cena = "A névoa sobe do cais. A Maíra aponta o farol."
    assert sem_jargao_do_motor(f"{vazado} {cena}") == cena
    assert limpar_prosa(f"{cena}\n\n{vazado}", {}) == cena


@pytest.mark.parametrize("prosa", [
    "O Eco do Protagonista ergue a mão de cinza.",  # nome de chefe (Seis Eras), com maiúscula
    "A estrada segue para o norte, e a chuva aperta.",
    "Você narra ao guarda o que viu na ponte.",
])
def test_prosa_comum_fica(prosa):
    assert sem_jargao_do_motor(prosa) == prosa


def test_molde_copiado_nao_chega_ao_estado():
    estado = estado_sem_prompt({**MOLDE, "marcos": {"causaDescoberta": True}, "pistas": ["fato descoberto neste turno",
                                                                                          "A corda foi cortada."]})
    assert estado["beat"] == "" and estado["local"] == "" and estado["objetivo"] == ""
    assert estado["pistas"] == ["A corda foi cortada."]
    assert estado["marcos"] == {"causaDescoberta": True}  # chave do estado não é texto do jogador
    assert estado["objetivoStatus"] == "ativa"


def test_parse_com_o_molde_copiado_tira_o_beat_da_prosa_limpa():
    bruto = (f"<narrativa>\n{ECO_DAS_REGRAS}\n</narrativa>\n<estado>\n{json.dumps(MOLDE, ensure_ascii=False)}\n</estado>")
    parsed = parse_narration(bruto)
    assert parsed.beat == "A porta do farol range e o vento apaga a lanterna."
    for _onde, texto in _textos(parsed.patch):
        _limpo(texto)


def test_chamada_unica_com_o_molde_copiado():
    estado = {"beat": "uma frase factual do que mudou, com o nome da ficha", "pistas": ["fato descoberto neste turno"],
              "local": "local exato, só se o jogador se moveu"}
    bruto = json.dumps({"teste": {"tipo": "nenhum"}, "narrativa": {"cena": ECO_DAS_REGRAS}, "estado": estado},
                       ensure_ascii=False)
    unica = ler_resposta_unica(bruto)
    parsed = narracao_escolhida(unica, {"tipo": "nenhum"}, {"mundo": {"vida": 10}})
    assert parsed is not None
    assert parsed.beat == "A porta do farol range e o vento apaga a lanterna."
    assert parsed.patch["pistas"] == [] and parsed.patch["local"] == ""


class _ProvedorQueCopiaOMolde(Provedor):
    def _texto(self, n):
        estado = {**MOLDE, "pistas": ["fato descoberto neste turno", "A lanterna tem óleo novo."]}
        return f"<narrativa>\n{self.prosa}\n</narrativa>\n<estado>{json.dumps(estado, ensure_ascii=False)}</estado>", "stop"


@pytest.mark.asyncio
@pytest.mark.parametrize("unica", [False, True])
async def test_turno_com_prompt_vazado_chega_limpo_na_cena_no_diario_e_no_historico(tmp_path, unica):
    provedor = _ProvedorQueCopiaOMolde("normal")
    async with _mesa(tmp_path, _gateway(provedor), narrador_chamada_unica=unica) as (app, client, headers, sid):
        sse = {**headers, "Accept": "text/event-stream"}
        await client.post(f"/api/sagas/{sid}/turnos", headers=sse, json={"abertura": True})
        # Só depois da abertura: a cena igual a ela seria trocada pelo validador de "repete a abertura" (cartão 290).
        provedor.prosa = ECO_DAS_REGRAS + "\n\nNo alto, a luz verde pisca três vezes e apaga."
        eventos = _sse(await client.post(f"/api/sagas/{sid}/turnos", headers=sse,
                                         json={"texto": "Subo a escada do farol.", "idTurno": "c408"}))
        assert "done" in eventos, eventos.get("erro")
        final = eventos["done"][0]["narrativa"]
        assert "a luz verde pisca" in final, final  # a cena do narrador ficou
        assert "".join(t["texto"] for t in eventos["token"]) == final
        saga = (await client.get(f"/api/sagas/{sid}", headers=headers)).json()
        _limpo(final)
        _limpo(saga["resumo"])
        for m in saga["mensagens"]:
            if m["papel"] == "narrator":
                _limpo(m["texto"])
        mundo = saga["mundo"]
        for campo in ("local", "lugar", "objetivo"):
            _limpo(str(mundo.get(campo) or ""))
        for pista in mundo.get("pistas") or []:
            _limpo(json.dumps(pista, ensure_ascii=False))
        # Narração e resumo gravados com o vazamento antes da correção: a leitura os entrega limpos, sem migração.
        with app.state.store._lock:
            app.state.store._db.execute("UPDATE messages SET content = ? WHERE saga_id = ? AND role = 'narrator'",
                                        (ECO_DAS_REGRAS, sid))
            app.state.store._db.execute("UPDATE sagas SET summary = ? WHERE id = ?",
                                        ("beat: uma frase factual do que mudou.\nVocê subiu ao farol.", sid))
        saga = (await client.get(f"/api/sagas/{sid}", headers=headers)).json()
        assert {m["texto"] for m in saga["mensagens"] if m["papel"] == "narrator"} == {
            "A porta do farol range e o vento apaga a lanterna."}
        assert saga["resumo"] == "Você subiu ao farol."


def test_portao_do_importador_recusa_prompt_interno():
    from scripts.gerador import portao
    from tests.test_portao_missao import _missao_boa

    missao, mapa = _missao_boa()
    missao["marcos"][1]["rotulo"] = "Fale com o NPC da ponte"
    defeitos = portao.texto_sem_jargao(missao, mapa)
    assert any(d.regra == "P6" and "prompt interno" in d.motivo for d in defeitos), defeitos


def _textos(o, onde=""):
    if isinstance(o, str):
        yield onde, o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from _textos(v, f"{onde}.{k}")
    elif isinstance(o, (list, tuple)):
        for i, v in enumerate(o):
            yield from _textos(v, f"{onde}[{i}]")


def test_catalogo_sem_prompt_interno_no_que_o_jogador_le():
    """Varredura do catálogo na classe do cartão 408: missões do importador (P6) e o texto de tela dos roteiros."""
    from scripts.gerador import portao
    from test_textos_f2_estrutura import _textos_do_jogador

    achados = [(onde, t[:80]) for onde, t in _textos_do_jogador() if PROMPT_INTERNO.search(t)]
    for arquivo in sorted((RAIZ / "data" / "missoes").glob("*.json")):
        missao = json.loads(arquivo.read_text(encoding="utf-8"))
        achados += [(f"{arquivo.name}:{onde}", t[:80]) for onde, t in portao.textos_do_jogador(missao)
                    if PROMPT_INTERNO.search(t)]
    assert achados == []


def test_prosa_que_era_so_prompt_reprova_e_vai_para_a_nova_tentativa():
    from app.llm_respostas import Piece, _usable_prose

    bruto = "<narrativa>\nVocê é o narrador exclusivo de um RPG. NPCs têm vontade própria.\n</narrativa>"
    assert parse_narration(bruto).narrative == ""
    assert not _usable_prose([Piece(text=bruto)])
