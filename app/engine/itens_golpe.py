"""O que os itens raros fazem no golpe e na defesa (SRD 5.2.1, Etapa 1, Parte 2).

Tudo sai do registro de efeitos (app/engine/effects.py); aqui fica só a conta, sem `if` por item:

- `dano_extra` com `contra` (tipo de criatura do bestiário), `tipoDano` ou `qtd`: dano a mais no acerto da
  arma, com a resistência do alvo ao tipo; fora do limite de 2 fontes extras do turno, mas com teto de 2 dados;
- `no_critico`: dados a mais no crítico; com `dreno`, quem ataca cura o mesmo;
- `ferida`: o alvo fica Amaldiçoado (não cura) até o fim do combate;
- `desvia_ataques`: quem ataca o herói tem desvantagem até ele ser atingido na rodada;
- `ve_invisivel`: inimigo invisível perde a vantagem contra o herói;
- técnica guardada (uso `guardaTecnica`): a próxima técnica de círculo até 3 sai sem PE.

Parte 3 (épicos): `dano_extra` com `distancia` só vale no golpe à distância (Aljavas Matadoras) e com `jurado`
só no inimigo jurado pelo uso `jura` (Arco do Juramento).
"""

from __future__ import annotations

from collections.abc import Callable

TIPOS_CRIATURA = {
    "aberracao", "besta", "celestial", "constructo", "corruptor", "dragao", "elemental", "fada", "gigante",
    "humanoide", "limo", "monstruosidade", "morto_vivo", "planta",
}
CIRCULO_GUARDADO = 3


def tipo_criatura(inimigo: dict | None) -> str:
    """O tipo do inimigo pelo bestiário (constructo, morto_vivo...). Inimigo sem ficha não tem tipo."""
    inimigo = inimigo or {}
    if inimigo.get("tipoCriatura"):
        return str(inimigo["tipoCriatura"])
    from app.bestiario import criatura_do_inimigo

    criatura = criatura_do_inimigo(inimigo)
    return criatura.tipo if criatura else ""


def _vale_contra(efeito: dict, tipo: str) -> bool:
    return not efeito.get("contra") or tipo in efeito["contra"]


def chave_do_alvo(alvo: dict | None) -> str:
    from app.engine.acao_comum import _enemy_key

    return _enemy_key(alvo or {})


def _vale_no_golpe(world: dict, efeito: dict, alvo: dict, distancia: bool) -> bool:
    """Aljava só à distância; Arco do Juramento só no inimigo jurado."""
    if efeito.get("distancia") and not distancia:
        return False
    return not efeito.get("jurado") or bool(world.get("jurado")) and world.get("jurado") == chave_do_alvo(alvo)


def jurar(world: dict) -> str:
    """Uso `jura`: o inimigo da frente vira o jurado até o fim da missão."""
    from app.engine.acao_comum import _active_enemies

    inimigos = _active_enemies(world)
    if not inimigos:
        return "  Não há inimigo para jurar."
    world["jurado"] = chave_do_alvo(inimigos[0])
    return f"  {inimigos[0].get('nome') or 'O inimigo'} está jurado: o arco morde mais nele."


def no_acerto(world: dict, alvo: dict, critico: bool, rolar: Callable[[int], int], tipo_arma: str,
              distancia: bool = False) -> tuple[int, list[str], list[str]]:
    """Dano a mais dos itens num golpe de arma que acertou: (dano já com a resistência do alvo, rótulos, notas)."""
    from app.engine import condicoes as cond
    from app.engine.combat import apply_resistance
    from app.engine.effects import EFEITO_MAX, efeitos_equipados

    tipo = tipo_criatura(alvo)
    total, rotulos, notas, dreno = 0, [], [], 0
    for nome, efeito in efeitos_equipados(world, golpe=True):
        qtd = min(int(efeito.get("qtd", 1)), EFEITO_MAX["dados_golpe"])
        tipo_dano = str(efeito.get("tipoDano") or tipo_arma)
        especial = (efeito["tipo"] == "dano_extra" and set(efeito) & {"contra", "tipoDano", "qtd"}
                    and _vale_no_golpe(world, efeito, alvo, distancia))
        no_crit = efeito["tipo"] == "no_critico" and critico
        if (especial and _vale_contra(efeito, tipo)) or no_crit:
            dano = apply_resistance(sum(rolar(int(efeito["dado"])) for _ in range(qtd)), tipo_dano, alvo)
            total += dano
            dreno += dano if efeito.get("dreno") else 0
            rotulos.append(f"{nome} {qtd}d{efeito['dado']} {tipo_dano}")
        if efeito["tipo"] == "ferida" and not cond.tem(alvo, "amaldicoado"):
            cond.aplicar(alvo, "amaldicoado")
            notas.append(f"{nome}: a ferida não fecha")
    if dreno:
        world["vida"] = min(int(world.get("vidaMax") or 0), int(world.get("vida") or 0) + dreno)
        notas.append(f"você bebe {dreno} PV do golpe")
    # Veneno passado na lâmina (Etapa 2, Parte B; app/engine/itens_frasco.py).
    from app.engine.itens_frasco import na_lamina

    veneno, veneno_rotulos, veneno_notas = na_lamina(world, alvo, rolar, tipo_arma)
    return total + veneno, rotulos + veneno_rotulos, notas + veneno_notas


def lados_do_heroi_defendendo(world: dict, atacante: dict | None) -> tuple[bool, list[str]]:
    """Desvantagem a mais para quem ataca o herói: Manto do Borrão e quem vê o invisível."""
    from app.engine import condicoes as cond
    from app.engine.effects import tem_efeito

    if atacante is None or world.get("inimigos") is None:
        return False, []
    notas = []
    if tem_efeito(world, "desvia_ataques") and not world.get("borraoQuebrado"):
        notas.append("você borrado")
    if cond.tem(atacante, "invisivel") and tem_efeito(world, "ve_invisivel"):
        notas.append("você o vê")
    from app.engine import magias_m3

    notas.extend(magias_m3.defesa(world))  # Corpo Turvo, Pé no Ar e Sumir de Vista (Lote M3)
    from app.engine import magias_m4

    notas.extend(magias_m4.defesa(world, atacante))  # Parede de Vento e Círculo de Cinza (Lote M4)
    return bool(notas), notas


def guardar_tecnica(world: dict) -> None:
    world["tecnicaGuardada"] = True


def custo_com_guardada(world: dict, circulo: int, custo: int) -> tuple[int, str]:
    """A técnica guardada no anel paga o PE da próxima técnica de círculo até 3."""
    if not world.get("tecnicaGuardada") or circulo > CIRCULO_GUARDADO or custo <= 0:
        return custo, ""
    world.pop("tecnicaGuardada", None)
    return 0, "a técnica guardada no anel sai sem PE"
