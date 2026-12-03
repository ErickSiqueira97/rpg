"""Fluxo do jogador novato: sugestão de ficha, deck inicial, PE, modais e textos."""

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.catalog import concept_class_hits, normalize_quero, resolve_quero

STATIC = Path(__file__).resolve().parent.parent / "static"


# ------------------------------------------------------------------ item 1: sugestão de ficha


@pytest.mark.parametrize(
    "texto, classe",
    [
        ("um caçador fraco que acha um grimório e evolui sozinho", "grimorista"),
        ("uma grimorista que estuda livros proibidos", "grimorista"),
        ("um guerreiro que protege a vila", "espadachim"),
        ("uma ladina esperta das ruas", "sombra"),
        ("uma curandeira de aldeia", "devoto"),
        ("um caçador de monstros errante", "cacador"),
        ("um mago jovem e curioso", "grimorista"),
    ],
)
def test_sugestao_mapeia_o_conceito_para_a_classe(texto, classe):
    build = asyncio.run(resolve_quero(texto))
    assert build["classe"] == classe
    assert build["resumo"].startswith("Sugeri: ")


def test_conceito_ganha_da_ia_quando_ela_ignora_a_pista():
    class Gateway:
        def __init__(self):
            self.mensagens = []

        async def stream(self, _route, messages, *, expect, temperature):
            self.mensagens.append(messages)
            yield SimpleNamespace(text=json.dumps({
                "classe": "exorcista", "arquetipo_id": "vampiro_devorador", "raca": "noturno",
                "origemId": "estudante_de_exorcismo", "confianca": 0.9, "motivo": "sombrio",
            }))

    gateway = Gateway()
    build = asyncio.run(resolve_quero("um caçador fraco que acha um grimório e evolui sozinho", gateway))
    assert build["classe"] == "grimorista"
    assert build["raca"] != "noturno"
    assert "grimório" in build["resumo"]
    prompt = gateway.mensagens[0][0]["content"]
    # O modelo recebe o catálogo real e é obrigado a usar só itens dele.
    for trecho in ("grimorista: Grimorista", "noturno: Noturno", "erudito: Erudito", "SÓ itens do catálogo"):
        assert trecho in prompt


def test_ia_escolhe_classe_raca_e_origem_validas_do_catalogo():
    class Gateway:
        async def stream(self, _route, _messages, *, expect, temperature):
            yield SimpleNamespace(text=json.dumps({
                "classe": "grimorista", "arquetipo_id": "", "raca": "miudo", "origemId": "nobre_decadente",
                "confianca": 0.8, "motivo": "estudioso de livros antigos",
            }))

    build = asyncio.run(resolve_quero("estudioso de tomos antigos e esquecidos", Gateway()))
    assert (build["classe"], build["raca"], build["origemId"]) == ("grimorista", "miudo", "nobre_decadente")
    assert set(build["bonusOrigem"]) <= {"intelecto", "percepcao", "essencia"}


def test_ia_com_ids_inventados_e_descartada():
    class Gateway:
        async def stream(self, _route, _messages, *, expect, temperature):
            yield SimpleNamespace(text=json.dumps({
                "classe": "necromago", "arquetipo_id": "lich", "raca": "elfo", "origemId": "x",
                "confianca": 0.95, "motivo": "inventado",
            }))

    build = asyncio.run(resolve_quero("zorblax", Gateway()))
    assert build["precisaEscolha"] is True


def test_classe_sem_arquetipo_monta_ficha_valida():
    from app.engine.sheet import apply_origin_bonus
    from app.catalog import origin_by_id

    build = asyncio.run(resolve_quero("um bardo viajante"))
    assert build["classe"] == "idolo"
    apply_origin_bonus(build["atributos"], build["bonusOrigem"], origin_by_id(build["origemId"])["atributos"])


def test_nome_de_personagem_protegido_e_explicado():
    build = asyncio.run(resolve_quero("quero ser o goku"))
    assert build["nomeProtegido"] == "Goku"
    assert "nomeProtegido" not in asyncio.run(resolve_quero("uma ladina esperta"))


def test_caçador_de_monstros_nao_conta_o_cacador_de_dentro_duas_vezes():
    hits = concept_class_hits(normalize_quero("um caçador de monstros"))
    assert hits["cacador"]["termos"] == ["cacador de monstros"]


def test_tela_da_sugestao_nao_sobrescreve_o_nome_e_tem_trocar():
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    inicio = js.index("function preencherFichaSugerida(data)")
    corpo = js[inicio:js.index("async function resolverQuero(")]
    assert 'querySelector("#nome").value = data.nome' not in corpo
    assert "O nome pedido não entra na ficha" not in js
    assert '"Trocar"' in corpo and "abrirTroca" in corpo
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert 'id="nome-protegido"' in html


# ------------------------------------------------------------------ item 2: barra de baixo no celular


def test_conteudo_do_lobby_reserva_a_altura_da_barra_e_a_area_segura():
    css = (STATIC / "gravura.css").read_text(encoding="utf-8")
    bloco = css[css.index("Novato no celular (dez/2026)"):]
    assert "--barra-baixo: calc(4.6rem + env(safe-area-inset-bottom))" in bloco
    assert "body:has(#lobby:not([hidden])) { padding-bottom: var(--barra-baixo); }" in bloco
    assert "scroll-padding-bottom" in bloco
    # Boneco encolhe em tela baixa; licença das técnicas deixa de grudar na barra.
    assert ".inv-vitrine { max-width: clamp(" in bloco
    assert ".tec-srd { position: static" in bloco


def test_apagar_personagem_fica_no_fim_do_hub():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    cabecalho = html[html.index('<header class="hub-cabecalho">'):html.index("</header>", html.index('<header class="hub-cabecalho">'))]
    assert "hub-apagar" not in cabecalho
    rodape = html.index('<footer class="hub-rodape">')
    assert html.index('id="hub-apagar"') > rodape > html.index('id="hub-painel-treino"')
