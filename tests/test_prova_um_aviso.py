"""Reteste do ajuste de 10/12/2026, prompt 02: Prova da Guilda com um aviso só, CTA fixo e "Preparar e iniciar" sem
duplicar aventura. Só tela: nenhuma regra, cota ou narração muda. A medida real (botões da Prova por tela, "Detalhes"
acima do CTA, "Continuar missão" com a Prova só aberta, "Continuar aventura" dentro do bloco) é scripts/ux/checar-prova-aviso.mjs."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STATIC = RAIZ / "static"
UX = (STATIC / "ux.css").read_text(encoding="utf-8")
BLOCO = UX[UX.index("Reteste do ajuste de 10/12 · 02"):]
APP = (STATIC / "app.js").read_text(encoding="utf-8")
AVENTURAS = (STATIC / "aventuras.js").read_text(encoding="utf-8")


def test_sem_banner_da_prova_na_tela_de_aventuras():
    # Auditoria de 19/12: missões, sagas e campanhas moram na mesma tela e os três avisos viraram um só no topo.
    # Emenda do portão (decisão do Erick, 20/12/2026 19:04): esse último banner também saiu; com a régua única,
    # o cadeado e a sequência mostram o caminho.
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert ">Ir à Prova</button>" not in html and "aventuras-aviso-prova" not in html
    assert '"Ir à Prova"' not in AVENTURAS and "aventuras-aviso-prova" not in AVENTURAS
    assert "avisoDaProva" not in AVENTURAS and ".aviso-prova" not in UX
    # A faixa da Guilda saiu da tela do herói (21/12) e, na decisão das 22:04, o botão "Fazer a Prova" saiu do
    # jogo: a Prova se alcança pelo cartão de missão dela no rank E, como qualquer missão (a sugerida do quadro).
    assert "guilda-faixa" not in UX and 'id="guilda-faixa"' not in html
    assert 'id="hub-tab-missao"' not in html
    assert 'id="aventuras-prova"' not in html and ">Fazer a Prova</button>" not in html
    assert "m.sugerida" in AVENTURAS  # abrirGuilda segue abrindo o detalhe da missão sugerida (a Prova)


def test_um_botao_da_prova_na_tela_do_heroi():
    # Redesenho de Heróis (19/12): o "Próximo passo" da coluna dos heróis saiu de vez (no celular também), então o
    # botão da Prova em Heróis é só o da faixa da Guilda.
    assert "#proximo-passo" not in APP and 'id="proximo-passo"' not in (STATIC / "index.html").read_text(encoding="utf-8")


def test_detalhes_no_pe_do_cartao_nunca_sobre_a_arte():
    # Antes subia para a capa porque o botão fixo cobria o pé do cartão; sem botão fixo, fica no mesmo lugar em todos.
    assert ".carta-acoes:not(:has(.carta-acao))" not in UX and "position: sticky; bottom: calc(var(--barra-baixo" not in UX


def test_aventura_so_com_a_abertura_vira_continuar():
    # Sem turnos ainda, ela está em andamento: o cartão diz "Continuar" e fica atrás das que já têm história.
    assert 'if (lista.some((p) => p.aberta)) return "andamento";' in AVENTURAS
    assert "(p.solo && p.solo.vazia ? 1 : 0)" in AVENTURAS and 'p.solo.vazia ? "Sem turnos"' in AVENTURAS


def test_continuar_da_saga_em_uma_linha():
    # Reteste do staging (e53992b): o "Continuar aventura" do "Enquanto isso" da aba Saga. Fase 4.1: a aba Saga saiu e
    # o que dá para continuar mora em Aventuras › Em andamento (com a contagem na própria vista); o bloco antigo não
    # volta, para não haver dois caminhos para a mesma aventura.
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert 'id="saga-mais"' not in html and "saga-mais" not in UX
    assert 'id="aventuras-vista-andamento"' in html and 'id="aventuras-andamento-conta"' in html
    # Fase 4.2+4.4: a contagem soma as mesas em grupo.
    assert '$("#aventuras-andamento-conta").textContent = andamento || "";' in AVENTURAS
    assert "return [...solo, ...mesas].sort(" in AVENTURAS
