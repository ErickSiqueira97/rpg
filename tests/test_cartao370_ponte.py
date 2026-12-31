"""A ponte requer teste mesmo quando o narrador lê a travessia como deslocamento."""
import httpx
import pytest

from app.desfecho import teste_do_marco as pedir_teste
from app.engine import rng
from tests.test_cartao345_passo_da_cena import FRASE, _app, _na_orla, _no_passo
from tests.test_geada_conclusao import MISSAO, SEM_TESTE, d20_em_15  # noqa: F401


@pytest.mark.parametrize("acao", ["Cruzo a ponte de gelo.", "Passo pela ponte.", "Seguimos pela ponte de gelo."])
@pytest.mark.asyncio
async def test_ponte_sem_ajuda_do_narrador(tmp_path, d20_em_15, acao, monkeypatch):
    app = _app(tmp_path)
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            agir, seguir, _, _ = await _na_orla(client, app, "ponte370")
            mundo = (await agir(FRASE))["mundo"]
            await agir(seguir(mundo))
            mundo = (await agir("Cruzo o lago gelado pelo meio, testando o gelo."))["mundo"]
            # O chip de viagem já tenta atravessar. A primeira tentativa falha.
            rolar = rng._Gerador.randint

            def falha(self, a, b):
                valor = rolar(self, a, b)
                if (a, b) == (1, 20):
                    valor = 2
                    if rng._REGISTRO.get():
                        rng._REGISTRO.get()[-1]["valor"] = valor
                return valor

            with monkeypatch.context() as contexto:
                contexto.setattr(rng._Gerador, "randint", falha)
                mundo = (await agir(seguir(mundo)))["mundo"]
            assert mundo["local"] == "Ponte de gelo da Garganta Branca"
            assert not mundo["progressoConclusao"]["gargantaVencida"]
            mundo = (await agir(acao))["mundo"]
            assert mundo["progressoConclusao"]["gargantaVencida"]
            assert not mundo["progressoConclusao"]["marcasNoChao"]
    finally:
        app.state.store.close()


@pytest.mark.parametrize("acao", ["Vou até a ponte.", "Cruzo os braços na ponte.", "Não cruzo a ponte.", "Cruzo a ponte?"])
def test_aproximar_ou_perguntar_nao_atravessa(acao):
    mundo = _no_passo(MISSAO, "gargantaVencida")
    mundo["progressoConclusao"].update(matilhaRepelida=True, travessiaEscolhida=True)
    assert pedir_teste(mundo, "Cruzo a ponte.", SEM_TESTE)["marcoTentado"] == "gargantaVencida"
    assert pedir_teste(mundo, acao, SEM_TESTE) == SEM_TESTE
