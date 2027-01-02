"""Fase 2, Frente C (momento de recompensa): itens 19 a 21."""

from pathlib import Path

from app.recompensa import item_revelado, montar


def _mundo(**extra):
    return {"inventario": ["um broquel"], "runas": 130, "itensGanhos": [], **extra}


def test_item19_itens_entram_do_comum_ao_lendario_com_origem_e_o_que_muda():
    mundo = _mundo(itensGanhos=[{"nome": "a Lâmina do Primeiro Rasgo", "origem": "guardião vencido"}])
    mundo["inventario"] = ["um broquel", "o elmo do vigia", "uma espada longa"]
    r = montar(mundo, {"xp": 260, "nivel": 1}, {"xp": 302, "nivel": 1}, {"runas": 30},
               inventario_antes=["um broquel"], achado="o elmo do vigia")
    raridades = [i["raridade"] for i in r["itens"]]
    assert raridades == ["comum", "raro", "lendario"]
    elmo = next(i for i in r["itens"] if i["nome"] == "o elmo do vigia")
    assert elmo["origem"] == "achado da conclusão" and elmo["muda"]
    espada = next(i for i in r["itens"] if i["nome"] == "uma espada longa")
    assert espada["origem"] == "recompensa da missão" and "Dano" in espada["muda"]
    assert mundo["recompensa"] is r


def test_item19_item_sem_cadastro_nao_quebra_a_revelacao():
    item = item_revelado("um bilhete amassado", "recompensa da missão")
    assert item["raridade"] == "comum" and item["muda"]


def test_item19_revelacao_carrega_tarde_e_tem_destaque_por_raridade():
    html = Path("static/index.html").read_text(encoding="utf-8")
    assert "recompensa.js" not in html and "recompensa.css" not in html  # fora da primeira tela
    css = Path("static/recompensa.css").read_text(encoding="utf-8")
    for rar in ("incomum", "raro", "epico", "lendario", "mitico"):
        assert f'data-raridade="{rar}"' in css
    js = Path("static/app.js").read_text(encoding="utf-8")
    assert 'const RECOMPENSA_JS = "/static/recompensa.js?v=6";' in js and "rpgRecompensa.revelar(host, recompensa, prova && {" in js
    # Cartão 375: o componente chama a revelação (eventos.revelar) uma vez por recompensa; o solo a liga.
    assert "revelar: revelarRecompensa," in js
    tela = Path("static/missao-tela.js").read_text(encoding="utf-8")
    assert "eventos.revelar(host, f.recompensa, f.prova)" in tela


def test_item20_nivel_tem_momento_proprio_com_o_que_destravou():
    antes = {"xp": 250, "nivel": 1, "vidaMax": 9, "peMax": 2, "reserva": "meia", "classeId": "cacador"}
    depois = {"xp": 320, "nivel": 2, "vidaMax": 15, "peMax": 3, "reserva": "meia", "classeId": "cacador", "pendente": False}
    r = montar(_mundo(), antes, depois, {"runas": 10}, inventario_antes=["um broquel"])
    assert r["nivel"]["de"] == 1 and r["nivel"]["para"] == 2
    assert "Vida máxima 9 → 15" in r["nivel"]["destravou"] and "PE 2 → 3" in r["nivel"]["destravou"]


def test_item20_critico_celebra_com_selo_pequeno_e_som_sem_bloquear():
    js = Path("static/app.js").read_text(encoding="utf-8")
    assert "function momentosDoTurno(" in js and 'rpgRecompensa.critico(' in js
    rec = Path("static/recompensa.js").read_text(encoding="utf-8")
    assert 'rpgCelebrar("Crítico!"' in rec and 'tom("critico")' in rec
    css = Path("static/gravura.css").read_text(encoding="utf-8")
    assert '.celebracao-selo[data-tipo="critico"]' in css  # selo menor; .celebracao já é pointer-events: none
    assert ".celebracao { position: fixed; inset: 5rem 0 auto; z-index: 60; display: flex; justify-content: center; pointer-events: none; }" in css


def test_item21_contadores_no_valor_do_servidor_e_diamante_nao_conta():
    # Cartão 128: a conclusão não paga Diamante; mesmo um mundo salvo com o campo antigo não anima Diamantes.
    mundo = _mundo(diamantesGanhos={"valor": 5, "origem": "conclusão de missão", "saldo": 25})
    r = montar(mundo, {"xp": 260, "nivel": 1}, {"xp": 302, "nivel": 1}, {"runas": 30}, inventario_antes=["um broquel"])
    assert r["xp"] == {"ganho": 42, "antes": 260, "total": 302, "motivo": None, "parcelas": [], "naLuta": None}
    assert r["runas"] == {"ganho": 30, "saldo": 130}
    assert r["diamantes"] is None
    rec = Path("static/recompensa.js").read_text(encoding="utf-8")
    # Cartão 164: o painel não conta o "+N" (a contagem lida no meio mostrava números parciais); nasce final.
    assert "rpgAnimar.contar" not in rec and "function contar(" not in rec and "prefers-reduced-motion" in rec


def test_item21_rotina_sem_pagamento_nao_anima_runas_nem_diamantes():
    mundo = _mundo(diamantesGanhos={"valor": 5, "origem": "conclusão de missão", "saldo": 25})
    r = montar(mundo, {"xp": 260}, {"xp": 260}, {"runas": 30}, inventario_antes=["um broquel"], pago=False)
    assert r["runas"]["ganho"] == 0 and r["diamantes"] is None


def test_cartao452_sem_pagamento_avisa_na_conclusao_e_pago_nao():
    from app.rotina import AVISO_SEM_PAGAMENTO

    premio = {"runas": 25, "xp": 0, "rank": "E", "tipo": "rotina", "motivo": "limite de 3 contratos de rotina pagos por dia"}
    cortada = montar(_mundo(), {"xp": 260}, {"xp": 260}, premio, inventario_antes=["um broquel"], pago=False)
    assert cortada["aviso"] == AVISO_SEM_PAGAMENTO and "limite" not in AVISO_SEM_PAGAMENTO.lower()
    assert cortada["xp"]["motivo"] is None and "escala" not in cortada["xp"]  # o aviso diz o porquê, uma vez
    paga = montar(_mundo(), {"xp": 260}, {"xp": 350}, {**premio, "xp": 90, "motivo": ""}, inventario_antes=["um broquel"])
    assert "aviso" not in paga
    rec = Path("static/recompensa.js").read_text(encoding="utf-8")
    assert 'if (r.aviso) host.append(el("p", "rec-aviso", r.aviso));' in rec
    assert ".rec-aviso {" in Path("static/recompensa.css").read_text(encoding="utf-8")
