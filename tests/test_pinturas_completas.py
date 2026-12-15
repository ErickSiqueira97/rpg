"""Plano de 15/12, segunda rodada (auditoria nota 90), item 2: nenhuma história jogável fica sem pintura.

Vale para a capa e cada ato das sagas, a capa e cada noite das campanhas em grupo (é nos atos e nas noites que
ficam os chefes e os cenários), cada missão solo, travessia e contrato da Guilda, a Prova e as 120 rotinas (que
usam a pintura do tipo e do mundo). Conteúdo novo sem pintura faz este teste falhar: antes de subir uma história,
pinte as imagens dela (prompts em `scripts/arte/banners_d4.py`) e registre no `LICENSES-ASSETS.md`.
"""

from pathlib import Path

from app.banners import _PREVISTAS, IMAGENS, chave_da_imagem

PASTA = Path(__file__).resolve().parents[1] / "static" / "art" / "banners"

# Pendência explícita (decisão da Sasa em 15/12): a cota diária do gerador de imagens acabou com 26 pinturas por fazer (mais as 7 da Descida das Sete Cobranças e as 4 da Praça do Patíbulo, que entraram depois).
# Os prompts já estão em scripts/arte/banners_d4.py. Quando uma chegar em static/art/banners/, tire a chave daqui;
# o teste falha nos dois sentidos (pintura nova faltando fora da lista, ou pintura pronta ainda na lista).
PINTURAS_PENDENTES = {
    "grupo-praca-do-patibulo",
    "grupo-patibulo-1",
    "grupo-patibulo-2",
    "grupo-patibulo-3",
    "descida-das-sete-cobrancas",
    "descida-das-sete-cobrancas:1",
    "descida-das-sete-cobrancas:2",
    "descida-das-sete-cobrancas:3",
    "descida-das-sete-cobrancas:4",
    "descida-das-sete-cobrancas:5",
    "descida-das-sete-cobrancas:6",
    "contrato-pedagio-da-vila-seca",
    "grupo-bigorna-1",
    "grupo-bigorna-2",
    "grupo-bigorna-3",
    "grupo-festival-1",
    "grupo-festival-2",
    "grupo-festival-das-academias",
    "grupo-fiandeira-1",
    "grupo-fiandeira-2",
    "grupo-fiandeira-atras-das-linhas",
    "grupo-horas-vazias-1",
    "grupo-horas-vazias-2",
    "grupo-horas-vazias-3",
    "grupo-horas-vazias-do-areal",
    "grupo-provas-2",
    "grupo-rachadura-na-bigorna",
    "grupo-saloes-1",
    "grupo-saloes-2",
    "grupo-saloes-3",
    "grupo-saloes-do-avesso",
    "grupo-semente-1",
    "grupo-semente-2",
    "grupo-semente-que-cobra",
    "grupo-torre-cartas-1",
    "grupo-torre-cartas-2",
    "grupo-torre-das-cartas-vivas",
}


def _chaves_das_historias() -> dict[str, str]:
    """Cada chave de pintura que o jogo pede, com o nome da história para a mensagem de erro."""
    from app.engine.prova import PROVA
    from app.grupo_historias import HISTORIAS
    from app.missions import CATALOG as MISSIONS_CATALOG
    from app.rotina import ROTINAS
    from app.sagas import SAGAS

    chaves: dict[str, str] = {}
    for saga in SAGAS.values():
        chaves[saga.id] = f"capa da saga {saga.titulo}"
        for ato in saga.atos:
            chaves[f"{saga.id}:{ato.numero}"] = f"ato {ato.numero} da saga {saga.titulo}"
    for campanha in HISTORIAS.values():
        chaves[campanha.id] = f"capa da campanha {campanha.title}"
        for ato in campanha.atos:
            chaves[ato.script.id] = ato.script.title
    for script in (PROVA, *MISSIONS_CATALOG.values(), *ROTINAS.values()):
        chaves[chave_da_imagem(script.id)] = script.title
    return chaves


def test_toda_missao_ato_e_campanha_tem_pintura():
    chaves = _chaves_das_historias()
    faltam = sorted(f"{chave} ({nome})" for chave, nome in chaves.items() if chave not in IMAGENS and chave not in PINTURAS_PENDENTES)
    assert faltam == [], "sem pintura: " + "; ".join(faltam)


def test_lista_de_pendentes_so_tem_o_que_ainda_falta_e_ja_tem_prompt():
    from scripts.arte.banners_d4 import PROMPTS

    chaves = _chaves_das_historias()
    for chave in PINTURAS_PENDENTES:
        assert chave in chaves, f"{chave} não é história: tire de PINTURAS_PENDENTES"
        assert chave not in IMAGENS, f"{chave} já está pintada: tire de PINTURAS_PENDENTES"
        assert chave in _PREVISTAS and chave in PROMPTS, chave


def test_toda_pintura_prevista_existe_nos_dois_tamanhos():
    for chave, arquivo in _PREVISTAS.items():
        if chave in PINTURAS_PENDENTES:
            continue
        grande = PASTA / arquivo
        assert grande.is_file(), chave
        assert grande.with_name(grande.stem + "-768.webp").is_file(), chave


def test_cobre_todos_os_tipos_de_historia():
    chaves = _chaves_das_historias()
    assert len(chaves) > 200
    for exemplo in ("legiao-que-ninguem-conta:6", "grupo-fiandeira-2", "missao-pedido-que-vira-vidro",
                    "contrato-pedagio-da-vila-seca", "rotina-praga-vespera", "prova-da-guilda"):
        assert exemplo in chaves, exemplo
