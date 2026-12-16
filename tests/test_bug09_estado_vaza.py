"""Bug 9 do playtest de 15/12 (noite): depois de uma falha de Investigação, a tela mostrou "<estado>{\"beat\": ...".

O modelo esqueceu o </narrativa> (ou o </estado>) e o metadado do motor ia para a narração, na hora (streaming) e na
mensagem gravada. Agora o <estado> sempre encerra a prosa."""
from app.story import NarrativeExtractor, parse_narration

ESTADO = '<estado>{"beat": "A busca falha.", "marcos": {}}</estado>'
RESPOSTAS = [
    "<narrativa>\nVocê revira a cabine e não acha nada.\n" + ESTADO,  # sem </narrativa>
    "<narrativa>\nVocê revira a cabine e não acha nada.\n" + ESTADO + "\n</narrativa>",  # estado dentro da prosa
    "Você revira a cabine e não acha nada. " * 10 + "\n" + ESTADO,  # sem marca nenhuma, mais de 240 letras
    "<narrativa>\nVocê revira a cabine e não acha nada.\n</narrativa>\n<estado>{\"beat\": \"cortado",  # estado sem fim
]


def _na_tela(resposta: str, passo: int) -> str:
    extrator = NarrativeExtractor()
    return "".join(extrator.push(resposta[i:i + passo]) for i in range(0, len(resposta), passo))


def test_bug09_narracao_gravada_nao_tem_metadado():
    for resposta in RESPOSTAS:
        texto = parse_narration(resposta).narrative
        assert "estado" not in texto.lower() and "beat" not in texto and "{" not in texto, resposta
        assert "revira a cabine" in texto


def test_bug09_streaming_nao_mostra_o_estado():
    for resposta in RESPOSTAS:
        for passo in (1, 7, 50, 1000):
            texto = _na_tela(resposta, passo)
            assert "<estado" not in texto.lower() and '"beat"' not in texto, (resposta, passo, texto)
            assert "revira a cabine" in texto
