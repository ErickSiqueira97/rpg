"""Cartão 430 (QA de 01/01): a narração colada persistia depois do #839.

O #839 tirou o markdown no cano comum (``limpar_prosa``) e separou o nome em destaque colado ("a**Maíra**responde").
Ficaram dois caminhos de fora:
1. a Torre (cartão 392) passava só por ``limpar_prosa`` e nunca por ``separar_nomes_colados``: o nome do guardião ou do
   herói grudado sem markdown ("encontraMaíraperto") e a frase colada ("recua.Ele") chegavam assim à tela;
2. ``sem_markdown`` só punha o espaço quando o marcador encostava numa letra. Depois de pontuação ("pausa.**Maíra**")
   a frase saía grudada ("pausa.Maíra"), inclusive no histórico relido (``db.get_saga`` não separa frases).
"""

import re

import httpx
import pytest

from app.prosa_limpa import limpar_prosa, sem_markdown
from tests.test_torre_servico import ATAQUE, INICIO, _app, conta, post, sementes_fixas  # noqa: F401


@pytest.mark.parametrize(("bruto", "limpo"), [
    ("Ela faz uma pausa.**Maíra** ergue a lanterna.", "Ela faz uma pausa. Maíra ergue a lanterna."),
    ("Ele grita:**Corra**!", "Ele grita: Corra!"),
    ("Você hesita,**Salão** adentro.", "Você hesita, Salão adentro."),
    ("O eco some…*Silêncio*.", "O eco some… Silêncio."),
    # o que já funcionava segue igual
    ("A **Maíra** responde baixo.", "A Maíra responde baixo."),
    ("o**cais**ao longe", "o cais ao longe"),
    ("“**Corra**”, ela diz.", "“Corra”, ela diz."),
    ("Ninguém responde.**", "Ninguém responde."),
])
def test_sem_markdown_depois_de_pontuacao_nao_gruda_a_frase(bruto, limpo):
    assert sem_markdown(bruto) == limpo


def test_limpar_prosa_nao_gruda_a_frase_depois_do_markdown():
    assert limpar_prosa("A porta range.**Maíra** entra.", {}) == "A porta range. Maíra entra."


@pytest.mark.guilda
@pytest.mark.asyncio
async def test_torre_separa_nome_e_frase_colados(tmp_path, monkeypatch):
    app = _app(tmp_path, liga_inicio=INICIO)
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    try:
        ana = await conta(client, app, "anabel")
        s = (await post(client, ana, "/api/torre/subir", {"personagemId": ana["c"]}))["subida"]
        visto = {}

        async def colado(_rota, mensagens, **_k):
            nome = re.search(r"^Nome: (.+)$", mensagens[-1]["content"], re.M).group(1).strip()
            visto["nome"] = nome
            return (f"<narrativa>A lâmina corta o ar.O guardião recua, e{nome}avança contra ele.</narrativa>",
                    "falso", 0, 0)

        monkeypatch.setattr(app.state.narrator, "_gather", colado)
        await post(client, ana, f"/api/torre/subidas/{s['id']}/agir", {"personagemId": ana["c"], "texto": ATAQUE})
        # Cartão 448: a cena chega depois do botão, pela ação "narracao".
        r = await post(client, ana, f"/api/torre/subidas/{s['id']}/narracao", {"personagemId": ana["c"]})
        nome = visto["nome"]
        assert r["narracao"] == f"A lâmina corta o ar. O guardião recua, e {nome} avança contra ele."
    finally:
        await client.aclose()
        app.state.store.close()
