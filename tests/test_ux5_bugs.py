"""UX5-01 (auditoria de UX de 09/12/2026): bloqueio único na Campanha, status que não vaza entre telas,
vazios com caminho e Loja sem "Comprar" ativo sem saldo. Só tela: nenhuma regra muda."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.factory import create_app

STATIC = Path(__file__).resolve().parents[1] / "static"


def _ler(nome: str) -> str:
    return (STATIC / nome).read_text(encoding="utf-8")


def test_campanha_calcula_o_bloqueio_pelo_rank_do_heroi_escolhido():
    # Fase 4.2+4.4: quem calcula é o servidor (/api/aventuras?personagemId=), com o herói de "Jogando com".
    grupo = _ler("aventuras.js")
    assert "liberada: c.liberada !== false" in grupo and 'if (!item.liberada) return "bloqueada";' in grupo
    # Reteste 10/12: o "Ir à Prova" saiu do cartão e virou o aviso único no topo. Emenda do portão (decisão do
    # Erick, 20/12/2026 19:04): o aviso do topo também saiu; o cartão da campanha segue só com o cadeado.
    assert '.filter((x) => x.status === "bloqueada" && ' not in grupo and "avisoDaProva" not in grupo
    assert '"Ir à Prova"' not in grupo
    assert "if (chave === chaveDaCarga) return;" in grupo  # trocou de herói ou de rank: pede de novo
    assert "window.rpgIrAGuilda = async (heroiId)" in _ler("app.js")


def test_status_pertence_a_tela_em_que_nasceu():
    app = _ler("app.js")
    assert 'const TELAS_STATUS = ["auth", "lobby", "jogo", "grupo-mesa", "duelo"];' in app
    assert "statusEl.dataset.tela = text ? telaAtualDoStatus() : \"\";" in app
    assert "new MutationObserver(limparStatusDeOutraTela)" in app
    # A mensagem da sala nova é do saguão: sai depois de abrir a sala, não antes.
    grupo = _ler("aventuras.js")
    assert grupo.index("await rpgGrupo.abrir(d.id);") < grupo.index('"Sala aberta. Mande o link ou chame os amigos."')


def test_saga_e_aventuras_vazias_tem_arte_frase_e_um_botao():
    html = _ler("index.html")
    assert "Escolha um personagem para ver a saga." not in html
    # Fase 4.1: sagas, missões e contratos moram em Aventuras › Para jogar; sem herói, um vazio só cobre os três.
    assert '<div class="vazio-cta" id="jogar-vazio" hidden>' in html and 'id="saga-vazia"' not in html
    assert "Crie seu herói para ver as aventuras de cada rank." in html and 'data-vazio-acao="criar">Criar herói</button>' in html
    assert '<div class="vazio-cta" id="aventuras-vazio" hidden>' in html
    assert "Nenhuma aventura ainda." in html and 'data-vazio-acao="aventuras">Ver aventuras</button>' in html
    assert '$("#aventuras-vazio").hidden = !(nada && vista === "andamento");' in _ler("aventuras.js")


def test_pro_le_a_regra_de_turnos_do_servidor(tmp_path):
    js = _ler("diamantes.js")
    assert "Turnos sem teto por dia" not in js
    # O texto do Pro segue a regra em vigor (NARRADOR_TURNOS_IA_DIA_PRO): sem teto só quando for 0.
    assert "beneficiosDaRegra(v.regras)" in js and "Turnos com narrador sem limite diário" in js
    assert "vale também no Pro." in js
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), narrador_turnos_ia_dia=40, characters_paid=3,
                        semente_segredo="teste")
    with TestClient(create_app(settings)) as cliente:
        regras = cliente.get("/api/diamantes/pacotes").json()["regras"]
    assert regras == {"turnosIaDia": 40, "turnosIaDiaPro": 0, "personagensPro": 3}
