"""Auditoria do Duet sobre o Diário fiel e a identidade única (21/12): os furos que a primeira rodada não nomeou.

1. Ator sem ``nomeReal`` virava "None" depois da revelação. 2. A junção é pelo ID do ator, em todos os atores com
segredo (solo, sagas e campanhas de grupo), também de um ato para o outro. 3. O chefe atende pelo codinome e pelo nome
real. 4. Disposição escrita pelo narrador não é fato no Diário. Motor puro, sem rede e sem IA."""

import json

import pytest

from app import diario_guilda, memory, reputacao
from app.db import Store
from app.engine import identidade, npcs, viagem
from app.engine.chefe import citado, tentativa
from app.engine.objetos import npcs_presentes
from app.grupo_historias import HISTORIAS
from app.mapas import mapa_da_missao
from app.missions import CATALOG, SAL, STARTER, mission_by_id
from app.sagas import ATOS, SAGAS, aplicar_entrada
from app.story import apply_patch, initial_world
from tests.test_diario_identidade import _heroi, _narrar, _textos

DE_GRUPO = {ato.script.id: ato.script for campanha in HISTORIAS.values() for ato in campanha.atos}
ROTEIROS = {**CATALOG, **ATOS, **DE_GRUPO}
COM_SEGREDO = [pytest.param(r, i, id=f"{r.id}-{ator['id']}") for r in ROTEIROS.values() for i, ator in enumerate(r.atores)]
SEM_NOME_REAL = [("cripta-de-khorval", "Brum, o fantasma do ferreiro"),
                 ("labirinto-dos-espelhos-quebrados", "Ostrel, o mago atrás do espelho"),
                 ("grupo-contencao-2", "O sineiro calado")]
SO_NO_DIARIO = ["cicatriz-ato-1", "retrato-ato-1", "retrato-ato-3", "retrato-ato-4", "retrato-ato-5"]
CHAVES = {"character_id": "h", "saga_id": "s"}


def _mundo(roteiro):
    return initial_world(_heroi(), roteiro)


def _formas(ator):
    """Como a pessoa pode ter entrado na lista: codinome inteiro e curto, nome real inteiro e sem a descrição."""
    referencia = str(ator.get("referencia") or ator["nomePublico"])
    real = str(ator.get("nomeReal") or "")
    formas = [ator["nomePublico"], referencia, referencia[:1].upper() + referencia[1:], real, real.split(",")[0]]
    return list(dict.fromkeys(f for f in formas if f))


def _diario(store, world):
    return [e["texto"] for e in diario_guilda.ler(store, **CHAVES, world=world) if e["tipo"] == "npc"]


@pytest.fixture
def store(tmp_path):
    return Store(str(tmp_path / "rpg.sqlite"))


# --------------------------------------------------------------- item 1: nunca "None"


@pytest.mark.parametrize("roteiro_id,publico", SEM_NOME_REAL)
@pytest.mark.parametrize("motivo", ["pistas", "historia"])
def test_ator_sem_nome_real_atende_pelo_nome_publico(roteiro_id, publico, motivo):
    world = _mundo(ROTEIROS[roteiro_id])
    ator = npcs.atores(world)[0]
    assert not ator.get("nomeReal")
    ator["emCena"] = True
    world["npcs"] = [{"nome": publico}]
    linhas = []
    npcs._revelar(world, ator, linhas, motivo)
    npcs.sincronizar(world)
    contexto = npcs.contexto_narrador(world)
    painel = npcs.mundo_publico(world)
    mapa = mapa_da_missao(roteiro_id, world)
    tudo = json.dumps([linhas, contexto, painel, mapa, npcs._nome(ator), diario_guilda.entradas_do_mundo(world),
                       npcs_presentes(world)], ensure_ascii=False)
    assert "None" not in tudo
    assert publico in linhas[0] and publico in contexto[0].split("identidade já descoberta pelo jogador: ")[1]
    assert npcs._nome(ator) == publico
    assert [n["nome"] for n in painel["npcs"]] == [publico] == npcs_presentes(world)
    assert _textos(world, "npc") == [publico]


@pytest.mark.parametrize("roteiro,indice", COM_SEGREDO)
def test_nenhum_ator_do_jogo_vira_none(roteiro, indice):
    world = _mundo(roteiro)
    ator = npcs.atores(world)[indice]
    linhas = []
    npcs._revelar(world, ator, linhas, "pistas")
    npcs._executar(world, ator, "investigar_ruido", linhas, "s")
    assert "None" not in json.dumps([linhas, npcs.contexto_narrador(world), diario_guilda.entradas_do_mundo(world)],
                                    ensure_ascii=False)


# --------------------------------------------------------------- item 2: junção pelo ID do ator


def test_a_matriz_cobre_os_atores_da_auditoria():
    """A auditoria contou 118; a primeira rodada, 100, porque deixou as campanhas de grupo de fora."""
    assert len(COM_SEGREDO) >= 118
    assert {r for r, _ in SEM_NOME_REAL} | set(SO_NO_DIARIO) <= {p.values[0].id for p in COM_SEGREDO}


@pytest.mark.parametrize("roteiro,indice", COM_SEGREDO)
def test_todo_ator_com_segredo_e_uma_pessoa_no_mundo_no_painel_e_no_diario(store, roteiro, indice):
    world = _mundo(roteiro)
    ator = npcs.atores(world)[indice]
    ator["emCena"] = True
    formas = _formas(ator)
    world["npcs"] = [{"nome": ator["nomePublico"]}]
    diario_guilda.sincronizar(store, **CHAVES, world=world, turno=1)
    world["npcs"] = [{"nome": n} for n in formas]
    npcs._revelar(world, ator, [], "pistas")
    npcs.sincronizar(world)
    world = _narrar(world, {"npcs": [{"nome": n} for n in formas[:6]]})
    nome = identidade.nome_conhecido(npcs.atores(world)[indice])
    assert [(n["nome"], n["atorId"]) for n in world["npcs"]] == [(nome, ator["id"])]
    assert set(world["npcs"][0]["aka"]) == set(formas) - {nome}
    # Outro ator do roteiro que já está em cena (a Rosália acompanha o herói no Pedágio da Vila Seca, #347) é
    # outra pessoa e pode estar no painel; deste ator, só uma entrada, com o nome único e nenhum apelido.
    outros = {identidade.nome_conhecido(a) for i, a in enumerate(npcs.atores(world)) if i != indice}
    painel = [n["nome"] for n in npcs.mundo_publico(world)["npcs"]]
    assert [n for n in painel if n not in outros] == [nome]
    assert len(painel) == len(set(painel))
    diario_guilda.sincronizar(store, **CHAVES, world=world, turno=2)
    assert len(_diario(store, world)) == 1
    previa = diario_guilda.previa(store, **CHAVES, world=world, turno=3)
    assert [e["texto"] for e in previa if e["tipo"] == "npc"] == _diario(store, world)


@pytest.mark.parametrize("roteiro_id", SO_NO_DIARIO)
def test_os_cinco_so_do_diario_fecham_tambem_no_ato_seguinte(store, roteiro_id):
    """O codinome já era o nome: o painel juntava, o Diário não. A pessoa volta no ato seguinte como elenco."""
    world = _mundo(ROTEIROS[roteiro_id])
    saga_id = roteiro_id.rsplit("-ato-", 1)[0]
    saga = next(s for s in SAGAS.values() if any(a.script and a.script.id == roteiro_id for a in s.atos))
    world["campanha"] = {"id": saga.id}
    ator = npcs.atores(world)[0]
    world["npcs"] = [{"nome": ator["nomePublico"], "papel": "conhecido"}]
    diario_guilda.sincronizar(store, **CHAVES, world=world, turno=1)
    assert len(_diario(store, world)) == 1
    npcs._revelar(world, ator, [], "pistas")
    npcs.sincronizar(world)
    diario_guilda.sincronizar(store, **CHAVES, world=world, turno=2)
    revelada = _diario(store, world)
    assert revelada == [ator["nomeReal"]]
    outro = _mundo(next(a.script for a in saga.atos if a.script and a.script.id != roteiro_id))
    assert saga_id in outro["roteiroId"]
    outro["campanha"] = {"id": saga.id}
    outro["npcs"] = [{"nome": ator["nomePublico"], "papel": "conhecido"}]
    previa = diario_guilda.previa(store, **CHAVES, world=outro, turno=3)
    diario_guilda.sincronizar(store, **CHAVES, world=outro, turno=3)
    assert _diario(store, outro) == revelada == [e["texto"] for e in previa if e["tipo"] == "npc"]


def test_diario_ja_gravado_com_a_chave_antiga_nao_duplica(store):
    """Save de antes desta correção: a pessoa revelada foi gravada com a chave do nome real."""
    roteiro = ROTEIROS["cicatriz-ato-1"]
    real = roteiro.atores[0]["nomeReal"]
    antiga = {"tipo": "npc", "chave": diario_guilda._chave("npc", real), "texto": real}
    campanha = {"id": next(s.id for s in SAGAS.values() if roteiro in [a.script for a in s.atos])}
    outro = {**_mundo(ROTEIROS["cicatriz-ato-2"]), "campanha": campanha, "npcs": [{"nome": "Lucrécio Dízimo"}]}
    store.diario_guilda_gravar("h", diario_guilda.escopo(outro, "s"), "s", antiga, 1)
    diario_guilda.sincronizar(store, **CHAVES, world=outro, turno=2)
    assert _diario(store, outro) == [real]
    mesmo = {**_mundo(roteiro), "campanha": campanha}
    npcs._revelar(mesmo, npcs.atores(mesmo)[0], [], "pistas")
    diario_guilda.sincronizar(store, **CHAVES, world=mesmo, turno=3)
    assert _diario(store, mesmo) == [real]


@pytest.mark.parametrize("ato,outro", [("cicatriz-ato-3", "Tácito Rubrica"), ("cicatriz-ato-4", "Dom Entrelinha")])
def test_nome_parecido_de_outra_pessoa_nao_e_fundido(ato, outro):
    """"Tácito Rubrica de outra linha do tempo" tem as palavras de "Tácito Rubrica", mas o ID é de outra pessoa."""
    world = _mundo(mission_by_id(ato))
    ator = npcs.atores(world)[0]
    world["npcs"] = [{"nome": ator["nomePublico"]}, {"nome": outro}]
    npcs._revelar(world, ator, [], "pistas")
    npcs.sincronizar(world)
    esperado = {identidade.nome_conhecido(ator), outro}
    assert {n["nome"] for n in npcs.mundo_publico(world)["npcs"]} == esperado
    novo = apply_patch(world, {"npcs": [{"nome": outro}, {"nome": identidade.nome_conhecido(ator)}]})
    assert {n["nome"] for n in novo["npcs"]} == esperado and len(novo["npcs"]) == 2


def test_apelido_e_id_atravessam_a_noite_da_mesa():
    """O Diário da mesa leva a pessoa para um mundo sem o ator: o codinome continua sendo dela."""
    from app.grupo_rodada import guardar_diario, juntar_diario

    world = _mundo(STARTER)
    ator = npcs.atores(world)[0]
    world["npcs"] = [{"nome": "Guardião"}]
    npcs._revelar(world, ator, [], "pistas")
    npcs.sincronizar(world)
    dados = {}
    guardar_diario(dados, world)
    noite2 = {"npcs": []}
    juntar_diario(noite2, dados["diario"])
    novo = apply_patch(noite2, {"npcs": [{"nome": "Guardião", "papel": "vigia"}]})
    assert [n["nome"] for n in novo["npcs"]] == ["Elói Varela"]


def test_antes_da_revelacao_a_lista_nao_leva_id_nem_apelido():
    world = _mundo(STARTER)
    world["npcs"] = [{"nome": "Guardião"}]
    npcs.sincronizar(world)
    assert world["npcs"] == [{"nome": "Guardião"}]


# --------------------------------------------------------------- item 3: o chefe pelos dois nomes


@pytest.mark.parametrize("roteiro,antigo,novos", [
    (STARTER, "Guardião", ["Elói", "Varela"]), (SAL, "homem de capa encerada", ["contrabandista"])], ids=["farol", "livro-do-sal"])
def test_chefe_revelado_atende_pelo_codinome_e_pelo_nome_real(roteiro, antigo, novos):
    world = _mundo(roteiro)
    chefe = next(e for e in world["inimigos"] if e.get("final"))
    conversa = {"tipo": "pericia", "pericia": "persuasao"}
    assert citado(chefe, f"convenço o {antigo} a parar", world)
    assert not any(citado(chefe, f"convenço {n} a parar", world) for n in novos)  # antes da revelação, segredo
    npcs._revelar(world, npcs.atores(world)[0], [], "pistas")
    for nome in [antigo, *novos]:
        assert citado(chefe, f"convenço {nome} a parar", world), nome
        assert tentativa(world, conversa, f"convenco {nome} a parar") is chefe, nome
    assert not citado(chefe, "convenço Maíra a parar", world)


# --------------------------------------------------------------- item 4: disposição narrada não é fato


def test_disposicao_escrita_pelo_narrador_nao_entra_no_diario():
    world = _narrar(_mundo(STARTER), {"npcs": [{"nome": "Maíra", "papel": "guia", "disposicao": "grata"},
                                               {"nome": "Bento", "papel": "aliado", "disposicao": "grato"},
                                               {"nome": "Rui", "papel": "vigia rendido, pescador", "disposicao": ""}]})
    assert _textos(world, "npc") == ["Maíra (guia)", "Bento", "Rui (vigia, pescador)"]
    assert world["npcs"][0]["disposicao"] == "grata"  # o narrador continua com a cor da cena


def test_o_playtest_aliado_e_grato_depois_da_luta_nao_vira_fato():
    from tests.test_diario_identidade import _derrubar

    world = _derrubar(_mundo(STARTER))
    world = _narrar(world, {"npcs": [{"nome": "Elói Varela", "papel": "aliado", "disposicao": "grato"}]})
    texto = " ".join(_textos(world, "npc"))
    assert "Elói Varela" in texto and "caiu em combate" in texto
    assert "aliado" not in texto and "grato" not in texto


def test_disposicao_confirmada_pelo_motor_entra_e_a_narracao_nao_a_apaga():
    world = _mundo(STARTER)
    world["npcs"] = [{"nome": "Maíra", "papel": "guia"}]
    reputacao.consequencia_do_crime(world, "furto", "Maíra", True)
    assert _textos(world, "npc") == ["Maíra (guia, hostil)"]
    world = _narrar(world, {"npcs": [{"nome": "Maíra", "disposicao": "grata", "confirmado": {"disposicao": "devota"}}]})
    assert _textos(world, "npc") == ["Maíra (guia, hostil)"]


def test_as_outras_disposicoes_do_motor_sao_fato():
    lembrado = {"npcs": [{"nome": "Maíra"}]}
    ficha = {"reputacao": {"npcs": {"maira": {"nome": "Maíra", "disposicao": -3, "motivo": "viu o seu furto"}}}}
    assert reputacao.lembrar_npcs(ficha, lembrado) == ["Maíra"]
    assert _textos(lembrado, "npc") == ["Maíra (odeia você)"]
    navio = {}
    viagem.iniciar(navio, next(iter(viagem.ROTAS)))
    assert all("amigável" in t for t in _textos(navio, "npc"))
    ato = _mundo(ATOS["cicatriz-ato-1"])
    elenco = {"severina": {"nome": "Severina Prumo", "papel": "mestra", "relacao": 1}}
    aplicar_entrada(ato, {"id": "cicatriz", "elenco": elenco, "marcas": [], "reputacao": {}}, "cicatriz-ato-1")
    assert "Severina Prumo (mestra, simpático a você)" in _textos(ato, "npc")


def test_a_memoria_e_o_diario_usam_a_mesma_marca_de_origem():
    world = _mundo(STARTER)
    world["npcs"] = [{"nome": "Maíra", "disposicao": "grata"}, {"nome": "Bento"}]
    reputacao.consequencia_do_crime(world, "furto", "Bento", True)
    marcas = {f["conteudo"]: (f["origem"], f["confianca"]) for f in memory.fatos_do_mundo(world, 1) if f["chave"] == "disposicao"}
    assert marcas == {"Maíra: grata": ("narrador", "narrado"), "Bento: hostil": ("motor", "confirmado")}
