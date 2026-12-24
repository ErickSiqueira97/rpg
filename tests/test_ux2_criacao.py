"""UX-2: criação de personagem com caminho rápido primeiro.

O fluxo no navegador (Criar herói em 3 decisões, cartões de toque, nada estourando a largura em
360×640 e 412×892) é conferido por scripts/ux/checar-criacao.mjs; aqui ficam as regras que dá para
provar sem navegador: marcação, ligações do JS, o catálogo de arquétipos e a escolha por cartão na API.
"""

import re
from pathlib import Path

import httpx
import pytest

from app.catalog import public_catalog
from app.config import Settings
from app.factory import create_app

STATIC = Path(__file__).resolve().parent.parent / "static"


def _html():
    return (STATIC / "index.html").read_text(encoding="utf-8")


def _dialogo():
    return _html().split('<dialog id="ficha-dialog"', 1)[1].split("</dialog>", 1)[0]


def _etapa(numero):
    dialogo = _dialogo()
    inicio = dialogo.index(f'<section class="etapa" data-etapa="{numero}"')
    proxima = dialogo.find(f'<section class="etapa" data-etapa="{numero + 1}"', inicio)
    return dialogo[inicio:proxima if proxima != -1 else dialogo.index('<aside class="criacao-resumo"')]


def _js():
    return (STATIC / "app.js").read_text(encoding="utf-8")


def _funcao(nome):
    js = _js()
    inicio = js.index(f"function {nome}(")
    return js[inicio:js.index("\n}\n", inicio)]


def _ux():
    return (STATIC / "ux.css").read_text(encoding="utf-8")


# ------------------------------------------------------------------ caminho rápido


def test_caminho_rapido_em_tres_decisoes_na_etapa_um():
    etapa = _etapa(1)
    # 1. nome com "Gerar"; 2. arquétipo em cartões; 3. classe em cartões.
    assert etapa.index('id="nome"') < etapa.index('id="arquetipos-rapidos"') < etapa.index('id="classe-rapida"')
    assert 'id="gerar-nome"' in etapa
    assert etapa.count('class="decisao-numero"') == 3
    # "Criar herói" no rodapé, ao lado do "Detalhar" (o submit que segue pelas etapas).
    rodape = _dialogo().split('<footer class="colofao">', 1)[1]
    assert 'id="criar-rapido"' in rodape and 'id="confirmar-ficha"' in rodape
    botao = _funcao("atualizarBotaoConfirmar")
    assert 'etapaAtual === 1 ? "Detalhar" : "Continuar"' in botao
    assert 'document.querySelector("#criar-rapido").hidden = etapaAtual !== 1;' in botao


def test_criar_heroi_da_etapa_um_usa_o_mesmo_envio_e_exige_so_o_nome():
    js = _js()
    envio = js.split('document.querySelector("#ficha").addEventListener("submit"', 1)[1].split("\n});", 1)[0]
    assert "const rapida = criacaoRapida;" in envio
    assert "if (!exigirIdentidade()) return;" in envio
    # Pendência de outra etapa (ex.: pontos) leva à revisão em vez de criar.
    assert "if (rapida) irPara(TOTAL_ETAPAS);" in envio
    assert 'criacaoRapida = true;\n  document.querySelector("#ficha").requestSubmit();' in js


def test_opcionais_da_identidade_ficam_atras_de_personalizar_fechado():
    etapa = _etapa(1)
    personalizar = re.search(r'<details class="folio personalizar">(.*?)\n            </details>', etapa, re.S)
    assert personalizar, "falta o bloco Personalizar"
    corpo = personalizar.group(1)
    for campo in ["ficha-retrato-seletor", "ficha-corpo", "ficha-referencia-query", "procedencia", "passado",
                  "motivacoes", "objetivos-personagem", "tracos-personalidade", "comportamento"]:
        assert f'id="{campo}"' in corpo, campo
    # O cartão de herói (retrato, nome e conceito) fica fora, à vista.
    for campo in ["ficha-retrato", "nome", "conceito"]:
        assert f'id="{campo}"' not in corpo, campo
    assert '<details class="folio personalizar" open' not in etapa


def test_trocar_de_classe_leva_o_maior_valor_ao_atributo_da_classe_sem_mudar_o_custo():
    puxar = _funcao("puxarAtributoDaClasse")
    # Só troca dois valores de lugar (mesmo custo) e só enquanto o jogador não mexeu à mão.
    assert "document.getElementById(maior).value = String(valores[classe.atributo]);" in puxar
    assert "document.getElementById(classe.atributo).value = String(valores[maior]);" in puxar
    assert "if (!atributosMexidos) puxarAtributoDaClasse(id);" in _funcao("escolherClasseRapida")


def test_gerar_nome_nao_usa_nome_de_outra_obra():
    js = _js()
    bloco = js.split("const NOMES_GERADOS = {", 1)[1].split("};", 1)[0]
    nomes = re.findall(r'"([^"]+)"', bloco)
    assert len(nomes) >= 30
    from app.catalog import ARCHETYPES

    protegidos = {a["nome"].lower() for a in ARCHETYPES}
    assert not protegidos & {n.lower() for n in nomes}


# ------------------------------------------------------------------ catálogo e API


def test_catalogo_traz_os_arquetipos_para_os_cartoes():
    catalogo = public_catalog()
    classes = {c["id"] for c in catalogo["classes"]}
    arquetipos = catalogo["arquetipos"]
    assert len(arquetipos) >= 8
    assert all(a["classe"] in classes and a["nome"] and a["descricao"] for a in arquetipos)
    destaque = re.search(r"const ARQUETIPOS_DESTAQUE = \[([^\]]+)\]", _js()).group(1)
    ids = {a["id"] for a in arquetipos}
    assert set(re.findall(r'"([^"]+)"', destaque)) <= ids


def test_cada_classe_tem_descricao_de_uma_linha_no_cartao():
    bloco = _js().split("const DESCRICAO_CLASSE = {", 1)[1].split("};", 1)[0]
    descricoes = dict(re.findall(r'(\w+): "([^"]+)"', bloco))
    for classe in public_catalog()["classes"]:
        texto = descricoes.get(classe["id"])
        assert texto, classe["id"]
        assert len(texto) <= 80, classe["id"]
    assert 'if (type === "classe") return DESCRICAO_CLASSE[item.id] || "";' in _funcao("linhaCurta")


@pytest.fixture
def app(tmp_path):
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off")
    application = create_app(settings)
    yield application
    application.state.store.close()


@pytest.fixture
async def client(app):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        yield http


async def _cadastrar(client):
    created = await client.post("/api/cadastro", json={"usuario": "rapida", "senha": "segredo"})
    assert created.status_code == 200
    return {"Authorization": f"Bearer {created.json()['token']}", "Accept": "application/json"}


async def test_cartao_de_arquetipo_escolhe_sem_texto_e_sem_aprender_apelido(client, app):
    headers = await _cadastrar(client)
    escolha = await client.post("/api/quero", headers=headers, json={"texto": "", "arquetipo_id": "mago_elemental"})
    assert escolha.status_code == 200, escolha.text
    build = escolha.json()
    assert build["classe"] == "grimorista" and build["buildId"] == "mago_elemental"
    assert sum(1 for _ in build["atributos"]) == 6
    store = app.state.store
    user = store.user_by_token(headers["Authorization"].split()[1])
    assert user is not None and store.learned_archetype(user.id, "") is None
    errado = await client.post("/api/quero", headers=headers, json={"texto": "", "arquetipo_id": "nao_existe"})
    assert errado.status_code == 400
    # Sem cartão e sem texto continua pedindo uma frase.
    vazio = await client.post("/api/quero", headers=headers, json={"texto": ""})
    assert vazio.status_code == 400


# ------------------------------------------------------------------ Origem, Vocação, Atributos


def test_origem_e_vocacao_em_cartoes_com_detalhe_so_do_escolhido():
    dialogo = _dialogo()
    for tipo in ["raca", "origem-id", "traco", "classe", "subclasse", "via"]:
        picker = f'<details class="catalog-picker" data-picker-for="{tipo}" open>'
        resumo = f'data-selected-summary-for="{tipo}"'
        assert picker in dialogo, tipo
        # O verbete do escolhido vem logo depois da fileira de cartões.
        assert dialogo.index(picker) < dialogo.index(resumo), tipo
    render = _funcao("renderCatalogPicker")
    assert "picker.open = false" not in render and "picker.open = true;" in render
    assert 'choose.className = "opcao-escolher";' in render
    ux = _ux()
    # O botão cobre o cartão inteiro; no celular raça, origem e traço rolam de lado em duas linhas.
    assert ".gravura #ficha .catalog-option > .opcao-escolher {\n  position: absolute; inset: 0;" in ux
    assert 'grid-template-rows: repeat(2, auto); grid-auto-flow: column;' in ux


def test_atributos_sem_tabela_repetida_e_com_resultado_ao_vivo():
    etapa = _etapa(4)
    assert etapa.count('class="atributo-total"') == 6
    assert 'id="pontos-dica"' in etapa
    assert '<h4 id="folio-resultado">Em combate</h4>' in etapa
    render = _funcao("renderizarResultadoAtributos")
    assert "tabela-atributos" not in render and "<table" not in render
    assert ".atributo-total[data-total-for=" in render
    assert '["pv", "PV"' in render and '["ca", "Defesa"' in render and '["iniciativa", "Iniciativa"' in render
    # Stepper com alvo de 48 px.
    assert ".gravura #ficha .atributo button[data-step] { width: var(--toque-fino); min-width: var(--toque-fino); height: var(--toque-fino);" in _ux()


# ------------------------------------------------------------------ Revisão


def test_revisao_sem_numeros_e_suas_fontes_aberto_por_padrao():
    etapa = _etapa(5)
    assert '<details id="quero-revisao" class="detalhamento folio ver-contas">' in etapa
    assert "Ver contas" in etapa and "Números e suas fontes" in etapa
    assert '<details id="quero-revisao" class="detalhamento folio ver-contas" open' not in etapa
    revisao = _funcao("renderizarRevisao")
    assert "numeros.open = false;" in revisao
    # Um cartão só: retrato, três chips e os atributos logo depois da identidade.
    assert 'chips.className = "revisao-chips";' in revisao
    assert "const blocos = [cabeca, blocoAtributos, blocoCombate, blocoOrigem, blocoVocacao, blocoKit];" in revisao


def test_resumo_lateral_nao_repete_o_cartao_de_heroi_nem_a_revisao():
    ux = _ux()
    assert '#ficha-dialog:is([data-etapa="1"], [data-etapa="5"]) .criacao-resumo { display: none; }' in ux
    assert "fichaDialog.dataset.etapa = String(etapaAtual);" in _funcao("atualizarBotaoConfirmar")
    assert 'id="resumo-linha"' in _dialogo()
