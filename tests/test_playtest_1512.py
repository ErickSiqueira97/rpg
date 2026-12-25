"""Fase 1a das missões como sessões: correções de leitura e UI do playtest de 15/12/2026 (Muse na Prova da Guilda).

Uma correção por teste, sem mudança de regra: texto colado, CD vazia, conta do dano, "sem lutar", mapa por etapa,
sugestões de combate, explicações na primeira vez, subida de nível e o que a conclusão rendeu.
"""

import json

import httpx
import pytest

from app import guilda
from app.config import Settings
from app.engine import prova
from app.engine.combate_vivo import opcoes_de_combate, sem_fala
from app.engine.dados import _conta_do_dano
from app.engine.explicar import explicar_primeira_vez, linha_de_nivel
from app.factory import create_app
from app.mapas import mapa_da_missao
from app.profiles import venceu_sem_lutar
from app.story import cd_do_turno, preencher_cd_vazia, repete_abertura, separar_nomes_colados
from tests.test_guilda_prova import FICHA, NarradorQueTentaMarcar

pytestmark = pytest.mark.guilda


# --------------------------------------------------------------------------- bug 1: texto colado
def test_nome_colado_antes_e_depois_e_por_partes():
    nomes = ["Quitéria Alinhavo", "Kael", "Salão da Guilda do Arremate", "Severina Prumo", "Tácito Rubrica"]
    texto = ("Você cruza oSalão daGuilda. Quitéria Alinhavocarimba a ficha e Alinhavosorri. "
             "Severina Prumoolha a mesa deTácito, e Tácito Rubricase cala. Kaele a escrivã esperam.")
    assert separar_nomes_colados(texto, nomes) == (
        "Você cruza o Salão da Guilda. Quitéria Alinhavo carimba a ficha e Alinhavo sorri. "
        "Severina Prumo olha a mesa de Tácito, e Tácito Rubrica se cala. Kael e a escrivã esperam.")


def test_nome_bem_escrito_fica_igual():
    texto = "Quitéria Alinhavo, no Salão, sorri para Kael."
    assert separar_nomes_colados(texto, ["Quitéria Alinhavo", "Kael", "Salão da Guilda"]) == texto


# --------------------------------------------------------------------------- bug 2: CD vazia
def test_cd_vazia_volta_com_o_numero_do_motor():
    texto = "Quitéria aponta o corredor.\n\nO CD para esse teste é . Boa sorte."
    assert preencher_cd_vazia(texto, 13) == "Quitéria aponta o corredor.\n\nA CD para esse teste é 13. Boa sorte."


def test_cd_vazia_sem_numero_conhecido_sai_a_frase():
    assert preencher_cd_vazia("Ela sorri. O CD é . Vai.", None) == "Ela sorri. Vai."
    assert preencher_cd_vazia("A CD é 13. Vai.", None) == "A CD é 13. Vai."


def test_cd_do_turno_vem_da_rolagem_ou_da_linha():
    assert cd_do_turno({"rolagem": {"cd": 15}}) == 15
    assert cd_do_turno({"linhas": ["Prova 1: atravessar. Teste de Acrobacia, CD 13."]}) == 13
    assert cd_do_turno({}) is None


# --------------------------------------------------------------------------- bug 6: dano "D63"
def test_conta_do_dano_legivel():
    conta = _conta_do_dano([{"tipo": "d6", "valor": 3}], {"mod": 3, "bruto": 6, "final": 6, "tipo": "cortante"})
    assert conta == "1d6+3 = 6 cortante (dado: 3)"
    dois = _conta_do_dano([{"tipo": "d6", "valor": 3}, {"tipo": "d6", "valor": 2}], {"mod": 0, "bruto": 5, "final": 5})
    assert dois == "2d6 = 5 (dados: 3 e 2)"
    assert "D6" not in conta + dois


# --------------------------------------------------------------------------- bug 11: "Missões 1 · sem lutar"
def _mundo_concluido(resultado: str, vida_boneco: int) -> dict:
    return {"objetivoStatus": "concluida", "prova": {"resultados": {"combate": resultado}},
            "inimigos": [{"id": prova.BONECO_ID, "final": True, "superado": True, "vida": vida_boneco}]}


def test_boneco_derrubado_nao_conta_como_sem_luta_nem_em_ficha_antiga():
    assert venceu_sem_lutar(_mundo_concluido("venceu", 0)) is False  # gravado antes da correção
    assert venceu_sem_lutar(_mundo_concluido("resistiu", 3)) is False
    assert venceu_sem_lutar(_mundo_concluido("superou", 5)) is True
    fora_da_prova = {"inimigos": [{"final": True, "superado": True, "vida": 4}]}
    assert venceu_sem_lutar(fora_da_prova) is True


def test_prova_nao_marca_superado_quando_o_boneco_cai():
    sheet = {"nivel": 1, "classeId": "cacador", "pericias": [], "salvaguardas": []}
    world = prova.preparar({"roteiroId": prova.PROVA_ID, "progressoConclusao": {}, "vida": 9, "vidaMax": 9}, sheet)
    world["prova"]["etapa"] = "combate"
    world["inimigos"][0]["vida"] = 0
    prova.depois(world, {"linhas": []})
    assert world["prova"]["resultados"]["combate"] == "venceu"
    assert not world["inimigos"][0].get("superado") and world["inimigos"][0]["ativo"] is False


# --------------------------------------------------------------------------- bug 4: mapa parado na chegada
def test_local_e_mapa_acompanham_as_etapas_da_prova():
    sheet = {"nivel": 1, "classeId": "cacador", "pericias": [], "salvaguardas": []}
    world = prova.preparar({"roteiroId": prova.PROVA_ID, "progressoConclusao": {}, "vida": 9, "vidaMax": 9}, sheet)
    assert world["local"] == "Salão da Guilda do Arremate"
    prova.antes(None, world, sheet, "olho o salão", "s")
    assert world["local"] == "Sala de provas"
    world["prova"]["etapa"] = "combate"
    world["inimigos"][0]["vida"] = 0
    prova.depois(world, {"linhas": []})
    assert world["local"] == "Corredor do poço"
    mapa = mapa_da_missao(prova.PROVA_ID, {**world, "progressoConclusao": {"provaChegada": True, "provaAtributo": True,
                                                                             "provaCombate": True}})
    jogador = next(n for n in mapa["nos"] if n["id"] == "jogador")
    decisao = next(n for n in mapa["nos"] if n["id"] == "obj-provaDecisao")
    assert (jogador["x"], jogador["y"]) == (decisao["x"], decisao["y"])
    assert "Corredor do poço" in mapa["resumo"]


# --------------------------------------------------------------------------- bug 5: sugestões absurdas
def test_combate_contra_constructo_nao_sugere_negociar():
    world = {"vida": 9, "vidaMax": 9, "inimigos": [{**prova.boneco(1), "ativo": True}]}
    rotulos = [o["rotulo"] for o in opcoes_de_combate(world)]
    assert not any(r.startswith("Negociar") for r in rotulos)
    assert "Esquivar" in rotulos
    assert sem_fala(prova.boneco(1))
    gente = {"vida": 9, "vidaMax": 9, "inimigos": [{"id": "x", "nome": "Contrabandista", "vida": 8, "vidaMax": 8,
                                                    "ativo": True}]}
    assert any(o["rotulo"].startswith("Negociar") for o in opcoes_de_combate(gente))


# --------------------------------------------------------------------------- bug 7 e 12: explicar e subir de nível
def test_explicacao_aparece_uma_vez_por_ficha():
    sheet: dict = {}
    linhas = ["⚔️ Ataque: 14 + 2 = 16 vs CA 11 — acerto · dano 1d6 + 3 = 6 + golpe oculto 1d6",
              "🗡️ Acossar: o próximo ataque seu contra Boneco tem vantagem."]
    primeira = explicar_primeira_vez(linhas, sheet)
    assert len(primeira) == 2 and any("Acossar" in x for x in primeira) and any("Golpe Oculto" in x for x in primeira)
    assert explicar_primeira_vez(linhas, sheet) == []
    assert sheet["explicados"] == ["acossar", "golpe_oculto"]


def test_linha_de_nivel_mostra_o_ganho_de_pv_e_a_regra():
    antes = {"nivel": 1, "vidaMax": 9, "classeId": "sombra"}
    depois = {"nivel": 2, "vidaMax": 15, "classeId": "sombra"}
    linha = linha_de_nivel(antes, depois)
    assert "Nível 2" in linha and "9 → 15" in linha and "+6" in linha and "d8 de vida" in linha
    assert linha_de_nivel(depois, depois) == ""
    # 23/12: o PV do nível novo espera a rolagem do jogador; a linha chama para o dado em vez de inventar o ganho.
    pendente = {**depois, "vidaMax": 9, "vidaPendente": [2]}
    linha = linha_de_nivel(antes, pendente)
    assert "Nível 2" in linha and "Role o d8" in linha and "PV máximo e no atual" in linha
    dois = {**pendente, "nivel": 3, "vidaPendente": [2, 3]}
    assert "Níveis 2 a 3" in linha_de_nivel(antes, dois) and "2 vezes, uma por nível" in linha_de_nivel(antes, dois)


# --------------------------------------------------------------------------- bug 13: repetir a abertura
def test_parafrase_da_abertura_e_pega():
    abertura = ("Quitéria Alinhavo recebe você no balcão do Salão da Guilda do Arremate. Ela aponta o quadro de "
                "contratos e a Balança de Aferição e explica: a Prova tem três partes, um teste do seu talento "
                "principal, o Boneco de Aferição e uma decisão no corredor do poço.")
    repetida = ("Quitéria sorri e repete: a Prova tem três partes. Primeiro um teste do seu talento principal, depois "
                "o Boneco de Aferição, e por fim uma decisão no corredor do poço. A Balança de Aferição marca tudo, "
                "diz ela apontando o quadro de contratos.")
    nova = ("Você cumprimenta Quitéria, que carimba sua ficha com um estalo seco. O cheiro de tinta fresca sobe do "
            "papel; atrás do balcão, um recruta tropeça carregando caixas e derruba pregos no chão de pedra.")
    assert repete_abertura(repetida, abertura) is True
    assert repete_abertura(nova, abertura) is False


# --------------------------------------------------------------------------- bugs 9, 10 e 12 pela API
@pytest.mark.asyncio
async def test_conclusao_da_prova_mostra_runas_nivel_e_chamado(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorQueTentaMarcar()
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    try:
        token = (await client.post("/api/cadastro", json={"usuario": "muse_teste", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        pid = (await client.post("/api/personagens", headers=h, json=FICHA)).json()["id"]
        # Fase 1d: a Prova paga 180 XP (40% a menos); com 150 XP de antes, ela ainda sobe o herói para o nível 2.
        store = app.state.store
        heroi = store.get_character(store.user_by_username("muse_teste").id, pid)
        # Erick, 20/12: na primeira conclusão da vida ninguém sobe de nível; este herói já concluiu outra missão.
        heroi.sheet = {**(heroi.sheet or {}), "xp": 150, "conclusoesXp": {"farol-de-vespera": 1}}
        # Portão do jogador novo: a Prova só abre depois da primeira missão (feito do Farol gravado).
        heroi.sheet = guilda.registrar_feitos(heroi.sheet, [{"tipo": "missao", "id": "farol-de-vespera", "rank": "E"}], agora=1)
        store.update_character_sheet(heroi)
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": prova.PROVA_ID})).json()
        url = f"/api/sagas/{saga['id']}/turnos"
        await client.post(url, headers=h, json={"abertura": True})
        r = (await client.post(url, headers=h, json={"texto": "Cumprimento Quitéria."})).json()
        r = (await client.post(url, headers=h, json={"texto": "Faço a tentativa com cuidado."})).json()
        for _ in range(12):
            if r["mundo"]["prova"]["etapa"] != "combate":
                break
            r = (await client.post(url, headers=h, json={"texto": "Ataco o Boneco de Aferição."})).json()
        assert r["mundo"]["mapa"]["resumo"].endswith("Corredor do poço")
        r = (await client.post(url, headers=h, json={"texto": "Levanto a viga e protejo o recruta."})).json()
        mundo = r["mundo"]
        assert mundo["objetivoStatus"] == "concluida"
        ganhos = mundo["ganhosDaConclusao"]
        texto = json.dumps(ganhos, ensure_ascii=False)
        assert "XP" in texto and f"+{mundo['runas']} Runas" in texto and "Nível 2" in texto
        assert mundo["runas"] > 0  # a carteira já tem as Runas na tela de conclusão
        perfil = (await client.get(f"/api/personagens/{pid}/perfil", headers=h)).json()
        assert perfil["estatisticas"]["missoesConcluidas"] == 1
        lutou = mundo["prova"]["resultados"]["combate"] != "superou"
        assert perfil["estatisticas"]["semLuta"] == (0 if lutou else 1)
    finally:
        await client.aclose()
        app.state.store.close()


def test_cair_ou_aguentar_nao_diz_que_superou_o_boneco():
    sheet = {"nivel": 1, "classeId": "cacador", "pericias": [], "salvaguardas": []}
    for resultado in ("caiu", "resistiu"):
        world = prova.preparar({"roteiroId": prova.PROVA_ID, "progressoConclusao": {}, "vida": 9, "vidaMax": 9}, sheet)
        world["prova"]["etapa"] = "combate"
        if resultado == "caiu":
            world["vida"] = 0
        else:
            world["prova"]["rodadas"] = prova.RODADAS_BONECO
        prova.depois(world, {"linhas": [], "semRodada": True})
        boneco = world["inimigos"][0]
        assert world["prova"]["resultados"]["combate"] == resultado
        assert not boneco.get("superado") and boneco["recuou"] is True and boneco["ativo"] is False


def test_farol_nome_colado_dos_dois_lados_antes_da_fala():
    nomes = ["Maíra", "Elói Varela"]
    assert separar_nomes_colados("Então aMaíraresponde e oElóipergunta.", nomes) == "Então a Maíra responde e o Elói pergunta."
    assert separar_nomes_colados("MaíraElóiresponde.", nomes) == "Maíra Elói responde."
    assert separar_nomes_colados("A Mariana responde.", ["Maria", "Mariana"]) == "A Mariana responde."
