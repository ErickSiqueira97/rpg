"""SRD 5.2.1, Etapa 4, Lote M4: o que as magias de círculo 3 (app/tecnicas_m4.py) pedem ao motor.

Quem chama o quê:
- ``bloqueio`` (antes de pagar o PE): Corpo de Névoa não deixa usar outra técnica; Sopro de Volta só no grupo;
  Servo de Osso só em combate e com um inimigo já derrubado.
- ``utilidade`` (de magias_srd.utilidade): os estados novos do herói, os aliados (Servo de Osso, Matilha Chamada),
  a Marca Armada, o Desfazer o Nó e o Sol de Bolso.
- ``aplicar`` (de magias_srd.aplicar_auxilio): Sopro de Volta, Desfazer o Nó, Forro Isolante e os estados que vão
  para a frente toda (Parede de Vento, Fio de Esperança, Círculo de Cinza), na campanha em grupo.
- ``falhou_na_area`` e ``depois_da_area`` (técnica de área): a zona que pede salvaguarda a cada rodada, a Espiral
  que guarda a vida de quem ficou fascinado e a Parede de Vento.
- ``salva_com_desvantagem``: o Vagaroso (Areia no Relógio) salva Agilidade com desvantagem.
- ``passar_rodada`` (começo da rodada, de magias_srd.passar_rodada): a zona que prende, a Marca Armada que dispara,
  os estados que perdem uma rodada e o que dura até o fim da luta.
- ``golpe_impedido`` (vez dos inimigos): quem está Fascinado não age; o Passo Piscante some com você. ``piscou``
  também segura a ação especial (acao_especial.separar).
- ``defesa``, ``lados_do_teste``, ``ca_extra``, ``resistencias``, ``cura_maxima``, ``dano_praga``, ``sem_ataque``,
  ``passo_livre`` e ``condicao_barrada`` (defesa, testes, CA, resistências, cura, acerto e troca de zona);
  ``cura_rolada`` na poção (world.py), no item com uso (itens_uso.py) e nos dois fôlegos (acao_fontes.py).
- ``engolir`` (de acao_especial.usar): a reação Palavra Engolida.
- ``desfazer`` (app/engine/concentracao.py): o Pulso Acelerado cobra a ação quando acaba. ``pede_concentracao``: o
  Forro Isolante na campanha em grupo não pede.

Estado de cada herói (fica em VITAIS, app/grupo_comum.py): ``pulso``, ``piscante``, ``paredeVento``, ``forro``,
``esperanca``, ``circulo``, ``nevoa`` e ``maldicaoSolta``. No mundo: ``zonaCondicao`` e ``marcaArmada``.
"""

from __future__ import annotations

from collections.abc import Callable

from app.frases import plural
from app.engine import condicoes as cond
from app.engine.combat import DANO_NOMES
from app.engine.math import ATTR_NAMES
from app.engine.rng import anotar, roll_d20, roll_die, roller


def _m3():
    from app.engine import magias_m3

    return magias_m3


def _contar(world: dict, chave: str, lados: int) -> int:
    from app.engine.magias_srd import _dado_contado

    return _dado_contado(world, chave, lados, "m4")


def _fonte(world: dict) -> str:
    return str(world.get("heroiChave") or "heroi")


def _inimigos_de_pe(world: dict) -> list[dict]:
    return _m3()._inimigos_de_pe(world)


def _escolhido(texto: str, opcoes: list[str], padrao: str) -> str:
    """O tipo que o herói disse na ação (pelo nome em português, sem acento), ou o padrão."""
    dito = _m3()._palavras(texto)
    rotulos = {**DANO_NOMES, "morto_vivo": "morto-vivo"}
    for opcao in opcoes:
        palavras = _m3()._palavras(rotulos.get(opcao, opcao).replace("-", " ")).strip()
        if palavras and f" {palavras} " in dito:
            return opcao
    return padrao


def _rotulo_tipo(tipo: str) -> str:
    return {"morto_vivo": "morto-vivo"}.get(tipo, DANO_NOMES.get(tipo, tipo))


def _no_grupo(world: dict, aux: dict, texto: str) -> None:
    world["auxilios"] = [*(world.get("auxilios") or []), {**aux, "de": str(world.get("heroiChave")),
                                                           "texto": str(texto or "")[:200]}]


# ------------------------------------------------------------------------------- antes de pagar o PE

def _derrubados(world: dict) -> list[dict]:
    """Inimigos já derrubados nesta missão que ainda podem se erguer como Servo de Osso."""
    return [i for i in world.get("inimigos") or [] if isinstance(i, dict) and int(i.get("vida") or 0) <= 0
            and not i.get("recuou") and not i.get("ossoErguido") and not i.get("sombraErguida")]


def bloqueio(world: dict, t, _texto: str) -> str:
    """Corpo de Névoa, Sopro de Volta no solo e Servo de Osso sem inimigo derrubado. Ou ""."""
    efeito = t.efeito
    tecnica = t.tecnica or {}
    nome = tecnica.get("nome") or "Esta técnica"
    nevoa = world.get("nevoa")
    if isinstance(nevoa, dict) and tecnica.get("id") != "magia_corpo_nevoa":
        return f"Em {nevoa.get('fonte') or 'Corpo de Névoa'} você não usa técnicas. Nenhum PE gasto."
    if efeito.get("auxilio") == "revive" and not world.get("heroiChave"):
        return f"{nome} só vale na campanha em grupo: traz de volta um aliado que caiu neste combate."
    if efeito.get("servo"):
        if not _inimigos_de_pe(world):
            return f"{nome} só sai em combate. Nenhum PE gasto."
        if not _derrubados(world):
            return f"{nome} pede um inimigo já derrubado nesta missão. Nenhum PE gasto."
    return ""


# ------------------------------------------------------------------------------- utilidade

def utilidade(world: dict, efeito: dict, nome: str, atributo: str, rng, texto: str, *, mod: int = 0,
              cd: int = 12) -> list[str] | None:
    """O efeito das utilidades do Lote M4, ou None quando a técnica não tem nenhuma das chaves dele."""
    estado = next((chave for chave in _ESTADOS if efeito.get(chave)), "")
    if not estado:
        return None
    return _ESTADOS[estado](world, efeito[estado], nome, atributo=atributo, mod=mod, cd=cd, texto=texto)


def _por_rodadas(chave: str, texto: str, frente: bool = False):
    """Estado simples por rodadas. ``frente``: na campanha em grupo vale também para a frente toda."""
    def aplicar(world: dict, dados: dict, nome: str, texto_acao: str = "", **_kw) -> list[str]:
        estado = {**dados, "rodadas": int(dados.get("rodadas") or 10), "fonte": nome}
        world[chave] = estado
        linhas = [f"{nome}: {texto} por {plural(estado['rodadas'], 'rodada', 'rodadas')}."]
        if frente and world.get("heroiChave"):
            _no_grupo(world, {"tipo": "estado_m4", "chave": chave, "dados": estado, "fonte": nome}, texto_acao)
            linhas.append(f"{nome} vale também para quem está na mesma frente.")
        return linhas
    return aplicar


def _com_texto(funcao):
    def aplicar(world: dict, dados: dict, nome: str, texto: str = "", **kw) -> list[str]:
        return funcao(world, dados, nome, texto_acao=texto, **kw)
    return aplicar


def _aliado(world: dict, dados: dict, nome: str, *, mod: int, cd: int, **extra) -> dict:
    return {"nome": nome, "ataque": max(2, cd - 8), "dado": int(dados.get("dado") or 8), "danoMod": max(0, mod),
            "tipoDano": str(dados.get("tipo") or "cortante"), "tecnica": str(dados.get("tecnica") or ""), **extra}


def _servo(world: dict, dados: dict, nome: str, mod: int = 0, cd: int = 12, **_kw) -> list[str]:
    caido = next(iter(_derrubados(world)), None)
    if caido is None:
        return [f"{nome}: não há inimigo derrubado para se erguer."]
    caido["ossoErguido"] = True
    quem = str(caido.get("nome") or "o inimigo")
    servo = _aliado(world, dados, f"{nome} ({quem})", mod=mod, cd=cd, ateOFim=True)
    world["aliados"] = [*(world.get("aliados") or []), servo]
    return [f"{nome}: os ossos de {quem} se erguem e lutam ao seu lado até o fim do combate (1d{servo['dado']} + "
            f"{servo['danoMod']} de {DANO_NOMES.get(servo['tipoDano'], servo['tipoDano'])} por rodada)."]


def _matilha(world: dict, dados: dict, nome: str, mod: int = 0, cd: int = 12, **_kw) -> list[str]:
    rodadas, alvos = int(dados.get("rodadas") or 10), int(dados.get("alvos") or 2)
    tecnica = str(dados.get("tecnica") or "")
    outros = [a for a in world.get("aliados") or [] if not _m3().do_dono(world, a, tecnica)]
    matilha = {**_aliado(world, dados, nome, mod=mod, cd=cd, rodadas=rodadas, alvos=alvos), "dono": _fonte(world)}
    world["aliados"] = [*outros, matilha]
    return [f"{nome}: por {plural(rodadas, 'rodada', 'rodadas')} a matilha ataca até {alvos} inimigos a cada rodada (1d{matilha['dado']} + "
            f"{matilha['danoMod']} de {DANO_NOMES.get(matilha['tipoDano'], matilha['tipoDano'])} em cada um)."]


def _marca_armada(world: dict, dados: dict, nome: str, cd: int = 12, texto: str = "", **_kw) -> list[str]:
    tipo = _escolhido(texto, list(dados.get("tipos") or ["trovao"]), "trovao")
    qtd, lados = (int(v) for v in dados.get("dados") or (5, 8))
    trocou = isinstance(world.get("marcaArmada"), dict)
    world["marcaArmada"] = {"local": str(world.get("local") or ""), "tipo": tipo, "cd": int(cd), "dados": [qtd, lados],
                            "alvos": int(dados.get("alvos") or 3), "salvar": str(dados.get("salvar") or "agilidade"),
                            "fonte": nome}
    antes = " A marca anterior se apaga." if trocou else ""
    return [f"{nome}: a marca fica aqui; no primeiro combate neste lugar, até {world['marcaArmada']['alvos']} inimigos "
            f"levam {qtd}d{lados} de {_rotulo_tipo(tipo)}.{antes}"]


def _forro(world: dict, dados: dict, nome: str, texto: str = "", **_kw) -> list[str]:
    tipo = _escolhido(texto, list(dados.get("tipos") or ["fogo"]), "fogo")
    if world.get("heroiChave"):
        _no_grupo(world, {"tipo": "forro", "forro": tipo, "fonte": nome}, texto)
        return [f"{nome} (resistência a {_rotulo_tipo(tipo)}) vai para o aliado que você citou (sem nome, fica com você)."]
    world["forro"] = {"tipo": tipo, "fonte": nome, "combate": bool(_inimigos_de_pe(world))}
    return [f"{nome}: você resiste a {_rotulo_tipo(tipo)} até o fim do combate."]


def _circulo(world: dict, dados: dict, nome: str, texto: str = "", **_kw) -> list[str]:
    tipo = _escolhido(texto, list(dados.get("tipos") or ["morto_vivo"]), "morto_vivo")
    world["circulo"] = {"tipo": tipo, "fonte": nome, "combate": bool(_inimigos_de_pe(world))}
    linhas = [f"{nome}: até o fim do combate, quem é {_rotulo_tipo(tipo)} ataca você com desvantagem e não deixa "
              "ninguém Enfeitiçado nem Amedrontado."]
    if world.get("heroiChave"):
        _no_grupo(world, {"tipo": "estado_m4", "chave": "circulo", "dados": world["circulo"], "fonte": nome}, texto)
        linhas.append(f"{nome} vale também para quem está na mesma frente.")
    return linhas


def _desfazer_no(heroi: dict) -> str:
    tiradas = [c for c in dict.fromkeys([*cond.magicas(heroi), *(["amaldicoado"] if cond.tem(heroi, "amaldicoado") else [])])]
    for cid in tiradas:
        cond.remover(heroi, cid)
    from app.engine.effects import item_maldito
    from app.engine.equipment import SLOT_NAMES, equipped_item

    soltos = [slot for slot in SLOT_NAMES if item_maldito(equipped_item(heroi, slot))]
    if soltos:
        heroi["maldicaoSolta"] = sorted({*(heroi.get("maldicaoSolta") or []), *soltos})
    partes = []
    if tiradas:
        partes.append("deixa de estar " + " e ".join(cond.nome(c).lower() for c in tiradas))
    if soltos:
        partes.append("o item maldito se solta e pode ser tirado")
    return " e ".join(partes) if partes else "não tinha nó para desfazer"


def _desfazer(world: dict, _dados, nome: str, texto: str = "", **_kw) -> list[str]:
    if world.get("heroiChave"):
        _no_grupo(world, {"tipo": "desfazer", "fonte": nome}, texto)
        return [f"{nome} vai para o aliado que você citou (sem nome, fica com você)."]
    return [f"{nome}: você {_desfazer_no(world)}."]


def _sol(world: dict, _dados, nome: str, **_kw) -> list[str]:
    from app.engine import concentracao

    dados = concentracao.atual(world)
    if dados and dados.get("tecnica") == "magia_breu":
        return [f"{nome}: a luz forte desfaz o Breu.", *concentracao.encerrar(world, f"a luz de {nome} desfaz o breu")]
    return []


_ESTADOS: dict[str, Callable[..., list[str]]] = {
    "pulso": _por_rodadas("pulso", "+2 na defesa e vantagem nas resistências de Agilidade"),
    "piscante": _por_rodadas("piscante", "depois da sua ação, metade de chance de sumir até a próxima"),
    "esperanca": _com_texto(_por_rodadas("esperanca", "vantagem nas resistências de Essência e cura no máximo",
                                         frente=True)),
    "nevoa": _por_rodadas("nevoa", "resiste a golpes e troca de zona sem ataque de oportunidade, mas não ataca nem "
                                   "usa técnicas"),
    "servo": _servo,
    "matilha": _matilha,
    "marcaArmada": _marca_armada,
    "forro": _forro,
    "circulo": _circulo,
    "desfazerNo": _desfazer,
    "solDeBolso": _sol,
}


# ------------------------------------------------------------------------------- auxílios no herói

def _revive(heroi: dict, _aux: dict) -> str:
    if heroi.get("morto"):
        return "já está morto: o sopro não traz de volta"
    if int(heroi.get("vida") or 0) > 0:
        return "não estava caído"
    return _m3()._helpers()._curar(heroi, 1)


def _forro_no_aliado(heroi: dict, aux: dict) -> str:
    tipo = str(aux.get("forro") or "fogo")
    heroi["forro"] = {"tipo": tipo, "fonte": str(aux.get("fonte") or "Forro Isolante")}
    return f"resiste a {_rotulo_tipo(tipo)} até o fim do combate"


def _estado_no_aliado(heroi: dict, aux: dict) -> str:
    chave = str(aux.get("chave") or "")
    if chave not in {"paredeVento", "esperanca", "circulo"}:
        return ""
    heroi[chave] = dict(aux.get("dados") or {})
    return f"fica sob {aux.get('fonte') or 'o efeito'}"


_AUXILIOS: dict[str, Callable[[dict, dict], str]] = {
    "revive": _revive,
    "desfazer": lambda heroi, _aux: _desfazer_no(heroi),
    "forro": _forro_no_aliado,
    "estado_m4": _estado_no_aliado,
}


def aplicar(heroi: dict, aux: dict) -> str:
    """Põe um auxílio do Lote M4 no herói. Devolve o que aconteceu, sem sujeito, ou "" para os outros auxílios."""
    feito = _AUXILIOS.get(str(aux.get("tipo") or ""))
    return feito(heroi, aux) if feito else ""


# ------------------------------------------------------------------------------- técnica de área

def falhou_na_area(world: dict, t, alvo: dict) -> list[str]:
    """Quem falhou a salvaguarda: as outras condições da zona (Fumaça de Panela) e a vida guardada de quem ficou
    Fascinado (a Espiral se quebra quando ele leva dano)."""
    efeito = t.efeito
    notas = []
    zona = efeito.get("zonaCondicao")
    if isinstance(zona, dict):
        for cid in zona.get("condicoes") or []:
            if cid != efeito.get("condicao") and cond.aplicar(alvo, str(cid), 1, fonte=_fonte(world), magica=True):
                notas.append(cond.nome(str(cid)).lower())
    if efeito.get("condicao") == "fascinado" and cond.tem(alvo, "fascinado"):
        alvo["fascinadoVida"] = int(alvo.get("vida") or 0)
    return notas


def depois_da_area(world: dict, t) -> list[str]:
    """Depois dos alvos: a zona que prende a cada rodada e o vento que fica."""
    efeito = t.efeito
    nome = str((t.tecnica or {}).get("nome") or "A zona")
    linhas = []
    zona = efeito.get("zonaCondicao")
    if isinstance(zona, dict):
        rodadas = int(zona.get("rodadas") or 10)
        world["zonaCondicao"] = {"condicoes": list(zona.get("condicoes") or []), "salvar": str(efeito.get("salvar") or "vigor"),
                                 "alvos": int(efeito.get("alvos") or 3), "cd": t.dc, "rodadas": rodadas, "fonte": nome,
                                 "dono": _fonte(world)}
        linhas.append(f"{nome} fica: a cada rodada pede a resistência de novo ({plural(rodadas, 'rodada', 'rodadas')}, enquanto você se "
                      "concentra).")
    vento = efeito.get("paredeVento")
    if isinstance(vento, dict):
        linhas.extend(_por_rodadas("paredeVento", "ataques de longe contra você têm desvantagem", frente=True)(
            world, vento, nome, texto_acao=""))
    return linhas


def salva_com_desvantagem(alvo: dict, atributo: str) -> bool:
    """Vagaroso (Areia no Relógio): desvantagem nas salvaguardas de Agilidade."""
    return any(atributo in (cond.CONDICOES.get(c, {}).get("salvaDesv") or ()) for c in cond.ativas(alvo))


# ------------------------------------------------------------------------------- começo da rodada

def _zona_condicao(world: dict) -> list[str]:
    """Fumaça de Panela e Nevasca Curta: quem está na zona faz a salvaguarda de novo no começo da rodada."""
    from app.engine.combat import enemy_save_bonus

    zona = world.get("zonaCondicao")
    if not isinstance(zona, dict):
        return []
    alvos = _inimigos_de_pe(world)[: int(zona.get("alvos") or 3)]
    nome = str(zona.get("fonte") or "A zona")
    if not alvos:
        world.pop("zonaCondicao", None)
        return [f"{nome} se desfaz: a luta acabou."]
    salvar, cd = str(zona.get("salvar") or "vigor"), int(zona.get("cd") or 12)
    linhas = []
    for alvo in alvos:
        dados = [_contar(world, "zonaCondicao", 20) for _ in range(2 if salva_com_desvantagem(alvo, salvar) else 1)]
        total = min(dados) + enemy_save_bonus(alvo, salvar)
        quem = str(alvo.get("nome") or "o inimigo")
        if total >= cd:
            linhas.append(f"{nome}: {quem} resiste ({ATTR_NAMES.get(salvar, salvar)} {total} contra CD {cd}).")
            continue
        postas = [c for c in zona.get("condicoes") or [] if cond.aplicar(alvo, str(c), 1, fonte=_fonte(world), magica=True)]
        fica = " e ".join(cond.nome(str(c)).lower() for c in postas) or "preso na zona"
        linhas.append(f"{nome}: {quem} falha ({ATTR_NAMES.get(salvar, salvar)} {total} contra CD {cd}) e fica {fica} "
                      "nesta rodada.")
    return linhas


def _marca_dispara(world: dict) -> list[str]:
    """Marca Armada: o primeiro combate no lugar da marca a faz explodir."""
    from app.engine.combat import apply_resistance, enemy_save_bonus

    marca = world.get("marcaArmada")
    alvos = _inimigos_de_pe(world)
    if not isinstance(marca, dict) or not alvos or str(marca.get("local") or "") != str(world.get("local") or ""):
        return []
    world.pop("marcaArmada")
    nome, tipo = str(marca.get("fonte") or "Marca Armada"), str(marca.get("tipo") or "trovao")
    salvar, cd = str(marca.get("salvar") or "agilidade"), int(marca.get("cd") or 12)
    qtd, lados = (int(v) for v in marca.get("dados") or (5, 8))
    linhas = [f"💥 {nome} dispara: {qtd}d{lados} de {_rotulo_tipo(tipo)}, {ATTR_NAMES.get(salvar, salvar)} para metade."]
    for alvo in alvos[: int(marca.get("alvos") or 3)]:
        bruto = max(1, sum(_contar(world, "marca", lados) for _ in range(qtd)))
        dados = [_contar(world, "marcaSalva", 20) for _ in range(2 if salva_com_desvantagem(alvo, salvar) else 1)]
        salvou = min(dados) + enemy_save_bonus(alvo, salvar) >= cd
        dano = apply_resistance(bruto // 2 if salvou else bruto, tipo, alvo)
        alvo["vida"] = max(0, int(alvo.get("vida") or 0) - dano)
        linhas.append(f"  {alvo.get('nome') or 'o inimigo'}: {'metade' if salvou else 'cheio'} · {dano} "
                      f"{DANO_NOMES.get(tipo, tipo)}.")
    return linhas


_FIM = {
    "pulso": "acaba: o corpo cobra o ritmo e você perde a próxima ação",
    "piscante": "acaba: você para de piscar",
    "paredeVento": "cai: o vento passa",
    "esperanca": "se apaga",
    "nevoa": "acaba: o corpo volta a ser sólido",
    "zonaCondicao": "se desfaz",
}
_ATE_O_FIM_DA_LUTA = ("forro", "circulo")


def _cobra_o_pulso(world: dict) -> None:
    cond.aplicar(world, "sem_acao")


def _contar_rodadas(world: dict) -> list[str]:
    linhas = []
    for chave, fim in _FIM.items():
        estado = world.get(chave)
        if not isinstance(estado, dict):
            continue
        restam = int(estado.get("rodadas") or 0) - 1
        if restam > 0:
            world[chave] = {**estado, "rodadas": restam}
            continue
        world.pop(chave, None)
        if chave == "pulso":
            _cobra_o_pulso(world)
        linhas.append(f"{estado.get('fonte') or 'O efeito'} {fim}.")
    return linhas


def _fim_da_luta(world: dict) -> list[str]:
    """Forro Isolante, Círculo de Cinza e o Servo de Osso valem até o fim do combate (usados fora de luta, esperam a
    próxima)."""
    em_luta = bool(_inimigos_de_pe(world))
    linhas = []
    for chave in _ATE_O_FIM_DA_LUTA:
        estado = world.get(chave)
        if isinstance(estado, dict) and em_luta:
            world[chave] = {**estado, "combate": True}
        elif isinstance(estado, dict) and estado.get("combate"):
            world.pop(chave)
            linhas.append(f"{estado.get('fonte') or 'O efeito'} se desfaz: a luta acabou.")
    servos = [a for a in world.get("aliados") or [] if a.get("ateOFim")]
    if servos and not em_luta:
        world["aliados"] = [a for a in world.get("aliados") or [] if not a.get("ateOFim")]
        linhas.extend(f"{a.get('nome') or 'O servo'} volta a ser só ossos: a luta acabou." for a in servos)
    return linhas


def passar_rodada(world: dict) -> list[str]:
    """Começo da rodada: a Marca Armada dispara, a zona prende de novo, os estados perdem uma rodada e o que dura até
    o fim da luta acaba com ela."""
    return [*_marca_dispara(world), *_zona_condicao(world), *_contar_rodadas(world), *_fim_da_luta(world)]


# ------------------------------------------------------------------------------- vez dos inimigos

def piscou(world: dict, seed: str) -> bool:
    """Passo Piscante: metade de chance de você sumir. ``seed`` é a da vez dos inimigos, então a resposta é a mesma
    para todos eles na rodada."""
    return isinstance(world.get("piscante"), dict) and roll_die(roller(f"{seed}|piscar"), 2) == 1


def golpe_impedido(world: dict, inimigo: dict, seed: str) -> str:
    """Quem está Fascinado não age (até levar dano), e o Passo Piscante leva você para longe nesta rodada. Devolve a
    linha, ou "" quando o golpe segue."""
    nome = str(inimigo.get("nome") or "Opositor")
    if cond.tem(inimigo, "fascinado"):
        if int(inimigo.get("vida") or 0) < int(inimigo.get("fascinadoVida") or 0):
            cond.remover(inimigo, "fascinado")
            inimigo.pop("fascinadoVida", None)
        else:
            return f"😵 {nome} está fascinado pela espiral e não age."
    if piscou(world, seed):
        return f"✨ {nome} ataca o vazio: {world['piscante'].get('fonte') or 'o Passo Piscante'} levou você para outro lugar."
    return ""


def defesa(world: dict, atacante: dict | None) -> list[str]:
    """Desvantagem para quem ataca o herói: Parede de Vento (de longe) e Círculo de Cinza (o tipo escolhido)."""
    from app.engine.itens_golpe import tipo_criatura

    notas = []
    if isinstance(world.get("paredeVento"), dict) and str(world.get("zona") or "corpo") != "corpo":
        notas.append("parede de vento")
    circulo = world.get("circulo")
    if isinstance(circulo, dict) and atacante is not None and tipo_criatura(atacante) == circulo.get("tipo"):
        notas.append("círculo de cinza")
    return notas


def condicao_barrada(world: dict, inimigo: dict, cid: str) -> bool:
    """Círculo de Cinza: o tipo escolhido não deixa ninguém Enfeitiçado nem Amedrontado."""
    from app.engine.itens_golpe import tipo_criatura

    circulo = world.get("circulo")
    return (cid in {"enfeiticado", "amedrontado"} and isinstance(circulo, dict)
            and tipo_criatura(inimigo) == circulo.get("tipo"))


def engolir(character, world: dict, sheet: dict, inimigo: dict, especial: dict, seed: str) -> list[str] | None:
    """Palavra Engolida (reação): o inimigo que usa técnicas faz Vigor; falhou, a ação especial não sai. Devolve as
    linhas quando a reação disparou (a ação especial parou se a última diz "não sai"), ou None."""
    from app.catalog import VIAS
    from app.engine import antimagia, reacoes
    from app.engine.acao_comum import _sync_pe
    from app.engine.acao_vida import technique_dc
    from app.engine.combat import enemy_save_bonus
    from app.engine.math import modifier
    from app.engine.sheet import proficiency_bonus
    from app.engine.tipos import pe_atual

    achada = reacoes.disponivel(world, sheet, "inimigo_especial", tipo="engolir", atacante=inimigo)
    if not achada or int(world.get("vida") or 0) <= 0:
        return None
    chave, reacao = achada
    _sync_pe(world, sheet, pe_atual(world) - reacoes.pagar(world, sheet, chave, reacao))
    via = next((item for item in VIAS if item["id"] == "rancor"), {})
    mod = modifier(character.attributes.get(str(via.get("atributo") or "essencia"), 10))
    cd, _corte = technique_dc(int(sheet.get("nivel") or 1), mod, proficiency_bonus(sheet))
    anotar(seed, nome=str(inimigo.get("nome") or "o inimigo"))
    _dados, usado, _modo = roll_d20(roller(seed), antimagia.resiste_tecnica(inimigo), False)
    bonus = enemy_save_bonus(inimigo, "vigor")
    total = usado + bonus
    quem = str(inimigo.get("nome") or "O inimigo")
    acao = str(especial.get("nome") or "a ação especial")
    conta = f"Vigor {usado} + {bonus} = {total} contra CD {cd}"
    if total >= cd:
        return [f"↺ Reação: {reacao['nome']} contra {quem} ({conta}): ele resiste e {acao} sai assim mesmo."]
    return [f"↺ Reação: {reacao['nome']} contra {quem} ({conta}): a palavra morre na boca e {acao} não sai."]


# ------------------------------------------------------------------------------- testes, CA, dano e resistências

def lados_do_teste(world: dict, b, *, kind: str, ability: str) -> None:
    """Pulso Acelerado (Agilidade) e Fio de Esperança (Essência): vantagem na salvaguarda."""
    if kind != "salvaguarda":
        return
    for chave, atributo in (("pulso", "agilidade"), ("esperanca", "essencia")):
        estado = world.get(chave)
        if isinstance(estado, dict) and ability == atributo:
            b.advantage = True
            b.notes.append(str(estado.get("fonte") or chave))


def ca_extra(world: dict) -> int:
    """Pulso Acelerado: +2, dentro do teto do bônus temporário da CA."""
    pulso = world.get("pulso")
    return int(pulso.get("ca") or 2) if isinstance(pulso, dict) else 0


def resistencias(world: dict) -> set[str]:
    """Forro Isolante (o tipo escolhido) e Corpo de Névoa (golpes)."""
    saida = set()
    forro = world.get("forro")
    if isinstance(forro, dict):
        saida.add(str(forro.get("tipo") or "fogo"))
    if isinstance(world.get("nevoa"), dict):
        saida |= {"contundente", "cortante", "perfurante"}
    return saida


def cura_maxima(world: dict) -> bool:
    """Fio de Esperança: as curas que o herói recebe saem no máximo."""
    return isinstance(world.get("esperanca"), dict)


def cura_rolada(world: dict, rolado: int, maximo: int) -> tuple[int, str]:
    """A cura de poção, item ou fôlego: o que saiu nos dados ou, com o Fio de Esperança, o máximo deles. Devolve
    (cura, nota para a linha)."""
    if not cura_maxima(world):
        return rolado, ""
    return maximo, f" ({world['esperanca'].get('fonte') or 'Fio de Esperança'}: no máximo)"


def dano_praga(world: dict, alvo: dict, rolar, critico: bool = False) -> tuple[int, list[str]]:
    """Praga Rogada: +1d8 necrótico em cada acerto seu no alvo amaldiçoado por você. Devolve (dano, notas)."""
    from app.engine.combat import apply_resistance

    if not cond.tem(alvo, "amaldicoado") or (alvo.get("condicaoFonte") or {}).get("amaldicoado") != _fonte(world):
        return 0, []
    dano = apply_resistance(sum(rolar(8) for _ in range(2 if critico else 1)), "necrotico", alvo)
    return dano, [f"praga +{dano} necrótico"] if dano else []


def sem_ataque(world: dict) -> str:
    """Corpo de Névoa: sem ataque com arma. Devolve o motivo, ou ""."""
    nevoa = world.get("nevoa")
    if not isinstance(nevoa, dict):
        return ""
    return f"Em {nevoa.get('fonte') or 'Corpo de Névoa'} você não ataca: o corpo é só névoa."


def passo_livre(world: dict) -> bool:
    """Corpo de Névoa: troca de zona sem ataque de oportunidade."""
    return isinstance(world.get("nevoa"), dict)


# ------------------------------------------------------------------------------- concentração

def pede_concentracao(world: dict, efeito: dict) -> bool:
    """O Forro Isolante na campanha em grupo vai para outro herói: quem lançou não se concentra nele, e a concentração
    que já tinha continua."""
    return not (efeito.get("forro") and world.get("heroiChave"))


def desfazer(world: dict, tipo: str, _dados: dict) -> bool:
    """O Pulso Acelerado que acaba antes da hora também cobra a próxima ação. False para os outros tipos."""
    if tipo != "estado:pulso":
        return False
    if world.pop("pulso", None) is not None:
        _cobra_o_pulso(world)
    return True
