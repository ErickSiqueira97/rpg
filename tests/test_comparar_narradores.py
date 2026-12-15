"""Plano de 15/12, item 8: scripts/comparar_narradores.py joga as mesmas 20 ações com cada provedor do narrador.

Aqui roda só no modo falso (sem rede). A rodada de verdade, com as chaves, é feita fora do CI."""

import dataclasses
import importlib.util
import json
from pathlib import Path

from app.config import Settings
from app.engine import rng

RAIZ = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("comparar_narradores", RAIZ / "scripts" / "comparar_narradores.py")
cn = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cn)


def test_o_conjunto_fixo_tem_20_acoes_diferentes():
    assert len(cn.TURNOS) == 20 and len(set(cn.TURNOS)) == 20
    assert cn.MISSAO == "farol-de-vespera"


def test_cada_rodada_usa_so_a_entrada_pedida_e_nenhuma_rota_paga(tmp_path):
    base = dataclasses.replace(Settings(database_path="data/rpg.sqlite"), gemini_api_key="g", groq_api_key="q",
                               paid_api_key="p", narrador_provedores="gemini,groq")
    s = cn.ajustes_da_rodada(base, "groq:openai/gpt-oss-120b", str(tmp_path), falso=False)
    assert s.narrador_provedores == "groq:openai/gpt-oss-120b" and s.paid_api_key == "" and not s.fake
    assert Path(s.database_path).parent == tmp_path and "rpg.sqlite" not in s.database_path
    assert s.trial_turns_per_day >= 21 and s.narrador_turnos_ia_dia >= 21
    assert cn.entradas_do_pool(base) == ["gemini", "groq"]
    sem_lista = dataclasses.replace(base, narrador_provedores="", openrouter_api_key="o")
    assert cn.entradas_do_pool(sem_lista) == ["gemini", "groq", "openrouter"]


def test_roda_so_com_as_chaves_exportadas_sem_semente_do_servidor(tmp_path):
    """Plano de 15/12, segunda rodada, item 5: fora do servidor, só com as chaves no ambiente, o jogo recusaria subir
    sem RPG_SEMENTE_SEGREDO. A rodada usa um segredo descartável (banco temporário, dados no máximo) e mantém o do
    servidor quando ele existe."""
    from app.factory import create_app

    sem = cn.ajustes_da_rodada(Settings(database_path="x", gemini_api_key="g"), "gemini", str(tmp_path), falso=False)
    assert len(sem.semente_segredo) >= 32
    create_app(sem)  # não levanta ConfigError
    com = cn.ajustes_da_rodada(Settings(database_path="x", semente_segredo="do-servidor"), "gemini", str(tmp_path), falso=False)
    assert com.semente_segredo == "do-servidor"


def test_resumo_conta_reserva_erro_e_p90():
    def turno(n, **extra):
        return {"turno": n, "status": 200, "reserva": False, "modelo": "m", "primeiroTexto": float(n),
                "total": float(n) * 2, "palavras": 10, "termos": [], "motivo": "", "marcos": 0,
                "objetivoStatus": "ativa", **extra}

    turnos = [turno(0), *(turno(n) for n in range(1, 9)), turno(9, reserva=True, motivo="gemini: cota"),
              turno(10, status=503, motivo="narrador_indisponivel")]
    r = cn.resumo("gemini", turnos)
    assert (r["jogados"], r["narrados"], r["reserva"], r["erros"]) == (10, 8, 1, 1)
    assert r["primeiroTexto"] == 4.5 and r["primeiroTextoP90"] == 7.0 and r["totalP90"] == 14.0
    assert r["motivos"] == {"gemini: cota": 1, "narrador_indisponivel": 1} and r["terminou"] == 0


def test_rodada_falsa_de_ponta_a_ponta(tmp_path, monkeypatch):
    monkeypatch.setattr(rng._Gerador, "randint", rng._Gerador.randint)  # o script troca os dados; volta depois
    monkeypatch.delenv("NARRADOR_PROVEDORES", raising=False)
    saida, turnos = tmp_path / "comparacao.md", tmp_path / "turnos.json"
    assert cn.main(["--falso", "--provedores", "gemini,cloudflare", "--saida", str(saida), "--json", str(turnos)]) == 0
    texto = saida.read_text(encoding="utf-8")
    assert "| gemini |" in texto and "| cloudflare |" in texto and "modo falso" in texto
    todos = json.loads(turnos.read_text(encoding="utf-8"))
    assert set(todos) == {"gemini", "cloudflare"}
    for entrada, lista in todos.items():
        assert lista[0]["acao"] == "(abertura)" and [t["acao"] for t in lista[1:]] == list(cn.TURNOS[:len(lista) - 1])
        assert all(t["status"] == 200 for t in lista), entrada
        assert lista[-1]["objetivoStatus"] == "concluida" or len(lista) == 21, entrada
