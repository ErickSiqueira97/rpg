"""A missão do evento de Natal Grimdale (docs/fases/fase-grimdale-natal.md): ligada ao evento pelo registro, no ar
no Natal com RPG_EVENTOS, e com as mecânicas declaradas implementadas nos marcos (padrão de missão de 20/12)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app import eventos, nevoa
from app.config import Settings
from app.missions import CATALOG

RAIZ = Path(__file__).resolve().parents[1]
MISSAO = "longa-geada-de-vau-das-candeias"
BRT = timezone(timedelta(hours=-3))
# Nomes do pacote de referência (licença restritiva) que nunca podem aparecer: só o esqueleto entra.
PROIBIDOS = ("alicia", "edmund", "hylda", "bjorn", "espírito da ravina", "espirito da ravina", "gelo sem fim", "taberneiro")


def _ts(dia: str, hora: str = "12:00") -> int:
    return int(datetime.fromisoformat(f"{dia}T{hora}").replace(tzinfo=BRT).timestamp())


def _dados() -> dict:
    return json.loads((RAIZ / "data" / "missoes" / f"{MISSAO}.json").read_text(encoding="utf-8"))


def test_o_registro_lista_a_missao_e_ela_esta_no_catalogo():
    # A missão solo abre a lista (a chamada e o portal levam a ela); a mesa do Krampus (batida 2) vem depois.
    assert eventos.registro()["grimdale-natal"]["missoes"] == [MISSAO, "grupo-krampus"]
    assert MISSAO in CATALOG


def test_no_ar_no_natal_com_a_variavel_e_fora_sem_ela():
    cfg = Settings(eventos="grimdale-natal")
    natal = _ts("2026-12-25")
    guilda = eventos.da_guilda(cfg, natal)
    assert guilda["portal"]["acao"] == {"tipo": "abrirMissao", "id": MISSAO}
    assert guilda["portal"]["titulo"] == "Fenda da Geada Longa"
    # A marca do evento (decisão do Erick, 21/12): a sigla ES no portal e na chamada.
    assert guilda["portal"]["sigla"] == "ES" and guilda["sigla"] == "ES"
    assert eventos.do_topo(cfg, natal)["chamada"] == "Participe do evento de Natal"
    # A janela cadastrada: 24/12 a 06/01, em Brasília. Desligado, nada.
    assert eventos.no_ar(cfg, _ts("2026-12-24", "00:00")) and eventos.no_ar(cfg, _ts("2027-01-06", "23:59"))
    assert not eventos.no_ar(cfg, _ts("2026-12-23", "23:59")) and not eventos.no_ar(cfg, _ts("2027-01-07", "00:00"))
    assert eventos.no_ar(Settings(eventos=""), natal) == []


def test_rank_e_solo_e_jogavel_fora_do_evento():
    # Decisão do Erick (21/12): missão de evento é pra todos — rank E, nível 1, aberta a herói novo.
    d = _dados()
    assert d["rank_minimo"] == "E" and d["nivel"] == 1
    assert d["molde"]["modos"] == ["solo"]
    # O portal é destaque: a missão não depende do evento para existir no catálogo.
    assert "evento" not in d


def test_a_missao_tem_a_marca_es_e_as_comuns_nao():
    # A sigla ES é da missão de evento (pelo registro, no ar ou não); missão comum não tem sigla nenhuma.
    assert eventos.SIGLA == "ES"
    assert eventos.sigla_da_missao(MISSAO) == "ES"
    assert eventos.sigla_da_missao("farol-de-vespera") is None


def test_mecanicas_declaradas_estao_nos_marcos():
    d = _dados()
    marcos = d["molde"]["marcos"]
    # (c) combate além do chefe (a matilha, rolada no servidor) e o próprio chefe.
    assert marcos["matilhaRepelida"]["credito"] == "teste_do_motor"
    assert marcos["cervoSuperado"] == {"tipo": "combate", "credito": "inimigo_superado"}
    # (a) travessia: a escolha da rota cobra recurso (vida) ou caminho (chefe mais forte), e a ponte é teste do motor.
    assert marcos["travessiaEscolhida"]["credito"] == "escolha_resolvida"
    assert d["molde"]["escolha"]["marco"] == "travessiaEscolhida"
    efeitos = {o["id"]: o["efeito"] for o in d["escolha"]["opcoes"]}
    # Chefe mais forte é fração NEGATIVA (app/escolhas.py); a positiva o feria antes da luta (relato do Bambu, 23/12).
    assert efeitos["lago"]["vida"] > 0 and efeitos["encosta"]["chefe"] < 0
    assert marcos["gargantaVencida"]["credito"] == "teste_do_motor"
    # As marcas no chão: investigação pelas pistas do NPC com segredo.
    assert marcos["marcasNoChao"]["credito"] == "pista_identificada"
    assert any(a.get("marcoAoIdentificar") == "marcasNoChao" for a in d["atores"])
    # (d) escolha final explícita, com saídas apresentadas ao jogador, e é o último marco.
    assert list(marcos)[-1] == "destinoDoInverno" and marcos["destinoDoInverno"]["credito"] == "desfecho_decidido"
    assert len(d["desfecho"]["opcoes"]) == 3


def test_nevoa_do_mapa_funciona():
    mapa = json.loads((RAIZ / "data" / "mapas" / f"missao-{MISSAO}.json").read_text(encoding="utf-8"))
    assert mapa["nevoa"]["raio"] > 0 and len(mapa["objetivos"]) == 6
    assert nevoa.conferir(MISSAO) == []


def test_recompensa_so_com_a_maquinaria_existente():
    d = _dados()
    assert d["entrega"]["itens"] == ["Lanterna de Brasa Fria", "Poção de Cura"]
    assert d["item"]["efeitos"] == [{"tipo": "pericia", "pericia": "sobrevivencia", "bonus": 1}]
    # XP e Runas da conclusão saem da tabela do rank: nenhum número fixo na missão nem na entrega, e nada de Diamantes.
    for chave in ("xp", "runas", "diamantes", "xp_reward"):
        assert chave not in d and chave not in d["entrega"]
    assert "diamante" not in json.dumps(d, ensure_ascii=False).lower()
    # As únicas Runas da missão são o abrigo da encosta (efeito da escolha, dentro do teto do motor).
    assert [o["efeito"].get("runas") for o in d["escolha"]["opcoes"]] == [None, 10]


def test_nomes_originais_sem_nada_do_pacote_de_referencia():
    arquivos = [RAIZ / "data" / "missoes" / f"{MISSAO}.json", RAIZ / "data" / "mapas" / f"missao-{MISSAO}.json",
                RAIZ / "scripts" / "gerador" / "entradas" / f"{MISSAO}.yaml", RAIZ / "data" / "eventos" / "grimdale-natal.json"]
    for arquivo in arquivos:
        texto = arquivo.read_text(encoding="utf-8").lower()
        for nome in PROIBIDOS:
            assert nome not in texto, f"{nome} em {arquivo.name}"


def test_banner_e_a_arte_aprovada_do_cervo_em_webp_de_verdade():
    """Ordem do Erick (21/12 20:06): o banner provisório (silhueta em SVG) virou a arte aprovada do chefe, um banner
    pintado no padrão de docs/arte/banners.md (faixa 3:1, 1536×512 e 768×256 em WebP), gerado pela entrada."""
    from PIL import Image

    from app.banners import IMAGENS

    dados = _dados()
    assert dados["banner"] == f"{MISSAO}.webp" and IMAGENS[MISSAO] == f"{MISSAO}.webp"
    assert dados["assets"]["banner"]["formato"] == "webp"
    pasta = RAIZ / "static" / "art" / "banners"
    for nome, tamanho, teto in ((f"{MISSAO}.webp", (1536, 512), 61_440), (f"{MISSAO}-768.webp", (768, 256), 40_960)):
        with Image.open(pasta / nome) as img:
            assert (img.format, img.size) == ("WEBP", tamanho), nome
        assert (pasta / nome).stat().st_size <= teto, nome
    assert not (pasta / f"{MISSAO}.svg").exists()  # o provisório saiu
    entrada = (RAIZ / "scripts" / "gerador" / "entradas" / f"{MISSAO}.yaml").read_text(encoding="utf-8")
    assert "banner_formato: webp" in entrada and 'arte_origem: "artes/cervo-espectral.png"' in entrada
