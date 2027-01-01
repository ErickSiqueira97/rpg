"""Modelo das campanhas em grupo (AtoGrupo e CampanhaGrupo), separado para os módulos de cada campanha."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.missions import MissionScript


@dataclass(frozen=True)
class AtoGrupo:
    script: MissionScript
    frentes: tuple[tuple[str, str], ...] = ()  # (id, nome)
    inimigos_frente: tuple[dict, ...] = ()
    final_frente: str = ""
    final_invocador: bool = False
    ecos: str = ""  # "", "pessoais", "campeao", "aliados"
    # O que o inimigo final chama por rodada quando é invocador ({nome, vida, ca, ataque, dado, danoMod, tipoDano,
    # anuncio com "{onde}"}). Vazio: o Eco do sino da Grande Contenção.
    invocado: dict = field(default_factory=dict)
    # Chefe que não cai no dano até a mesa resolver um puzzle declarado (app/mesa_couraca.py; a mesa do Krampus).
    couraca: dict = field(default_factory=dict, hash=False, compare=False)
    # Eixo nível da escala (app/mesa_escala.aplicar_nivel): 0 = desligado; senão o nível em que valem os números do
    # roteiro (o Krampus: 15). E o teto anti-one-shot (fração do PV máximo do alvo por golpe; 0 = sem teto).
    nivel_referencia: int = 0
    teto_golpe: float = 0.0

    def frentes_de_partida(self, n: int) -> list[str]:
        """Onde os n heróis nascem, em ordem (o herói i vai na i-ésima, em ciclo). Cartão 442: com menos heróis que
        frentes, a frente do chefe ficava vazia e o golpe no chefe caía no inimigo da frente; agora o último herói
        nasce nela. Quem já cobria as frentes segue no mesmo lugar."""
        ids = [f for f, _n in self.frentes]
        if self.final_frente in ids and ids.index(self.final_frente) >= n > 0:
            ids.insert(n - 1, ids.pop(ids.index(self.final_frente)))
        return ids


@dataclass(frozen=True)
class CampanhaGrupo:
    id: str
    title: str
    place: str
    objective: str
    span: str
    recommended_level: int
    atos: tuple[AtoGrupo, ...]
    recompensa_item: str = ""
    # Itens que vão junto do item do fim (ids de app/items.py), como a Sétima Porta de A Praça do Patíbulo.
    recompensa_extra: tuple[str, ...] = ()
    minimo: int = 2
    maximo: int = 8
    resumo_atos: tuple[str, ...] = field(default=())
    # Guilda: rank mínimo de cada membro para entrar na mesa (None = livre).
    rank_minimo: str | None = None
    # Arcos de docs/referencias que o roteiro usou (ids do mapeamento.json, ex.: "A15"). Só contagem.
    arco_origem: tuple[str, ...] = ()
    # Exclusivo de mesa no fim da campanha (selo ou título, nunca poder), como o das missões em mesa.
    selo_mesa: dict = field(default_factory=dict, hash=False, compare=False)
    # O texto do fim quando todos caem (vazio: "Todos os heróis caíram").
    derrota: str = ""
    # O que o cartão mostra em "Chefe final" (vazio: o nome do inimigo final). Campanha cujo chefe é a revelação
    # da noite (o Krampus) põe aqui um texto neutro: o nome só aparece jogando.
    chefe_publico: str = ""
    # O cartão lista os marcos como os objetivos neutros do mapa (o "pendente", antes de jogar) em vez dos rótulos de
    # resultado, que podem entregar a revelação ("A couraça de elos do Krampus rompida").
    marcos_pelo_mapa: bool = False
