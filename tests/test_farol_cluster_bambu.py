"""Cluster do Farol (reteste do Bambu, 22/12 15:11–15:22, NO-GO de novo com o #421 no ar).

O defeito mora na fronteira motor × classificação do narrador × combate: cada item roda com o narrador classificando
a mesma ação de jeitos diferentes (social, intuição, percepção, combate, sem teste). Sem rede e sem IA: o motor puro
com o d20 travado e, onde o relato pede, a API inteira com um narrador roteirizado.

1. Marcos que não avançam: a pista sai pelo ponto citado, não pela perícia; "sem teste" num ponto pede o teste; o
   Guardião segue barrando a passagem (na tela e para o narrador).
2. Conversa que falha vira luta pela iniciativa rolada: empate ou herói na frente, a vez é do herói; o golpe do chefe
   sai na mesa como "Ataque de <chefe>", nunca "Seu ataque".
3. Rerrolagem com Inspiração que vence o teste contra o chefe desfaz a luta que a falha puxou e convence o chefe;
   contra o chefe sem o segredo, a rerrolagem segue a regra do 20 natural.
4. Sem o segredo, o 20 natural é o que a tela mostra (linha, mesa, sugestão de negociar), nunca "17 vs CD 13 — falha";
   com o segredo, a CD mostrada é a que decide.
5. Custódia da caixa: entregar nunca larga a caixa no chão; o Elói ainda obstáculo não a recebe; depois dele superado,
   recebe "sem abrir"; o narrador não marca a caixa aberta sem o jogador abrir.
6. Técnica acesa na Árvore e fora do deck, citada pelo nome, rola ataque e dano (a Fagulha da Vigília do Bambu).
7. Heroína no feminino: "Devota" na ficha e no bloco do narrador, o roteiro lido como "a protagonista", as linhas do
   motor e a prosa concordando com ela ("ataca você caída"), sem tocar o que é de outra pessoa.
"""

import json
import re

import httpx
import pytest

from app import desfecho
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine import rng
from app.engine.npcs import _revelar, atores
from app.engine.resolve import resolve_action
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.llm import FakeGateway, Piece
from app.missions import STARTER
from app.story import Character, initial_world

ATTRS = {"forca": 13, "agilidade": 10, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 15}


def _p(pericia, atributo, dificuldade="medio"):
    return {"tipo": "pericia", "intencao": "teste", "atributo": atributo, "pericia": pericia, "dificuldade": dificuldade,
            "vantagem": "nenhuma"}


SEM_TESTE = {"tipo": "nenhum", "intencao": "nenhum", "atributo": "", "pericia": "", "dificuldade": "medio",
             "vantagem": "nenhuma"}
INVESTIGACAO = _p("investigacao", "intelecto")
PERCEPCAO = _p("percepcao", "percepcao")
INTUICAO = _p("intuicao", "percepcao")
PERSUASAO = _p("persuasao", "essencia")
OLHAR = [pytest.param(INVESTIGACAO, id="investigacao"), pytest.param(PERCEPCAO, id="percepcao"),
         pytest.param(INTUICAO, id="intuicao"), pytest.param(SEM_TESTE, id="sem-teste")]


def _heroina(classe="devoto", via="fe"):
    sheet = ensure_level_one_marks(blank_sheet(classe, ATTRS))
    sheet.update({"viaId": via, "corpo": "feminino"})
    return Character("c", "u", "Luna Bambu", "Porto", "Devoto", "", dict(ATTRS), sheet)


@pytest.fixture
def d20(monkeypatch):
    """d20(valor) ou d20([v1, v2, ...]): o d20 sai o valor (a fila, um por dado; vazia, o último). Outros dados: o
    máximo. Sem 20 nem 1 por padrão: o crítico solta pista extra e esconderia o defeito."""
    estado = {"fila": [15]}
    original = rng._Gerador.randint

    def travado(self, a, b):
        original(self, a, b)
        if (a, b) == (1, 20):
            fila = estado["fila"]
            valor = fila.pop(0) if len(fila) > 1 else fila[0]
        else:
            valor = b
        registro = rng._REGISTRO.get()
        if registro and a == 1:
            registro[-1]["valor"] = int(valor)
        return valor

    monkeypatch.setattr(rng._Gerador, "randint", travado)
    return lambda valor: estado.update(fila=list(valor) if isinstance(valor, list) else [valor])


def _agir(world, texto, intent, heroi=None, seed="s"):
    return resolve_action(character=heroi or _heroina(), world=world, action=texto, intent=dict(intent), seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def _guardiao(world):
    return next(e for e in world["inimigos"] if e.get("final"))


def _reveladas(world):
    return {p["id"] for a in atores(world) for p in a.get("pistas") or [] if p.get("revelada")}


def _no_cais():
    world = initial_world(_heroina(), STARTER)
    world["local"] = "Cais de Véspera"
    return world


def _na_galeria(revelado=True):
    """Causa descoberta (Elói revelado), o Guardião é o passo da vez, de pé e fora da luta, na galeria."""
    world = initial_world(_heroina(), STARTER)
    world["progressoConclusao"]["causaDescoberta"] = True
    if revelado:
        for ator in atores(world):
            for pista in ator.get("pistas") or []:
                pista["revelada"] = True
            _revelar(world, ator, [], "pistas")
    world["local"] = "Galeria da lanterna"
    return world


# ======================================================================== item 1: marcos que não avançam


@pytest.mark.parametrize("intent", OLHAR)
def test_investigar_o_poste_solta_o_selo_seja_qual_for_a_classificacao(d20, intent):
    """O relato do recomeço: socorro e investigação, e o Mapa seguia 0/3. Classificado como Percepção ou Intuição, o
    exame do poste caía em "observar" e soltava as pistas de outros pontos (as pegadas da escadaria, ainda no cais);
    "sem teste" não rolava nada. O ponto citado decide a pista."""
    d20(15)
    res = _agir(_no_cais(), "Investigo o símbolo riscado no poste do cais.", intent)
    assert res["rolagem"] and res["rolagem"]["resultado"] == "sucesso", res["linhas"]
    assert _reveladas(res["mundo"]) == {"selo"}, res["linhas"]


@pytest.mark.parametrize("intent", OLHAR)
def test_pegadas_so_na_escadaria_e_pela_pista_delas(d20, intent):
    d20(15)
    world = initial_world(_heroina(), STARTER)
    world["local"] = "Escadaria do farol"
    res = _agir(world, "Examino as pegadas nos degraus.", intent)
    assert _reveladas(res["mundo"]) == {"pegadas"}, res["linhas"]


def test_o_verbo_do_jogador_vence_a_pericia_de_olhar_do_narrador():
    from app.engine.npcs import metodo_principal

    assert metodo_principal("investigo o simbolo", PERCEPCAO) == "investigar"
    assert metodo_principal("observo a figura de longe", INVESTIGACAO) == "observar"
    assert metodo_principal("olho as pegadas", INVESTIGACAO) == "arredores"
    # Sem verbo de olhar no texto, segue a perícia; conversa e furtividade ficam como eram.
    assert metodo_principal("o que tem ali", PERCEPCAO) == "observar"
    assert metodo_principal("converso com o guardiao", INTUICAO) == "conversar"


def test_pergunta_e_combate_nao_viram_teste_do_ponto():
    from app.pontos import teste_do_ponto

    world = _no_cais()
    assert teste_do_ponto(world, "Investigo o poste?", dict(SEM_TESTE)) == SEM_TESTE
    # Gesto social que cita a caixa não é exame (test_ajustes_origem_admin_cd_marcos segue valendo).
    assert teste_do_ponto(world, "Mostro a caixa ao guardião e peço passagem.", dict(SEM_TESTE)) == SEM_TESTE
    _guardiao(world)["ativo"] = True
    assert teste_do_ponto(world, "Investigo o poste.", dict(SEM_TESTE)) == SEM_TESTE
    world = _no_cais()
    world["local"] = "Galeria da lanterna"  # o poste fica no cais
    assert teste_do_ponto(world, "Investigo o poste.", dict(SEM_TESTE)) == SEM_TESTE


@pytest.mark.parametrize("intent", [pytest.param(INTUICAO, id="intuicao"), pytest.param(SEM_TESTE, id="sem-teste"),
                                    pytest.param(PERCEPCAO, id="percepcao")])
def test_tentar_passar_pelo_guardiao_diz_que_a_passagem_segue_barrada(d20, intent):
    """15:12 do relato: "ele não bloqueia seu caminho" narrado e o marco parado. Agora a tela diz o que falta e o
    narrador recebe a ordem de não narrar a passagem."""
    d20(15)
    res = _agir(_na_galeria(), "Tento passar pelo Guardião.", intent)
    world = res["mundo"]
    assert not world["progressoConclusao"]["guardiaoDerrotado"]
    assert any(linha.startswith("🚧 A passagem segue barrada. Para passar, fale com Elói Varela cara a cara")
               for linha in res["linhas"]), res["linhas"]
    nota = " ".join(desfecho.linhas_narrador(world))
    assert "PASSAGEM BARRADA" in nota and "Não narre que o protagonista passa" in nota


def test_conversa_de_verdade_com_o_guardiao_nao_ganha_a_linha_de_barrado(d20):
    d20(15)
    res = _agir(_na_galeria(), "Falo com Elói Varela e peço passagem.", PERSUASAO)
    assert res["rolagem"]["contraOChefe"]
    assert not any("passagem segue barrada" in linha for linha in res["linhas"])


def test_barrado_so_com_o_guardiao_no_lugar_e_sendo_o_passo_da_vez(d20):
    d20(15)
    world = _na_galeria()
    world["local"] = "Cais de Véspera"  # o ator ronda o cais também; o que muda é a causa ainda aberta
    world["progressoConclusao"]["causaDescoberta"] = False
    res = _agir(world, "Tento passar pelo Guardião.", SEM_TESTE)
    assert not any("passagem segue barrada" in linha for linha in res["linhas"])
    assert "PASSAGEM BARRADA" not in " ".join(desfecho.linhas_narrador(res["mundo"]))


# ======================================================================== item 2: conversa que vira luta

# Classificações do narrador para a conversa cara a cara com o Elói: social direto, intuição e sem teste (o motor
# converte a abordagem pelo nome em Persuasão contra o chefe, app/engine/chefe.abordagem_ao_chefe).
CONVERSA = [pytest.param(PERSUASAO, id="persuasao"), pytest.param(INTUICAO, id="intuicao"),
            pytest.param(SEM_TESTE, id="sem-teste")]


@pytest.mark.parametrize("intent", CONVERSA)
def test_iniciativa_empatada_depois_da_conversa_da_a_vez_a_heroina(d20, intent):
    """15:13 do relato: Persuasão 11 × CD 13, iniciativa 6 = 6 ("no empate, você começa") e o Elói atacou antes."""
    d20([9, 6, 6])  # Persuasão 9 + 2 = 11 × CD 13 (pelo segredo), iniciativa da heroína (Agilidade 10: +0), iniciativa do Guardião (+0)
    res = _agir(_na_galeria(), "Falo com Elói Varela e peço passagem.", intent)
    world = res["mundo"]
    assert res["rolagem"]["contraOChefe"] and res["rolagem"]["resultado"] == "falha", res["linhas"]
    assert _guardiao(world)["ativo"] and world["iniciativa"]["ordem"][0]["heroi"]
    assert world["vida"] == world["vidaMax"], res["linhas"]
    assert not any("ataca:" in linha for linha in res["linhas"]), res["linhas"]
    assert any(linha.endswith("A próxima ação é sua.") for linha in res["linhas"]), res["linhas"]
    assert world["iniciativa"]["vez"] == "heroi"
    # A mesa não mostra golpe nenhum: só o teste e a iniciativa.
    rotulos = [g["rotulo"] for g in res["mesa"]["grupos"]]
    assert not any("Ataque" in r or "ataque" in r for r in rotulos), rotulos


@pytest.mark.parametrize("intent", CONVERSA)
def test_chefe_que_tira_mais_ataca_e_a_mesa_diz_que_o_golpe_e_dele(d20, intent):
    """15:14 do relato: o passo rotulado "Seu ataque" aplicou o dano do Elói na Luna (Vida 7 → 0). A semente do golpe
    terminava em "|chefe|ataque" e a mesa lia "ataque" como o ataque do jogador."""
    d20([9, 5, 12, 15])  # Persuasão falha; heroína 5 × Guardião 12; o golpe do Guardião acerta
    res = _agir(_na_galeria(), "Falo com Elói Varela e peço passagem.", intent)
    world = res["mundo"]
    assert not world["iniciativa"]["ordem"][0]["heroi"]
    assert world["vida"] < world["vidaMax"], res["linhas"]
    grupos = res["mesa"]["grupos"]
    assert not any(g["rotulo"].startswith(("Seu ataque", "Seu dano")) for g in grupos), [g["rotulo"] for g in grupos]
    golpe = [g for g in grupos if g["quem"] == "inimigo"]
    nome = _guardiao(world)["nome"]
    assert [g["rotulo"] for g in golpe] == [f"Ataque de {nome}", f"Dano de {nome}"], [g["rotulo"] for g in grupos]
    assert all(g["lado"] == "inimigo" for g in golpe)
    # Os PV na mesa são os da heroína depois do golpe: o dano é do chefe e cai nela.
    assert golpe[1]["pv"]["antes"] == world["vidaMax"] and golpe[1]["pv"]["depois"] == world["vida"]


def test_vez_do_inimigo_depois_de_um_teste_na_luta_e_do_inimigo_na_mesa(d20):
    """Na luta, o teste social do herói passa a vez (combate_vivo.pressao_do_inimigo, semente "|pressao"). O golpe
    que vinha depois saía na mesa como "Rolagem" do jogador."""
    d20(9)
    world = _na_galeria()
    _guardiao(world)["ativo"] = True
    res = _agir(world, "Respiro fundo e rezo em voz baixa.", _p("crencas", "intelecto"))
    nome = _guardiao(res["mundo"])["nome"]
    rotulos = [(g["rotulo"], g["quem"]) for g in res["mesa"]["grupos"]]
    assert (f"Ataque de {nome}", "inimigo") in rotulos and (f"Dano de {nome}", "inimigo") in rotulos, rotulos
    assert not any(r == "Rolagem" for r, _q in rotulos), rotulos


# ======================================================================== item 3: rerrolagem com Inspiração


def _inspirada():
    heroina = _heroina()
    heroina.sheet["inspiracao"] = True
    return heroina


def _conversa_que_derruba(intent, revelado=True, texto="Falo com Elói Varela e peço passagem."):
    """15:13–15:14 do relato: a conversa falha, o Elói tira mais na iniciativa e o golpe leva a Luna de 7 a 0."""
    world = _na_galeria(revelado)
    world["vida"] = 7
    heroina = _inspirada()
    res = _agir(world, texto, intent, heroi=heroina)
    return res, heroina


@pytest.mark.parametrize("intent", CONVERSA)
def test_rerrolagem_que_vence_desfaz_a_luta_e_convence_o_eloi(d20, intent):
    d20([9, 5, 12, 15, 20])  # Persuasão 11 × CD 13; heroína 5 × Elói 12; golpe acerta; a rerrolagem tira 20
    res, heroina = _conversa_que_derruba(intent)
    world = res["mundo"]
    assert world["vida"] == 0 and _guardiao(world)["ativo"], res["linhas"]
    assert world.get("ofertaInspiracao"), res["linhas"]
    res = _agir(world, "Uso minha inspiração.", SEM_TESTE, heroi=heroina, seed="s2")
    world = res["mundo"]
    linhas = " ".join(res["linhas"])
    assert res["rolagem"]["resultado"] == "sucesso" and "luta não chega a começar" in linhas, res["linhas"]
    assert world["vida"] == 7 and not (world.get("morte") or {}).get("falhas"), res["linhas"]
    guardiao = _guardiao(world)
    assert guardiao.get("convencido") and guardiao.get("superado") and not guardiao.get("ativo")
    assert world["progressoConclusao"]["guardiaoDerrotado"] is True
    assert not (world.get("iniciativa") or {}).get("ativa")
    assert "antesDaLutaComOChefe" not in world and res["sheet"]["inspiracao"] is False
    assert res.get("semRodada") and res.get("inspiracaoResposta")


def test_rerrolagem_contra_o_chefe_sem_o_segredo_pede_o_20_natural(d20):
    d20([15, 5, 12, 15, 19])  # sem o segredo: 15 + 2 = 17 não basta; a rerrolagem tira 19 e também não
    res, heroina = _conversa_que_derruba(PERSUASAO, revelado=False, texto="Tento convencer o Guardião a me deixar passar.")
    assert res["mundo"].get("ofertaInspiracao"), res["linhas"]
    res = _agir(res["mundo"], "Uso minha inspiração.", SEM_TESTE, heroi=heroina, seed="s2")
    world = res["mundo"]
    assert res["rolagem"] and res["rolagem"]["resultado"] == "falha", res["linhas"] and "só um 20 natural convence" in " ".join(res["linhas"])
    assert _guardiao(world)["ativo"] and world["vida"] == 0 and "antesDaLutaComOChefe" not in world


def test_recusar_ou_agir_outra_coisa_descarta_o_mundo_guardado(d20):
    d20([9, 5, 12, 15])
    res, heroina = _conversa_que_derruba(PERSUASAO)
    assert "antesDaLutaComOChefe" in res["mundo"]
    from app.engine.npcs import mundo_publico

    assert "antesDaLutaComOChefe" not in mundo_publico(res["mundo"])  # leva os segredos: nunca vai para a tela
    res = _agir(res["mundo"], "Mantenho o resultado e guardo a inspiração.", SEM_TESTE, heroi=heroina, seed="s2")
    assert "antesDaLutaComOChefe" not in res["mundo"] and _guardiao(res["mundo"])["ativo"]
    assert res["sheet"]["inspiracao"] is True


def test_sem_inspiracao_nada_fica_guardado(d20):
    d20([9, 5, 12, 15])
    heroina = _heroina()
    heroina.sheet["inspiracao"] = False
    res = _agir(_na_galeria(), "Falo com Elói Varela e peço passagem.", PERSUASAO, heroi=heroina)
    assert "antesDaLutaComOChefe" not in res["mundo"]


# ======================================================================== item 4: a regra real antes e depois da rolagem


NEGOCIA = [pytest.param(PERSUASAO, id="persuasao"), pytest.param(INTUICAO, id="intuicao"),
           pytest.param(SEM_TESTE, id="sem-teste"),
           pytest.param({**SEM_TESTE, "intencao": "negociar"}, id="negociar-sem-pericia")]


def _na_luta(revelado):
    world = _na_galeria(revelado)
    _guardiao(world)["ativo"] = True
    return world


def _sem_cd(linha):
    return "vs CD" not in linha and "só se rende com um 20 natural (bônus e CD não contam)" in linha


@pytest.mark.parametrize("intent", NEGOCIA)
def test_negociar_na_luta_sem_o_segredo_mostra_so_o_20_natural(d20, intent):
    """15:20 do relato: "Persuasão 17 contra CD 13 — Falha" e só depois "só se rende com 20 natural"."""
    d20(15)  # 15 + 2 = 17, acima da CD 13 de antes
    world = _na_luta(revelado=False)
    from app.engine.combate_vivo import opcoes_de_combate

    sugestao = next(o for o in opcoes_de_combate(world) if o["id"] == "negociar")
    assert sugestao["nota"] == "só um 20 natural convence · bônus e CD não contam"
    res = _agir(world, "Baixo a arma e proponho um acordo ao Guardião.", intent)
    linha = next(linha for linha in res["linhas"] if linha.startswith("🎲 Negociação"))
    assert _sem_cd(linha) and "d20 15" in linha and linha.endswith("— falha"), res["linhas"]
    resumo = res["mesa"]["resumo"]
    assert resumo["soNatural"] and resumo["total"] == 15 and resumo["cd"] == 20 and resumo["resultado"] == "falha"
    assert res["rolagem"]["cd"] == 20 and res["rolagem"]["soNatural"]


@pytest.mark.parametrize("intent", NEGOCIA)
def test_negociar_na_luta_com_o_segredo_a_cd_mostrada_decide(d20, intent):
    d20(15)
    world = _na_luta(revelado=True)
    from app.engine.combate_vivo import opcoes_de_combate

    sugestao = next(o for o in opcoes_de_combate(world) if o["id"] == "negociar")
    assert sugestao["nota"] == "teste com CD 13 · o segredo abre a conversa"
    res = _agir(world, "Baixo a arma e proponho um acordo ao Elói.", intent)
    linha = next(linha for linha in res["linhas"] if linha.startswith("🎲 Negociação"))
    assert "= 17 vs CD 13 — sucesso" in linha, res["linhas"]
    assert _guardiao(res["mundo"]).get("superado") and not res["mesa"]["resumo"].get("soNatural")


@pytest.mark.parametrize("intent", CONVERSA)
def test_conversa_fora_da_luta_sem_o_segredo_mostra_so_o_20_natural(d20, intent):
    d20([15, 15, 2])  # 17 contra a CD de antes; a heroína vence a iniciativa
    res = _agir(_na_galeria(revelado=False), "Tento convencer o Guardião a me deixar passar.", intent)
    assert res["rolagem"]["contraOChefe"], res["linhas"]
    linha = res["linhas"][0]
    assert "vs CD" not in linha and "só se deixa convencer com um 20 natural" in linha and "d20 15" in linha, linha
    assert res["mesa"]["resumo"]["soNatural"] and res["mesa"]["resumo"]["total"] == 15


def test_a_dica_do_marco_ja_dizia_a_regra_antes(d20):
    from app.engine.chefe import como_superar

    assert "só um 20 natural convence" in como_superar(_na_galeria(revelado=False))


# ======================================================================== item 5: custódia da caixa

ATAQUE = {"tipo": "ataque", "intencao": "atacar", "atributo": "", "pericia": "", "dificuldade": "medio",
          "vantagem": "nenhuma"}
ENTREGA = [pytest.param(SEM_TESTE, id="sem-teste"), pytest.param(PERSUASAO, id="persuasao"),
           pytest.param(INTUICAO, id="intuicao"), pytest.param(ATAQUE, id="ataque")]


def _caixa(world):
    from app.engine import objetos

    return next(o for o in objetos.objetos(world) if o["id"] == "caixa_maira")


@pytest.mark.parametrize("local", ["Escadaria do farol", "Galeria da lanterna"])
@pytest.mark.parametrize("intent", ENTREGA)
def test_entregar_a_caixa_ao_eloi_ainda_obstaculo_nao_a_larga(d20, intent, local):
    """15:19 do relato: "sem abrir" narrado como "abre a caixa", e a caixa ficou na Escadaria. A regra da entrega pedia
    uma palavra só entre o verbo e quem recebe ("entrego caixa ao X"); "entrego a caixa ao Elói" virava largar."""
    d20([12, 15, 2])
    world = _na_galeria()
    world["local"] = local
    res = _agir(world, "Entrego a caixa ao Elói sem abrir.", intent)
    caixa = _caixa(res["mundo"])
    assert caixa["portador"] == "protagonista", res["linhas"]
    assert not any("Você deixa" in linha for linha in res["linhas"]), res["linhas"]
    assert any("Elói Varela não recebe a caixa de Maíra" in linha and "ela segue com você" in linha
               for linha in res["linhas"]), res["linhas"]


@pytest.mark.parametrize("texto", ["Entrego a caixa ao Elói sem abrir.", "Entrego ao Elói a caixa, lacrada.",
                                   "Entrego a caixa de Maíra para o Elói."])
def test_com_o_eloi_superado_ele_recebe_a_caixa_lacrada(d20, texto):
    d20(15)
    world = _na_galeria()
    _guardiao(world).update({"superado": True, "convencido": True})
    world["progressoConclusao"]["guardiaoDerrotado"] = True
    res = _agir(world, texto, SEM_TESTE)
    caixa = _caixa(res["mundo"])
    assert caixa["portador"].startswith("Elói Varela"), res["linhas"]
    assert caixa["historico"][-1]["portador"] == "protagonista"
    linha = next(linha for linha in res["linhas"] if linha.startswith("📦"))
    assert linha.startswith("📦 Você entrega a caixa de Maíra") and "Elói Varela" in linha
    assert ("sem abrir" in linha) is bool(re.search("sem abrir|lacrada", texto))


def test_entregar_a_quem_nao_esta_ou_sem_dizer_a_quem_mantem_a_caixa(d20):
    d20(15)
    res = _agir(_na_galeria(), "Entrego a caixa à Maíra.", SEM_TESTE)  # Maíra ficou no cais
    assert _caixa(res["mundo"])["portador"] == "protagonista", res["linhas"]
    assert any("Ninguém com esse nome está aqui" in linha for linha in res["linhas"]), res["linhas"]
    res = _agir(_na_galeria(), "Entrego a caixa.", SEM_TESTE)
    assert _caixa(res["mundo"])["portador"] == "protagonista"
    assert any("Entregar a caixa de Maíra a quem?" in linha for linha in res["linhas"]), res["linhas"]


def test_largar_de_verdade_continua_deixando_no_chao(d20):
    d20(15)
    res = _agir(_na_galeria(), "Deixo a caixa no chão da galeria.", SEM_TESTE)
    caixa = _caixa(res["mundo"])
    assert caixa["portador"] == "" and caixa["local"] == "Galeria da lanterna"


@pytest.mark.parametrize("texto, abriu", [("Abro a caixa de Maíra.", True), ("Entrego a caixa sem abrir.", False),
                                          ("Não abro a caixa: entrego lacrada.", False),
                                          ("Arrombo a caixa com a faca.", True), ("Abro a porta da galeria.", False)])
def test_o_narrador_so_marca_a_caixa_aberta_quando_o_jogador_abre(texto, abriu):
    from app.story import validate_narrator_patch

    world = _na_galeria()
    _clean, updates = validate_narrator_patch(world, {"marcos": {"caixaAberta": True}}, texto,
                                              progresso={"testes": [], "inimigoCaiu": False})
    assert bool((updates.get("marcos") or {}).get("caixaAberta")) is abriu, updates


# ======================================================================== item 6: a Fagulha da Vigília na luta

TECNICA = {"tipo": "tecnica", "intencao": "tecnica", "atributo": "", "pericia": "", "dificuldade": "medio",
           "vantagem": "nenhuma"}
FAGULHA = [pytest.param(TECNICA, id="tecnica"), pytest.param(ATAQUE, id="ataque"), pytest.param(SEM_TESTE, id="sem-teste"),
           pytest.param(_p("crencas", "intelecto"), id="crencas")]


def _com_fagulha_na_arvore():
    """A ficha do Bambu: a Árvore acesa com a Fagulha (1 ponto), o deck antigo sem ela."""
    from app.arvore import ORIGEM_PONTO, migrar
    from app.techniques import aprendidas, deck

    heroina = _heroina()
    heroina.sheet["deck"] = ["fe_chama_sagrada", "fe_lanca_luz"]
    sheet = migrar(heroina.sheet)["sheet"]
    sheet["arvore"]["nos"]["magia_fagulha_vigilia"] = {"origem": ORIGEM_PONTO, "em": 0}
    heroina.sheet = sheet
    assert "magia_fagulha_vigilia" in aprendidas(sheet) and "magia_fagulha_vigilia" not in deck(sheet)
    return heroina


@pytest.mark.parametrize("intent", FAGULHA)
def test_fagulha_acesa_fora_do_deck_rola_ataque_e_dano(d20, intent):
    """15:18 do relato: a Fagulha na luta não gerou rolagem nem dano (Guardião 8/8, PE 4/4). Fora do deck, o motor
    rebaixava a intenção para "nenhum" e a vez passava ("falar não é uma ação de luta") com o Elói atacando."""
    d20(15)
    world = _na_galeria()
    _guardiao(world)["ativo"] = True
    pe = world.get("pe")
    res = _agir(world, "Uso a Fagulha da Vigília no Guardião.", intent, heroi=_com_fagulha_na_arvore())
    linhas = " ".join(res["linhas"])
    assert res["rolagem"]["tipo"] == "tecnica" and res["rolagem"]["resultado"] == "sucesso", res["linhas"]
    assert "Fagulha da Vigília" in linhas and "Sua vez passou" not in linhas
    assert _guardiao(res["mundo"])["vida"] < 8, res["linhas"]
    assert res["mundo"].get("pe") == pe  # truque: grátis
    rotulos = [g["rotulo"] for g in res["mesa"]["grupos"] if g["quem"] == "jogador"]
    assert any("Fagulha" in r or "técnica" in r.lower() for r in rotulos), rotulos


def test_tecnica_nao_aprendida_segue_recusada_sem_gastar_a_vez(d20):
    d20(15)
    world = _na_galeria()
    _guardiao(world)["ativo"] = True
    res = _agir(world, "Uso o Sopro de Geada no Guardião.", TECNICA, heroi=_com_fagulha_na_arvore())
    assert res["linhas"] == ["Você não aprendeu Sopro de Geada. Nada foi gasto e a vez continua sua."]
    assert _guardiao(res["mundo"])["vida"] == 16  # cartão 365: chefe do nível 1 acima do maior golpe


# ======================================================================== item 7: a heroína no feminino


@pytest.mark.parametrize("texto, esperado", [
    ("🗡️ Elói ataca você caído e acerta (1 falha)", "🗡️ Elói ataca você caída e acerta (1 falha)"),
    ("Você está estável, mas segue caído e inconsciente.", "Você está estável, mas segue caída e inconsciente."),
    ("Você atacou: deixa de estar escondido.", "Você atacou: deixa de estar escondida."),
    ("Você fica com 1 PV, ferido mas consciente.", "Você fica com 1 PV, ferida mas consciente."),
    ("Você está caído e não consegue beber a poção sozinho.", "Você está caída e não consegue beber a poção sozinha."),
    ("Maíra entrega a caixa ao protagonista; o herói agradece.", "Maíra entrega a caixa à protagonista; a heroína agradece."),
    # O que é de outra pessoa fica como está.
    ("Você vê o guarda ferido no chão.", "Você vê o guarda ferido no chão."),
    ("O guarda está ferido e você o ajuda.", "O guarda está ferido e você o ajuda."),
    ("Você nota que o guarda está cansado.", "Você nota que o guarda está cansado."),
])
def test_concordancia_so_no_que_e_da_heroina(texto, esperado):
    from app.genero import ajustar

    assert ajustar(texto, {"corpo": "feminino"}) == esperado
    assert ajustar(texto, {"corpo": "masculino"}) == texto
    assert ajustar(texto, {}) == texto


def test_classe_no_feminino_e_no_bloco_do_narrador():
    from app.genero import classe_no_genero
    from app.story import format_sheet

    heroina = _heroina()
    assert classe_no_genero("Devoto", heroina.sheet) == "Devota"
    assert classe_no_genero("Sentinela", heroina.sheet) == "Sentinela"
    assert classe_no_genero("Devoto", {"corpo": "masculino"}) == "Devoto"
    assert "Arquétipo: Devota" in format_sheet(heroina)


@pytest.mark.parametrize("intent", [pytest.param(ATAQUE, id="ataque"), pytest.param(SEM_TESTE, id="sem-teste"),
                                    pytest.param(PERSUASAO, id="persuasao")])
def test_linhas_do_motor_com_a_heroina_caida_no_feminino(d20, intent):
    d20(15)
    world = _na_galeria()
    _guardiao(world)["ativo"] = True
    world["vida"] = 0
    world["morte"] = {"sucessos": 0, "falhas": 0, "estavel": False}
    res = _agir(world, "Tento me levantar.", intent)
    texto = " ".join(res["linhas"])
    assert "caído" not in texto and "caída" in texto, res["linhas"]
    assert res["mundo"]["ultimaLinhas"] == res["linhas"]


def test_a_prosa_do_narrador_passa_pela_concordancia():
    from app.turno_etapas import texto_da_cena

    texto, mudou = texto_da_cena("A névoa sobe. Você está cansado e molhado.", "Luna Bambu", "bambu1", {},
                                 {"sheet": {"corpo": "feminino"}, "linhas": []})
    assert texto.endswith("Você está cansada e molhada.") and mudou
    texto, mudou = texto_da_cena("Você está cansado.", "Rizzo", "rizzo", {}, {"sheet": {"corpo": "masculino"}})
    assert texto == "Você está cansado." and not mudou


@pytest.mark.asyncio
async def test_api_ficha_devota_e_roteiro_lido_no_feminino(tmp_path, d20):
    d20(15)
    app, client, agir, personagem = await _jogo(tmp_path, [])
    assert personagem["arquetipo"] == "Devota"
    await agir({"abertura": True})
    gateway = app.state.narrator.gateway
    lidas = " ".join(str(m.get("content") or "") for _rota, mensagens in gateway.calls for m in mensagens)
    assert "Arquétipo: Devota" in lidas
    # O roteiro do Farol ("ajuda o protagonista a se levantar") chega ao narrador no feminino.
    assert "ajuda a protagonista a se levantar" in lidas and "ajuda o protagonista a se levantar" not in lidas
    await client.aclose()
    app.state.store.close()


# --------------------------------------------------------------- ponta a ponta: o recomeço do Bambu pela API


def _acao_do_jogador(messages):
    texto = messages[-1].get("content") or ""
    return texto.rsplit("AÇÃO", 1)[-1].lower() if "AÇÃO" in texto else texto.lower()


class NarradorRoteirizado(FakeGateway):
    """Classifica cada ação pela primeira chave que casar em ``passos``: (chave, teste ou None, estado, cena)."""

    def __init__(self, passos):
        super().__init__()
        self.passos = passos

    async def stream(self, route, messages, *, expect="prose", temperature=None):
        self.calls.append((route, messages))
        acao = _acao_do_jogador(messages)
        teste, estado, cena = next(((t, e, c) for chave, t, e, c in self.passos if chave in acao),
                                   (None, {}, "A névoa se move sobre o farol."))
        teste = {**(teste or SEM_TESTE)}
        if expect == "json":
            com = teste["tipo"] != "nenhum"
            yield Piece(text=json.dumps({
                "intencao": "agir", "teste": teste, "riscos": {"falha": "nenhum", "condicao_na_falha": None},
                "ganchos": {"sucesso": "", "falha": ""},
                "narrativa": {"cena": "" if com else cena, "sucesso": cena if com else "", "falha": cena if com else ""},
                "estado": {"beat": cena, **estado}}, ensure_ascii=False), model="fake")
            return
        yield Piece(text=f"<narrativa>\n{cena}\n</narrativa>\n<estado>\n{json.dumps({'beat': cena, **estado}, ensure_ascii=False)}\n</estado>",
                    model="fake")


async def _jogo(tmp_path, passos):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado(passos)
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    token = (await client.post("/api/cadastro", json={"usuario": "bambu_local", "senha": "segredo1"})).json()["token"]
    h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    ficha = {"nome": "Luna Bambu", "origem": "Aspirante a Herói", "origemId": "aspirante_a_heroi", "arquetipo": "Devoto",
             "classe": "Devoto", "corpo": "feminino", "via": "fe", "conceito": "devota da Via da Fé",
             "atributos": {"forca": 13, "agilidade": 10, "vigor": 14, "percepcao": 12, "intelecto": 8, "essencia": 15}}
    personagem = (await client.post("/api/personagens", headers=h, json=ficha)).json()
    saga = (await client.post("/api/sagas", headers=h, json={"personagemId": personagem["id"], "roteiroId": STARTER.id})).json()
    url = f"/api/sagas/{saga['id']}/turnos"

    async def agir(corpo):
        r = await client.post(url, headers=h, json=corpo if isinstance(corpo, dict) else {"texto": corpo})
        assert r.status_code == 200, r.text
        return r.json()

    return app, client, agir, personagem


@pytest.mark.parametrize("olhar", OLHAR)
@pytest.mark.asyncio
async def test_recomeco_do_bambu_socorro_e_investigacao_avancam_o_mapa(tmp_path, d20, olhar):
    d20(15)
    passos = [("socorro", _p("atletismo", "forca", "facil"), {}, "Você puxa o guarda das pedras."),
              ("poste", olhar, {}, "O símbolo no poste."), ("caixa", olhar, {}, "A marca da caixa.")]
    app, client, agir, _ = await _jogo(tmp_path, passos)
    await agir({"abertura": True})
    await agir("Desço nas pedras e socorro o guarda preso.")
    mundo = (await agir("Investigo o símbolo riscado no poste do cais."))["mundo"]
    mundo = (await agir("Examino de perto a marca na caixa de Maíra."))["mundo"]
    assert mundo["progressoConclusao"]["causaDescoberta"] is True, mundo.get("ultimaLinhas")
    assert mundo["dicaPendente"]["marco"] == "guardiaoDerrotado"
    await client.aclose()
    app.state.store.close()
