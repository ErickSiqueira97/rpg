"""Furo do narrador (21/12, 17:29, feedback do Tizatto, herói "Invocador de Sombras").

Um modelo do pool escreveu o raciocínio como <pensamento>...</pensamento> dentro do próprio texto, e o jogador leu os
bastidores do motor (RESULTADO_TRAVADO, "fazer_perguntas"...). O raciocínio sai em todos os caminhos do parse e do
streaming; o que ainda tiver marca de bastidor vira narrativa vazia (nova tentativa ou reserva).
Critério em docs/fases/fase-furo-narrador-pensamento.md."""
import pytest

from app.llm_respostas import Piece, _usable_prose
from app.story import NarrativeExtractor, parse_narration

# O raw reconstruído do incidente, como chegou ao jogador.
INCIDENTE = (
    "Sua jogadaFalo com escrivã que apaga os nomes de quem desfiou: se você não fazer isso, eu vou ter que fazer\n"
    '<pensamento> O usuário está ameaçando a escrivã: "se você não fazer isso, eu vou ter que fazer". O '
    'RESULTADO_TRAVADO indica que o NPC "escrivã que apaga os nomes de quem desfiou" está em estado "desconfiado", '
    'percebe o prota como "localizado" e a última reação decidida pelo motor é "fazer_perguntas". Preciso narrar a '
    "reação dela: desconfiança, perguntas. Nome do protagonista: Invocador de Sombras. Local: Portão de Fora.\n"
    "Narrativa: A ameaça cai na penumbra. A escrivã fecha o Livro dos Anos devagar e levanta os olhos."
)
BASTIDOR = ("pensamento", "RESULTADO_TRAVADO", "fazer_perguntas", "Sua jogada", "Narrativa:", "protagonista",
            "desconfiado", "<", "usuário")
RACIOCINIO = (
    'O RESULTADO_TRAVADO indica que o NPC está em estado "desconfiado" e a reação decidida pelo motor é '
    '"fazer_perguntas". Preciso narrar a reação dela. Nome do protagonista: Invocador de Sombras. ' * 3
)


def _sem_bastidor(texto: str) -> None:
    for marca in BASTIDOR:
        assert marca.lower() not in texto.lower(), (marca, texto)


def _na_tela(resposta: str, passo: int) -> str:
    extrator = NarrativeExtractor()
    return "".join(extrator.push(resposta[i:i + passo]) for i in range(0, len(resposta), passo))


def test_incidente_parse_entrega_so_a_narrativa():
    texto = parse_narration(INCIDENTE).narrative
    _sem_bastidor(texto)
    assert texto == "A ameaça cai na penumbra. A escrivã fecha o Livro dos Anos devagar e levanta os olhos."
    assert _usable_prose([Piece(text=INCIDENTE)])


@pytest.mark.parametrize("passo", [1, 3, 7, 50, 240, 1000])
def test_incidente_streaming_nao_mostra_o_raciocinio(passo):
    texto = _na_tela(INCIDENTE, passo)
    _sem_bastidor(texto)
    assert "A ameaça cai na penumbra" in texto


@pytest.mark.parametrize("tag", ["pensamento", "think", "thinking", "raciocinio", "raciocínio", "reflexao", "PENSAMENTO"])
def test_so_raciocinio_e_inutilizavel(tag):
    for raw in (f"<{tag}>{RACIOCINIO}</{tag}>", f"<{tag}>{RACIOCINIO}"):
        assert parse_narration(raw).narrative == "", raw
        assert not _usable_prose([Piece(text=raw)])
        for passo in (1, 7, 1000):
            assert _na_tela(raw, passo) == ""  # o stream acaba dentro do raciocínio: nada dele sai


def test_raciocinio_aberto_corta_dali_em_diante():
    # Sem fechamento nem "Narrativa:"/<narrativa> depois: tudo da abertura em diante é raciocínio (critério do doc).
    raw = "A porta range. <pensamento> Agora devo descrever o RESULTADO_TRAVADO. A escrivã grita com a guarda."
    assert parse_narration(raw).narrative == "A porta range."
    # Com um terminador de prosa depois, a prosa volta a valer.
    raw2 = "<pensamento> devo narrar a desconfiança\n<narrativa>A escrivã ergue os olhos.</narrativa>"
    assert parse_narration(raw2).narrative == "A escrivã ergue os olhos."
    for passo in (1, 7, 1000):
        assert _na_tela(raw2, passo) == "A escrivã ergue os olhos."


def test_fechamento_orfao_tira_o_que_veio_antes():
    raw = f"{RACIOCINIO}</think>\nA escrivã ergue os olhos devagar."
    assert parse_narration(raw).narrative == "A escrivã ergue os olhos devagar."
    for passo in (1, 7, 1000):
        texto = _na_tela(raw, passo)
        assert "RESULTADO_TRAVADO" not in texto and "think" not in texto


def test_caso_sao_pensamento_antes_da_narrativa_bem_formada():
    raw = (f"<pensamento>{RACIOCINIO}</pensamento>\n<narrativa>A escrivã fecha o Livro dos Anos.</narrativa>\n"
           '<estado>{"beat": "A escrivã desconfia."}</estado>')
    parsed = parse_narration(raw)
    assert parsed.narrative == "A escrivã fecha o Livro dos Anos."
    assert parsed.beat == "A escrivã desconfia."
    for passo in (1, 7, 50, 1000):
        assert _na_tela(raw, passo) == "A escrivã fecha o Livro dos Anos."


def test_pensamento_dentro_da_narrativa_sai():
    raw = "<narrativa>A escrivã recua.<pensamento>agora o motor manda fazer_perguntas</pensamento> E pergunta.</narrativa>"
    assert parse_narration(raw).narrative == "A escrivã recua. E pergunta."


@pytest.mark.parametrize("raw", [
    "A escrivã recua. O RESULTADO_TRAVADO manda que ela faça perguntas. Ela pergunta seu nome.",
    "<narrativa>A escrivã recua, o RESULTADO_TRAVADO é falha.</narrativa>",
    "A escrivã recua. </reflexao extra> Ela pergunta.",
])
def test_contaminacao_residual_vira_narrativa_vazia(raw):
    assert parse_narration(raw).narrative == ""
    assert not _usable_prose([Piece(text=raw)])
    for passo in (1, 7, 1000):
        assert "RESULTADO_TRAVADO" not in _na_tela(raw, passo)


def test_prosa_comum_nao_muda():
    raw = "Sua jogada ousada faz o guarda recuar. A narrativa da cidade é antiga."
    assert parse_narration(raw).narrative == raw
    longa = "Você revira a cabine e não acha nada. " * 10
    assert _na_tela(longa, 7) == longa
