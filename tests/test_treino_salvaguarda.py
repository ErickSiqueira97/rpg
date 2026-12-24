"""Treino (Professor e arena): técnicas de área usam a salvaguarda do alvo contra a CD, não ataque contra a CA."""

from app.engine.duel import _cast, archetype_profile, make_profile
from app.engine.math import modifier, proficiency

ATRIBUTOS_MAGO = {"forca": 8, "agilidade": 14, "vigor": 14, "percepcao": 12, "intelecto": 16, "essencia": 12}


class _Sequencia:
    def __init__(self, valores):
        self.valores = iter(valores)

    def randint(self, _minimo, _maximo):
        return next(self.valores)


def _grimorista():
    return make_profile("grimorista", ATRIBUTOS_MAGO, 9, nome="Maga")


def _area(perfil):
    return next(t for t in perfil["tecnicas"] if t["modo"] == "area")


def test_tecnicas_de_duelo_trazem_modo_cd_e_salvaguarda():
    grim = _grimorista()
    area = _area(grim)
    assert area["salvar"] == "agilidade"
    # CD = 8 + mod + proficiência + marco "Assinatura Arcana" (+1 no nível 9), como nas missões.
    assert area["cd"] == 8 + modifier(16) + proficiency(9) + 1
    ataque = next(t for t in grim["tecnicas"] if t["modo"] == "ataque")
    assert ataque["salvar"] is None and ataque["cd"] is None


def test_perfil_tem_bonus_de_salvaguarda_com_proficiencia_da_classe():
    grim = _grimorista()
    assert grim["salvaguardas"]["intelecto"] == modifier(16) + proficiency(9)  # grimorista é proficiente
    assert grim["salvaguardas"]["agilidade"] == modifier(14)  # sem proficiência


def test_area_falha_na_salvaguarda_leva_dano_cheio_mesmo_com_ca_alta():
    grim = _grimorista()
    area = _area(grim)
    alvo = {**archetype_profile("tanque", 9), "ca": 40, "salvaguardas": {"agilidade": 0}}
    vida = alvo["vida"]
    dados = [3] * area["dados"]
    linha = _cast(_Sequencia([*dados, 2]), grim, alvo, area, False)  # salvaguarda: 2 + 0 < CD
    cheio = max(1, sum(dados) + area["mod"])
    assert "CA" not in linha and "defesa" not in linha
    assert f"CD {area['cd']}" in linha and "resistência de Agilidade" in linha
    assert "falha" in linha
    assert alvo["vida"] == vida - cheio


def test_area_sucesso_na_salvaguarda_leva_metade():
    grim = _grimorista()
    area = _area(grim)
    alvo = {**archetype_profile("tanque", 9), "salvaguardas": {"agilidade": 3}}
    vida = alvo["vida"]
    dados = [4] * area["dados"]
    linha = _cast(_Sequencia([*dados, area["cd"] - 3]), grim, alvo, area, False)  # exatamente a CD: resiste
    cheio = max(1, sum(dados) + area["mod"])
    assert "resiste" in linha
    assert alvo["vida"] == vida - cheio // 2


def test_area_nao_tem_critico_do_conjurador():
    grim = _grimorista()
    area = _area(grim)
    alvo = {**archetype_profile("tanque", 9), "salvaguardas": {"agilidade": 0}}
    vida = alvo["vida"]
    dados = [6] * area["dados"]
    _cast(_Sequencia([*dados, 1]), grim, alvo, area, False)
    assert vida - alvo["vida"] == max(1, sum(dados) + area["mod"])  # sem crítico em técnica de salvaguarda


def test_tecnica_de_ataque_continua_contra_a_ca():
    grim = _grimorista()
    ataque = next(t for t in grim["tecnicas"] if t["modo"] == "ataque")
    alvo = archetype_profile("tanque", 9)
    linha = _cast(_Sequencia([2]), grim, alvo, ataque, False)
    assert "vs defesa" in linha and "erro" in linha


def test_perfil_antigo_sem_salvaguardas_nao_quebra():
    grim = _grimorista()
    area = _area(grim)
    alvo = archetype_profile("tanque", 9)
    alvo.pop("salvaguardas", None)
    linha = _cast(_Sequencia([*([1] * area["dados"]), 10]), grim, alvo, area, False)
    assert "resistência" in linha
