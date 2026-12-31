"""Cartão 399 (QA de 31/12): narração colada e markdown cru no histórico.

O narrador às vezes escreve o nome em destaque com markdown e sem os espaços ("a**Maíra**responde"). Os asteriscos
iam crus para a tela e para o banco, e travavam o separador de nomes colados. O filtro mora no cano comum
(app/prosa_limpa.limpar_prosa: solo, mesa e Torre) e na leitura do histórico (db.get_saga).
"""

import json
import re
import sys
from pathlib import Path

import pytest

from app.prosa_limpa import limpar_prosa, sem_markdown
from app.story import separar_nomes_colados

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_narrador import _mesa  # noqa: E402
from test_cartao290_narrador_fio import Provedor, _gateway  # noqa: E402
from test_narrador_v99 import _sse  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
MARCAS = ("*", "`", "__", "## ")


@pytest.mark.parametrize(("bruto", "limpo"), [
    ("A **Maíra** responde baixo.", "A Maíra responde baixo."),
    ("Você vê *a sombra* no __Salão__.", "Você vê a sombra no Salão."),
    ("o**cais**ao longe", "o cais ao longe"),  # marcador grudado na letra: faltava o espaço
    ("**— Fique quieto.**", "— Fique quieto."),
    ("## Cena\nA porta range.", "Cena\nA porta range."),
    ("* uma corda\n+ uma lanterna", "uma corda\numa lanterna"),
    ("> O vento sopra.", "O vento sopra."),
    ("A névoa sobe.\n\n---\n\nO guarda geme.", "A névoa sobe.\n\nO guarda geme."),
    ("**Escolha: socorrer ou seguir?", "Escolha: socorrer ou seguir?"),  # ênfase cortada: o órfão sai
    ("Use a `chave` velha.", "Use a chave velha."),
])
def test_sem_markdown(bruto, limpo):
    assert sem_markdown(bruto) == limpo


@pytest.mark.parametrize("texto", [
    "— Ajuda aqui — ele pede.\n- Vem logo - ela diz.",  # hífen de fala fica
    "O mapa_velho e a trilha_norte.",  # sublinhado dentro da palavra não é ênfase
    "A conta deu 2 + 3 = 5.",
])
def test_sem_markdown_deixa_a_prosa_comum(texto):
    assert sem_markdown(texto) == texto


def test_markdown_colado_no_nome_volta_a_ser_separado():
    nomes = ["Maíra", "Salão"]
    colado = "Você vê a**Maíra**responde no**Salão**."
    assert separar_nomes_colados(colado, nomes) == colado  # antes: o * travava o separador
    assert separar_nomes_colados(limpar_prosa(colado, {}), nomes) == "Você vê a Maíra responde no Salão."


PROSA_MD = ("Você entra no **Salão do Farol** e a*Maíra*responde baixo:\n\n"
            "**— Fique quieto.**\n\n## O que muda\n\n* a lanterna treme\n\nO vento empurra a porta.")


@pytest.mark.asyncio
@pytest.mark.parametrize("unica", [False, True])
async def test_turno_em_pedacos_chega_limpo_e_igual_na_tela_e_no_historico(tmp_path, unica):
    """O provedor manda a cena em pedaços de 40 caracteres (cortando palavras e marcas no meio): o texto do token, o
    do done e o gravado no histórico são o mesmo, com os espaços certos e sem marcação."""
    provedor = Provedor("normal")
    async with _mesa(tmp_path, _gateway(provedor), narrador_chamada_unica=unica) as (app, client, headers, sid):
        sse = {**headers, "Accept": "text/event-stream"}
        await client.post(f"/api/sagas/{sid}/turnos", headers=sse, json={"abertura": True})
        # Só depois da abertura: a cena igual a ela seria trocada pelo validador de "repete a abertura" (cartão 290).
        provedor.prosa = PROSA_MD
        eventos = _sse(await client.post(f"/api/sagas/{sid}/turnos", headers=sse,
                                         json={"texto": "Ando até a janela do farol.", "idTurno": "c399"}))
        assert "done" in eventos, eventos.get("erro")
        assert eventos["done"][0]["narracaoReserva"] is False  # a cena é a do narrador, não a reserva
        tela = "".join(t["texto"] for t in eventos["token"])
        final = eventos["done"][0]["narrativa"]
        assert tela == final
        saga = (await client.get(f"/api/sagas/{sid}", headers=headers)).json()
        gravadas = [m["texto"] for m in saga["mensagens"] if m["papel"] == "narrator"]
        assert gravadas[-1] == final
        # O que o banco guardou, sem o filtro da leitura: também limpo.
        bruto = app.state.store._db.execute(
            "SELECT content FROM messages WHERE saga_id = ? AND role = 'narrator'", (sid,)).fetchall()
        for texto in [*gravadas, *(r["content"] for r in bruto)]:
            assert not any(m in texto for m in MARCAS), texto
        assert "a Maíra responde" in final, final  # a cena do narrador ficou, com o nome colado separado
        # Narração gravada com markdown antes da correção: a leitura do histórico a entrega limpa, sem migração.
        with app.state.store._lock:
            app.state.store._db.execute("UPDATE messages SET content = ? WHERE saga_id = ? AND role = 'narrator'",
                                        ("A **Maíra** responde.", sid))
            app.state.store._db.execute("UPDATE messages SET content = ? WHERE saga_id = ? AND role = 'player'",
                                        ("olho o *mapa*", sid))
        saga = (await client.get(f"/api/sagas/{sid}", headers=headers)).json()
        assert {m["texto"] for m in saga["mensagens"] if m["papel"] == "narrator"} == {"A Maíra responde."}
        assert {m["texto"] for m in saga["mensagens"] if m["papel"] == "player"} == {"olho o *mapa*"}  # o do jogador fica


def test_portao_do_importador_recusa_markdown():
    from scripts.gerador import portao
    from tests.test_portao_missao import _missao_boa

    missao, mapa = _missao_boa()
    missao["marcos"][1]["rotulo"] = "A **ponte** velha"
    defeitos = portao.texto_sem_jargao(missao, mapa)
    assert any(d.regra == "P6" and "markdown" in d.motivo for d in defeitos), defeitos


def _textos(o, onde=""):
    import dataclasses

    if isinstance(o, str):
        yield onde, o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from _textos(v, f"{onde}.{k}")
    elif isinstance(o, (list, tuple)):
        for i, v in enumerate(o):
            yield from _textos(v, f"{onde}[{i}]")
    elif dataclasses.is_dataclass(o):
        yield from _textos(dataclasses.asdict(o), onde)


def test_catalogo_sem_markdown():
    """Varredura do catálogo na classe do cartão 399: o narrador copia o estilo do roteiro (abertura, cenas, marcos)."""
    from app.grupo_historias import HISTORIAS
    from app.missions import CATALOG
    from app.prosa_limpa import MARKDOWN
    from app.rotina import ROTINAS
    from app.sagas import ATOS

    grupo = {ato.script.id: ato.script for h in HISTORIAS.values() for ato in h.atos}
    fontes = [(f"roteiro/{rid}", s) for rid, s in {**CATALOG, **ROTINAS, **ATOS, **grupo}.items()]
    for pasta in ("missoes", "mapas"):
        fontes += [(f"{pasta}/{a.name}", json.loads(a.read_text(encoding="utf-8")))
                   for a in sorted((RAIZ / "data" / pasta).glob("*.json"))]
    achados = [(onde, t[:80]) for nome, fonte in fontes for onde, t in _textos(fonte, nome)
               if MARKDOWN.search(t) and not re.search(r"\\[bw]", t)]  # padrão do motor (\\b, \\w) não é texto
    assert achados == []
