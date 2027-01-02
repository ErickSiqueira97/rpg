"""Fase 2, Frente G (cache e economia do narrador): itens 30 a 32, um teste (ou mais) por item."""

from types import SimpleNamespace

import httpx
import pytest

from app import diario_guilda, grupo_comum, pvp
from app.admin_tokens import tokens_por_turno
from app.config import Settings
from app.db import Store
from app.factory import create_app
from app.llm_provedores import ROTA_SIMPLES, attempts_for, cadeia_simples
from app.llm_respostas import chunk_cached
from app.missions import STARTER
from app.narrador_unico import PROMPT_UNICO
from app.narrator import ARBITER_PROMPT, NOTA_ARBITRO_SAGA, _nota_do_arbitro
from app.plans import day_key
from app.roteamento import ACAO_LONGA, rota_do_turno
from app.story import SYSTEM_PROMPT, Character, assemble_context, estimate_tokens, initial_world
from tests.test_fase1_sagas_api import NarradorRoteirizado

ATTRS = {"forca": 14, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
PREFIXOS_FIXOS = {PROMPT_UNICO, SYSTEM_PROMPT, ARBITER_PROMPT}


def _heroi(cid="h1", nome="Rizzo"):
    return Character(cid, "u1", nome, "Véspera", "Errante", "", dict(ATTRS),
                     {"classeId": "espadachim", "racaId": "humano", "nivel": 1, "vidaMax": 12},
                     {"inventario": [], "equipados": {}})


async def _jogar(tmp_path, *, unica: bool, nomes=("Lia Prumo", "Teodoro Vasto"), acoes=("Olho a névoa do cais.",)):
    """Dois heróis diferentes jogam a mesma missão; devolve as chamadas à IA de cada um."""
    settings = Settings(database_path=str(tmp_path / f"g-{unica}.sqlite"), fake=True, moderation="off",
                        narrador_chamada_unica=unica)
    app = create_app(settings)
    narrador = NarradorRoteirizado()
    narrador.roteiro = {}
    app.state.narrator.gateway = app.state.gateway = narrador
    por_heroi = {}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        for i, nome in enumerate(nomes):
            token = (await client.post("/api/cadastro", json={"usuario": f"g{i}{int(unica)}", "senha": "segredo"})
                     ).json()["token"]
            h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
            ficha = {"nome": nome, "origem": "Véspera", "arquetipo": "Errante", "conceito": "andarilha",
                     "atributos": {n: 6 for n in ATTRS}}
            pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
            saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": STARTER.id})
                    ).json()
            url = f"/api/sagas/{saga['id']}/turnos"
            narrador.calls.clear()
            await client.post(url, headers=h, json={"abertura": True})
            for acao in acoes:
                await client.post(url, headers=h, json={"texto": acao})
            por_heroi[nome] = list(narrador.calls)
    return por_heroi


# ---------------------------------------------------------------- item 30: prefixo fixo do narrador
@pytest.mark.asyncio
@pytest.mark.parametrize("unica", [True, False])
async def test_item30_prefixo_byte_a_byte_igual_entre_herois_e_turnos(tmp_path, unica):
    por_heroi = await _jogar(tmp_path, unica=unica, acoes=("Olho a névoa do cais.", "Pergunto ao vigia do farol."))
    for nome, chamadas in por_heroi.items():
        assert chamadas
        for _rota, msgs in chamadas:
            assert msgs[0]["role"] == "system"
            # O prompt de sistema é uma das constantes, idêntico byte a byte em todo turno e de todo herói.
            assert msgs[0]["content"] in PREFIXOS_FIXOS
            assert nome.split()[0] not in msgs[0]["content"]
    sistemas = [{m[0]["content"] for _r, m in c} for c in por_heroi.values()]
    assert sistemas[0] == sistemas[1]


@pytest.mark.asyncio
async def test_item30_parte_estavel_vem_antes_do_que_muda(tmp_path):
    """Depois do prompt fixo vem o roteiro (igual a missão inteira), a ficha e a parte fixa do mundo; a memória e o
    estado do turno vêm depois (cartão 439). Assim o cache de prefixo também cobre o roteiro entre os turnos."""
    por_heroi = await _jogar(tmp_path, unica=True, nomes=("Lia Prumo",),
                             acoes=("Olho a névoa do cais.", "Pergunto ao vigia do farol."))
    canons = [m[1]["content"] for _r, m in por_heroi["Lia Prumo"]]
    assert all(c.startswith("ROTEIRO") for c in canons)
    assert all(c.index("FICHA") < c.index("\n\nMUNDO\n\n") < c.index("MEMÓRIA DA SAGA")
               < c.index("\n\nCENA\n\n") for c in canons)
    roteiros = {c.split("\n\nFICHA", 1)[0] for c in canons}
    assert len(roteiros) == 1  # o mesmo começo em todos os turnos


def test_item30_nota_da_saga_do_arbitro_fica_fora_do_prompt_de_sistema():
    assert _nota_do_arbitro({"tipo": "saga"}) == NOTA_ARBITRO_SAGA
    assert _nota_do_arbitro({"tipo": "missao"}) == ""
    assert NOTA_ARBITRO_SAGA.strip() not in ARBITER_PROMPT


def test_item30_grupo_e_duelo_tambem_tem_prefixo_constante():
    # Grupo e duelo montam o sistema só com constantes (nenhum argumento: nada do herói, da hora ou do sorteio).
    assert grupo_comum._prompt_narrador() == SYSTEM_PROMPT
    assert grupo_comum._prompt_arbitro() == ARBITER_PROMPT
    assert pvp._arbiter_prompt() == ARBITER_PROMPT


# ---------------------------------------------------------------- item 31: resumo agressivo sem amnésia
def test_item31_trinta_turnos_sem_perder_pista_nem_decisao(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "r.sqlite"), fake=True, moderation="off"))
    narrator, store = app.state.narrator, app.state.store
    heroi = _heroi()
    world = initial_world(heroi, STARTER)
    pistas, decisoes = [], []
    resumo = ""
    for turno in range(1, 31):
        if turno % 3 == 0:
            pistas.append(f"Pista {turno}: marca de óleo número {turno} na escada.")
        if turno % 10 == 0:
            decisoes.append({"tipo": "consequente", "id": f"d{turno}", "texto": f"Decidiu no turno {turno}."})
        world["pistas"] = list(pistas)
        world["escolhasFeitas"] = list(decisoes)
        diario_guilda.sincronizar(store, character_id=heroi.id, saga_id="s1", world=world, turno=turno)
        resumo += f"\n- No turno {turno} o herói andou pelo cais e conversou com gente do porto, sem pressa."
    compacto = narrator._resumo_compacto(heroi, "s1", world, resumo.strip())
    assert estimate_tokens(compacto) <= narrator.settings.resumo_com_diario_tokens < estimate_tokens(resumo)
    bloco = narrator._bloco_de_memoria(heroi, "s1", world, {"texto": ""})
    pacote = assemble_context(character=heroi, world=world, summary=compacto, recent=[], action="x", max_recent=4,
                              max_context_tokens=2800, history_max_tokens=600, summary_max_tokens=300,
                              message_max_tokens=180, memory_block=bloco)
    texto = "\n".join(m["content"] for m in pacote.messages)
    for pista in pistas:
        assert pista in texto
    for decisao in decisoes:
        assert decisao["texto"] in texto


def test_item31_sem_diario_o_resumo_fica_inteiro(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "r.sqlite"), fake=True, moderation="off"))
    resumo = "\n".join(f"- cena {n} com bastante detalhe para ocupar espaço no resumo" for n in range(40))
    assert app.state.narrator._resumo_compacto(_heroi(), "vazia", {}, resumo) == resumo


# ---------------------------------------------------------------- item 32: roteamento por complexidade
def _mundo():
    return initial_world(_heroi(), STARTER)


def test_item32_turno_simples_vai_ao_modelo_menor_e_cena_ao_melhor():
    world = _mundo()
    world["escolhaOferecida"] = 1  # a escolha já foi apresentada e só espera
    assert rota_do_turno("free", world, "Olho a névoa do cais.") == (ROTA_SIMPLES, "simples")
    assert rota_do_turno("free", world, "x", abertura=True) == ("free", "abertura")
    assert rota_do_turno("free", world, "x", encerrar=True) == ("free", "encerramento")
    assert rota_do_turno("free", world, "Desço nas pedras e socorro o guarda.")[0] == "free"  # escolha decidida
    assert rota_do_turno("free", world, "a" * (ACAO_LONGA + 1)) == ("free", "acao_longa")
    luta = _mundo()
    luta["escolhaOferecida"] = 1
    chefe = next(e for e in luta["inimigos"] if e.get("final"))
    chefe["ativo"] = True
    assert rota_do_turno("free", luta, "Ataco.") == ("free", "climax")
    assert rota_do_turno("paid", world, "Olho.") == ("paid", "")  # só a rota grátis é roteada


def test_item32_cadeia_do_turno_simples_prefere_o_20b_e_cai_no_resto():
    base = Settings(groq_api_key="k", narrador_provedores="groq:openai/gpt-oss-120b,gemini", gemini_api_key="g")
    cadeia = attempts_for(base, ROTA_SIMPLES)
    assert [a.modelo_id for a in cadeia][:2] == ["openai/gpt-oss-20b", "openai/gpt-oss-120b"]
    assert attempts_for(base, "free")[0].modelo_id == "openai/gpt-oss-120b"
    desligado = Settings(**{**base.__dict__, "narrador_modelo_simples": ""})
    assert cadeia_simples(desligado) == attempts_for(desligado, "free")
    sem_groq = Settings(narrador_provedores="gemini", gemini_api_key="g")
    assert cadeia_simples(sem_groq) == attempts_for(sem_groq, "free")


@pytest.mark.asyncio
async def test_item32_o_narrador_decide_a_rota_antes_da_chamada(tmp_path):
    chamadas = (await _jogar(tmp_path, unica=True, nomes=("Lia Prumo",),
                             acoes=("Desço nas pedras e socorro o guarda preso.", "Olho a névoa do cais.")))["Lia Prumo"]
    rotas = [rota for rota, _m in chamadas]
    assert rotas[0] == "free"  # abertura: cena
    assert rotas[1] == "free"  # a escolha consequente: cena
    assert rotas[-1] == ROTA_SIMPLES  # olhar em volta: simples


def test_item32_tokens_em_cache_e_cartao_por_turno(tmp_path):
    assert chunk_cached({"usage": {"prompt_tokens": 900, "prompt_tokens_details": {"cached_tokens": 640}}}) == 640
    assert chunk_cached(SimpleNamespace(usage=SimpleNamespace(prompt_tokens_details=SimpleNamespace(cached_tokens=64)))) == 64
    assert chunk_cached({"usage": {"prompt_tokens": 900}}) is None
    store = Store(str(tmp_path / "t.sqlite"))
    settings = Settings()
    agora = 1_800_000_000
    dia = day_key(agora, settings.day_offset_hours)
    for slot, ok, tokens, cache in (("groq:openai/gpt-oss-120b", 2, 4000, 2400), ("groq:openai/gpt-oss-20b", 4, 6000, 4000)):
        store.contar_narrador(dia, slot, "ok", ok)
        store.contar_narrador(dia, slot, "tokens", tokens)
        store.contar_narrador(dia, slot, "cache", cache)
    cartao = tokens_por_turno(store, settings, agora)
    por_modelo = {m["rotulo"]: m for m in cartao["hoje"]}
    assert por_modelo["groq:openai/gpt-oss-120b"]["totalPorTurno"] == 2000
    assert por_modelo["groq:openai/gpt-oss-120b"]["contaPorTurno"] == 800
    assert por_modelo["groq:openai/gpt-oss-20b"]["cachePorTurno"] == 1000
    assert cartao["dias"][0] == {**cartao["dias"][0], "rotulo": dia, "turnos": 6, "total": 10000, "cache": 6400,
                                 "conta": 3600, "contaPorTurno": 600}
    assert len(cartao["dias"]) == 7
