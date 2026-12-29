"""Portão do importador (cartão 148): o esqueleto do detector publica a missão boa e devolve a ruim com o defeito
nomeado, regra por regra (docs/fases/fase-portao-importador.md)."""

from __future__ import annotations

import copy

import pytest

from scripts.gerador import portao


def _missao_boa() -> tuple[dict, dict]:
    tipos = {"chegada": ("exploracao", "local_alcancado"), "ponte": ("exploracao", "teste_do_motor"),
             "vigias": ("combate", "inimigo_superado"), "conversa": ("social", "teste_do_motor"),
             "sinete": ("enigma", "pista_identificada"), "guardiao": ("combate", "inimigo_superado"),
             "fim": ("decisao", "desfecho_decidido")}
    rotulos = {"chegada": "A torre alcançada", "ponte": "A ponte velha cruzada", "vigias": "Os vigias afastados",
               "conversa": "A sineira convencida", "sinete": "O dono do sinete reconhecido",
               "guardiao": "O Guardião de Cobre superado", "fim": "O destino da torre escolhido"}
    missao = {
        "id": "torre-do-sino-mudo", "titulo": "A Torre do Sino Mudo", "lugar": "Vila de Pedralva e a torre velha",
        "objetivo": "Subir a torre que calou o sino de Pedralva, achar quem o calou e escolher o que fazer com ela.",
        "marcos": [{"id": mid, "rotulo": rotulo} for mid, rotulo in rotulos.items()],
        "atores": [{"id": "olinda", "nomePublico": "Olinda, a sineira", "termos": ["badalo de cera"],
                    "marcoAoIdentificar": "sinete"}],
        "desfecho": {"marco": "fim", "opcoes": ["Derrubar a torre", "Devolver o sino à vila"]},
        "escolha": {"pergunta": "A sineira pede segredo. Contar à vila ou guardar?",
                    "opcoes": [{"id": "contar", "rotulo": "Contar", "texto": "Conto tudo.", "diario": "Contou tudo.",
                                "efeito": {"pista": "A vila lembra do badalo."}},
                               {"id": "guardar", "rotulo": "Guardar", "texto": "Guardo.", "diario": "Guardou.",
                                "efeito": {"vida": 2}}]},
        "inimigo_final": {"nome": "Guardião de Cobre"},
        "item": {"nome": "o Badalo Partido", "efeitos": [{"tipo": "pericia", "pericia": "intuicao", "bonus": 1}],
                 "catalogo": {"descricao": "Um pedaço de bronze que ainda vibra."}},
        "entrega": {"itens": ["Badalo Partido"]},
        "banner": "torre-do-sino-mudo.webp",
        "molde": {"modos": ["solo", "mesa"], "marcos": {mid: {"tipo": t, "credito": c} for mid, (t, c) in tipos.items()},
                  "capangas": [{"id": "vigia", "nome": "Vigia de Lata"}],
                  "recompensa_mesa": {"tipo": "selo", "nome": "Selo do Sino"}},
        "assets": {"mapa": {"casamento": "aproximado", "conferido_visualmente": True}},
    }
    mapa = {"fundo": "/static/img/mapas/torre.webp",
            "objetivos": [{"marco": "chegada", "pendente": "Chegar à torre"},
                          {"marco": "guardiao", "pendente": "Vencer quem guarda o alto da torre"}]}
    return missao, mapa


def test_missao_boa_publica():
    missao, mapa = _missao_boa()
    veredito = portao.conferir(missao, mapa, nomes_do_pacote=("Torre Sombria",))
    assert veredito.publica, str(veredito)
    assert str(veredito) == "publica"


def _tirar_miolo(m, _):
    for mid in ("ponte", "vigias", "conversa"):
        del m["molde"]["marcos"][mid]


def _gatilho_de_texto(m, _):
    m["molde"]["marcos"]["sinete"]["credito"] = "narrador_conta"


def _diamante_na_conclusao(m, _):
    m["entrega"]["diamantes"] = 5


def _chefe_no_objetivo(m, _):
    m["objetivo"] = "Subir a torre e derrubar o Guardião de Cobre."


def _mapa_sem_nevoa(_, mapa):
    mapa["objetivos"] = mapa["objetivos"][:1]


def _jargao(m, _):
    m["marcos"][1]["rotulo"] = "A ponte velha descoberta pelo motor"


def _nome_do_pacote(m, _):
    m["titulo"] = "O Sino da Torre Sombria"


DEFEITOS = [
    (_tirar_miolo, "P1", "caminho raso"),
    (_gatilho_de_texto, "P2", "não é do motor"),
    (_diamante_na_conclusao, "P3", "Diamante nunca sai de missão"),
    (_chefe_no_objetivo, "P4", "nomeia o chefe"),
    (_mapa_sem_nevoa, "P5", "a névoa não tem o que esconder"),
    (_jargao, "P6", "jargão de máquina"),
    (_nome_do_pacote, "P7", "repete o nome do pacote"),
]


@pytest.mark.parametrize(("estragar", "regra", "motivo"), DEFEITOS, ids=[r for _, r, _ in DEFEITOS])
def test_missao_ruim_volta_com_o_defeito_nomeado(estragar, regra, motivo):
    missao, mapa = _missao_boa()
    estragar(missao, mapa)
    veredito = portao.conferir(missao, mapa, nomes_do_pacote=("Torre Sombria",))
    assert not veredito.publica
    assert any(d.regra == regra and motivo in d.motivo for d in veredito.defeitos), str(veredito)
    assert str(veredito).startswith("volta:\n- P")


def test_missao_ruim_de_proposito_volta_com_todos_os_defeitos_de_uma_vez():
    missao, mapa = _missao_boa()
    for estragar, _, _ in DEFEITOS:
        estragar(missao, mapa)
    regras = {d.regra for d in portao.conferir(missao, mapa, nomes_do_pacote=("Torre Sombria",)).defeitos}
    assert regras == {"P1", "P2", "P3", "P4", "P5", "P6", "P7"}


def test_spoiler_so_conta_antes_do_marco_que_revela():
    missao, mapa = _missao_boa()
    assert "Guardião de Cobre" in missao["marcos"][5]["rotulo"]  # o rótulo do próprio chefe pode nomeá-lo
    m = copy.deepcopy(missao)
    m["marcos"][1]["rotulo"] = "O badalo de cera achado"  # o segredo antes do marco que identifica
    assert [str(d) for d in portao.sem_spoiler(m, mapa)] == [
        "P4 · marco ponte · entrega o segredo de olinda ('badalo de cera')"]


def test_termo_protegido_de_obra_alheia_reprova():
    missao, _ = _missao_boa()
    missao["item"]["nome"] = "o Sharingan de Cobre"
    assert any("termo protegido" in d.motivo for d in portao.nomes_proprios(missao))
