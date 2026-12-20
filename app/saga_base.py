"""Estrutura de uma saga (Saga e Ato), sem conteúdo.

Fica num módulo próprio para que as sagas em arquivos separados (app/saga_colmeia.py,
app/saga_retrato.py) possam ser importadas em qualquer ordem, sem import circular com app/sagas.py.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.missions import MissionScript


@dataclass(frozen=True)
class Ato:
    numero: int
    titulo: str
    funcao: str
    resumo: str  # o que o jogador vê antes de jogar
    revelacao: str  # o que o jogador passa a saber ao concluir
    evento_global: str  # o que muda no mundo principal ao concluir
    script: MissionScript | None = None  # None = ainda não jogável
    # Fio da Campanha: o que o servidor lê no fim do ato e aplica no começo do próximo.
    marcas: tuple[dict, ...] = ()  # decisões detectadas pelo estado (e, na falta, pelo desfecho)
    entrada: tuple[dict, ...] = ()  # regras "se X aconteceu antes, então Y" ao abrir o ato
    elenco: tuple[str, ...] = ()  # personagens recorrentes presentes ao abrir o ato
    # Estado de motor posto no mundo ao abrir o ato: ("enxame", (ids de inimigos que aprendem)),
    # ("zonaOuvida", True), ("tintaDisponivel", True)... (app/engine/sagas_motor.py).
    mundo: tuple[tuple[str, object], ...] = ()


@dataclass(frozen=True)
class Saga:
    id: str
    titulo: str
    genero: str
    premissa: str
    lore: str
    atos: tuple[Ato, ...] = field(default_factory=tuple)
    elenco: tuple[tuple[str, dict], ...] = ()  # (id, {nome, papel, grupo})
    grupos: tuple[tuple[str, str], ...] = ()  # (id, nome) com reputação
    # Guilda: rank mínimo para começar o Ato 1 (None = livre). Saga começada nunca trava no meio.
    rank_minimo: str | None = None
    # Rank da saga inteira, só exibição e escala (app/guilda.rank_da_saga). None = vale o rank do Ato 1. Não trava nada.
    rank: str | None = None
    # Arcos de docs/referencias que o roteiro usou (ids do mapeamento.json, ex.: "A15"). Só contagem.
    arco_origem: tuple[str, ...] = ()
