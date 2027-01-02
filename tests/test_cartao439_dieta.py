"""Cartão 439, item 3: dieta de turnos do narrador (poda, teto por tipo de turno e escalonamento por importância)."""

import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_fase1_sagas_api import NarradorRoteirizado  # noqa: E402
from test_fila_multimodelo import GROQ, GEMINI, Fake, _gateway  # noqa: E402
from test_fila_provedores import _ler  # noqa: E402

from app import diario_guilda  # noqa: E402
from app import dieta_turno as dieta  # noqa: E402
from app.config import Settings, load_settings  # noqa: E402
from app.factory import create_app  # noqa: E402
from app.fila_provedores import FilaProvedores  # noqa: E402
from app.llm_provedores import cadeia_do_narrador  # noqa: E402
from app.missions import STARTER  # noqa: E402
from app.narrator import teto_narracao, teto_unica  # noqa: E402
from app.story import Character, assemble_context, estimate_tokens, format_world, initial_world  # noqa: E402

ATTRS = {"forca": 14, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
PISTA = "Um só par de pegadas sobe e desce os degraus do farol, pulando o degrau quebrado."
PISTA_ANTIGA = "No ato anterior, a Guilda selou a lâmpada azul na torre com o mesmo símbolo."


def _heroi():
    return Character("h1", "u1", "Rizzo", "Véspera", "Errante", "", dict(ATTRS),
                     {"classeId": "espadachim", "racaId": "humano", "nivel": 1, "vidaMax": 12},
                     {"inventario": [], "equipados": {}})


def _mundo():
    world = initial_world(_heroi(), STARTER)
    world["pistas"] = [PISTA]
    world["objetos"] = [{"id": "caixa", "nome": "caixa de Maíra", "portador": "protagonista"}]
    return world


MEMORIA = "\n".join([
    "DIÁRIO DA GUILDA (registrado pelo motor; é cânone: não contradiga, não esqueça e não pergunte de novo o que já "
    "foi decidido)",
    f"- Pistas: {PISTA[:60]}…; {PISTA_ANTIGA}",
    "- NPCs conhecidos: Maíra (pescadora do cais)",
    "",
    "Em caso de conflito vale, nesta ordem: estado atual do mundo > eventos confirmados > resumo.",
    "ESTADO ATUAL DE OBJETOS E NPCs (vale sobre qualquer lembrança):",
    "- caixa de Maíra: com o protagonista",
    "ECHO — O QUE CADA NPC PRESENTE LEMBRA DE RIZZO (só isso; rumor e suspeita não são fato):",
    "- Maíra — relação com Rizzo: confiança +2. LEMBRA (viu): Rizzo ajudou a puxar a rede.",
    "RELACIONADO À AÇÃO:",
    f"- [#25 em Cais de Véspera; confirmado] 🔎 Pista: {PISTA}",
    "- [#8 em Cais de Véspera; dito pelo jogador] Rizzo: Pergunto a Maíra o que tem na caixa.",
])


# ------------------------------------------------------------------------------------------------ poda


def test_poda_tira_da_memoria_so_o_que_o_mundo_do_motor_ja_diz():
    mundo = format_world(_mundo())
    assert PISTA in mundo and "caixa de Maíra: com o protagonista" in mundo
    podada = dieta.podar_memoria(MEMORIA, mundo)
    # Saiu: a pista (inteira e cortada com "…"), o objeto e o evento da pista, e o cabeçalho que ficou vazio.
    assert PISTA not in podada and PISTA[:40] not in podada
    assert "caixa de Maíra: com o protagonista" not in podada
    assert "ESTADO ATUAL DE OBJETOS" not in podada
    # Ficou: o que o mundo não diz (pista de outro ato, ECHO, relação, fala do jogador) e a regra de hierarquia.
    assert f"- Pistas: {PISTA_ANTIGA}" in podada
    for fica in ("NPCs conhecidos: Maíra", "confiança +2", "Pergunto a Maíra o que tem na caixa",
                 "Em caso de conflito vale", "RELACIONADO À AÇÃO:", "DIÁRIO DA GUILDA"):
        assert fica in podada, fica
    assert "\n\n\n" not in podada
    assert estimate_tokens(podada) < estimate_tokens(MEMORIA)


def test_poda_nao_confunde_objeto_com_o_mesmo_portador_nem_item_curto():
    mundo = format_world(_mundo())  # no mundo: só a caixa está com o protagonista
    bloco = "ESTADO ATUAL DE OBJETOS E NPCs (vale sobre qualquer lembrança):\n- lampião de bronze: com o protagonista"
    assert dieta.podar_memoria(bloco, mundo) == bloco
    assert dieta.podar_memoria("CABEÇALHO:\n- nenhum", mundo) == "CABEÇALHO:\n- nenhum"
    assert dieta.podar_memoria(MEMORIA, "") == MEMORIA


def _prompt(narrator, world, bloco_recuperado):
    """O canon do narrador (o prompt de usuário com roteiro, ficha, mundo e memória) montado como no turno."""
    heroi = _heroi()
    diario_guilda.sincronizar(narrator.store, character_id=heroi.id, saga_id="s1", world=world, turno=3)
    bloco = narrator._bloco_de_memoria(heroi, "s1", world, {"texto": bloco_recuperado})
    pacote = assemble_context(character=heroi, world=world, summary="", recent=[], action="Olho o cais.",
                              max_recent=4, max_context_tokens=2800, history_max_tokens=600,
                              summary_max_tokens=300, message_max_tokens=180, memory_block=bloco)
    return pacote.messages[1]["content"], bloco


@pytest.mark.parametrize("poda", [True, False])
def test_prompt_do_turno_sem_o_bloco_podado(tmp_path, poda):
    """O prompt de verdade (Diário registrado pelo motor + memória recuperada) não repete a pista e o objeto que o
    MUNDO já traz: cada um aparece no prompt só as vezes que o mundo do motor o diz. Com NARRADOR_PODA_ECHO=0, a
    memória repete (o teste mede a mudança, não o acaso). Não depende da ordem dos blocos (cartão 439, cache)."""
    app = create_app(Settings(database_path=str(tmp_path / "p.sqlite"), fake=True, moderation="off",
                              narrador_poda_echo=poda))
    world = _mundo()
    canon, memoria = _prompt(app.state.narrator, world, MEMORIA.split("\n\n", 1)[1])
    mundo = format_world(world)
    for texto in (PISTA[:50], "caixa de Maíra: com o protagonista"):
        assert texto in mundo  # a verdade do motor continua no prompt
        assert (canon.count(texto) == mundo.count(texto)) is poda, texto
        assert (texto in memoria) is not poda, texto
    assert "confiança +2" in memoria and "confiança +2" in canon  # o ECHO que o mundo não diz fica


def test_chave_da_poda_e_do_escalonamento_no_ambiente():
    s = load_settings({"NARRADOR_PODA_ECHO": "0", "NARRADOR_ESCALONAR": "0", "NARRADOR_MAX_SAIDA_COMUM": "300",
                       "NARRADOR_MAX_SAIDA_CLIMAX": "450", "NARRADOR_MAX_SAIDA_FECHAMENTO": "600"})
    assert (s.narrador_poda_echo, s.narrador_escalonar) == (False, False)
    assert (s.narrador_max_saida_comum, s.narrador_max_saida_climax, s.narrador_max_saida_fechamento) == (300, 450, 600)
    padrao = load_settings({})
    assert (padrao.narrador_poda_echo, padrao.narrador_escalonar) == (True, True)


# ------------------------------------------------------------------------------------- teto por tipo


def test_tipo_do_turno_vem_do_roteamento_do_motor():
    assert dieta.tipo_do_turno("simples") == dieta.COMUM
    assert dieta.tipo_do_turno("climax") == dieta.tipo_do_turno("desfecho") == dieta.CLIMAX
    assert dieta.tipo_do_turno("encerramento") == dieta.FECHAMENTO
    for cena in ("abertura", "escolha", "marco", "acao_longa", "erro", ""):
        assert dieta.tipo_do_turno(cena) == dieta.CENA
    assert dieta.importante(dieta.CLIMAX) and dieta.importante(dieta.FECHAMENTO)
    assert not dieta.importante(dieta.COMUM) and not dieta.importante(dieta.CENA)


def test_teto_de_saida_por_tipo_de_turno():
    s = Settings()
    assert teto_narracao(s, tipo=dieta.COMUM) == 320
    assert teto_narracao(s, tipo=dieta.CENA) == teto_narracao(s) == 400  # abertura, escolha: como antes
    assert teto_narracao(s, tipo=dieta.CLIMAX) == 400
    assert teto_narracao(s, tipo=dieta.FECHAMENTO) == 560  # folga: o fechamento não é cortado no meio
    assert teto_unica(s, dieta.COMUM) == 840 and teto_unica(s) == 1000 and teto_unica(s, dieta.CLIMAX) == 1000
    assert teto_unica(s, dieta.FECHAMENTO) == 1100  # nunca acima de NARRADOR_MAX_TOKENS_UNICA
    assert teto_narracao(Settings(narrador_max_saida_comum=10), tipo=dieta.COMUM) == 64  # piso
    # Só o turno comum pede a extensão menor: é o único cujo teto caiu.
    assert dieta.pedido_de_extensao(dieta.COMUM) == dieta.EXTENSAO_COMUM
    assert all(dieta.pedido_de_extensao(t) == "" for t in (dieta.CENA, dieta.CLIMAX, dieta.FECHAMENTO))


class NarradorComTeto(NarradorRoteirizado):
    """O narrador de teste que aceita prazo e max_tokens (como o gateway de verdade) e anota o tipo do turno."""

    suporta_prazo = True

    def __init__(self):
        super().__init__()
        self.tetos = []

    async def stream(self, route, messages, *, expect="prose", temperature=None, prazo=None, max_tokens=None):
        self.tetos.append((dieta.TIPO_DO_TURNO.get(), expect, max_tokens, messages[-1]["content"]))
        async for piece in super().stream(route, messages, expect=expect, temperature=temperature):
            yield piece


async def _turnos(tmp_path, *, unica: bool):
    settings = Settings(database_path=str(tmp_path / f"t{unica}.sqlite"), fake=True, moderation="off",
                        narrador_chamada_unica=unica)
    app = create_app(settings)
    narrador = NarradorComTeto()
    narrador.roteiro = {}
    app.state.narrator.gateway = app.state.gateway = narrador
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": f"dieta{int(unica)}", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Lia", "origem": "Véspera", "arquetipo": "Errante", "conceito": "andarilha",
                 "atributos": {n: 6 for n in ATTRS}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": STARTER.id})).json()
        url = f"/api/sagas/{saga['id']}/turnos"
        await client.post(url, headers=h, json={"abertura": True})
        await client.post(url, headers=h, json={"texto": "Desço nas pedras e socorro o guarda preso."})
        await client.post(url, headers=h, json={"texto": "Olho a névoa do cais."})
    assert dieta.TIPO_DO_TURNO.get() == dieta.CENA  # o tipo do turno não vaza para fora dele
    return narrador.tetos


@pytest.mark.asyncio
@pytest.mark.parametrize("unica", [True, False])
async def test_teto_aplicado_por_tipo_de_turno_no_turno_de_verdade(tmp_path, unica):
    tetos = await _turnos(tmp_path, unica=unica)
    # O árbitro do modo de 2 chamadas não narra: fica com o teto do JSON de sempre (fora da dieta).
    narram = [t for t in tetos if unica or t[1] == "prose"]
    cena = [t for t in narram if t[0] == dieta.CENA]
    comum = [t for t in narram if t[0] == dieta.COMUM]
    assert cena and comum
    for _tipo, expect, teto, acao in cena:  # abertura e escolha: como antes
        assert teto == (1000 if expect == "json" else 400)
        assert dieta.EXTENSAO_COMUM not in acao
    for _tipo, expect, teto, acao in comum:
        assert teto == (840 if expect == "json" else 320)
        assert acao.rstrip().endswith(dieta.EXTENSAO_COMUM)  # o pedido vem no fim: o prefixo não muda


# ------------------------------------------------------------------------------------- escalonamento


def _settings(**extra):
    base = dict(gemini_api_key=GEMINI, groq_api_key=GROQ, narrador_lentos="nenhum", narrador_preferencia=0,
                narrador_provedores="groq:openai/gpt-oss-120b,gemini:gemini-3.5-flash-lite,groq:qwen/qwen3.8-27b",
                narrador_pesos="groq:openai/gpt-oss-120b:100,gemini:gemini-3.5-flash-lite:100,groq:qwen/qwen3.8-27b:100")
    base.update(extra)
    return Settings(**base)


def _dia_com_historico(fila):
    """Hoje: o 120b acertou 15 de 20, o Flash-Lite 19 de 20 (os dois muito usados), o Qwen 1 de 2 (pouco usado)."""
    fila.uso = {"groq:openai/gpt-oss-120b": 20, "gemini:gemini-3.5-flash-lite": 20, "groq:qwen/qwen3.8-27b": 2}
    fila.bons = {"groq:openai/gpt-oss-120b": 15, "gemini:gemini-3.5-flash-lite": 19, "groq:qwen/qwen3.8-27b": 1}
    fila._dia_uso = fila.dia()


def test_climax_vai_ao_slot_com_mais_turnos_bons_e_o_comum_segue_o_rodizio():
    s = _settings()
    fila = FilaProvedores(s)
    _dia_com_historico(fila)
    cadeia = cadeia_do_narrador(s)
    comum, _ = fila.ordenar(cadeia, 10)
    climax, _ = fila.ordenar(cadeia, 10, importante=True)
    # Turno comum: rodízio (o Qwen gastou menos do dia). Não vai ao melhor slot à toa.
    assert comum[0].slot == "groq:qwen/qwen3.8-27b"
    # Clímax: o Flash-Lite, que acertou 19 de 20 hoje. O Qwen (1 de 2) não passa na frente por ter pouca amostra.
    assert [t.slot for t in climax] == ["gemini:gemini-3.5-flash-lite", "groq:openai/gpt-oss-120b",
                                        "groq:qwen/qwen3.8-27b"]
    assert fila.qualidade("gemini:gemini-3.5-flash-lite") == pytest.approx(20 / 22)
    assert fila.qualidade("slot:sem-dado") == 0.5


def test_climax_nao_espera_slot_em_pausa_nem_lento():
    s = _settings(narrador_lentos="gemini:")
    fila = FilaProvedores(s)
    _dia_com_historico(fila)
    cadeia = cadeia_do_narrador(s)
    ordem, _ = fila.ordenar(cadeia, 10, importante=True)
    assert ordem[-1].slot == "gemini:gemini-3.5-flash-lite"  # o melhor, mas lento: segue no fim da fila
    fila.pausar("groq:openai/gpt-oss-120b", 60, "cota_minuto")
    ordem, pulados = fila.ordenar(cadeia, 10, importante=True)
    assert "groq:openai/gpt-oss-120b" not in [t.slot for t in ordem]
    assert [(t.slot, m) for t, m in pulados] == [("groq:openai/gpt-oss-120b", "pausa")]


@pytest.mark.asyncio
@pytest.mark.parametrize("tipo,escalonar,primeiro", [
    (dieta.CLIMAX, True, "gemini/gemini-3.5-flash-lite"),
    (dieta.FECHAMENTO, True, "gemini/gemini-3.5-flash-lite"),
    (dieta.COMUM, True, "groq/qwen/qwen3.8-27b"),
    (dieta.CENA, True, "groq/qwen/qwen3.8-27b"),
    (dieta.CLIMAX, False, "groq/qwen/qwen3.8-27b"),  # NARRADOR_ESCALONAR=0: rodízio puro (medir em separado)
])
async def test_gateway_escalona_so_o_turno_importante(tipo, escalonar, primeiro):
    fake = Fake()
    gw = _gateway(fake, _settings(narrador_escalonar=escalonar, llm_first_token_live_seconds=0.3))
    _dia_com_historico(gw.fila)
    marca = dieta.TIPO_DO_TURNO.set(tipo)
    try:
        await _ler(gw, [{"role": "user", "content": "Ataco o guardião."}], max_tokens=400)
    finally:
        dieta.TIPO_DO_TURNO.reset(marca)
    assert fake.chamadas[0] == primeiro


@pytest.mark.asyncio
async def test_turno_bom_conta_na_qualidade_e_sobrevive_ao_reinicio(tmp_path):
    settings = _settings(database_path=str(tmp_path / "q.sqlite"), semente_segredo="teste-dieta")
    fake = Fake()
    app = create_app(settings, gateway=_gateway(fake, settings))
    gw = app.state.gateway
    await _ler(gw, [{"role": "user", "content": "Olho."}], max_tokens=400)
    slot = next(iter(gw.fila.bons))
    assert gw.fila.bons[slot] == 1 and gw.fila.pedidos_do_dia(slot) == 1
    # Reinício: a fila nova lê do contador do painel (sucessos e chamadas do dia por slot).
    app.state.store.close()
    novo = create_app(settings, gateway=_gateway(Fake(), settings))
    fila = novo.state.gateway.fila
    assert fila.qualidade(slot) == pytest.approx(2 / 3)
    assert fila.bons == {slot: 1}
    novo.state.store.close()
