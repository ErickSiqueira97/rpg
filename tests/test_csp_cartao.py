"""CSP x formulário do cartão do Mercado Pago (Card Payment Brick).

Com ``RPG_CSP_BLOQUEAR=1`` o formulário aparecia sem estilo, porque o Brick monta o CSS na página com
elementos ``<style>`` e busca fontes no Mercado Pago. Estilo embutido e os domínios do Mercado Pago
ficam liberados em estilo e fonte; script continua sem nada embutido.
"""

from app.cabecalhos import CSP, MERCADO_PAGO


def _diretivas() -> dict[str, list[str]]:
    saida = {}
    for parte in CSP.split(";"):
        nomes = parte.split()
        if nomes:
            saida[nomes[0]] = nomes[1:]
    return saida


def test_estilo_do_formulario_do_cartao_passa():
    estilo = _diretivas()["style-src"]
    assert "'unsafe-inline'" in estilo
    for dominio in MERCADO_PAGO.split():
        assert dominio in estilo


def test_fontes_do_mercado_pago_passam():
    fontes = _diretivas()["font-src"]
    for dominio in MERCADO_PAGO.split():
        assert dominio in fontes


def test_script_continua_sem_nada_embutido():
    d = _diretivas()
    assert "'unsafe-inline'" not in d["script-src"]
    assert "'unsafe-eval'" not in d["script-src"]
    assert d["object-src"] == ["'none'"]
