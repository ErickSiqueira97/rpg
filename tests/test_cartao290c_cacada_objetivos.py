"""Cartão 290c (reteste do Bambu, Caçada nas ruínas de Cinzário): "Seguir o rastro" ficou 0/1 a missão inteira.

Duas causas, as duas no motor (o narrador não marcou o campo "marcos", e nada mais marcava):
- o marco "Rastro da criatura encontrado" pedia Percepção (pelo particípio "encontrado"), cujos verbos não têm
  "sigo"; a tela mostra "Seguir o rastro" e o jogador que segue o rastro não ganhava teste nenhum;
- o teste vencido com a ação do marco não cumpria o marco sem o narrador mandar ``marcos`` (app/story.py).
"""

from app import desfecho
from app import rotina as R
from test_guilda_rank import FICHA_API, _conta
from tests.test_fase0_missao_farol import dados_no_maximo  # noqa: F401
from tests.test_rotina_conclusao_paga import _botao, jogo  # noqa: F401

RID = "rotina-caca-cinzario-e-escavador_de_acido"


def test_rastro_da_cacada_e_sobrevivencia():
    marco = next(m for m in [{"id": k, "rotulo": r, "tipo": t} for k, r, t in R.ROTINAS[RID].markers]
                 if m["id"] == R.MARCO_DO_RASTRO)
    assert desfecho.pericia_do_marco({"roteiroId": RID}, marco) == "sobrevivencia"


async def test_seguir_o_rastro_cumpre_o_objetivo_sem_o_narrador_marcar(jogo, dados_no_maximo):  # noqa: F811
    client, app, narrador, monkeypatch = jogo
    script = R.ROTINAS[RID]
    monkeypatch.setattr(R, "oferta_do_dia", lambda *_a, **_k: [script])
    # O narrador desta cena nunca manda "marcos" (o do reteste não mandou): quem decide é o motor.
    monkeypatch.setattr(narrador, "decidir", lambda acao, _d=narrador.decidir: (
        lambda d, e: (d, {k: v for k, v in e.items() if k != "marcos"}))(*_d(acao)))
    store = app.state.store
    h = await _conta(client, "bambu_290c")
    pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
    uid = store.user_by_username("bambu_290c").id
    sid = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": RID})).json()["id"]

    async def turno(corpo):
        narrador.mundo = store.saga_memory(uid, sid)["mundo"]
        resp = await client.post(f"/api/sagas/{sid}/turnos", headers=h, json=corpo)
        assert resp.status_code == 200, resp.text
        return resp.json()["mundo"]

    mundo = await turno({"abertura": True})
    mundo = await turno({"texto": _botao(mundo, R.MARCO_DO_RASTRO)})
    assert mundo["local"] == "Trilha fresca"
    mundo = await turno({"texto": "Sigo o rastro da criatura."})
    assert mundo["progressoConclusao"][R.MARCO_DO_RASTRO] is True, mundo["progressoConclusao"]
