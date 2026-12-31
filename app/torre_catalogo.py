"""Torre Infinita, PR 01: o catálogo do lote piloto (andares 1 a 20), versionado e conferido contra o jogo.

- O catálogo não inventa chefe nem número: cada andar aponta para o id real de um inimigo final que já existe
  (Caçada do SRD, missão/contrato ou noite de campanha em grupo), e a ficha sai do bestiário (app/bestiario.py),
  o mesmo roteiro que monta o inimigo no mundo. Só o chefe final do roteiro entra: nada de escolta ou capanga
  da noite original (R16).
- O catálogo só aponta para o roteiro para conferir a origem do chefe; jogar um andar não conclui a missão nem a
  campanha de onde ele veio (R13: o motor da Torre, PR 03, luta com a ficha, fora das missões).
- Versionado (R14): cada versão publicada fica em PUBLICADAS com a impressão digital do conteúdo. Uma subida
  guarda a versão em que começou e lê sempre o mesmo catálogo; mudar a escada é publicar uma versão nova, nunca
  editar uma publicada — validar() reprova a versão cuja impressão não bate.
- A escada e as Runas são as do lote piloto APROVADO pelo Erick em 21/12/2026 (22:39). A ordem é a aprovada: a
  validação confere que ela não contradiz os dados (vida sem cair de um andar para o outro), não reordena nada.
- Cartão 336 (Torre infinita além do 20): a versão ``infinita-1`` é a mesma escada e os mesmos marcos do piloto, com
  uma ``Escalada``. Depois do último andar a escada recomeça do 1º, uma volta mais forte, e a subida não tem topo:
  ela só acaba por queda, recuo ou abandono. Quem começou no ``piloto-1`` continua nele e conclui no 20 (R14).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass

# Andar de marco (com descanso depois dele) a cada 5 andares.
INTERVALO_MARCO = 5
FONTES = ("cacada", "missao", "campanha")


@dataclass(frozen=True)
class Andar:
    numero: int
    chefe: str  # id do inimigo no jogo (o mesmo do bestiário)
    fonte: str  # "cacada" (SRD), "missao" (missão solo ou contrato da Guilda) ou "campanha" (noite de mesa)
    roteiro: str  # id da criatura do SRD, do roteiro da missão ou da campanha em grupo
    noite: int = 0  # campanha: a noite (ato) de onde vem o chefe, contando de 1
    invocador: bool = False  # chama reforço a cada rodada (confere com AtoGrupo.final_invocador)


@dataclass(frozen=True)
class Marco:
    andar: int
    runas: int  # pagas na 1ª vez que o herói alcança o marco na temporada (o pagamento é do PR 05)
    extra: str = ""


@dataclass(frozen=True)
class Escalada:
    """Cartão 336: como a escada cresce depois do último andar (a Torre infinita).

    O andar ``n`` além do topo repete o guardião do andar ``(n - 1) % topo + 1`` da escada, na volta
    ``(n - 1) // topo`` (a 1ª volta é a da escada: 0). A cada volta o guardião soma a vida do guardião do topo
    (assim a vida nunca cai de um andar para o outro: o 21 já é mais forte que o 20) e ganha ``ca`` de CA e
    ``ataque`` de bônus de ataque. Dano, reforço do invocador e marcos não escalam: depois do topo não há marco
    novo (nem Runas novas), só o recorde cresce.

    PROVISÓRIO: a regra mais simples que mantém a escada só subindo. Decisão do Erick (cartão 336, como os
    andares depois do 20 escalam e se pagam marco)."""
    ca: int = 1
    ataque: int = 1


@dataclass(frozen=True)
class Catalogo:
    versao: str
    andares: tuple[Andar, ...]
    marcos: tuple[Marco, ...]
    infinita: Escalada | None = None  # cartão 336: sem topo, a escada recomeça mais forte

    @property
    def topo(self) -> int:
        """O último andar da escada escrita (20 no piloto). Na Torre infinita a subida passa dele: ver ``ultimo``."""
        return len(self.andares)

    @property
    def ultimo(self) -> int | None:
        """O andar que encerra a subida como conclusão; ``None`` na Torre infinita (não há conclusão)."""
        return None if self.infinita else self.topo

    def existe(self, numero: int) -> bool:
        """O andar existe nesta escada (na infinita, todo andar a partir do 1º)."""
        return numero >= 1 and (self.infinita is not None or numero <= self.topo)

    def concluida(self, andar_maximo: int) -> bool:
        """Vencer ``andar_maximo`` conclui a escada? Nunca na Torre infinita."""
        return self.ultimo is not None and int(andar_maximo) >= self.ultimo

    def andar(self, numero: int) -> Andar | None:
        """O andar ESCRITO na escada (1 ao topo). Para um andar além do topo, ``origem_do_andar``."""
        return self.andares[numero - 1] if 1 <= numero <= len(self.andares) else None

    def origem_do_andar(self, numero: int) -> tuple[Andar, int] | None:
        """(andar escrito, volta) de onde sai o guardião do andar ``numero``; volta 0 é a escada escrita."""
        if not self.existe(numero) or not self.andares:
            return None
        volta, indice = divmod(numero - 1, self.topo)
        return self.andares[indice], volta

    def marco(self, numero: int) -> Marco | None:
        return next((m for m in self.marcos if m.andar == numero), None)

    def impressao(self) -> str:
        """Impressão digital do conteúdo (andares, marcos e, na infinita, a escalada; sem a versão)."""
        conteudo = {"andares": [asdict(a) for a in self.andares], "marcos": [asdict(m) for m in self.marcos]}
        if self.infinita is not None:  # o piloto-1 não tem a chave: a impressão publicada dele não muda
            conteudo["infinita"] = asdict(self.infinita)
        bruto = json.dumps(conteudo, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(bruto.encode("utf-8")).hexdigest()[:16]


def _srd(numero: int, cid: str) -> Andar:
    return Andar(numero, "srd_" + cid, "cacada", cid)


PILOTO_1 = Catalogo(
    versao="piloto-1",
    andares=(
        _srd(1, "arminho_gigante"),
        _srd(2, "lobo_cinzento"),
        _srd(3, "pantera_da_mata"),
        _srd(4, "urso_negro"),
        Andar(5, "caranguejo_rei", "campanha", "grupo-corvo-marinho", noite=1),
        _srd(6, "escorpiao_gigante"),
        Andar(7, "ladrao_minutos", "missao", "contrato-feira-horas-vagas"),
        Andar(8, "lebre_borrao", "missao", "contrato-horto-borrado"),
        Andar(9, "vasco_ferrolho", "missao", "travessia-livro-de-contas"),
        Andar(10, "juiz_mor", "campanha", "grupo-resgate-da-re", noite=2, invocador=True),
        Andar(11, "carcereiro_ferro", "campanha", "grupo-resgate-da-re", noite=1),
        _srd(12, "elefante"),
        Andar(13, "sentinela_pedra_relento", "missao", "missao-urna-da-companhia"),
        Andar(14, "duplo_barao", "campanha", "grupo-leilao-ponteiro", noite=2, invocador=True),
        Andar(15, "automato_lances", "campanha", "grupo-leilao-ponteiro", noite=1),
        _srd(16, "triceratops"),
        Andar(17, "ulisses_brasao", "missao", "travessia-fruto-que-nao-apodrece"),
        Andar(18, "senhora_sono_fundo", "campanha", "grupo-caravana-sono-lento", noite=2, invocador=True),
        Andar(19, "mercador_desbotado", "campanha", "grupo-cacada-cervo", noite=2, invocador=True),
        Andar(20, "guardiao_primeiro_sono", "campanha", "grupo-caravana-sono-lento", noite=1),
    ),
    marcos=(
        Marco(5, 25),
        Marco(10, 50, "Título «Vigia do 10º Andar»"),
        Marco(15, 75),
        Marco(20, 100, "Troféu de andar para a casa"),
    ),
)

# Cartão 336: a mesma escada e os mesmos marcos do piloto, sem topo. Subida nova começa aqui; a do piloto-1 segue nele.
INFINITA_1 = Catalogo(versao="infinita-1", andares=PILOTO_1.andares, marcos=PILOTO_1.marcos, infinita=Escalada())

VERSAO_ATUAL = INFINITA_1.versao
_CATALOGOS: dict[str, Catalogo] = {c.versao: c for c in (PILOTO_1, INFINITA_1)}
# Uma linha por versão publicada, gravada uma vez e nunca mais mudada (R14). Mudou a escada? Versão nova.
PUBLICADAS: dict[str, str] = {
    "piloto-1": "766d89973b4ba692",
    "infinita-1": "2b2a8e774cb4f709",
}


class CatalogoInvalido(ValueError):
    pass


def versoes() -> tuple[str, ...]:
    return tuple(_CATALOGOS)


def catalogo(versao: str | None = None) -> Catalogo:
    """O catálogo da versão pedida (a de uma subida ativa) ou o atual. Versão desconhecida é erro, nunca o atual."""
    chave = VERSAO_ATUAL if versao is None else str(versao)
    if chave not in _CATALOGOS:
        raise KeyError(f"versão do catálogo da Torre desconhecida: {chave!r}")
    return _CATALOGOS[chave]


def _origem(andar: Andar) -> tuple[tuple | None, tuple, bool | None] | None:
    """(final_enemy, final_enemy_stats, invocador) do roteiro de onde o andar diz que o chefe vem; None se não há."""
    if andar.fonte == "cacada":
        from app import cacada

        c = cacada.criaturas().get(andar.roteiro)
        if c is None:
            return None
        return (cacada.inimigo_id(andar.roteiro), c["nome"], c["vida"], c["ca"]), cacada.ficha_de_luta(c), None
    if andar.fonte == "missao":
        from app.missions import mission_by_id

        script = mission_by_id(andar.roteiro)
        return (script.final_enemy, script.final_enemy_stats or (), None) if script else None
    if andar.fonte == "campanha":
        from app.grupo_historias import HISTORIAS

        h = HISTORIAS.get(andar.roteiro)
        if h is None or not 1 <= andar.noite <= len(h.atos):
            return None
        ato = h.atos[andar.noite - 1]
        return ato.script.final_enemy, ato.script.final_enemy_stats or (), bool(ato.final_invocador)
    return None


def _problemas_do_chefe(andar: Andar) -> list[str]:
    from app.bestiario import criatura_do_inimigo
    from app.story import ficha_do_chefe

    rotulo = f"andar {andar.numero} ({andar.chefe})"
    if andar.fonte not in FONTES:
        return [f"{rotulo}: fonte desconhecida {andar.fonte!r}"]
    problemas = []
    criatura = criatura_do_inimigo({"id": andar.chefe})
    if criatura is None:
        problemas.append(f"{rotulo}: chefe não existe no bestiário")
    origem = _origem(andar)
    if origem is None:
        return problemas + [f"{rotulo}: roteiro {andar.roteiro!r} não existe na fonte {andar.fonte}"]
    final, stats, invocador = origem
    if not final or final[0] != andar.chefe:
        problemas.append(f"{rotulo}: o chefe final de {andar.roteiro!r} é {final[0] if final else None!r}")
    try:
        ficha_do_chefe(stats)
    except (TypeError, ValueError) as erro:
        problemas.append(f"{rotulo}: a ficha do chefe não resolve ({erro})")
    if invocador is not None and invocador != andar.invocador:
        problemas.append(f"{rotulo}: invocador no catálogo = {andar.invocador}, no roteiro = {invocador}")
    if invocador is None and andar.invocador:
        problemas.append(f"{rotulo}: só chefe de campanha é invocador")
    if criatura is not None and (criatura.vida <= 0 or criatura.ca <= 0):
        problemas.append(f"{rotulo}: ficha sem vida ou CA")
    return problemas


def _problemas_da_ordem(cat: Catalogo) -> list[str]:
    from app.bestiario import criatura_do_inimigo

    problemas = []
    if not cat.andares:
        return ["catálogo sem andares"]
    numeros = [a.numero for a in cat.andares]
    if numeros != list(range(1, len(numeros) + 1)):
        problemas.append(f"andares fora de ordem ou com buraco: {numeros}")
    vistos: dict[str, int] = {}
    for a in cat.andares:
        criatura = criatura_do_inimigo({"id": a.chefe})
        chave = criatura.id if criatura else a.chefe  # dois ids do mesmo bicho contam como um
        if chave in vistos:
            problemas.append(f"chefe repetido: {a.chefe} nos andares {vistos[chave]} e {a.numero}")
        vistos.setdefault(chave, a.numero)
    vidas = [(a.numero, c.vida) for a in cat.andares if (c := criatura_do_inimigo({"id": a.chefe}))]
    for (n1, v1), (n2, v2) in zip(vidas, vidas[1:]):
        if v2 < v1:
            problemas.append(f"a vida cai do andar {n1} ({v1}) para o {n2} ({v2}): a escada só sobe")
    return problemas


def _problemas_dos_marcos(cat: Catalogo) -> list[str]:
    problemas = []
    andares = [m.andar for m in cat.marcos]
    esperados = list(range(INTERVALO_MARCO, cat.topo + 1, INTERVALO_MARCO))
    if andares != esperados:
        problemas.append(f"marcos {andares}: o esperado é um a cada {INTERVALO_MARCO} andares, {esperados}")
    runas = [m.runas for m in cat.marcos]
    if any(r <= 0 for r in runas) or any(b <= a for a, b in zip(runas, runas[1:])):
        problemas.append(f"Runas dos marcos têm de ser positivas e crescer a cada marco: {runas}")
    for m in cat.marcos:
        andar = cat.andar(m.andar)
        if andar is None:
            problemas.append(f"marco no andar {m.andar}, que não existe")
        elif andar.fonte != "campanha" and not andar.invocador:
            problemas.append(f"marco no andar {m.andar}: o guardião de marco é chefe de campanha ou invocador")
    return problemas


def validar(cat: Catalogo) -> list[str]:
    """Tudo o que está errado no catálogo (vazio = íntegro), conferido contra os dados reais do jogo."""
    problemas = []
    publicada = PUBLICADAS.get(cat.versao)
    if not cat.versao:
        problemas.append("catálogo sem versão")
    elif publicada is None:
        problemas.append(f"versão {cat.versao!r} não está em PUBLICADAS")
    elif publicada != cat.impressao():
        problemas.append(f"a versão {cat.versao!r} mudou depois de publicada (impressão {cat.impressao()}, "
                         f"publicada {publicada}): publique uma versão nova")
    problemas += _problemas_da_ordem(cat)
    for andar in cat.andares:
        problemas += _problemas_do_chefe(andar)
    return problemas + _problemas_dos_marcos(cat)


def exigir_valido(versao: str | None = None) -> Catalogo:
    cat = catalogo(versao)
    problemas = validar(cat)
    if problemas:
        raise CatalogoInvalido("; ".join(problemas))
    return cat


def ficha_do_andar(numero: int, versao: str | None = None) -> dict | None:
    """A ficha do guardião do andar, do bestiário (PV, CA, ataque, dano, resistências e afinidades), mais o andar."""
    from app.bestiario import criatura_do_inimigo

    cat = catalogo(versao)
    andar = cat.andar(numero)
    criatura = criatura_do_inimigo({"id": andar.chefe}) if andar else None
    if andar is None or criatura is None:
        return None
    marco = cat.marco(numero)
    return {**criatura.ficha(), "andar": numero, "versao": cat.versao, "invocador": andar.invocador,
            "marco": asdict(marco) if marco else None}


def resumo(versao: str | None = None) -> dict:
    """A versão exposta: o que uma subida grava ao começar e o que o painel pode mostrar."""
    cat = catalogo(versao)
    return {"versao": cat.versao, "impressao": cat.impressao(), "atual": cat.versao == VERSAO_ATUAL,
            "andares": cat.topo, "infinita": cat.infinita is not None, "intervaloMarco": INTERVALO_MARCO, "marcos": [asdict(m) for m in cat.marcos]}
