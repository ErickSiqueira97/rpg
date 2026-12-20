"""Reteste do ajuste de 10/12/2026, prompt 02: Prova da Guilda com um aviso só, CTA fixo e "Preparar e iniciar" sem
duplicar aventura. Só tela: nenhuma regra, cota ou narração muda. A medida real (botões da Prova por tela, "Detalhes"
acima do CTA, "Continuar missão" com a Prova só aberta, "Continuar aventura" dentro do bloco) é scripts/ux/checar-prova-aviso.mjs."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"
UX = (STATIC / "ux.css").read_text(encoding="utf-8")
BLOCO = UX[UX.index("Reteste do ajuste de 10/12 · 02"):]
APP = (STATIC / "app.js").read_text(encoding="utf-8")


def test_um_aviso_da_prova_para_a_tela_toda():
    # Auditoria de 19/12: missões, sagas e campanhas moram na mesma tela e cada uma tinha o seu aviso com o mesmo
    # botão. Agora é um só, no topo, que soma as três.
    aventuras = (STATIC / "aventuras.js").read_text(encoding="utf-8")
    assert aventuras.count('"Ir à Prova"') == 1 and "irAGuilda().catch((erro) => say(erro.message))" in aventuras
    assert 'aviso.id = "aventuras-aviso-prova";' in aventuras and "aviso.hidden = !partes.length;" in aventuras
    # A faixa da Guilda continua no herói, e o botão dela fica quando o herói não tem rank.
    assert '> #guilda-faixa { display: none; }' not in UX
    assert 'id="hub-tab-missao"' not in (STATIC / "index.html").read_text(encoding="utf-8")
    assert 'document.querySelector("#guilda-ir").dataset.prova = guilda && !guilda.rank ? "true" : "";' in APP


def test_um_botao_da_prova_na_tela_do_heroi():
    # Redesenho de Heróis (19/12): o "Próximo passo" da coluna dos heróis saiu de vez (no celular também), então o
    # botão da Prova em Heróis é só o da faixa da Guilda.
    assert "#proximo-passo" not in APP and 'id="proximo-passo"' not in (STATIC / "index.html").read_text(encoding="utf-8")


def test_detalhes_no_pe_do_cartao_nunca_sobre_a_arte():
    # Antes subia para a capa porque o botão fixo cobria o pé do cartão; sem botão fixo, fica no mesmo lugar em todos.
    assert ".carta-acoes:not(:has(.carta-acao))" not in UX and "position: sticky; bottom: calc(var(--barra-baixo" not in UX


def test_aventura_so_com_a_abertura_vira_continuar():
    assert 'minhas.find((s) => s.vazia && (s.objetivoStatus || "ativa") === "ativa")' in APP
    assert 'if (document.querySelector("#prep-missao").value) renderizarPreparacao();' in APP
    assert 'iniciar.textContent = iniciar.dataset.sagaId ? "Continuar missão" : "Preparar e iniciar";' in APP


def test_continuar_da_saga_em_uma_linha():
    # Reteste do staging (e53992b): o "Continuar aventura" do "Enquanto isso" da aba Saga. Fase 4.1: a aba Saga saiu e
    # o que dá para continuar mora em Aventuras › Em andamento (com a contagem na própria vista); o bloco antigo não
    # volta, para não haver dois caminhos para a mesma aventura.
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert 'id="saga-mais"' not in html and "saga-mais" not in UX
    assert 'id="aventuras-vista-andamento"' in html and 'id="aventuras-andamento-conta"' in html
    # Fase 4.2+4.4: a contagem soma as mesas em grupo.
    assert 'document.querySelector("#aventuras-andamento-conta").textContent = ativas || "";' in APP
