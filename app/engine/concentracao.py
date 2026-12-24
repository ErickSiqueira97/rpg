"""Concentração (Fase 1, SRD 5.2).

Algumas técnicas duram enquanto o herói se concentra. Regras:

- Só um efeito de concentração por vez: lançar outro encerra o anterior.
- Ao sofrer dano, salvaguarda de Vigor com CD = máx(10, metade do dano, arredondada para baixo),
  teto 30. Falhou: o efeito acaba na hora.
- Cair a 0 PV (inconsciente) encerra a concentração.
- Quando o efeito termina sozinho (rodadas acabam, o alvo se solta), a concentração some.

Estado em ``world["concentracao"]``: {"tecnica", "nome", "alvo"} ou ausente. Na mesa é de cada herói
(app/grupo_comum.VITAIS): cada um sustenta a sua, e perder o foco só desfaz o que ele mesmo pôs (``_dono``).
O dano sofrido fica em ``world["_danoConcentracao"]`` (lista) até o motor rolar a salvaguarda.
"""

from __future__ import annotations

from app.engine import condicoes as cond
from app.engine import magias_m3, magias_m4

# Técnicas que pedem concentração e como desfazer o efeito de cada uma.
TECNICAS = {
    "magia_prender": "condicao_no_alvo",    # Grilhão de Geada: Impedido no alvo
    "magia_invisibilidade": "escondido",    # Manto da Penumbra: herói escondido
    "magia_metamorfose": "pele",            # Pele Emprestada
    "magia_ilusao": "ilusao",               # Aquarela Falsa
    # SRD 5.2.1, Etapa 4, Lote M2. "estado:<chave>": o efeito vive em world[chave] (app/engine/magias_srd.py).
    "fe_bencao_lume": "estado:bencao",
    "rancor_mau_olhado": "estado:marcaAlvo",
    "magia_halo_guarda": "estado:halo",
    "magia_coragem_acesa": "estado:coragem",
    # "condicao_em_area": a condição posta por você em todos os alvos da área (Raízes Presas, Peso no Ombro).
    "trans_raizes_presas": "condicao_em_area",
    "magia_peso_ombro": "condicao_em_area",
    # Lote M3 (círculo 2). "aliado", "continuo_no_alvo" e "dupla:<estado>:<condição>": app/engine/magias_m3.py.
    "engenho_rede_arame": "condicao_em_area",
    "magia_zona_muda": "condicao_em_area",
    "magia_breu": "condicao_em_area",
    "rancor_no_garganta": "condicao_no_alvo",
    "sangue_sangria_lenta": "condicao_no_alvo",
    "fe_arma_lume": "aliado",
    "magia_chapa_brasa": "continuo_no_alvo",
    "folego_corpo_turvo": "estado:turvo",
    "magia_talento_aceso": "estado:talento",
    "magia_passo_sem_rastro": "estado:semRastro",
    "magia_sumir_vista": "estado:sumido",
    "magia_palavra_mansa": "estado:ordemAceita",
    "magia_facho_palido": "estado:zonaFere",
    "magia_brasa_rolante": "estado:zonaFere",
    "magia_chao_espinhos": "estado:zonaFere",
    "magia_pe_no_ar": "dupla:noAr:flutuando",
    "magia_tamanho_trocado": "dupla:tamanho:encolhido",
    # Lote M4 (círculo 3): app/engine/magias_m4.py. "estado:pulso" cobra a próxima ação quando acaba.
    "aura_pulso_acelerado": "estado:pulso",
    "culinaria_fumaca_panela": "estado:zonaCondicao",
    "fe_guardas_lume": "estado:zonaFere",
    "grimorio_areia_relogio": "condicao_em_area",
    "rancor_praga_rogada": "condicao_no_alvo",
    "magia_parede_vento": "estado:paredeVento",
    "magia_forro_isolante": "estado:forro",
    "magia_fio_esperanca": "estado:esperanca",
    "magia_nuvem_raios": "estado:zonaFere",
    "magia_corpo_nevoa": "estado:nevoa",
    "magia_nevasca_curta": "estado:zonaCondicao",
    "magia_espiral_prende": "condicao_em_area",
    "magia_pavor_sangue": "condicao_em_area",
    "magia_matilha_chamada": "aliado",
}
CONDICAO_DO_ALVO = {"magia_prender": "impedido", "trans_raizes_presas": "contido", "magia_peso_ombro": "agourado",
                    "engenho_rede_arame": "contido", "magia_zona_muda": "silenciado", "magia_breu": "cego",
                    "rancor_no_garganta": "paralisado", "sangue_sangria_lenta": "enfraquecido",
                    "grimorio_areia_relogio": "vagaroso", "rancor_praga_rogada": "amaldicoado",
                    "magia_espiral_prende": "fascinado", "magia_pavor_sangue": "amedrontado"}


def _dono(world: dict) -> str:
    """Quem sustenta: o herói da mesa (heroiChave) ou o do solo. Os efeitos que ficam no mundo comum da mesa (zona,
    aliado, condição num inimigo) guardam quem os pôs, para a concentração de um herói não sustentar nem desfazer
    o efeito de outro."""
    return str(world.get("heroiChave") or "heroi")


def _e_meu(world: dict, efeito: object) -> bool:
    return not isinstance(efeito, dict) or efeito.get("dono", _dono(world)) == _dono(world)


def _posta_por_mim(world: dict, alvo: dict, cid: str) -> bool:
    return (alvo.get("condicaoFonte") or {}).get(cid, _dono(world)) == _dono(world)


def pede(tecnica_id: str) -> bool:
    return tecnica_id in TECNICAS


def atual(world: dict) -> dict | None:
    dados = world.get("concentracao")
    return dados if isinstance(dados, dict) and dados.get("tecnica") else None


def _alvo(world: dict, chave: str) -> dict | None:
    from app.engine.resolve import _enemy_key

    for inimigo in world.get("inimigos") or []:
        if isinstance(inimigo, dict) and _enemy_key(inimigo) == chave:
            return inimigo
    return None


def _presos_na_area(world: dict, dados: dict) -> list[dict]:
    """Inimigos de pé com a condição da área que esta concentração pôs (a fonte fica em ``alvo``)."""
    cid = CONDICAO_DO_ALVO[str(dados["tecnica"])]
    fonte = str(dados.get("alvo") or "")
    return [i for i in world.get("inimigos") or [] if isinstance(i, dict) and int(i.get("vida") or 0) > 0
            and cond.tem(i, cid) and (i.get("condicaoFonte") or {}).get(cid) == fonte]


def _efeito_vivo(world: dict, dados: dict) -> bool:
    tipo = TECNICAS.get(str(dados.get("tecnica")), "")
    do_m3 = magias_m3.vivo(world, tipo, dados)
    if do_m3 is not None:
        return do_m3
    if tipo.startswith("estado:"):
        valor = world.get(tipo.removeprefix("estado:"))
        return bool(valor) and _e_meu(world, valor)
    if tipo == "condicao_em_area":
        return bool(_presos_na_area(world, dados))
    if tipo == "condicao_no_alvo":
        alvo = _alvo(world, str(dados.get("alvo") or ""))
        cid = CONDICAO_DO_ALVO[dados["tecnica"]]
        return alvo is not None and int(alvo.get("vida") or 0) > 0 and cond.tem(alvo, cid) and _posta_por_mim(world, alvo, cid)
    if tipo == "escondido":
        return cond.tem(world, "escondido")
    if tipo == "pele":
        return int(world.get("peleEmprestada") or 0) > 0
    if tipo == "ilusao":
        return bool(world.get("ilusaoCriada"))
    return False


def _desfazer(world: dict, dados: dict) -> None:
    tipo = TECNICAS.get(str(dados.get("tecnica")), "")
    if magias_m4.desfazer(world, tipo, dados) or magias_m3.desfazer(world, tipo, dados):
        return
    if tipo.startswith("estado:"):
        chave = tipo.removeprefix("estado:")
        if _e_meu(world, world.get(chave)):
            world.pop(chave, None)
        return
    if tipo == "condicao_em_area":
        for inimigo in _presos_na_area(world, dados):
            cond.remover(inimigo, CONDICAO_DO_ALVO[str(dados["tecnica"])])
        return
    if tipo == "condicao_no_alvo":
        alvo = _alvo(world, str(dados.get("alvo") or ""))
        if alvo and _posta_por_mim(world, alvo, CONDICAO_DO_ALVO[dados["tecnica"]]):
            cond.remover(alvo, CONDICAO_DO_ALVO[dados["tecnica"]])
    elif tipo == "escondido":
        cond.remover(world, "escondido")
        furtivo = world.get("furtivo")
        if isinstance(furtivo, dict):
            world["furtivo"] = {**furtivo, "escondido": False}
    elif tipo == "pele":
        world["peleEmprestada"] = 0
    elif tipo == "ilusao":
        world["ilusaoCriada"] = False


def encerrar(world: dict, motivo: str = "") -> list[str]:
    dados = atual(world)
    world.pop("concentracao", None)
    world.pop("_danoConcentracao", None)
    if not dados:
        return []
    _desfazer(world, dados)
    return [f"🧠 Concentração em {dados.get('nome') or 'técnica'} se desfaz" + (f": {motivo}." if motivo else ".")]


def iniciar(world: dict, tecnica: dict, alvo: str = "") -> list[str]:
    """Começa a concentração. Se já havia outra, ela acaba antes (só uma por vez)."""
    linhas: list[str] = []
    anterior = atual(world)
    # Lote M2: a mesma técnica de estado ou de área de novo só renova; desfazer a anterior apagaria o efeito que
    # acabou de sair (o estado é a mesma chave, e a área marca os alvos com a mesma fonte).
    renova = anterior and anterior.get("tecnica") == tecnica["id"] and TECNICAS.get(tecnica["id"], "").startswith(
        ("estado:", "condicao_em_area", "dupla:", "aliado"))
    if anterior and not renova:
        linhas = encerrar(world, f"você passou a se concentrar em {tecnica['nome']}")
    world["concentracao"] = {"tecnica": tecnica["id"], "nome": tecnica["nome"], "alvo": alvo}
    if _efeito_vivo(world, world["concentracao"]):
        linhas.append(f"🧠 Concentração: {tecnica['nome']} dura enquanto você se concentra. "
                      "Dano pede resistência de Vigor; outra técnica de concentração encerra esta.")
    else:
        world.pop("concentracao", None)  # a técnica não pegou: nada a sustentar
    return linhas


def registrar_dano(world: dict, dano: int) -> None:
    if dano > 0 and atual(world):
        world["_danoConcentracao"] = [*(world.get("_danoConcentracao") or []), int(dano)]


def cd_do_dano(dano: int) -> int:
    return min(30, max(10, int(dano) // 2))


def conferir(world: dict, rolar_vigor) -> list[str]:
    """Rola as salvaguardas pendentes. ``rolar_vigor(cd, indice)`` devolve (d20, bônus, total)."""
    dados = atual(world)
    danos = list(world.pop("_danoConcentracao", None) or [])
    if not dados:
        return []
    if int(world.get("vida") or 0) <= 0:
        return encerrar(world, "você caiu")
    if not _efeito_vivo(world, dados):
        world.pop("concentracao", None)
        return []
    linhas: list[str] = []
    for indice, dano in enumerate(danos):
        cd = cd_do_dano(dano)
        d20, bonus, total = rolar_vigor(cd, indice)
        sinal = "+" if bonus >= 0 else "−"
        conta = f"{d20} {sinal} {abs(bonus)} = {total} vs CD {cd}"
        if total >= cd:
            linhas.append(f"🧠 Concentração em {dados['nome']} (Vigor, {dano} de dano): {conta} — mantém.")
            continue
        linhas.append(f"🧠 Concentração em {dados['nome']} (Vigor, {dano} de dano): {conta} — falha.")
        linhas.extend(encerrar(world, "o golpe quebrou o foco"))
        break
    return linhas


def passar_rodada(world: dict) -> list[str]:
    """Começo da rodada: efeito que acabou sozinho libera a concentração."""
    dados = atual(world)
    if dados and not _efeito_vivo(world, dados):
        world.pop("concentracao", None)
        return [f"{dados.get('nome') or 'A técnica'} terminou: você não precisa mais se concentrar."]
    return []


def publico(world: dict) -> dict | None:
    dados = atual(world)
    if not dados:
        return None
    return {"tecnica": dados["tecnica"], "nome": dados.get("nome") or "", "alvo": dados.get("alvo") or ""}
