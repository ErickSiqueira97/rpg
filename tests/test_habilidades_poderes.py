"""Etapa 3 do plano de poderes: as 10 habilidades (app/engine/habilidades.py), semente fixa."""

from app.engine import condicoes as cond
from app.engine import reacoes
from app.engine.habilidades import HABILIDADES, conceder, publicas
from app.engine.resolve import resolve_action
from app.story import Character
from conftest import em_combate  # noqa: E402

ATTRS = {"forca": 16, "agilidade": 14, "vigor": 12, "percepcao": 14, "intelecto": 10, "essencia": 12}
ATAQUE = {"tipo": "ataque", "intencao": "atacar"}
NADA = {"tipo": "nenhum", "intencao": "nenhum"}


def ficha(*habs, **extra):
    base = {"classeId": "espadachim", "nivel": 3, "reserva": "marcial", "peMax": 4, "salvaguardas": ["forca", "vigor"],
            "pericias": ["percepcao"], "habilidades": list(habs)}
    base.update(extra)
    return base


def mundo(**extra):
    base = {"vida": 30, "vidaMax": 30, "pe": 4, "peMax": 4, "energia": 4, "zona": "corpo", "inimigos": [
        {"id": "guarda", "nome": "Guarda", "vida": 80, "vidaMax": 80, "ca": 11, "ativo": True, "zona": "corpo",
         "ataque": 4, "dado": 6, "danoMod": 2, "resistencias": ["frio"]}]}
    base.update(extra)
    return base


def turno(acao, sheet, world=None, intent=NADA, seed="s", nome="Lia"):
    heroi = Character("c", "u", nome, "Porto", "Espadachim", "", dict(ATTRS), sheet)
    return resolve_action(character=heroi, world=em_combate(world or mundo()), action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def test_dez_habilidades_com_nomes_aprovados():
    assert [h["nome"] for h in HABILIDADES.values()] == [
        "Resposta de Aço", "Golpe Pleno", "Lâmina na Sombra", "Brado de Ferro", "Ordem de Marcha",
        "Corrente de Golpes", "Olho de Mestre", "Pés de Corredor", "Língua de Mercador", "Fio da Meada",
        "Corte que Desfaz", "Esquiva por Instinto", "Segundo Fôlego", "Teimosia do Vivo", "Faro de Rastro",
        "Golpe no Fôlego", "Mira Paciente"]
    sheet = {}
    assert conceder(sheet, "combo") and not conceder(sheet, "combo") and publicas(sheet)[0]["nome"] == "Corrente de Golpes"


def test_resposta_de_aco_e_reacao():
    assert reacoes.conhecidas(ficha("contra_ataque"))[0][0] == "contra_ataque"
    for i in range(200):
        res = turno("ataco o guarda", ficha("contra_ataque"), intent=ATAQUE, seed=f"r{i}")
        if any("Guarda ataca" in l and "erro" in l for l in res["linhas"]):
            assert any(l.startswith("↺ Reação: Resposta de Aço") and "(desvantagem)" in l for l in res["linhas"])
            return
    raise AssertionError


def test_golpe_pleno_dobra_o_proximo_acerto():
    carga = turno("carrego o golpe", ficha("golpe_carregado"))
    assert carga["mundo"]["golpeCarregado"] is True
    for i in range(50):
        res = turno("ataco o guarda", ficha("golpe_carregado"), world=dict(carga["mundo"]), intent=ATAQUE, seed=f"g{i}")
        if res["rolagem"]["resultado"] == "sucesso":
            assert "golpe pleno: dano dobrado" in " ".join(res["linhas"])
            assert res["mundo"]["golpeCarregado"] is False
            return
    raise AssertionError


def test_lamina_na_sombra_escondido():
    world = mundo()
    cond.aplicar(world, "escondido", 5)
    for i in range(50):
        res = turno("ataco o guarda", ficha("ataque_furtivo"), world=dict(world), intent=ATAQUE, seed=f"l{i}")
        if res["rolagem"]["resultado"] == "sucesso":
            assert "lâmina na sombra +" in " ".join(res["linhas"])
            return
    raise AssertionError


def test_corrente_de_golpes_sobe_e_zera():
    world = mundo(corrente=2)
    res = turno("ataco o guarda", ficha("combo"), world=world, intent=ATAQUE)
    texto = " ".join(res["linhas"])
    assert "Corrente de Golpes (+1 por acerto seguido, até +3; zera no erro) +2" in texto  # cartão 166: a parcela nomeada na origem do bônus
    esperado = 3 if res["rolagem"]["resultado"] == "sucesso" else 0
    assert res["mundo"]["corrente"] == esperado


def test_olho_de_mestre_revela_e_uma_vez():
    for i in range(30):
        res = turno("olho de mestre", ficha("ler_adversario"), seed=f"o{i}")
        if "resiste a frio" in res["linhas"][0]:
            assert "próximo golpe: contundente" in res["linhas"][0]
            assert "já leu" in turno("olho de mestre", ficha("ler_adversario"), world=res["mundo"], seed="x")["linhas"][0]
            return
    raise AssertionError


def test_pes_de_corredor_sem_oportunidade_e_vantagem_para_fugir():
    res = turno("recuo para longe", ficha("fuga"), intent={"tipo": "nenhum", "intencao": "nenhum", "zona": "longe"})
    assert res["mundo"]["zona"] == "longe" and not any("oportunidade" in l for l in res["linhas"])
    fuga = turno("fujo pela janela", ficha("fuga"), world=mundo(inimigos=[]),
                 intent={"tipo": "pericia", "intencao": "fugir", "pericia": "acrobacia", "atributo": "agilidade"})
    assert fuga["rolagem"]["modo"] == "vantagem"


def test_lingua_de_mercador_so_com_dinheiro():
    intent = {"tipo": "pericia", "intencao": "convencer", "pericia": "persuasao", "atributo": "essencia"}
    com = turno("ofereço 20 runas para ele abrir o portão", ficha("labia"), world=mundo(inimigos=[]), intent=intent)
    sem = turno("peço por favor para abrir o portão", ficha("labia"), world=mundo(inimigos=[]), intent=intent)
    assert com["rolagem"]["modo"] == "vantagem" and sem["rolagem"]["modo"] == "normal"


def test_brado_e_ordem_so_na_campanha():
    assert "só vale na campanha" in turno("brado de ferro", ficha("provocar"))["linhas"][0]
    world = mundo(heroiChave="u1", rodadaGrupo=7)
    res = turno("brado de ferro", ficha("provocar"), world=world)
    guarda = res["mundo"]["inimigos"][0]
    assert cond.tem(guarda, "provocado") and guarda["condicaoFonte"]["provocado"] == "u1"
    outro = dict(res["mundo"], heroiChave="u2")
    ataque = turno("ataco o guarda", ficha(), world=outro, intent=ATAQUE, seed="b")
    assert any("provocado por outro herói e ignora você" in l for l in ataque["linhas"])


def test_ordem_de_marcha_da_vantagem_ao_aliado():
    world = mundo(heroiChave="u1", inimigos=[])
    ordem = turno("ordem de marcha para Bruno", ficha("comando"), world=world)
    assert ordem["mundo"]["ordemDeMarcha"] == {"para": "Bruno"}
    intent = {"tipo": "pericia", "intencao": "escalar", "pericia": "atletismo", "atributo": "forca"}
    teste = turno("escalo o muro", ficha(), world=dict(ordem["mundo"], heroiChave="u2"), intent=intent, nome="Bruno")
    assert teste["rolagem"]["modo"] == "vantagem" and teste["mundo"]["ordemDeMarcha"] is None


def test_fio_da_meada_liga_pistas():
    world = mundo(inimigos=[], segredos={"atores": [{"id": "ator1", "nomePublico": "o estivador", "nomeReal": "o ladrão",
                                                  "pistas": [{"id": "p1", "texto": "luvas sujas", "revelada": True},
                                                             {"id": "p2", "texto": "bolso pesado", "revelada": True},
                                                             {"id": "p3", "texto": "a chave do cofre", "revelada": False}]}]})
    res = turno("junto as pistas", ficha("deducao"), world=world)
    assert "a chave do cofre" in res["mundo"].get("pistas", [])
    again = turno("fio da meada", ficha("deducao"), world=res["mundo"], seed="2")
    assert "Ainda não há" in again["linhas"][0]


def test_sem_habilidade_nada_muda():
    # Na luta, a vez passa (a linha só diz de quem foi a vez; nada de Brado sem a habilidade).
    from app.engine.resolve import VEZ_SEM_ACAO

    assert turno("brado de ferro", ficha(), world=mundo(heroiChave="u1"))["linhas"] in ([], [VEZ_SEM_ACAO])
