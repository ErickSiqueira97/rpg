"""SRD 5.2.1, Etapa 4, Lote M3: o que as magias de círculo 2 (app/tecnicas_m3.py) pedem ao motor.

Quem chama o quê:
- ``utilidade`` (de magias_srd.utilidade): os estados novos do herói e a forma da magia contra um inimigo citado
  (``contraInimigo``: Pé no Ar, Tamanho Trocado e Ânimo Sereno).
- ``aplicar`` (de magias_srd.aplicar_auxilio): os auxílios novos (Caldo de Ânimo, Roda de Cura, Chá de Alívio,
  Ânimo Sereno) e o Laço de Guarda e o Passo sem Rastro no aliado, na campanha em grupo.
- ``bloqueio`` e ``bloqueio_do_alvo`` (antes de pagar o PE): só fora de combate e só contra certos tipos.
- ``ajustar`` (de magias_srd.ajustar_tecnica): a condição escolhida pelo herói (Véu nos Olhos).
- ``ao_lancar``: usar outra técnica desfaz o Sumir de Vista.
- ``raios_extras`` e ``no_acerto_tecnica`` (técnica de ataque): Riscos de Brasa, Chapa em Brasa e a Corrosão.
- ``salvaguarda_da_area``, ``falhou_na_area`` e ``depois_da_area`` (técnica de área).
- ``passar_rodada`` (começo da rodada, de magias_srd.passar_rodada): a zona que fere, o fim dos estados, o Passo sem
  Rastro que acaba ao sair do lugar e o que acaba com a luta.
- ``defesa``, ``copia_absorve``, ``dano_menos`` e ``laco_divide`` (vez dos inimigos).
- ``lados_do_teste``, ``ca_extra``, ``dano_arma`` e ``resistencias`` (testes, CA, golpe com arma e resistências).
- ``vivo`` e ``desfazer`` (app/engine/concentracao.py).

Estado de cada herói (fica em VITAIS, app/grupo_comum.py): ``turvo``, ``casca``, ``talento``, ``laco``,
``semRastro``, ``copias``, ``sumido``, ``tamanho``, ``noAr`` e ``resisteVeneno``. No mundo: ``zonaFere``,
``abrigoDobrado`` e ``lacoDano`` (o dano que o laço manda para quem o lançou, entregue pela rodada do grupo).
"""

from __future__ import annotations

import re
from collections.abc import Callable

from app.frases import plural
from app.engine import condicoes as cond
from app.engine.combat import DANO_NOMES
from app.engine.math import ATTR_NAMES
from app.engine.rng import anotar, roll_d20, roll_die, roller


def _helpers():
    from app.engine import magias_srd

    return magias_srd


def _fold(texto: str) -> str:
    return _helpers()._fold(texto)


def _fonte(world: dict) -> str:
    return str(world.get("heroiChave") or "heroi")


def do_dono(world: dict, aliado: dict, tecnica: object) -> bool:
    """O aliado chamado por esta técnica e por este herói (na mesa, cada herói tem os seus; sem dono: de antes)."""
    return aliado.get("tecnica") == tecnica and aliado.get("dono", _fonte(world)) == _fonte(world)


def _inimigos_de_pe(world: dict) -> list[dict]:
    from app.engine.acao_comum import _active_enemies

    return _active_enemies(world)


def _chave(inimigo: dict) -> str:
    from app.engine.acao_comum import _enemy_key

    return _enemy_key(inimigo)


def _palavras(texto: str) -> str:
    return " " + " ".join(re.findall(r"\w+", _fold(texto))) + " "


def _inimigo_citado(world: dict, texto: str) -> dict | None:
    """O inimigo de pé que a ação cita pelo nome inteiro ou pela primeira palavra do nome (3 letras ou mais)."""
    dito = _palavras(texto)
    for inimigo in _inimigos_de_pe(world):
        nome = _palavras(str(inimigo.get("nome") or "")).strip()
        primeiro = nome.split()[0] if nome else ""
        if nome and (f" {nome} " in dito or (len(primeiro) >= 3 and f" {primeiro} " in dito)):
            return inimigo
    return None


_PLURAL = {"humanoide": "humanoides", "constructo": "constructos", "gigante": "gigantes"}


def _tipos(lista) -> str:
    nomes = [_PLURAL.get(str(tipo), str(tipo)) for tipo in lista]
    return ", ".join(nomes[:-1]) + " e " + nomes[-1] if len(nomes) > 1 else "".join(nomes)


def _tipo_fora(alvo: dict | None, contra) -> str:
    """O tipo do alvo quando a magia não pega nele (só contra ``contra``); "" quando pega ou o tipo é desconhecido."""
    from app.engine.itens_golpe import tipo_criatura

    if not contra or alvo is None:
        return ""
    tipo = tipo_criatura(alvo)
    return tipo if tipo and tipo not in contra else ""


# ------------------------------------------------------------------------------- antes de pagar o PE

def bloqueio(world: dict, t, texto: str) -> str:
    """Só fora de combate (Roda de Cura, Abrigo Dobrado) e o inimigo citado que não é do tipo certo. Ou ""."""
    efeito = t.efeito
    nome = (t.tecnica or {}).get("nome") or "Esta técnica"
    if efeito.get("foraDeCombate") and _inimigos_de_pe(world):
        return f"{nome} só sai fora de combate. Nenhum PE gasto."
    contra = (efeito.get("contraInimigo") or {}).get("contra")
    alvo = _inimigo_citado(world, texto) if contra else None
    tipo = _tipo_fora(alvo, contra)
    if tipo and alvo is not None:
        return f"{nome} só pega em {_tipos(contra)}: {alvo.get('nome') or 'o inimigo'} não é. Nenhum PE gasto."
    return ""


def bloqueio_do_alvo(t) -> str:
    """Nó na Garganta e Chapa em Brasa: o alvo escolhido tem de ser de um dos tipos de ``contra``. Ou ""."""
    contra = t.efeito.get("contra")
    tipo = _tipo_fora(t.target, contra)
    if not tipo:
        return ""
    nome = (t.tecnica or {}).get("nome") or "Esta técnica"
    return f"{nome} só pega em {_tipos(contra)}: {t.target.get('nome') or 'o alvo'} não é. Nenhum PE gasto."


def ajustar(t, texto: str) -> None:
    """Véu nos Olhos: a condição que o herói disse (``condicaoEscolhida``) no lugar da principal."""
    escolhas = t.efeito.get("condicaoEscolhida") or {}
    dito = _palavras(texto)
    escolhida = next((cid for cid, palavras in escolhas.items() if any(f" {p} " in dito for p in palavras)), "")
    if escolhida:
        t.efeito = {**t.efeito, "condicao": escolhida}


def ao_lancar(world: dict, t) -> list[str]:
    """Sumir de Vista acaba quando o herói usa outra técnica."""
    if not isinstance(world.get("sumido"), dict) or (t.tecnica or {}).get("id") == "magia_sumir_vista":
        return []
    fonte = world.pop("sumido").get("fonte") or "Sumir de Vista"
    cond.remover(world, "invisivel")
    return [f"{fonte} acaba: você usou outra técnica e volta a ser visto."]


# ------------------------------------------------------------------------------- utilidade

def utilidade(world: dict, efeito: dict, nome: str, atributo: str, rng, texto: str, *, mod: int = 0,
              cd: int = 12) -> list[str] | None:
    """O efeito das utilidades do Lote M3, ou None quando a técnica não tem nenhuma das chaves dele."""
    contra = efeito.get("contraInimigo")
    alvo = _inimigo_citado(world, texto) if contra else None
    if contra and alvo is not None:
        return _contra_inimigo(world, contra, alvo, nome, rng, cd)
    estado = next((chave for chave in _ESTADOS if efeito.get(chave)), "")
    if not estado:
        return None
    return _ESTADOS[estado](world, efeito[estado], nome, atributo=atributo, mod=mod, cd=cd, texto=texto)


def _contra_inimigo(world: dict, contra: dict, alvo: dict, nome: str, rng, cd: int) -> list[str]:
    """A outra forma da magia, num inimigo citado: salvaguarda dele, e a condição em quem falha."""
    from app.engine import antimagia
    from app.engine.combat import enemy_save_bonus

    quem = str(alvo.get("nome") or "o inimigo")
    salvar = str(contra.get("salvar") or "vigor")
    bonus = enemy_save_bonus(alvo, salvar)
    _dados, usado, _modo = roll_d20(rng, antimagia.resiste_tecnica(alvo), False)
    total = usado + bonus
    conta = f"{ATTR_NAMES.get(salvar, salvar)} {usado} + {bonus} = {total} contra CD {cd}"
    world.pop("tregua", None)  # magia contra um inimigo: a Trégua acaba
    if total >= cd:
        return [f"{nome}: {quem} resiste ({conta})."]
    cid, rodadas = str(contra["condicao"]), int(contra.get("rodadas") or 10)
    cond.aplicar(alvo, cid, rodadas, cd=cd if contra.get("sair") else 0, salvar=str(contra.get("sair") or ""),
                 fonte=_fonte(world), magica=True)
    return [f"{nome}: {quem} falha ({conta}) e fica {cond.nome(cid).lower()} por até {plural(rodadas, 'rodada', 'rodadas')}."]


def _arma_lume(world: dict, dados: dict, nome: str, mod: int = 0, cd: int = 12, **_kw) -> list[str]:
    rodadas, dado = int(dados.get("rodadas") or 10), int(dados.get("dado") or 8)
    tipo = str(dados.get("tipo") or "energia")
    outros = [a for a in world.get("aliados") or [] if not do_dono(world, a, "fe_arma_lume")]
    world["aliados"] = [*outros, {"nome": nome, "rodadas": rodadas, "ataque": max(2, cd - 8), "dado": dado,
                                  "danoMod": max(0, mod), "tipoDano": tipo, "tecnica": "fe_arma_lume",
                                  "dono": _fonte(world)}]
    return [f"{nome}: por {plural(rodadas, 'rodada', 'rodadas')} ela ataca um inimigo a cada rodada (1d{dado} + {max(0, mod)} de "
            f"{DANO_NOMES.get(tipo, tipo)})."]


def _por_rodadas(chave: str, texto: str):
    """Estado simples por rodadas: só guarda e diz o que faz."""
    def aplicar(world: dict, dados: dict, nome: str, **_kw) -> list[str]:
        world[chave] = {**dados, "rodadas": int(dados.get("rodadas") or 10), "fonte": nome}
        return [f"{nome}: {texto} por {plural(world[chave]['rodadas'], 'rodada', 'rodadas')}."]
    return aplicar


def _casca(world: dict, dados: dict, nome: str, **_kw) -> list[str]:
    world["casca"] = {"ca": int(dados.get("ca") or 2), "fonte": nome}
    return [f"{nome}: +{world['casca']['ca']} na defesa até o fim do combate."]


def _talento(world: dict, dados: dict, nome: str, atributo: str = "", texto: str = "", **_kw) -> list[str]:
    dito = _palavras(texto)
    escolhido = next((chave for chave, rotulo in ATTR_NAMES.items() if f" {_fold(rotulo)} " in dito), "")
    escolhido = escolhido or (atributo if atributo in ATTR_NAMES else "forca")
    world["talento"] = {"atributo": escolhido, "rodadas": int(dados.get("rodadas") or 10), "fonte": nome}
    return [f"{nome}: vantagem nos testes de {ATTR_NAMES[escolhido]} por {plural(world['talento']['rodadas'], 'rodada', 'rodadas')}."]


def _laco(world: dict, dados: dict, nome: str, texto: str = "", **_kw) -> list[str]:
    bonus = int(dados.get("bonus") or 1)
    chave = world.get("heroiChave")
    if not chave:
        world["laco"] = {"bonus": bonus, "fonte": nome}
        return [f"{nome}: +{bonus} na defesa e nas resistências até o fim do combate."]
    world["auxilios"] = [*(world.get("auxilios") or []), {"tipo": "laco", "bonus": bonus, "fonte": nome,
                                                           "de": str(chave), "texto": str(texto or "")[:200]}]
    return [f"{nome} vai para o aliado que você citou (sem nome, fica com você)."]


def _gume(world: dict, dados: dict, nome: str, **_kw) -> list[str]:
    from app.engine.effects import aplicar_temporarios

    bonus = int(dados.get("bonus") or 1)
    return aplicar_temporarios(world, nome, [{"tipo": "bonus_ataque", "bonus": bonus}, {"tipo": "bonus_dano", "bonus": bonus}])


def _olhos(world: dict, _dados, nome: str, **_kw) -> list[str]:
    from app.engine.effects import aplicar_temporarios

    return aplicar_temporarios(world, nome, [{"tipo": "visao_escuro"}, {"tipo": "ve_invisivel"}])


def _sem_rastro(world: dict, dados: dict, nome: str, texto: str = "", **_kw) -> list[str]:
    bonus = int(dados.get("bonus") or 5)
    world["semRastro"] = {"bonus": bonus, "local": str(world.get("local") or ""), "fonte": nome}
    linhas = [f"{nome}: +{bonus} em Furtividade até você sair deste lugar."]
    chave = world.get("heroiChave")
    if chave:
        world["auxilios"] = [*(world.get("auxilios") or []), {"tipo": "sem_rastro", "bonus": bonus, "fonte": nome,
                                                               "de": str(chave), "texto": str(texto or "")[:200]}]
        linhas.append(f"{nome} vale também para quem está na mesma frente.")
    return linhas


def _sumir(world: dict, dados: dict, nome: str, **_kw) -> list[str]:
    rodadas = int(dados.get("rodadas") or 10)
    world["sumido"] = {"rodadas": rodadas, "fonte": nome}
    cond.aplicar(world, "invisivel", rodadas)
    return [f"{nome}: você fica invisível por até {plural(rodadas, 'rodada', 'rodadas')}; atacar ou usar outra técnica desfaz."]


def _abrigo(world: dict, _dados, nome: str, **_kw) -> list[str]:
    world["abrigoDobrado"] = {"fonte": nome}
    return [f"{nome}: o próximo descanso longo pode ser feito aqui, mesmo fora de um lugar seguro."]


_ESTADOS: dict[str, Callable[..., list[str]]] = {
    "armaLume": _arma_lume,
    "turvo": _por_rodadas("turvo", "quem ataca você tem desvantagem"),
    "casca": _casca,
    "talento": _talento,
    "laco": _laco,
    "gume": _gume,
    "semRastro": _sem_rastro,
    "copias": _por_rodadas("copias", "três cópias suas confundem quem ataca"),
    "sumir": _sumir,
    "tamanho": _por_rodadas("tamanho", "você cresce: +1d4 no dano com arma e vantagem em Força"),
    "noAr": _por_rodadas("noAr", "você flutua ou anda pelas paredes, e quem ataca você tem desvantagem"),
    "olhos": _olhos,
    "abrigo": _abrigo,
}


# ------------------------------------------------------------------------------- auxílios no herói

def _animo(heroi: dict, aux: dict) -> str:
    valor = int(aux.get("valor") or 5)
    heroi["vidaTemp"] = max(int(heroi.get("vidaTemp") or 0), valor)
    return f"fica com {heroi['vidaTemp']} PV temporários"


def _cura_roda(heroi: dict, aux: dict) -> str:
    return _helpers()._curar(heroi, int(aux.get("valor") or 1))


def _tirar(heroi: dict, condicoes: tuple[str, ...]) -> list[str]:
    tiradas = [c for c in condicoes if cond.tem(heroi, c)]
    for c in tiradas:
        cond.remover(heroi, c)
    return tiradas


def _alivio(heroi: dict, aux: dict) -> str:
    tiradas = _tirar(heroi, ("cego", "surdo", "paralisado", "envenenado"))
    if "envenenado" in tiradas:
        heroi["resisteVeneno"] = {"fonte": str(aux.get("fonte") or "Chá de Alívio")}
    if not tiradas:
        return "não tinha nada para tirar"
    resiste = " e resiste a veneno até o fim do combate" if "envenenado" in tiradas else ""
    return "deixa de estar " + " e ".join(cond.nome(c).lower() for c in tiradas) + resiste


def _sereno(heroi: dict, _aux: dict) -> str:
    tiradas = _tirar(heroi, ("amedrontado", "enfeiticado"))
    return "deixa de estar " + " e ".join(cond.nome(c).lower() for c in tiradas) if tiradas else "fica calmo"


def _laco_no_aliado(heroi: dict, aux: dict) -> str:
    bonus = int(aux.get("bonus") or 1)
    heroi["laco"] = {"bonus": bonus, "de": str(aux.get("de") or ""), "fonte": str(aux.get("fonte") or "Laço de Guarda")}
    return f"ganha +{bonus} na defesa e nas resistências até o fim do combate, e quem lançou leva metade do dano dele"


def _rastro_no_aliado(heroi: dict, aux: dict) -> str:
    bonus = int(aux.get("bonus") or 5)
    heroi["semRastro"] = {"bonus": bonus, "local": str(heroi.get("local") or ""), "fonte": str(aux.get("fonte") or "")}
    return f"ganha +{bonus} em Furtividade até sair deste lugar"


_AUXILIOS: dict[str, Callable[[dict, dict], str]] = {
    "animo": _animo,
    "cura_roda": _cura_roda,
    "alivio": _alivio,
    "sereno": _sereno,
    "laco": _laco_no_aliado,
    "sem_rastro": _rastro_no_aliado,
}


def aplicar(heroi: dict, aux: dict) -> str:
    """Põe um auxílio do Lote M3 no herói. Devolve o que aconteceu, sem sujeito, ou "" para os outros auxílios."""
    feito = _AUXILIOS.get(str(aux.get("tipo") or ""))
    return feito(heroi, aux) if feito else ""


# ------------------------------------------------------------------------------- técnica de ataque

def _um_raio(t, alvo: dict, origem: str, numero: int) -> str:
    from app.engine.combat import apply_resistance
    from app.engine.math import armor_class_cap

    quem = str(alvo.get("nome") or "o inimigo")
    anotar(origem, nome=f"Risco {numero}")
    rng = roller(origem)
    adv, dis, _notas = cond.lados_contra(alvo, dano=t.dmg_type, corpo=False)
    _dados, usado, _modo = roll_d20(rng, adv, dis)
    ca = min(cond.ca_de(alvo), armor_class_cap(t.level) + 2)
    total = usado + t.atk_bonus
    crit = usado == 20
    head = f"  Risco {numero} em {quem}: {usado} + {t.atk_bonus} = {total} contra a defesa {ca}"
    if not crit and (usado == 1 or total < ca):
        return head + " — errou."
    fixo = t.fixo_base + t.affinity
    rolado = sum(roll_die(rng, t.lados) for _ in range(t.dice_count * (2 if crit else 1)))
    bruto = max(1, rolado + fixo)
    dano = apply_resistance(bruto, t.dmg_type, alvo)
    anotar(origem, dano={"mod": fixo, "bruto": bruto, "final": dano, "tipo": str(t.dmg_type), "fonte": f"Risco {numero}"})
    alvo["vida"] = max(0, int(alvo.get("vida") or 0) - dano)
    return head + f" — {'crítico' if crit else 'acerto'} · {dano} {t.dmg_type}."


def raios_extras(world: dict, t, alvo: dict, seed: str) -> list[str]:
    """Riscos de Brasa: os riscos além do primeiro, cada um com o seu ataque. Alvo caído: vai para o próximo."""
    linhas = []
    for numero in range(2, int(t.efeito.get("raios") or 1) + 1):
        vivo = alvo if int(alvo.get("vida") or 0) > 0 else next(iter(_inimigos_de_pe(world)), None)
        if vivo is None:
            break
        alvo = vivo
        linhas.append(_um_raio(t, alvo, f"{seed}|raio|{numero}", numero))
    return linhas


def _arde(alvo: dict, arde: dict, cd: int, fonte: str) -> str:
    """Põe o dano por rodada no alvo. Devolve a nota ("2d8 de fogo por rodada, até 3 rodadas")."""
    alvo["danoContinuo"] = {**arde, "cd": cd, "fonte": fonte}
    tipo = str(arde.get("tipo") or "fogo")
    rodadas = int(arde.get("rodadas") or 0)
    ate = f", até {rodadas} rodada{'s' if rodadas > 1 else ''}" if rodadas else ""
    return f"{int(arde.get('qtd') or 1)}d{int(arde.get('dado') or 6)} de {DANO_NOMES.get(tipo, tipo)} por rodada{ate}"


def no_acerto_tecnica(world: dict, t, alvo: dict) -> list[str]:
    """Chapa em Brasa e Corrosão: o dano que fica no alvo atingido (e a condição enquanto arde). Devolve as notas;
    a linha da concentração fica em ``t.linhas_depois``."""
    from app.engine import concentracao

    arde = (t.efeito.get("aoAcertar") or {}).get("arde")
    if not arde or int(alvo.get("vida") or 0) <= 0:
        return []
    nome = str((t.tecnica or {}).get("nome") or "técnica")
    notas = [_arde(alvo, arde, t.dc, nome)]
    cid, rodadas = str(arde.get("condicao") or ""), int(arde.get("rodadas") or 1)
    if cid and cond.aplicar(alvo, cid, rodadas, fonte=_fonte(world), magica=True):
        notas.append(f"{cond.nome(cid).lower()} enquanto arde")
    if t.tecnica and concentracao.pede(t.tecnica["id"]):
        t.linhas_depois = concentracao.iniciar(world, t.tecnica, _chave(alvo))
    return notas


# ------------------------------------------------------------------------------- técnica de área

def _m4():
    from app.engine import magias_m4

    return magias_m4


def salvaguarda_da_area(t, alvo: dict, indice: int, salvar: str, seed: str) -> tuple[bool, str]:
    """A salvaguarda de um alvo da área: (salvou, conta). ``semSalvar``: pega sem rolagem."""
    from app.engine import antimagia
    from app.engine.combat import enemy_save_bonus

    if t.efeito.get("semSalvar"):
        return False, "sem resistência"
    bonus = enemy_save_bonus(alvo, salvar)
    molhado = t.dmg_type in sum((cond.CONDICOES.get(c, {}).get("vantagemContra") or [] for c in cond.ativas(alvo)), [])
    molhado = molhado or _m4().salva_com_desvantagem(alvo, salvar)  # Vagaroso (Lote M4)
    anotar(f"{seed}|area|{indice}", nome=str(alvo.get("nome") or "o inimigo"))
    _dados, usado, _modo = roll_d20(roller(f"{seed}|area|{indice}"), antimagia.resiste_tecnica(alvo), molhado)
    return usado + bonus >= t.dc, f"{usado} + {bonus} = {usado + bonus}"


def falhou_na_area(t, alvo: dict) -> list[str]:
    """Quem falhou a salvaguarda da área: é jogado longe (Sopro que Empurra) ou fica com o dano por rodada (Agulha
    na Mente). Devolve as notas."""
    efeito = t.efeito
    notas = []
    if efeito.get("empurra"):
        t.empurrou = True
        notas.append("jogado longe")
    if efeito.get("arde") and int(alvo.get("vida") or 0) > 0:
        notas.append(_arde(alvo, efeito["arde"], t.dc, str((t.tecnica or {}).get("nome") or "técnica")))
    return notas


def cabecalho_da_area(efeito: dict, salvar: str) -> str:
    """O pedaço da linha da área que diz a salvaguarda e o que acontece em quem falha."""
    rotulo = ATTR_NAMES.get(salvar, salvar)
    condicao = cond.nome(efeito["condicao"]).lower() if efeito.get("condicao") else ""
    if efeito.get("semSalvar"):
        return f"sem resistência; ficam {condicao}" if condicao else "sem resistência"
    if efeito.get("semDano"):
        fica = f"fica {condicao}" if condicao else "é jogado longe"
        return f"resistência de {rotulo}; quem falha {fica}"
    return f"resistência de {rotulo} para metade"


def depois_da_area(world: dict, t) -> list[str]:
    """Depois dos alvos: você sai do corpo a corpo (Sopro que Empurra), fica escondido (Breu) e a zona que fere."""
    efeito = t.efeito
    linhas = []
    if getattr(t, "empurrou", False) and str(world.get("zona") or "corpo") == "corpo":
        world["zona"] = "perto"
        linhas.append("Quem falhou é jogado longe: você deixa de estar no corpo a corpo.")
    if efeito.get("esconde"):
        cond.aplicar(world, "escondido", int(efeito.get("rodadas") or 10))
        linhas.append("No breu, você fica escondido.")
    zona = efeito.get("zonaFere")
    if isinstance(zona, dict):
        rodadas = int(zona.get("rodadas") or 10)
        world["zonaFere"] = {"dados": t.dice_count, "lados": t.lados, "fixo": t.fixo_base, "tipo": t.dmg_type,
                             "salvar": "" if efeito.get("semSalvar") else str(efeito.get("salvar") or ""),
                             "alvos": int(efeito.get("alvos") or 2), "cd": t.dc, "rodadas": rodadas,
                             "fonte": str((t.tecnica or {}).get("nome") or "A zona"), "dono": _fonte(world)}
        linhas.append(f"A zona continua ferindo a cada rodada ({plural(rodadas, 'rodada', 'rodadas')}, enquanto você se concentra).")
    return linhas


# ------------------------------------------------------------------------------- começo da rodada

def _zona_fere(world: dict) -> list[str]:
    """Facho Pálido, Brasa Rolante e Chão de Espinhos: a zona fere de novo os alvos que estão nela."""
    from app.engine.combat import apply_resistance, enemy_save_bonus

    zona = world.get("zonaFere")
    if not isinstance(zona, dict):
        return []
    alvos = _inimigos_de_pe(world)[: int(zona.get("alvos") or 2)]
    if not alvos:
        world.pop("zonaFere", None)
        return [f"{zona.get('fonte') or 'A zona'} se apaga: a luta acabou."]
    contar = _helpers()._dado_contado
    tipo, salvar, cd = str(zona.get("tipo") or "fogo"), str(zona.get("salvar") or ""), int(zona.get("cd") or 12)
    linhas = []
    for alvo in alvos:
        bruto = max(1, sum(contar(world, "zona", int(zona.get("lados") or 6), "zona")
                           for _ in range(int(zona.get("dados") or 1))) + int(zona.get("fixo") or 0))
        salvou = bool(salvar) and contar(world, "zonaSalva", 20, "zona") + enemy_save_bonus(alvo, salvar) >= cd
        dano = apply_resistance(bruto // 2 if salvou else bruto, tipo, alvo)
        alvo["vida"] = max(0, int(alvo.get("vida") or 0) - dano)
        metade = f" ({ATTR_NAMES.get(salvar, salvar)}: metade)" if salvou else ""
        linhas.append(f"{zona.get('fonte') or 'A zona'} fere {alvo.get('nome') or 'o inimigo'}: {dano} "
                      f"{DANO_NOMES.get(tipo, tipo)}{metade}.")
    return linhas


# Estados do Lote M3 que perdem uma rodada no começo de cada rodada.
_FIM = {
    "turvo": "se desfaz: o contorno volta ao normal",
    "talento": "se apaga",
    "copias": "some: as cópias se desfazem",
    "sumido": "acaba: você volta a ser visto",
    "tamanho": "acaba: você volta ao tamanho normal",
    "noAr": "acaba: os pés voltam ao chão",
    "zonaFere": "se apaga",
}

# Estados que duram até o fim do combate (e ficam enquanto não houver luta).
_ATE_O_FIM_DA_LUTA = ("casca", "laco", "resisteVeneno")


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
        if chave == "sumido":
            cond.remover(world, "invisivel")
        linhas.append(f"{estado.get('fonte') or 'O efeito'} {fim}.")
    return linhas


def _fim_da_luta(world: dict) -> list[str]:
    """Casca de Cerne, Laço de Guarda e a resistência do Chá de Alívio valem até o fim do combate em que foram usados
    (usados fora de luta, esperam a próxima)."""
    em_luta = bool(_inimigos_de_pe(world))
    linhas = []
    for chave in _ATE_O_FIM_DA_LUTA:
        estado = world.get(chave)
        if isinstance(estado, dict) and em_luta:
            world[chave] = {**estado, "combate": True}
        elif isinstance(estado, dict) and estado.get("combate"):
            world.pop(chave)
            linhas.append(f"{estado.get('fonte') or 'O efeito'} se desfaz: a luta acabou.")
    return linhas


def _rastro_perdido(world: dict) -> list[str]:
    rastro = world.get("semRastro")
    if not isinstance(rastro, dict) or str(rastro.get("local") or "") == str(world.get("local") or ""):
        return []
    world.pop("semRastro")
    return [f"Você saiu do lugar: {rastro.get('fonte') or 'o Passo sem Rastro'} acaba."]


def passar_rodada(world: dict) -> list[str]:
    """Começo da rodada: a zona fere, os estados perdem uma rodada e o que dura até o fim da luta acaba com ela."""
    return [*_zona_fere(world), *_contar_rodadas(world), *_fim_da_luta(world), *_rastro_perdido(world)]


# ------------------------------------------------------------------------------- vez dos inimigos

def defesa(world: dict) -> list[str]:
    """Desvantagem para quem ataca o herói: Corpo Turvo, Pé no Ar e Sumir de Vista. Devolve as notas."""
    rotulos = {"turvo": "você turvo", "noAr": "você no ar", "sumido": "você invisível"}
    return [rotulo for chave, rotulo in rotulos.items() if isinstance(world.get(chave), dict)]


def copia_absorve(world: dict, origem: str) -> str | None:
    """Cópias de Tinta: o golpe que acertaria o herói tem metade de chance de cair numa cópia, que some."""
    copias = world.get("copias")
    if not isinstance(copias, dict) or int(copias.get("qtd") or 0) <= 0 or roll_die(roller(origem), 2) != 1:
        return None
    restam = int(copias.get("qtd") or 0) - 1
    if restam > 0:
        world["copias"] = {**copias, "qtd": restam}
        return f"uma das cópias de tinta (restam {restam})"
    world.pop("copias", None)
    return "a última cópia de tinta"


def dano_menos(inimigo: dict, origem: str) -> int:
    """Encolhido (Tamanho Trocado): o dano do golpe do inimigo perde 1d4."""
    dado = max((int(cond.CONDICOES.get(c, {}).get("danoMenos") or 0) for c in cond.ativas(inimigo)), default=0)
    return roll_die(roller(origem), dado) if dado else 0


def laco_divide(world: dict, dano: int) -> tuple[int, list[str]]:
    """Laço de Guarda no aliado (campanha em grupo): ele leva metade; a outra metade vai para quem lançou o laço."""
    laco = world.get("laco")
    if not isinstance(laco, dict):
        return dano, []
    de = str(laco.get("de") or "")
    if not de or de == str(world.get("heroiChave") or "") or dano <= 1:
        return dano, []
    metade = dano // 2
    world["lacoDano"] = [*(world.get("lacoDano") or []), {"de": de, "valor": dano - metade, "fonte": laco.get("fonte")}]
    return metade, [f"🔗 {laco.get('fonte') or 'Laço de Guarda'}: metade do golpe ({dano - metade}) vai para quem lançou o laço."]


# ------------------------------------------------------------------------------- testes, CA, arma e resistências

def lados_do_teste(world: dict, b, *, kind: str, ability: str, skill: str) -> None:
    """Talento Aceso, Tamanho Trocado, Passo sem Rastro e Laço de Guarda nos testes do herói."""
    talento = world.get("talento")
    if isinstance(talento, dict) and kind in {"pericia", "atributo"} and talento.get("atributo") == ability:
        b.advantage = True
        b.notes.append(str(talento.get("fonte") or "talento"))
    if isinstance(world.get("tamanho"), dict) and ability == "forca" and kind in {"pericia", "atributo", "salvaguarda"}:
        b.advantage = True
        b.notes.append("tamanho maior")
    rastro = world.get("semRastro")
    if isinstance(rastro, dict) and skill == "furtividade":
        b.flat += int(rastro.get("bonus") or 5)
        b.notes.append(f"sem rastro +{int(rastro.get('bonus') or 5)}")
    laco = world.get("laco")
    if isinstance(laco, dict) and kind == "salvaguarda":
        b.flat += int(laco.get("bonus") or 1)
        b.notes.append(f"laço +{int(laco.get('bonus') or 1)}")


def ca_extra(world: dict) -> int:
    """Casca de Cerne (+2) e Laço de Guarda (+1): entram no bônus temporário da CA, que tem teto +2."""
    casca, laco = world.get("casca"), world.get("laco")
    return (int(casca.get("ca") or 2) if isinstance(casca, dict) else 0) + (int(laco.get("bonus") or 1) if isinstance(laco, dict) else 0)


def dano_arma(world: dict, rolar) -> tuple[int, list[str]]:
    """Tamanho Trocado: +1d4 no dano com arma. Devolve (dano, notas)."""
    tamanho = world.get("tamanho")
    if not isinstance(tamanho, dict):
        return 0, []
    valor = rolar(int(tamanho.get("dado") or 4))
    return valor, [f"tamanho +{valor}"]


def resistencias(world: dict) -> set[str]:
    """Chá de Alívio: quem estava envenenado resiste a veneno até o fim do combate."""
    return {"veneno"} if isinstance(world.get("resisteVeneno"), dict) else set()


# ------------------------------------------------------------------------------- concentração

def _presos(world: dict, cid: str) -> list[dict]:
    fonte = _fonte(world)
    return [i for i in world.get("inimigos") or [] if isinstance(i, dict) and int(i.get("vida") or 0) > 0
            and cond.tem(i, cid) and (i.get("condicaoFonte") or {}).get(cid) == fonte]


def _alvo(world: dict, chave: str) -> dict | None:
    return next((i for i in world.get("inimigos") or [] if isinstance(i, dict) and _chave(i) == chave), None)


def vivo(world: dict, tipo: str, dados: dict) -> bool | None:
    """Os tipos de concentração do Lote M3 (None para os outros):
    - ``aliado``: a Arma do Lume ainda luta;
    - ``continuo_no_alvo``: o alvo ainda arde (Chapa em Brasa);
    - ``dupla:<estado>:<condição>``: o estado no herói ou a condição num inimigo (Pé no Ar, Tamanho Trocado)."""
    if tipo == "aliado":
        return any(do_dono(world, a, dados.get("tecnica")) for a in world.get("aliados") or [])
    if tipo == "continuo_no_alvo":
        alvo = _alvo(world, str(dados.get("alvo") or ""))
        return alvo is not None and int(alvo.get("vida") or 0) > 0 and isinstance(alvo.get("danoContinuo"), dict)
    if tipo.startswith("dupla:"):
        _dupla, estado, cid = tipo.split(":")
        return isinstance(world.get(estado), dict) or bool(_presos(world, cid))
    return None


def desfazer(world: dict, tipo: str, dados: dict) -> bool:
    """Desfaz o efeito de um tipo do Lote M3 (e o Sumir de Vista, que também tira o Invisível). False para os outros."""
    if tipo == "aliado":
        world["aliados"] = [a for a in world.get("aliados") or [] if not do_dono(world, a, dados.get("tecnica"))]
    elif tipo == "continuo_no_alvo":
        alvo = _alvo(world, str(dados.get("alvo") or "")) or {}
        arde = alvo.pop("danoContinuo", None)
        if isinstance(arde, dict) and arde.get("condicao"):
            cond.remover(alvo, str(arde["condicao"]))
    elif tipo.startswith("dupla:"):
        _dupla, estado, cid = tipo.split(":")
        world.pop(estado, None)
        for inimigo in _presos(world, cid):
            cond.remover(inimigo, cid)
    elif tipo == "estado:sumido":
        world.pop("sumido", None)
        cond.remover(world, "invisivel")
    else:
        return False
    return True
