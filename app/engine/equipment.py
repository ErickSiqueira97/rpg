"""Regras explícitas para itens equipáveis (armas e escudo no padrão D&D 5e / SRD 5.2).

Arma no inventário não está equipada: só o que está em `equipados` conta no combate.
Os dados das armas iniciais repetem o dado que cada classe já usava, para não mexer
no balanceamento; o que muda é que agora a arma existe, aparece e pode ser trocada.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

SLOT_NAMES: dict[str, Any] = {
    "arma": "Arma corpo a corpo",
    "distancia": "Arma à distância",
    "escudo": "Escudo",
    "armadura": "Armadura (peitoral)",
    "cabeca": "Cabeça",
    "maos": "Mãos",
    "pes": "Pés",
    "manto": "Manto",
    "acessorio": "Acessório",
}

EQUIPMENT: dict[str, Any] = {
    "broquel": {"id": "broquel", "nome": "um broquel", "slot": "escudo", "bonusCA": 2},
    # Armas corpo a corpo (SRD 5.2). "categoria": simples ou marcial (proficiência por classe).
    "espada_longa": {"id": "espada_longa", "nome": "uma espada longa", "slot": "arma", "categoria": "marcial", "dado": 8, "dadoVersatil": 10, "maestria": "enfraquecer", "tipoDano": "cortante", "propriedades": ["versatil"]},
    # Fase C8: o Montante (espada grande do SRD 5.2), 2d6. Pendente desde o PR #54.
    "montante": {"id": "montante", "nome": "um montante", "slot": "arma", "categoria": "marcial", "dado": 6, "qtdDados": 2, "maestria": "raspao", "tipoDano": "cortante", "propriedades": ["duas_maos", "pesada"]},
    "machado_grande": {"id": "machado_grande", "nome": "um machado grande", "slot": "arma", "categoria": "marcial", "dado": 12, "maestria": "trespassar", "tipoDano": "cortante", "propriedades": ["duas_maos", "pesada"]},
    "rapieira": {"id": "rapieira", "nome": "uma rapieira", "slot": "arma", "categoria": "marcial", "dado": 8, "maestria": "acossar", "tipoDano": "perfurante", "propriedades": ["acuidade"]},
    "espada_curta": {"id": "espada_curta", "nome": "uma espada curta", "slot": "arma", "categoria": "marcial", "dado": 6, "maestria": "acossar", "tipoDano": "perfurante", "propriedades": ["acuidade", "leve"]},
    "adaga": {"id": "adaga", "nome": "uma adaga", "slot": "arma", "categoria": "simples", "dado": 4, "maestria": "corte_ligeiro", "tipoDano": "perfurante", "propriedades": ["acuidade", "leve", "arremesso"]},
    "bordao": {"id": "bordao", "nome": "um bordão", "slot": "arma", "categoria": "simples", "dado": 6, "dadoVersatil": 8, "maestria": "derrubar", "tipoDano": "contundente", "propriedades": ["versatil"]},
    "maca": {"id": "maca", "nome": "uma maça", "slot": "arma", "categoria": "simples", "dado": 6, "maestria": "enfraquecer", "tipoDano": "contundente", "propriedades": []},
    # Arma própria do Cozinheiro de Batalha (classe da casa): golpe de utensílio com acuidade.
    "frigideira": {"id": "frigideira", "nome": "uma frigideira de ferro", "slot": "arma", "categoria": "simples", "dado": 6, "maestria": "enfraquecer", "tipoDano": "contundente", "propriedades": ["acuidade"]},
    # Armas à distância (SRD 5.2).
    "arco_curto": {"id": "arco_curto", "nome": "um arco curto", "slot": "distancia", "categoria": "simples", "dado": 6, "maestria": "acossar", "tipoDano": "perfurante", "propriedades": ["duas_maos", "municao"]},
    "arco_longo": {"id": "arco_longo", "nome": "um arco longo", "slot": "distancia", "categoria": "marcial", "dado": 8, "maestria": "retardar", "tipoDano": "perfurante", "propriedades": ["duas_maos", "municao", "pesada"]},
    "besta_leve": {"id": "besta_leve", "nome": "uma besta leve", "slot": "distancia", "categoria": "simples", "dado": 8, "maestria": "retardar", "tipoDano": "perfurante", "propriedades": ["duas_maos", "municao"]},
    "besta_pesada": {"id": "besta_pesada", "nome": "uma besta pesada", "slot": "distancia", "categoria": "marcial", "dado": 10, "maestria": "empurrao", "tipoDano": "perfurante", "propriedades": ["duas_maos", "municao", "pesada"]},
    # Armaduras (SRD 5.2): CA base + Agilidade (leve: toda; média: até +2; pesada: nenhuma).
    # Furtividade com desvantagem e Força mínima como no SRD.
    "couro": {"id": "couro", "nome": "uma armadura de couro", "slot": "armadura", "tipoArmadura": "leve", "caBase": 11, "agiMax": None, "forcaMin": 0, "efeitos": []},
    "couro_batido": {"id": "couro_batido", "nome": "uma armadura de couro batido", "slot": "armadura", "tipoArmadura": "leve", "caBase": 12, "agiMax": None, "forcaMin": 0, "efeitos": []},
    "gibao_peles": {"id": "gibao_peles", "nome": "um gibão de peles", "slot": "armadura", "tipoArmadura": "media", "caBase": 12, "agiMax": 2, "forcaMin": 0, "efeitos": []},
    "camisao_malha": {"id": "camisao_malha", "nome": "um camisão de malha", "slot": "armadura", "tipoArmadura": "media", "caBase": 13, "agiMax": 2, "forcaMin": 0, "efeitos": []},
    "peitoral_aco": {"id": "peitoral_aco", "nome": "um peitoral de aço", "slot": "armadura", "tipoArmadura": "media", "caBase": 14, "agiMax": 2, "forcaMin": 0, "efeitos": []},
    "meia_armadura": {"id": "meia_armadura", "nome": "uma meia-armadura", "slot": "armadura", "tipoArmadura": "media", "caBase": 15, "agiMax": 2, "forcaMin": 0,
                      "efeitos": [{"tipo": "desvantagem_pericia", "pericia": "furtividade"}]},
    "cota_malha": {"id": "cota_malha", "nome": "uma cota de malha", "slot": "armadura", "tipoArmadura": "pesada", "caBase": 16, "agiMax": 0, "forcaMin": 13,
                   "efeitos": [{"tipo": "desvantagem_pericia", "pericia": "furtividade"}]},
    # Referências Fase 3 (Fase C7): as quatro armaduras do SRD 5.2 que faltavam.
    "acolchoada": {"id": "acolchoada", "nome": "uma armadura acolchoada", "slot": "armadura", "tipoArmadura": "leve", "caBase": 11, "agiMax": None, "forcaMin": 0,
                   "efeitos": [{"tipo": "desvantagem_pericia", "pericia": "furtividade"}]},
    "brunea": {"id": "brunea", "nome": "uma brunea", "slot": "armadura", "tipoArmadura": "media", "caBase": 14, "agiMax": 2, "forcaMin": 0,
               "efeitos": [{"tipo": "desvantagem_pericia", "pericia": "furtividade"}]},
    "cota_aneis": {"id": "cota_aneis", "nome": "uma cota de anéis", "slot": "armadura", "tipoArmadura": "pesada", "caBase": 14, "agiMax": 0, "forcaMin": 0,
                   "efeitos": [{"tipo": "desvantagem_pericia", "pericia": "furtividade"}]},
    "talas": {"id": "talas", "nome": "uma armadura de talas", "slot": "armadura", "tipoArmadura": "pesada", "caBase": 17, "agiMax": 0, "forcaMin": 15,
              "efeitos": [{"tipo": "desvantagem_pericia", "pericia": "furtividade"}]},
    "placas": {"id": "placas", "nome": "uma armadura de placas", "slot": "armadura", "tipoArmadura": "pesada", "caBase": 18, "agiMax": 0, "forcaMin": 15,
               "efeitos": [{"tipo": "desvantagem_pericia", "pericia": "furtividade"}]},
    # Peças mágicas do SRD 5.2 (efeitos traduzidos para os tipos que o motor aplica).
    "manto_protecao": {"id": "manto_protecao", "nome": "um manto de proteção", "slot": "manto",
                       "efeitos": [{"tipo": "ca", "bonus": 1}, {"tipo": "salvaguarda", "atributo": "todas", "bonus": 1}]},
    "botas_elficas": {"id": "botas_elficas", "nome": "um par de botas élficas", "slot": "pes",
                      "efeitos": [{"tipo": "vantagem_pericia", "pericia": "furtividade"}]},
    "luvas_ladrao": {"id": "luvas_ladrao", "nome": "um par de luvas de ladrão", "slot": "maos",
                     "efeitos": [{"tipo": "pericia", "pericia": "prestidigitacao", "bonus": 5}]},
    "anel_resistencia_fogo": {"id": "anel_resistencia_fogo", "nome": "um anel de resistência ao fogo", "slot": "acessorio",
                              "efeitos": [{"tipo": "resistencia", "dano": "fogo"}]},
    # Conjunto Vigia da Névoa (Porto de Véspera): seis peças com efeitos modestos próprios;
    # o conjunto soma bônus por quantidade de peças vestidas (ver CONJUNTOS).
    "elmo_vigia": {"id": "elmo_vigia", "nome": "o elmo do vigia", "slot": "cabeca", "conjunto": "vigia_nevoa",
                   "efeitos": [{"tipo": "pericia", "pericia": "percepcao", "bonus": 1}]},
    "couraca_vigia": {"id": "couraca_vigia", "nome": "a couraça do vigia", "slot": "armadura", "conjunto": "vigia_nevoa",
                      "tipoArmadura": "media", "caBase": 13, "agiMax": 2, "forcaMin": 0, "efeitos": []},
    "luvas_vigia": {"id": "luvas_vigia", "nome": "as luvas do vigia", "slot": "maos", "conjunto": "vigia_nevoa",
                    "efeitos": [{"tipo": "pericia", "pericia": "atletismo", "bonus": 1}]},
    "botas_vigia": {"id": "botas_vigia", "nome": "as botas do vigia", "slot": "pes", "conjunto": "vigia_nevoa",
                    "efeitos": [{"tipo": "pericia", "pericia": "sobrevivencia", "bonus": 1}]},
    "manto_vigia": {"id": "manto_vigia", "nome": "o manto do vigia", "slot": "manto", "conjunto": "vigia_nevoa",
                    "efeitos": [{"tipo": "salvaguarda", "atributo": "percepcao", "bonus": 1}]},
    "broquel_vigia": {"id": "broquel_vigia", "nome": "o broquel do vigia", "slot": "escudo", "conjunto": "vigia_nevoa", "bonusCA": 2},
    # Etapa 4 do plano de poderes: itens com os efeitos da Etapa 0 (nomes aprovados em docs/poderes.md).
    "anel_cinza_negra": {"id": "anel_cinza_negra", "nome": "o Anel de Cinza Negra", "slot": "acessorio",
                         "efeitos": [{"tipo": "bonus_ataque", "bonus": 2}, {"tipo": "maldicao", "custo_pv": 1}]},
    "saco_contador": {"id": "saco_contador", "nome": "o Saco do Contador", "slot": "acessorio",
                      "efeitos": [{"tipo": "espaco_mochila", "bonus": 10}]},
    # Referências Fase 3 (Fase C7): seis acessórios. Efeitos pequenos, dos tipos que o motor já aplica.
    "anel_resistencia_frio": {"id": "anel_resistencia_frio", "nome": "um anel de resistência ao frio", "slot": "acessorio",
                              "efeitos": [{"tipo": "resistencia", "dano": "frio"}]},
    "anel_resistencia_veneno": {"id": "anel_resistencia_veneno", "nome": "um anel de resistência ao veneno", "slot": "acessorio",
                                "efeitos": [{"tipo": "resistencia", "dano": "veneno"}]},
    "broche_anteparo": {"id": "broche_anteparo", "nome": "o Broche do Anteparo", "slot": "acessorio",
                        "efeitos": [{"tipo": "resistencia", "dano": "energia"}]},
    "pingente_batedor": {"id": "pingente_batedor", "nome": "o Pingente do Batedor", "slot": "acessorio",
                         "efeitos": [{"tipo": "pericia", "pericia": "sobrevivencia", "bonus": 2}]},
    "lente_relojoeiro": {"id": "lente_relojoeiro", "nome": "a Lente de Relojoeiro", "slot": "acessorio",
                         "efeitos": [{"tipo": "pericia", "pericia": "investigacao", "bonus": 2}]},
    "fita_da_promessa": {"id": "fita_da_promessa", "nome": "a Fita da Promessa", "slot": "acessorio",
                         "efeitos": [{"tipo": "salvaguarda", "atributo": "essencia", "bonus": 1}]},
    # Pacote de missões comprado (19/12/2026): o prêmio da Cripta de Khorval. Maça +1 pelos efeitos que o
    # motor já aplica (ataque e dano); o "eco de montanha" é a descrição, não um número novo.
    "martelo_khorval": {"id": "martelo_khorval", "nome": "o Martelo de Khorval", "slot": "arma",
                        "categoria": "simples", "dado": 6, "maestria": "enfraquecer", "tipoDano": "contundente", "propriedades": [],
                        "efeitos": [{"tipo": "bonus_ataque", "bonus": 1}, {"tipo": "bonus_dano", "bonus": 1}],
                        "catalogo": {"raridade": "raro", "origem": ["recompensa"],
                                     "descricao": "A maça de Khorval, o ferreiro que se selou sob Pedrasul. Bate como se a montanha empurrasse junto."}},
    "lamina_primeiro_rasgo": {"id": "lamina_primeiro_rasgo", "nome": "a Lâmina do Primeiro Rasgo", "slot": "arma",
                              "categoria": "simples", "dado": 8, "maestria": "acossar", "tipoDano": "cortante", "propriedades": ["acuidade"],
                              "escala": True, "feito": "primeiro_rasgo"},
}


def _pc(pid: str, nome: str, slot: str, conjunto: str, descricao: str, forma: str = "", efeitos: list | None = None, **mecanica) -> dict:
    """Peça de conjunto. A descrição e a forma (desenho no boneco) não têm efeito mecânico."""
    peca = {"id": pid, "nome": nome, "slot": slot, "conjunto": conjunto, "descricao": descricao, **mecanica}
    if slot != "escudo":
        peca["efeitos"] = list(efeitos or [])
    if forma:
        peca["forma"] = forma
    return peca


def _per(pericia: str, bonus: int = 1) -> dict:
    return {"tipo": "pericia", "pericia": pericia, "bonus": bonus}


def _salv(atributo: str, bonus: int = 1) -> dict:
    return {"tipo": "salvaguarda", "atributo": atributo, "bonus": bonus}


def _vant(pericia: str) -> dict:
    return {"tipo": "vantagem_pericia", "pericia": pericia}


def _resist(dano: str) -> dict:
    return {"tipo": "resistencia", "dano": dano}


_LEVE: dict[str, Any] = {"tipoArmadura": "leve", "agiMax": None, "forcaMin": 0}
_MEDIA: dict[str, Any] = {"tipoArmadura": "media", "agiMax": 2, "forcaMin": 0}

# Conjuntos básicos por estilo de luta. Cada peça tem um efeito pequeno (+1) e o conjunto completo
# soma bônus modestos. As peças respeitam a proficiência das classes de destino (ver vestivel_por).
_CONJUNTOS_BASICOS = [
    # Passo Velado (ninja): couro leve, tudo para não ser visto.
    _pc("capuz_velado", "o capuz velado", "cabeca", "passo_velado", "Capuz de pano escuro que apaga o rosto na penumbra.", "capuz", [_per("furtividade")]),
    _pc("gibao_velado", "o gibão velado", "armadura", "passo_velado", "Couro fino costurado em camadas que não rangem.", "", [], caBase=11, **_LEVE),
    _pc("luvas_veladas", "as luvas veladas", "maos", "passo_velado", "Dedos de pelica para soltar fivelas sem som.", "", [_per("prestidigitacao")]),
    _pc("tabis_velados", "os tabis velados", "pes", "passo_velado", "Sola dividida e macia: o chão quase não sente o peso.", "sandalias", [_per("acrobacia")]),
    _pc("faixa_velada", "a faixa velada", "manto", "passo_velado", "Faixa longa de seda negra que se confunde com a sombra.", "faixa", [_salv("agilidade")]),
    # Círculo de Giz (mago): sem armadura; foco no estudo e na vontade.
    _pc("chapeu_giz", "o chapéu de giz", "cabeca", "circulo_giz", "Chapéu pontudo com a aba manchada de giz e tinta.", "chapeu", [_per("arcano")]),
    _pc("manto_giz", "o manto de giz", "manto", "circulo_giz", "Manto bordado com círculos que o dono redesenha toda manhã.", "", [_salv("intelecto")]),
    _pc("luvas_giz", "as luvas de giz", "maos", "circulo_giz", "Luvas sem ponta nos dedos, para escrever runas no ar.", "", [_per("investigacao")]),
    _pc("sapatos_giz", "os sapatos de giz", "pes", "circulo_giz", "Sapatos de biblioteca que deixam pegadas de pó branco.", "sandalias", [_per("historia")]),
    _pc("anel_giz", "o anel de giz", "acessorio", "circulo_giz", "Aro de prata com um toco de giz encravado.", "anel", [_salv("essencia")]),
    # Punho Sereno (artes marciais): sem armadura nem escudo.
    _pc("faixa_serena", "a faixa de testa serena", "cabeca", "punho_sereno", "Faixa de algodão que segura o suor e a atenção.", "faixa", [_per("intuicao")]),
    _pc("ataduras_serenas", "as ataduras serenas", "maos", "punho_sereno", "Ataduras gastas de mil golpes no saco de areia.", "ataduras", [_per("atletismo")]),
    _pc("sandalias_serenas", "as sandálias serenas", "pes", "punho_sereno", "Palha trançada, leve o bastante para correr pelas paredes.", "sandalias", [_per("acrobacia")]),
    _pc("manto_sereno", "o manto de viagem sereno", "manto", "punho_sereno", "Manto curto de peregrino, remendado com cuidado.", "", [_salv("vigor")]),
    _pc("contas_serenas", "o colar de contas sereno", "acessorio", "punho_sereno", "Cento e oito contas de madeira, uma por respiração.", "colar", [_salv("essencia")]),
    # Bastião de Ferro (guerreiro de armadura pesada e escudo).
    _pc("elmo_bastiao", "o elmo do bastião", "cabeca", "bastiao_ferro", "Elmo fechado com viseira em grade.", "elmo_fechado", [_salv("vigor")]),
    _pc("cota_bastiao", "a cota do bastião", "armadura", "bastiao_ferro", "Malha de anéis grossos sob uma sobreveste com a torre do bastião.", "",
        [{"tipo": "desvantagem_pericia", "pericia": "furtividade"}], tipoArmadura="pesada", caBase=16, agiMax=0, forcaMin=13),
    _pc("manoplas_bastiao", "as manoplas do bastião", "maos", "bastiao_ferro", "Manoplas articuladas que não soltam o cabo.", "", [_per("atletismo")]),
    _pc("grevas_bastiao", "as grevas do bastião", "pes", "bastiao_ferro", "Grevas de ferro batido até o joelho.", "", [_salv("forca")]),
    _pc("escudo_bastiao", "o escudo do bastião", "escudo", "bastiao_ferro", "Escudo de brasão com a torre pintada em ocre.", "brasao", bonusCA=2),
    # Estepe Rubra (fúria): couro e peles, armadura média.
    _pc("elmo_chifres", "o elmo de chifres rubro", "cabeca", "estepe_rubra", "Elmo de couro coroado por dois chifres de auroque.", "chifres", [_per("intimidacao")]),
    _pc("gibao_rubro", "o gibão rubro", "armadura", "estepe_rubra", "Peles curtidas e tingidas de vermelho com raiz de garança.", "", [], caBase=12, **_MEDIA),
    _pc("bracadeiras_rubras", "as braçadeiras rubras", "maos", "estepe_rubra", "Couro cru amarrado do pulso ao cotovelo.", "ataduras", [_per("atletismo")]),
    _pc("botas_rubras", "as botas rubras", "pes", "estepe_rubra", "Botas forradas de pelo para a neve das estepes.", "", [_per("sobrevivencia")]),
    _pc("pele_rubra", "a pele de lobo rubra", "manto", "estepe_rubra", "Pele inteira de lobo, com a cabeça sobre o ombro.", "pele", [_salv("vigor")]),
    # Rastro Verde (caçador): couro leve e capas de mato.
    _pc("capuz_rastro", "o capuz do rastro", "cabeca", "rastro_verde", "Capuz verde-musgo com a borda desfiada como folhagem.", "capuz", [_per("percepcao")]),
    _pc("couraca_rastro", "a couraça do rastro", "armadura", "rastro_verde", "Couro batido com placas de casca de carvalho.", "", [], caBase=12, **_LEVE),
    _pc("luvas_rastro", "as luvas do rastro", "maos", "rastro_verde", "Luvas de falcoeiro com o polegar reforçado.", "", [_per("adestrar_animais")]),
    _pc("botas_rastro", "as botas do rastro", "pes", "rastro_verde", "Botas de cano alto que não guardam lama.", "", [_per("sobrevivencia")]),
    _pc("capa_rastro", "a capa do rastro", "manto", "rastro_verde", "Capa de mato trançado: deitado, você vira moita.", "", [_per("furtividade")]),
    # Lume Votivo (devoto): malha média e escudo com o símbolo.
    _pc("mitra_lume", "a mitra do lume", "cabeca", "lume_votivo", "Mitra baixa com uma chama bordada em fio de ouro.", "mitra", [_per("crencas")]),
    _pc("cota_lume", "a cota do lume", "armadura", "lume_votivo", "Camisão de malha sob uma túnica branca de vigília.", "", [], caBase=13, **_MEDIA),
    _pc("luvas_lume", "as luvas do lume", "maos", "lume_votivo", "Luvas de linho que cheiram a óleo de unção.", "", [_per("medicina")]),
    _pc("sandalias_lume", "as sandálias do lume", "pes", "lume_votivo", "Sandálias de romeiro, gastas de procissão.", "sandalias", [_salv("vigor")]),
    _pc("escudo_lume", "o escudo do lume", "escudo", "lume_votivo", "Escudo redondo com uma lamparina pintada no centro.", "", bonusCA=2),
    _pc("simbolo_lume", "o símbolo do lume", "acessorio", "lume_votivo", "Lamparina de latão do tamanho de um polegar, pendurada no pescoço.", "colar", [_per("intuicao")]),
    # Palco Dourado (ídolo): roupa de cena, couro leve.
    _pc("chapeu_palco", "o chapéu de plumas do palco", "cabeca", "palco_dourado", "Aba larga e uma pluma que a plateia segue com os olhos.", "plumas", [_per("atuacao")]),
    _pc("gibao_palco", "o gibão do palco", "armadura", "palco_dourado", "Couro acolchoado com botões dourados que brilham sob a ribalta.", "", [], caBase=11, **_LEVE),
    _pc("luvas_palco", "as luvas do palco", "maos", "palco_dourado", "Luvas brancas de mágico: o truque está sempre na outra mão.", "", [_per("prestidigitacao")]),
    _pc("botas_palco", "as botas do palco", "pes", "palco_dourado", "Botas de salto que marcam o compasso.", "", [_per("acrobacia")]),
    _pc("capa_palco", "a capa do palco", "manto", "palco_dourado", "Capa forrada de cetim que gira com estilo.", "", [_per("persuasao")]),
    # Brigada do Fogão (cozinheiro de batalha): couro leve de cozinha.
    _pc("touca_brigada", "a touca da brigada", "cabeca", "brigada_fogao", "Touca alta e engomada; ninguém discute com ela.", "touca", [_per("sobrevivencia")]),
    _pc("avental_brigada", "o avental da brigada", "armadura", "brigada_fogao", "Avental de couro grosso, com marcas de faca e de brasa.", "avental", [], caBase=11, **_LEVE),
    _pc("luvas_brigada", "as luvas de forno da brigada", "maos", "brigada_fogao", "Luvas acolchoadas que seguram panela quente sem reclamar.", "", [_per("medicina")]),
    _pc("tamancos_brigada", "os tamancos da brigada", "pes", "brigada_fogao", "Tamancos de madeira que não escorregam em chão engordurado.", "", [_per("atletismo")]),
    _pc("lenco_brigada", "o lenço da brigada", "acessorio", "brigada_fogao", "Lenço no pescoço para o suor e para as receitas.", "colar", [_per("intuicao")]),
    # Engenho de Latão (artífice e alquimista): couro leve cheio de bolsos.
    _pc("oculos_engenho", "os óculos do engenho", "cabeca", "engenho_latao", "Óculos de latão com lentes que trocam de aumento.", "oculos", [_per("investigacao")]),
    _pc("colete_engenho", "o colete do engenho", "armadura", "engenho_latao", "Colete de couro com vinte e três bolsos, todos cheios.", "", [], caBase=11, **_LEVE),
    _pc("luvas_engenho", "as luvas do engenho", "maos", "engenho_latao", "Luvas de couro fino com pontas de cobre.", "", [_per("prestidigitacao")]),
    _pc("botas_engenho", "as botas do engenho", "pes", "engenho_latao", "Botas com biqueira de aço e ferramentas no cano.", "", [_per("atletismo")]),
    _pc("engrenagem_engenho", "a engrenagem do engenho", "acessorio", "engenho_latao", "Engrenagem de latão que nunca para de girar.", "colar", [_per("arcano")]),
]
EQUIPMENT.update({peca["id"]: peca for peca in _CONJUNTOS_BASICOS})

# Conjunto novo da Etapa 4 (Rasgo): forjado nas caçadas das dungeons, liga com os itens de porta e mapa.
_CONJUNTO_LIMIAR = [
    _pc("capuz_limiar", "o capuz do limiar", "cabeca", "vigilia_limiar", "Capuz que escuta portas antes de abri-las.", "capuz", [_per("percepcao")]),
    _pc("luvas_limiar", "as luvas do limiar", "maos", "vigilia_limiar", "Luvas que sentem a fechadura do outro lado.", "", [_per("prestidigitacao")]),
    _pc("botas_limiar", "as botas do limiar", "pes", "vigilia_limiar", "Botas de quem atravessa corredores que mudam.", "", [_per("furtividade")]),
    _pc("manto_limiar", "o manto do limiar", "manto", "vigilia_limiar", "Manto costurado com retalhos de mapas.", "", [_salv("agilidade")]),
    _pc("chaveiro_limiar", "o chaveiro do limiar", "acessorio", "vigilia_limiar", "Argola de chaves que não abrem nada daqui.", "colar", [_per("investigacao")]),
]
EQUIPMENT.update({peca["id"]: peca for peca in _CONJUNTO_LIMIAR})

# Fase 1 do plano de conteúdo: recompensas das Sagas 2 e 3. Só vêm da história (nunca da loja).
# Vestes do Compasso (A Colmeia de Bronze): uma peça por ato, do III ao VI.
_CONJUNTO_COMPASSO = [
    _pc("chapeu_compasso", "o chapéu do compasso", "cabeca", "vestes_compasso",
        "Aba de feltro com um ponteiro costurado: quem usa conta os segundos sem querer.", "chapeu", [_per("investigacao")]),
    _pc("luvas_compasso", "as luvas do compasso", "maos", "vestes_compasso",
        "Luvas de relojoeiro, finas nas pontas, gastas de tanto dar corda.", "", [_per("prestidigitacao")]),
    _pc("botas_compasso", "as botas do compasso", "pes", "vestes_compasso",
        "Solas de bronze que batem no chão no ritmo de um metrônomo.", "", [_per("acrobacia")]),
    _pc("casaco_compasso", "o casaco do compasso", "manto", "vestes_compasso",
        "Casaco da Casa das Horas, forrado com mostradores parados.", "", [_salv("agilidade")]),
]
EQUIPMENT.update({peca["id"]: peca for peca in _CONJUNTO_COMPASSO})
# Fase C4: recompensas das 5 sagas novas. Só vêm da história (nunca da loja). A raridade marca a coleção,
# não o número: cada peça dá +1 numa perícia ou salvaguarda, como os conjuntos das Sagas 2 e 3.
# Malha de Urdume (O Cerco de Urdume): uma peça por ato, do III ao VI.
_CONJUNTO_URDUME = [
    _pc("capuz_urdume", "o capuz de urdume", "cabeca", "malha_urdume",
        "Capuz tricotado com linha da muralha: abafa o barulho de quem anda por perto.", "capuz", [_per("percepcao")]),
    _pc("luvas_urdume", "as luvas de urdume", "maos", "malha_urdume",
        "Luvas de tecelã, com a ponta dos dedos gasta de puxar fio.", "", [_per("prestidigitacao")]),
    _pc("botas_urdume", "as botas de urdume", "pes", "malha_urdume",
        "Botas forradas de lã da Planície Cardada: não deixam rastro na lã.", "", [_per("sobrevivencia")]),
    _pc("manto_urdume", "o manto de urdume", "manto", "malha_urdume",
        "Retalho da muralha desfeita, costurado em manto: ainda está morno.", "", [_salv("vigor")]),
]
EQUIPMENT.update({peca["id"]: peca for peca in _CONJUNTO_URDUME})
# Arremate do Avesso (O Avesso da Costura): uma peça por ato, do III ao VI.
_CONJUNTO_ARREMATE_AVESSO = [
    _pc("luvas_avesso", "as luvas do avesso", "maos", "arremate_avesso",
        "Luvas costuradas do lado de dentro, com a régua torta da aprendiz presa no punho.", "", [_per("intuicao")]),
    _pc("capuz_avesso", "o capuz do avesso", "cabeca", "arremate_avesso",
        "Capuz de linha preta tirado do banquete sem fim, que nunca fica com fome de nada.", "", [_per("percepcao")]),
    _pc("botas_avesso", "as botas do avesso", "pes", "arremate_avesso",
        "Botas com o solado no avesso, que pisam o chão de Véspera e o do Avesso ao mesmo tempo.", "", [_per("furtividade")]),
    _pc("manto_avesso", "o manto do avesso", "manto", "arremate_avesso",
        "Manto com a costura à mostra e um ponto solto no meio, que ninguém conseguiu arrematar.", "", [_salv("percepcao")]),
]
EQUIPMENT.update({peca["id"]: peca for peca in _CONJUNTO_ARREMATE_AVESSO})
# Relicário das Eras (As Seis Eras de Véspera): uma peça por ato, do III ao VI.
_CONJUNTO_RELICARIO_ERAS = [
    _pc("diadema_eras", "o diadema das eras", "cabeca", "relicario_eras",
        "Diadema de palha trançada da fundação, com uma conta de cinza do fim presa no meio.", "", [_per("historia")]),
    _pc("luvas_eras", "as luvas das eras", "maos", "relicario_eras",
        "Luvas de arquivista que não deixam marca em papel de nenhuma época.", "", [_per("investigacao")]),
    _pc("botas_eras", "as botas das eras", "pes", "relicario_eras",
        "Botas com a sola gasta em três séculos de escada da Torre do Relógio Partido.", "", [_per("acrobacia")]),
    _pc("manto_eras", "o manto das eras", "manto", "relicario_eras",
        "Manto de arquivista do último dia, com o forro bordado de datas que ainda não chegaram.", "", [_salv("essencia")]),
]
EQUIPMENT.update({peca["id"]: peca for peca in _CONJUNTO_RELICARIO_ERAS})
# Traje de Vidro Soprado (O Herdeiro da Areia Lenta): uma peça por ato, do III ao VI.
_CONJUNTO_TRAJE_VIDRO_SOPRADO = [
    _pc("lenco_vidro_soprado", "o lenço de vidro soprado", "cabeca", "traje_vidro_soprado",
        "Lenço de deserto com contas de vidro de tempo costuradas na barra: elas tilintam antes do vento mudar.", "", [_per("percepcao")]),
    _pc("luvas_vidro_soprado", "as luvas de vidro soprado", "maos", "traje_vidro_soprado",
        "Luvas de soprador de vidro, com a palma queimada e os dedos ágeis.", "", [_per("prestidigitacao")]),
    _pc("sandalias_vidro_soprado", "as sandálias de vidro soprado", "pes", "traje_vidro_soprado",
        "Sandálias dos Errantes: não afundam na areia lenta nem fazem barulho nela.", "", [_per("furtividade")]),
    _pc("manto_vidro_soprado", "o manto de vidro soprado", "manto", "traje_vidro_soprado",
        "Manto cor de duna, com um caco de ampulheta no fecho que nunca termina de escorrer.", "", [_salv("agilidade")]),
]
EQUIPMENT.update({peca["id"]: peca for peca in _CONJUNTO_TRAJE_VIDRO_SOPRADO})
# Vestes do Chamado (As Fendas do Chamado): uma peça por ato, do III ao VI.
_CONJUNTO_VESTES_CHAMADO = [
    _pc("capuz_chamado", "o capuz do chamado", "cabeca", "vestes_chamado",
        "Capuz cinzento de forro costurado à mão: dentro dele, a voz das tarefas soa mais baixa.", "", [_per("percepcao")]),
    _pc("luvas_chamado", "as luvas do chamado", "maos", "vestes_chamado",
        "Luvas sem carimbo, de couro fino, para desfazer o nó de uma fenda sem tremer.", "", [_per("prestidigitacao")]),
    _pc("botas_chamado", "as botas do chamado", "pes", "vestes_chamado",
        "Botas com pó de pedreira na sola: as sentinelas de pedra não ouvem quem as calça.", "", [_per("furtividade")]),
    _pc("manto_chamado", "o manto do chamado", "manto", "vestes_chamado",
        "Manto de caçador sem rank, com três linhas riscadas bordadas no forro, uma por tarefa do dia.", "", [_salv("essencia")]),
]
EQUIPMENT.update({peca["id"]: peca for peca in _CONJUNTO_VESTES_CHAMADO})
# Avental da Têmpera (Os Herdeiros do Inverno Parado): uma peça por ato, do III ao VI.
_CONJUNTO_AVENTAL_TEMPERA = [
    _pc("touca_tempera", "a touca da têmpera", "cabeca", "avental_tempera",
        "Touca de couro de herdeiro, chamuscada na aba: a marca da bigorna esquenta perto de metal mal forjado.", "", [_per("investigacao")]),
    _pc("luvas_tempera", "as luvas da têmpera", "maos", "avental_tempera",
        "Luvas grossas de forja que seguram ferro em brasa e gelo do Vale Parado sem queimar.", "", [_per("atletismo")]),
    _pc("botas_tempera", "as botas da têmpera", "pes", "avental_tempera",
        "Botas com cravos de rebite na sola: não escorregam na Ponte de Gelo.", "", [_per("sobrevivencia")]),
    _pc("avental_tempera_peca", "o avental da têmpera", "manto", "avental_tempera",
        "Avental de herdeiro da Casa, com a bigorna da linhagem bordada a fio de cobre no peito.", "", [_salv("vigor")]),
]
EQUIPMENT.update({peca["id"]: peca for peca in _CONJUNTO_AVENTAL_TEMPERA})
# Arnês do Fio Rubro (A Coroa de Ferrugem): uma peça por ato, do III ao VI.
_CONJUNTO_ARNES_FIO_RUBRO = [
    _pc("elmo_fio_rubro", "o elmo do fio rubro", "cabeca", "arnes_fio_rubro",
        "Elmo da Companhia com uma fita vermelha amarrada na viseira, uma por batalha vencida.", "", [_per("intimidacao")]),
    _pc("bracadeiras_fio_rubro", "as braçadeiras do fio rubro", "maos", "arnes_fio_rubro",
        "Braçadeiras de couro tingido, gastas onde a lança encosta.", "", [_per("atletismo")]),
    _pc("grevas_fio_rubro", "as grevas do fio rubro", "pes", "arnes_fio_rubro",
        "Grevas de marcha que já cruzaram todos os vales do Gume.", "", [_per("sobrevivencia")]),
    _pc("capa_fio_rubro", "a capa do fio rubro", "manto", "arnes_fio_rubro",
        "Capa vermelha da Companhia, remendada com fio de cada soldado que caiu.", "", [_salv("forca")]),
]
EQUIPMENT.update({peca["id"]: peca for peca in _CONJUNTO_ARNES_FIO_RUBRO})
EQUIPMENT.update({
    # A Cidade Sem Retrato, Ato II: armadura leve que borra o contorno de quem a veste.
    "gibao_borrao": {"id": "gibao_borrao", "nome": "o Gibão de Borrão", "slot": "armadura", "tipoArmadura": "leve",
                     "caBase": 11, "agiMax": None, "forcaMin": 0,
                     "efeitos": [{"tipo": "vantagem_pericia", "pericia": "furtividade"},
                                 {"tipo": "desvantagem_pericia", "pericia": "intimidacao"}]},
    # Os Herdeiros do Inverno Parado, Ato VI: uma lasca da Brasa. Protege do frio, mas brilha no escuro.
    "lasca_brasa": {"id": "lasca_brasa", "nome": "a Lasca da Brasa que Não Esfria", "slot": "acessorio",
                    "efeitos": [{"tipo": "resistencia", "dano": "frio"},
                                {"tipo": "desvantagem_pericia", "pericia": "furtividade"}]},
    # O Dia em que Véspera Caiu, Ato VI: o elmo de Ivo. A força pura perde o fio nele (como o Broche do Anteparo),
    # mas quem o usa não é reconhecido.
    "elmo_sem_rosto": {"id": "elmo_sem_rosto", "nome": "o Elmo sem Rosto", "slot": "acessorio",
                       "efeitos": [{"tipo": "resistencia", "dano": "energia"},
                                   {"tipo": "desvantagem_pericia", "pericia": "persuasao"}]},
    # A Cidade Sem Retrato, Ato V: o item amaldiçoado com preço. Só pesa em quem o veste.
    "moldura_prende": {"id": "moldura_prende", "nome": "a Moldura que Prende", "slot": "acessorio",
                       "efeitos": [{"tipo": "vantagem_pericia", "pericia": "enganacao"}, {"tipo": "maldicao", "custo_pv": 1}]},
})

# Conjuntos: bônus cumulativos por quantidade de peças vestidas (2, 4, 6...). Misturar
# peças de conjuntos diferentes é permitido; só conta o que está equipado.
CONJUNTOS: dict[str, Any] = {
    "vigia_nevoa": {
        "id": "vigia_nevoa", "pensadoPara": ["sentinela", "cacador"],
        "nome": "Vigia da Névoa",
        "raridade": "raro",
        "descricao": "Equipamento dos vigias do cais de Véspera, feito para enxergar através da névoa.",
        "bonus": {
            2: [{"tipo": "pericia", "pericia": "percepcao", "bonus": 1}],
            4: [{"tipo": "vantagem_pericia", "pericia": "percepcao"}],
            6: [{"tipo": "ca", "bonus": 1}],
        },
    },
    "vigilia_limiar": {"id": "vigilia_limiar", "pensadoPara": ["sombra", "cacador"], "nome": "Vigília do Limiar", "raridade": "raro",
                       "descricao": "Peças das caçadas nas masmorras do Rasgo: para quem abre portas que não deviam existir.",
                       "bonus": {2: [_per("investigacao")], 4: [_vant("percepcao")], 5: [{"tipo": "ca", "bonus": 1}]}},
    "passo_velado": {"id": "passo_velado", "pensadoPara": ["sombra"], "nome": "Passo Velado", "raridade": "incomum",
                     "descricao": "Roupas de quem entra sem bater e sai sem ser visto.",
                     "bonus": {2: [_per("furtividade")], 4: [_vant("furtividade")], 5: [{"tipo": "ca", "bonus": 1}]}},
    "circulo_giz": {"id": "circulo_giz", "pensadoPara": ["grimorista", "desperto", "invocador"], "nome": "Círculo de Giz", "raridade": "incomum",
                    "descricao": "Traje de estudo dos magos que desenham a magia antes de soltá-la.",
                    "bonus": {2: [_per("arcano")], 4: [_vant("arcano")], 5: [{"tipo": "ca", "bonus": 1}]}},
    "punho_sereno": {"id": "punho_sereno", "pensadoPara": ["punho_de_aura"], "nome": "Punho Sereno", "raridade": "incomum",
                     "descricao": "Veste de monastério: nada pesa, nada prende o movimento.",
                     "bonus": {2: [_per("acrobacia")], 4: [_vant("atletismo")], 5: [{"tipo": "ca", "bonus": 1}]}},
    "bastiao_ferro": {"id": "bastiao_ferro", "pensadoPara": ["sentinela", "espadachim"], "nome": "Bastião de Ferro", "raridade": "incomum",
                      "descricao": "Ferro dos guardiões de muralha: segurar a linha já é a vitória.",
                      "bonus": {2: [_per("intimidacao")], 4: [_vant("atletismo")], 5: [_salv("vigor")]}},
    "estepe_rubra": {"id": "estepe_rubra", "pensadoPara": ["furioso"], "nome": "Estepe Rubra", "raridade": "incomum",
                     "descricao": "Couro e pele das tribos que lutam no vento gelado.",
                     "bonus": {2: [_per("intimidacao")], 4: [_resist("frio")], 5: [_salv("vigor")]}},
    "rastro_verde": {"id": "rastro_verde", "pensadoPara": ["cacador"], "nome": "Rastro Verde", "raridade": "incomum",
                     "descricao": "Equipamento de quem segue pegadas por dias sem perder a trilha.",
                     "bonus": {2: [_per("natureza")], 4: [_vant("sobrevivencia")], 5: [_salv("percepcao")]}},
    "lume_votivo": {"id": "lume_votivo", "pensadoPara": ["devoto"], "nome": "Lume Votivo", "raridade": "incomum",
                    "descricao": "Paramentos dos que guardam a chama acesa a noite inteira.",
                    "bonus": {2: [_per("crencas")], 4: [_resist("necrotico")], 6: [_salv("essencia")]}},
    "palco_dourado": {"id": "palco_dourado", "pensadoPara": ["idolo"], "nome": "Palco Dourado", "raridade": "incomum",
                      "descricao": "Figurino de quem transforma qualquer praça num teatro.",
                      "bonus": {2: [_per("atuacao")], 4: [_vant("persuasao")], 5: [_salv("essencia")]}},
    "brigada_fogao": {"id": "brigada_fogao", "pensadoPara": ["cozinheiro_de_batalha"], "nome": "Brigada do Fogão", "raridade": "incomum",
                      "descricao": "Uniforme de cozinha de campanha: brasa, faca e panela no fogo.",
                      "bonus": {2: [_per("sobrevivencia")], 4: [_resist("fogo")], 5: [_salv("vigor")]}},
    "vestes_compasso": {"id": "vestes_compasso", "pensadoPara": ["artifice", "sombra"], "nome": "Vestes do Compasso", "raridade": "raro",
                        "soHistoria": True,
                        "descricao": "Roupas de quem marca o tempo do grupo: ninguém começa a luta antes de você.",
                        "bonus": {2: [{"tipo": "iniciativa", "bonus": 1}],
                                  4: [{"tipo": "iniciativa", "bonus": 1}, _vant("investigacao")]}},
    "malha_urdume": {"id": "malha_urdume", "pensadoPara": ["sentinela", "cacador"], "nome": "Malha de Urdume", "raridade": "raro",
                     "soHistoria": True,
                     "descricao": "Lã da muralha de Urdume: quem a veste aguenta o que desfia os outros.",
                     "bonus": {2: [_salv("vigor")], 4: [_resist("necrotico"), _vant("sobrevivencia")]}},
    "arnes_fio_rubro": {"id": "arnes_fio_rubro", "pensadoPara": ["espadachim", "furioso"], "nome": "Arnês do Fio Rubro", "raridade": "raro",
                     "soHistoria": True,
                     "descricao": "O arnês de quem marchou com a Companhia: pesa menos quando se luta ao lado de alguém.",
                     "bonus": {2: [_salv("forca")], 4: [_resist("frio"), _vant("atletismo")]}},
    "vestes_chamado": {"id": "vestes_chamado", "pensadoPara": ["invocador", "sombra"], "nome": "Vestes do Chamado", "raridade": "raro",
                     "soHistoria": True,
                     "descricao": "Roupas de quem fecha fendas sem rank: a voz das tarefas fala mais baixo, e as portas abrem mais perto.",
                     "bonus": {2: [_salv("percepcao")], 4: [_resist("necrotico"), _vant("percepcao")]}},
    "avental_tempera": {"id": "avental_tempera", "pensadoPara": ["sentinela", "espadachim"], "nome": "Avental da Têmpera", "raridade": "raro",
                     "soHistoria": True,
                     "descricao": "Roupas de herdeiro da Casa: o frio do Vale Parado demora a entrar, e o metal fala com quem as veste.",
                     "bonus": {2: [_salv("vigor")], 4: [_resist("frio"), _vant("investigacao")]}},
    "traje_vidro_soprado": {"id": "traje_vidro_soprado", "pensadoPara": ["sombra", "desperto"], "nome": "Traje de Vidro Soprado", "raridade": "epico",
                     "soHistoria": True,
                     "descricao": "Roupas dos Errantes, com contas de vidro de tempo: quem as veste nunca chega atrasado.",
                     "bonus": {2: [{"tipo": "iniciativa", "bonus": 1}], 4: [_resist("psiquico"), _vant("intuicao")]}},
    "relicario_eras": {"id": "relicario_eras", "pensadoPara": ["grimorista", "exorcista"], "nome": "Relicário das Eras", "raridade": "epico",
                     "soHistoria": True,
                     "descricao": "Peças de quatro épocas de Véspera, que só combinam em quem viajou entre elas.",
                     "bonus": {2: [_salv("intelecto")], 4: [_resist("necrotico"), _vant("historia")]}},
    "arremate_avesso": {"id": "arremate_avesso", "pensadoPara": ["sentinela", "devoto"], "nome": "Arremate do Avesso", "raridade": "epico",
                     "soHistoria": True,
                     "descricao": "Peças costuradas pelo lado de dentro, que só fecham em quem desceu ao Avesso e voltou.",
                     "bonus": {2: [_salv("essencia")], 4: [_resist("psiquico"), _vant("intuicao")]}},
    "engenho_latao": {"id": "engenho_latao", "pensadoPara": ["artifice", "alquimista"], "nome": "Engenho de Latão", "raridade": "incomum",
                      "descricao": "Traje de oficina: cada bolso guarda uma ferramenta e uma ideia.",
                      "bonus": {2: [_per("investigacao")], 4: [_resist("acido")], 5: [_salv("intelecto")]}},
}


def pecas_do_conjunto(conjunto_id: str) -> list[dict]:
    return [item for item in EQUIPMENT.values() if item.get("conjunto") == conjunto_id]


def vestivel_por(conjunto_id: str) -> list[str]:
    """Classes que vestem o conjunto inteiro (derivado da proficiência; Força mínima não conta)."""
    pecas = pecas_do_conjunto(conjunto_id)
    return [classe for classe in PROFICIENCIAS
            if pecas and all(not requisito_para_equipar(peca, classe, {"forca": 20}) for peca in pecas)]


def conjuntos_vestidos(world: dict) -> dict[str, int]:
    """Quantas peças de cada conjunto estão equipadas (cada slot conta uma vez)."""
    contagem: dict[str, int] = {}
    for slot in SLOT_NAMES:
        item = equipped_item(world, slot)
        if item and item.get("conjunto"):
            contagem[item["conjunto"]] = contagem.get(item["conjunto"], 0) + 1
    return contagem


def bonus_de_conjunto(world: dict) -> list[tuple[str, dict]]:
    """(rótulo, efeito) dos bônus ativos; recalculado a cada consulta, nunca guardado."""
    ativos: list[tuple[str, dict]] = []
    for conjunto_id, pecas in conjuntos_vestidos(world).items():
        conjunto = CONJUNTOS.get(conjunto_id)
        if not conjunto:
            continue
        for limiar, efeitos in sorted(conjunto["bonus"].items()):
            if pecas >= limiar:
                ativos.extend((f"{conjunto['nome']} ({limiar} peças)", efeito) for efeito in efeitos)
    return ativos


def progresso_conjuntos(world: dict) -> list[dict]:
    """Para a tela: conjuntos com alguma peça equipada ou na mochila."""
    from app.engine.effects import descrever_efeito

    vestidos = conjuntos_vestidos(world)
    na_mochila = {EQUIPMENT[item_id(nome)].get("conjunto") for nome in world.get("inventario") or [] if item_id(nome) in EQUIPMENT}
    resultado = []
    for conjunto_id, conjunto in CONJUNTOS.items():
        if conjunto_id not in vestidos and conjunto_id not in na_mochila:
            continue
        pecas = vestidos.get(conjunto_id, 0)
        from app.engine.sheet import NOMES_CLASSES

        resultado.append({
            "id": conjunto_id,
            "nome": conjunto["nome"],
            "descricao": conjunto["descricao"],
            "pensadoPara": [NOMES_CLASSES.get(c, c) for c in conjunto.get("pensadoPara") or []],
            "vestidas": pecas,
            "total": len(pecas_do_conjunto(conjunto_id)),
            "bonus": [
                {"pecas": limiar, "ativo": pecas >= limiar, "efeitosTexto": [descrever_efeito(e) for e in efeitos]}
                for limiar, efeitos in sorted(conjunto["bonus"].items())
            ],
        })
    return resultado

TIPOS_ARMADURA: dict[str, Any] = {"leve": "Leve", "media": "Média", "pesada": "Pesada", "arcana": "Arcana", "especial": "Especial"}

# Proficiência por classe (SRD 5.2, classe equivalente): armas e armaduras que a classe sabe usar.
# "marcial_leve"/"marcial_acuidade": só armas marciais com essa propriedade. Itens extras por classe
# preservam o kit inicial já entregue (ex.: a besta pesada do Artífice).
PROFICIENCIAS: dict[str, Any] = {
    "espadachim": {"armas": {"simples", "marcial"}, "armaduras": {"leve", "media", "pesada"}, "escudo": True},
    "furioso": {"armas": {"simples", "marcial"}, "armaduras": {"leve", "media"}, "escudo": True},
    "sentinela": {"armas": {"simples", "marcial"}, "armaduras": {"leve", "media", "pesada"}, "escudo": True},
    "cacador": {"armas": {"simples", "marcial"}, "armaduras": {"leve", "media"}, "escudo": True},
    "sombra": {"armas": {"simples", "marcial_acuidade", "marcial_leve"}, "armaduras": {"leve"}, "escudo": False},
    "punho_de_aura": {"armas": {"simples", "marcial_leve"}, "armaduras": set(), "escudo": False},
    "exorcista": {"armas": {"simples"}, "armaduras": {"leve"}, "escudo": False},
    "grimorista": {"armas": {"simples"}, "armaduras": set(), "escudo": False},
    "desperto": {"armas": {"simples"}, "armaduras": set(), "escudo": False},
    "alquimista": {"armas": {"simples"}, "armaduras": {"leve", "media"}, "escudo": True},
    "artifice": {"armas": {"simples"}, "armaduras": {"leve", "media"}, "escudo": True, "extras": {"besta_pesada"}},
    "invocador": {"armas": {"simples"}, "armaduras": {"leve", "media"}, "escudo": True},
    "devoto": {"armas": {"simples"}, "armaduras": {"leve", "media"}, "escudo": True},
    "idolo": {"armas": {"simples"}, "armaduras": {"leve"}, "escudo": False},
    "cozinheiro_de_batalha": {"armas": {"simples"}, "armaduras": {"leve", "media"}, "escudo": False},
}


def requisito_para_equipar(item: dict, class_id: str = "", attributes: dict | None = None) -> str:
    """Motivo pelo qual a ficha NÃO pode equipar o item ('' = pode). Sem classe informada, não restringe."""
    if not class_id or class_id not in PROFICIENCIAS:
        return ""
    prof = PROFICIENCIAS[class_id]
    if item["id"] in prof.get("extras", set()):
        return ""
    slot = item["slot"]
    if slot in {"arma", "distancia"}:
        categoria = item.get("categoria") or "simples"
        if categoria in prof["armas"]:
            return ""
        props = set(item.get("propriedades") or [])
        if categoria == "marcial" and (("marcial_leve" in prof["armas"] and "leve" in props)
                                       or ("marcial_acuidade" in prof["armas"] and "acuidade" in props)):
            return ""
        return f"A classe não tem proficiência em armas {'marciais' if categoria == 'marcial' else 'simples'} como essa."
    if slot == "escudo":
        return "" if prof["escudo"] else "A classe não tem proficiência com escudos."
    if slot == "armadura":
        tipo = item.get("tipoArmadura")
        if tipo not in prof["armaduras"]:
            return f"A classe não tem proficiência em armadura {TIPOS_ARMADURA.get(tipo or '', tipo or '').lower()}."
        forca = int((attributes or {}).get("forca", 10))
        if forca < int(item.get("forcaMin") or 0):
            return f"Exige Força {item['forcaMin']} (a ficha tem {forca})."
    return ""

def requisito_atendido(item: dict, chave: str, class_id: str = "", attributes: dict | None = None) -> bool | None:
    """Para a tela: se a ficha atende um requisito do item (chave de items._requisitos). None = não se aplica."""
    prof = PROFICIENCIAS.get(class_id)
    if not prof or chave not in {"arma", "armadura", "escudo", "forca"}:
        return None
    if chave == "forca":
        return int((attributes or {}).get("forca", 10)) >= int(item.get("forcaMin") or 0)
    if chave == "armadura":
        return item["id"] in prof.get("extras", set()) or item.get("tipoArmadura") in prof["armaduras"]
    return not requisito_para_equipar(item, class_id, attributes)  # arma e escudo: só a proficiência


def _texto_armas(prof: dict) -> str:
    armas = prof["armas"]
    if "marcial" in armas:
        texto = "Simples e marciais"
    else:
        parciais = [nome for chave, nome in (("marcial_acuidade", "Acuidade"), ("marcial_leve", "Leve")) if chave in armas]
        texto = (f"Simples e só as marciais com {' ou '.join(parciais)}" if parciais
                 else "Simples (marciais não)")
    extras = [EQUIPMENT[i]["nome"] for i in sorted(prof.get("extras", set())) if i in EQUIPMENT]
    return texto + (f"; exceção: {', '.join(extras)}" if extras else "")


def descrever_proficiencias(class_id: str) -> list[dict]:
    """Para a ficha: armas, armaduras e escudo que a classe sabe usar, em texto pronto."""
    prof = PROFICIENCIAS.get(class_id)
    if not prof:
        return []
    armaduras = [TIPOS_ARMADURA[t] for t in ("leve", "media", "pesada") if t in prof["armaduras"]]
    texto_armaduras = (", ".join(armaduras[:-1]) + " e " + armaduras[-1] if len(armaduras) > 1 else "".join(armaduras)) or "Nenhuma"
    return [
        {"id": "armas", "nome": "Armas", "valor": _texto_armas(prof)},
        {"id": "armaduras", "nome": "Armaduras", "valor": texto_armaduras.capitalize()},
        {"id": "escudo", "nome": "Escudo", "valor": "Sim" if prof["escudo"] else "Não"},
    ]


# Itens mágicos do SRD 5.2.1, Etapa 1: Parte 1 (app/engine/itens_srd.py) e Parte 2 (app/engine/itens_srd_raros.py).
from app.engine import itens_srd as _itens_srd  # noqa: E402
from app.engine import itens_srd_raros as _itens_raros  # noqa: E402
from app.engine import itens_srd_epicos as _itens_epicos  # noqa: E402
from app.engine import itens_srd_lendarios as _itens_lendarios  # noqa: E402
from app.engine import itens_srd_armas as _itens_armas  # noqa: E402
from app import dados_missoes as _dados_missoes  # noqa: E402

EQUIPMENT.update(_itens_srd.montar(EQUIPMENT))
EQUIPMENT.update(_itens_raros.montar(EQUIPMENT))
EQUIPMENT.update(_itens_epicos.montar(EQUIPMENT))  # Parte 3: os épicos (caem na conclusão; app/achado_epico.py)
EQUIPMENT.update(_itens_lendarios.montar(EQUIPMENT))  # Parte 4: os lendários (achado de rank A e S)
EQUIPMENT.update(_itens_armas.montar(EQUIPMENT))  # Etapa 2, Parte A: as armas do SRD que faltavam
for _pid, _srd in {**_itens_srd.JA_EXISTEM, **_itens_raros.JA_EXISTEM, **_itens_epicos.JA_EXISTEM,
                   **_itens_lendarios.JA_EXISTEM}.items():
    if _pid in EQUIPMENT:
        EQUIPMENT[_pid]["origem_srd"] = f"magic-items:{_srd}"

# Itens de recompensa das missões geradas pelo importador (data/missoes/<id>.json).
EQUIPMENT.update(_dados_missoes.itens())

ALIASES: dict[str, Any] = {" ".join(item["nome"].casefold().split()): item_id for item_id, item in EQUIPMENT.items()}
ALIASES.update({item_id.replace("_", " "): item_id for item_id in EQUIPMENT})
ALIASES.update({
    "broquel": "broquel",
    "martelo de khorval": "martelo_khorval",
    # Lâmina inicial antiga do Espadachim: era a espada longa da classe.
    "uma lâmina gasta": "espada_longa",
    "lâmina gasta": "espada_longa",
    "espada": "espada_longa",
    "machado": "machado_grande",
    "arco": "arco_curto",
    "besta": "besta_leve",
    "cajado": "bordao",
    "punhal": "adaga",
})
ALIASES.update(_dados_missoes.apelidos())

# Kit inicial por classe (inspirado no equipamento inicial do PHB 2024),
# com o mesmo dado que a classe já usava no combate.
STARTING_KITS: dict[str, Any] = {
    "espadachim": ["espada_longa"],  # com Agilidade maior: rapieira (acuidade), ver starting_kit
    "furioso": ["machado_grande"],
    "sentinela": ["espada_longa"],  # o escudo já está na CA base da Sentinela
    "cacador": ["rapieira", "arco_longo"],
    "artifice": ["besta_pesada"],
    "sombra": ["espada_curta", "adaga"],
    "cozinheiro_de_batalha": ["frigideira"],
    # Punho de Aura luta de mãos livres: o golpe já usa o dado de Artes Marciais com ou sem arma
    # (combat.weapon_profile), e a adaga equipada só fazia o "Atacar" dizer "com uma adaga".
    "punho_de_aura": [],
}
# Conjuradores: o ataque principal é a técnica; o bordão vai para a mochila sem equipar,
# para o golpe padrão da classe continuar igual (ninguém perde nem ganha dano).
DEFAULT_KIT = ["bordao"]

# Classes cuja CA base já conta um escudo (a arma versátil fica em uma mão).
SHIELD_IN_BASE_AC = {"sentinela"}


def item_id(name: object) -> str:
    key = " ".join(str(name or "").casefold().split())
    if key in EQUIPMENT:
        return key
    return ALIASES.get(key, "")


_item_id = item_id


# Criação livre (Fase 2): o kit da classe é só a sugestão. Na revisão o jogador escolhe entre estas
# opções, todas equipáveis pela proficiência da classe. Id da opção = ids dos itens unidos por "+";
# "maos_livres" = nenhuma arma. Sem escolha, vale a sugestão (STARTING_KITS e a regra da rapieira).
MAOS_LIVRES = "maos_livres"
ITEM_INICIAL_OPCOES: dict[str, Any] = {
    "espadachim": [["espada_longa"], ["rapieira"], ["espada_curta"]],
    "furioso": [["machado_grande"], ["montante"], ["espada_longa"], ["maca"]],
    "sentinela": [["espada_longa"], ["montante"], ["maca"]],
    "cacador": [["rapieira", "arco_longo"], ["espada_curta", "arco_curto"]],
    "artifice": [["besta_pesada"], ["besta_leve"]],
    "sombra": [["espada_curta", "adaga"], ["rapieira"], ["adaga"]],
    "cozinheiro_de_batalha": [["frigideira"], ["adaga"]],
    "punho_de_aura": [[], ["bordao"], ["espada_curta"]],
}
OPCOES_CONJURADOR = [["bordao"], ["adaga"], ["maca"]]


def id_opcao_item(keys: list[str]) -> str:
    return "+".join(keys) if keys else MAOS_LIVRES


def _chaves_sugeridas(class_id: str, attributes: dict | None = None) -> list[str]:
    keys = list(STARTING_KITS.get(class_id, DEFAULT_KIT))
    attrs = attributes or {}
    if class_id == "espadachim" and int(attrs.get("agilidade", 10)) > int(attrs.get("forca", 10)):
        keys = ["rapieira"]  # 5e: lâmina de acuidade para quem luta com Agilidade
    return keys


def opcoes_item_inicial(class_id: str, attributes: dict | None = None, arma_arquetipo: str = "",
                        arma_pedida: str = "") -> list[dict]:
    """Opções de arma inicial da classe para a revisão; a sugerida vem marcada (`sugerida`).

    `arma_pedida` (cartão 363): a arma comum que o jogador citou ao descrever o herói. Se a classe a usa e ela
    não está entre as opções, entra como mais uma; a opção dela vem marcada (`pedida`)."""
    listas = [list(op) for op in ITEM_INICIAL_OPCOES.get(class_id, OPCOES_CONJURADOR)]
    sugerida = _chaves_sugeridas(class_id, attributes)
    if arma_arquetipo and any(id_opcao_item(op) == arma_arquetipo for op in listas):
        sugerida = next(op for op in listas if id_opcao_item(op) == arma_arquetipo)
    if sugerida not in listas:
        listas.insert(0, sugerida)
    if arma_avulsa_valida(class_id, arma_pedida) and [arma_pedida] not in listas:
        listas.append([arma_pedida])
    equipa = class_id in STARTING_KITS
    saida = []
    for keys in listas:
        nomes = [EQUIPMENT[k]["nome"] for k in keys]
        saida.append({
            "id": id_opcao_item(keys),
            "nome": " e ".join(nomes) if nomes else "Mãos livres (Artes Marciais)" if class_id == "punho_de_aura" else "Mãos livres",
            "itens": nomes,
            "equipa": equipa,
            "sugerida": keys == sugerida,
            "pedida": bool(arma_pedida) and id_opcao_item(keys) == arma_pedida,
        })
    return saida


def validar_item_inicial(class_id: str, escolha: object, attributes: dict | None = None) -> str:
    """Id da opção pedida, se for uma das opções da classe; vazio = sugestão. ValueError se não for."""
    if escolha in (None, ""):
        return ""
    if not isinstance(escolha, str):
        raise ValueError("Essa arma inicial não está entre as opções da classe.")
    if escolha not in {op["id"] for op in opcoes_item_inicial(class_id, attributes)} and not arma_avulsa_valida(class_id, escolha):
        raise ValueError("Essa arma inicial não está entre as opções da classe.")
    return escolha


# Cartão 363 (Nota 91, criação): a arma que o jogador cita ao descrever o herói ("sentinela com uma lança") vira a
# escolha da revisão. Valem as armas comuns: as do kit das classes e as da Loja do Porto (SRD), nunca as mágicas.
ARMAS_COMUNS: tuple[str, ...] = tuple(dict.fromkeys(
    pid for pid in [*(k for ops in ITEM_INICIAL_OPCOES.values() for op in ops for k in op),
                    *(k for op in OPCOES_CONJURADOR for k in op), *_itens_armas.ARMAS]
    if pid in EQUIPMENT and EQUIPMENT[pid]["slot"] in {"arma", "distancia"}
))
# Nome do jogo sem artigo ("lanca", "machado de batalha") e os nomes que o jogador usa no lugar. Fora: "funda" e
# "pique", que no português de todo dia são outra coisa ("cicatriz funda", "ir a pique").
_ARMA_NAO_CITAVEL = {"funda", "pique"}
_SINONIMOS_DE_ARMA: dict[str, tuple[str, ...]] = {
    "espada": ("espada_longa", "espada_curta"), "espadas": ("espada_curta", "espada_longa"),
    "espadao": ("montante",), "espada grande": ("montante",),
    "machado": ("machado_grande", "machado_batalha", "machadinha"), "machados": ("machadinha",),
    "martelo": ("martelo_guerra", "martelo_leve"), "arco": ("arco_longo", "arco_curto"),
    "frigideira": ("frigideira",), "punhal": ("adaga",), "adagas": ("adaga",), "cajado": ("bordao",),
    "bastao": ("bordao",), "florete": ("rapieira",), "porrete": ("clava",), "lancas": ("lanca",), "dardos": ("dardo",),
}


def _dobrar(texto: object) -> str:
    sem_acento = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode().casefold()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", sem_acento).split())


def _termos_de_arma() -> dict[str, tuple[str, ...]]:
    termos: dict[str, tuple[str, ...]] = {}
    for pid in ARMAS_COMUNS:
        nome = _dobrar(EQUIPMENT[pid]["nome"]).split(" ", 1)[-1]  # sem o artigo
        if nome not in _ARMA_NAO_CITAVEL:
            termos.setdefault(nome, (pid,))
    termos.update(_SINONIMOS_DE_ARMA)
    return termos


TERMOS_DE_ARMA = _termos_de_arma()


def arma_avulsa_valida(class_id: str, escolha: object) -> bool:
    """Uma arma comum sozinha, que a classe sabe usar: vale como arma inicial quando o jogador pediu."""
    return escolha in ARMAS_COMUNS and not requisito_para_equipar(EQUIPMENT[str(escolha)], class_id)


def armas_citadas(texto: str) -> list[tuple[str, tuple[str, ...]]]:
    """(termo, ids) de cada arma comum citada, na ordem do texto. O termo mais longo ganha: "espada curta",
    não "espada"; e "espadachim" não cita espada."""
    dobrado = f" {_dobrar(texto)} "
    achados: list[tuple[int, str]] = []
    tomados: list[tuple[int, int]] = []
    for termo in sorted(TERMOS_DE_ARMA, key=len, reverse=True):
        for m in re.finditer(rf"(?<= ){re.escape(termo)}(?= )", dobrado):
            if any(m.start() < fim and inicio < m.end() for inicio, fim in tomados):
                continue
            tomados.append((m.start(), m.end()))
            achados.append((m.start(), termo))
    return [(termo, TERMOS_DE_ARMA[termo]) for _inicio, termo in sorted(achados)]


def _opcao_com(ids: tuple[str, ...], class_id: str, attributes: dict | None) -> str:
    """Opção de arma inicial com a arma pedida: primeiro as da classe (o arco do Caçador vem com a lâmina), depois a
    arma sozinha, se a classe sabe usar. Vazio = a classe não usa nenhuma delas."""
    opcoes = [op["id"] for op in opcoes_item_inicial(class_id, attributes)]
    for pid in ids:
        achada = next((op for op in opcoes if pid in op.split("+")), "")
        if achada:
            return achada
    return next((pid for pid in ids if arma_avulsa_valida(class_id, pid)), "")


def arma_pedida(texto: str, class_id: str, attributes: dict | None = None) -> dict:
    """A arma que a descrição do jogador cita, como opção de arma inicial da classe.

    {} = nenhuma arma comum citada; {"termo", "opcao"} = a primeira citada que a classe usa;
    {"termo", "opcao": ""} = citou, mas a classe não tem proficiência com nenhuma."""
    citadas = armas_citadas(texto)
    for termo, ids in citadas:
        opcao = _opcao_com(ids, class_id, attributes)
        if opcao:
            return {"termo": termo, "opcao": opcao}
    return {"termo": citadas[0][0], "opcao": ""} if citadas else {}


def starting_kit(class_id: str, attributes: dict | None = None, escolha: str = "") -> list[dict]:
    keys = _chaves_sugeridas(class_id, attributes)
    if escolha:
        keys = [] if escolha == MAOS_LIVRES else [k for k in escolha.split("+") if k in EQUIPMENT]
    return [EQUIPMENT[key] for key in keys]


# Todo herói novo nasce com 1 Poção de Cura (bugs v97, item 3): o tutorial da primeira missão ensina a
# beber a poção, e a dica só aparece com ela na mochila. Fichas antigas não recebem de novo.
POCAO_INICIAL = "Poção de Cura"


def entregar_pocao_inicial(satchel: dict) -> None:
    satchel["inventario"] = [*(satchel.get("inventario") or []), POCAO_INICIAL]


def grant_starting_kit(world: dict, class_id: str, attributes: dict | None = None, escolha: str = "") -> list[str]:
    """Entrega o kit uma única vez (marcado em `kitInicial`), sem duplicar o que já existe.

    `escolha` = opção de arma inicial já validada (validar_item_inicial); vazio = a sugestão da classe."""
    if world.get("kitInicial"):
        return []
    inventory = list(world.get("inventario") or [])
    equipped = dict(world.get("equipados") or {})
    owned = {item_id(name) for name in inventory}
    owned |= {item_id(entry.get("id") if isinstance(entry, dict) else entry) for entry in equipped.values()}
    lines = []
    auto_equip = class_id in STARTING_KITS
    for item in starting_kit(class_id, attributes, escolha):
        if item["id"] in owned:
            continue
        if auto_equip and item["slot"] not in equipped:
            equipped[item["slot"]] = {"id": item["id"], "nome": item["nome"]}
            lines.append(f"{item['nome']} (equipado)")
        else:
            inventory.append(item["nome"])
            lines.append(item["nome"])
    # A lâmina antiga do Espadachim, se estiver solta no inventário, já vai para a mão.
    for name in list(inventory) if auto_equip else []:
        found = EQUIPMENT.get(item_id(name))
        if found and found["slot"] != "escudo" and found["slot"] not in equipped:
            inventory.remove(name)
            equipped[found["slot"]] = {"id": found["id"], "nome": found["nome"]}
    world["inventario"] = inventory
    world["equipados"] = equipped
    world["kitInicial"] = True
    return lines


def equipped_item(world: dict, slot: str) -> dict | None:
    stored = (world.get("equipados") or {}).get(slot)
    found = EQUIPMENT.get(item_id(stored.get("id") if isinstance(stored, dict) else stored))
    return found if found and found["slot"] == slot else None


def golpe_do_heroi(world: dict | None) -> dict:
    """Com o que o herói ataca agora, para o atalho "Atacar" e para o narrador não inventar arma.

    Mesma escolha do motor (combat.equipped_weapon): no corpo a corpo a arma de mão; fora dele, a de distância
    (na zona perto, a arma de Alcance); sem arma equipada, o golpe desarmado."""
    from app.engine.combat import equipped_weapon

    world = world or {}
    item = equipped_weapon(world, str(world.get("zona") or "corpo"))
    if item:
        stored = (world.get("equipados") or {}).get(item["slot"])
        nome = str(stored.get("nome") if isinstance(stored, dict) and stored.get("nome") else item["nome"])
        return {"texto": f"com {nome}", "arma": nome, "desarmado": False}
    return {"texto": "com os punhos", "arma": "", "desarmado": True}


def _two_handed_melee(world: dict) -> bool:
    weapon = equipped_item(world, "arma")
    return bool(weapon and "duas_maos" in weapon.get("propriedades", []))


def _escudo_ocupa_mao(escudo: dict | None) -> bool:
    """Escudo que Anda Só (SRD 5.2.1, Etapa 1, Parte 3): defende sozinho e deixa as mãos livres."""
    return bool(escudo) and not (escudo or {}).get("soltoNasMaos")


def conflito_de_maos(world: dict, item: dict) -> str:
    """Regra 5e de mãos ('' = sem conflito): arma de duas mãos e escudo não cabem juntos."""
    if item["slot"] == "escudo" and _escudo_ocupa_mao(item) and _two_handed_melee(world):
        return "Arma de duas mãos equipada: não dá para usar escudo junto."
    if item["slot"] == "arma" and "duas_maos" in item.get("propriedades", []) and _escudo_ocupa_mao(equipped_item(world, "escudo")):
        return "Essa arma exige as duas mãos: desequipe o escudo antes."
    return ""


def _vestindo(world: dict, item: dict) -> dict:
    """Cópia do mundo com o item no espaço dele (hipótese para comparar; nada é gravado)."""
    return {**world, "equipados": {**(world.get("equipados") or {}), item["slot"]: {"id": item["id"], "nome": item["nome"]}}}


def _dano_no_espaco(world: dict, item: dict | None, attributes: dict | None, sheet: dict | None) -> tuple[str, float]:
    """(texto, média) do dano da arma do espaço dela, pela conta do motor (combat.dano_da_arma). Sem ficha, só os dados
    da arma (quantidade e dado; o versátil sem escudo)."""
    if not item:
        return "—", 0.0
    zona = "corpo" if item["slot"] == "arma" else "longe"
    if sheet is not None and attributes is not None:
        from app.engine.combat import dano_da_arma
        from app.engine.effects import atributos_com_itens

        conta = dano_da_arma(str(sheet.get("classeId") or ""), sheet, atributos_com_itens(attributes, world), world, zona)
        return conta["texto"], conta["qtd"] * (conta["lados"] + 1) / 2 + conta["fixo"]
    qtd = max(1, int(item.get("qtdDados") or 1))
    lados = int(item.get("dadoVersatil") or 0) if _versatil_livre(world, item) else int(item.get("dado") or 0)
    return f"{qtd}d{lados}", qtd * (lados + 1) / 2


def dano_no_golpe(world: dict, slot: str, attributes: dict, sheet: dict) -> dict:
    """Cartão 443: texto e origem do dano da arma do espaço, pela conta do motor ("2d6 + 9 cortante" e
    "Força +3, corte decisivo +2, evolução +4")."""
    from app.engine.combat import dano_da_arma
    from app.engine.effects import atributos_com_itens

    conta = dano_da_arma(str(sheet.get("classeId") or ""), sheet, atributos_com_itens(attributes, world), world,
                         "corpo" if slot == "arma" else "longe")
    return {"texto": conta["texto"], "detalhe": conta["detalhe"], "qtd": conta["qtd"], "lados": conta["lados"],
            "fixo": conta["fixo"]}


def _versatil_livre(world: dict, item: dict) -> bool:
    """Arma versátil sem escudo: usa o dado maior (a mesma regra de combat._equipped_weapon_profile)."""
    return bool("versatil" in (item.get("propriedades") or []) and item.get("dadoVersatil")
                and equipped_item(world, "escudo") is None)


def comparar(world: dict, item: dict, attributes: dict | None = None, sheet: dict | None = None) -> dict:
    """O que muda ao vestir `item` no lugar do que está no mesmo espaço. Só compara o mesmo espaço.

    Cada número vem da mesma conta do combate (CA real, dado da arma, efeitos e bônus de conjunto);
    nada aqui é inventado nem gravado.
    """
    from app.engine.effects import descrever_efeito

    atual = equipped_item(world, item["slot"])
    hipotese = _vestindo(world, item)
    linhas = []
    if sheet is not None and attributes is not None:
        from app.engine.effects import atributos_com_itens
        from app.engine.sheet import armor_class

        # Cada lado com os itens dele: vestir ou tirar uma peça de Agilidade também muda a CA.
        antes = armor_class(atributos_com_itens(attributes, world), sheet, world)
        depois = armor_class(atributos_com_itens(attributes, hipotese), sheet, hipotese)
        if antes != depois or item["slot"] in {"armadura", "escudo"}:
            linhas.append({"rotulo": "Defesa", "antes": str(antes), "depois": str(depois), "delta": depois - antes})
    if item["slot"] in {"arma", "distancia"}:
        # Cartão 443: o dano da comparação é o do golpe (dano_da_arma, a conta do motor): quantos dados (o Montante
        # rola 2d6), o dado versátil sem escudo, a arma que escala com o nível e o fixo da ficha. Antes mostrava
        # "d6" para o Montante e dizia que ele batia menos que a espada longa.
        antes_dano = _dano_no_espaco(world, atual, attributes, sheet)
        depois_dano = _dano_no_espaco(hipotese, item, attributes, sheet)
        delta = depois_dano[1] - antes_dano[1]
        linhas.append({"rotulo": "Dano", "antes": antes_dano[0] if atual else "—", "depois": depois_dano[0],
                       "delta": 0 if not atual else (1 if delta > 0 else -1 if delta < 0 else 0)})

    def textos(mundo: dict, peca: dict | None) -> list[str]:
        proprios = [descrever_efeito(e) for e in (peca or {}).get("efeitos") or []]
        conjunto = [f"{rotulo}: {descrever_efeito(e)}" for rotulo, e in bonus_de_conjunto(mundo)]
        return proprios + conjunto

    antes_ef, depois_ef = textos(world, atual), textos(hipotese, item)
    return {
        "atual": {"id": atual["id"], "nome": atual["nome"]} if atual else None,
        "linhas": linhas,
        "ganha": [t for t in depois_ef if t not in antes_ef],
        "perde": [t for t in antes_ef if t not in depois_ef],
    }


def equipment_details(world: dict, class_id: str = "", attributes: dict | None = None, sheet: dict | None = None) -> dict:
    from app.engine.effects import descrever_efeito

    equipped_items = []
    bonus_ca = 0
    for slot in SLOT_NAMES:
        item = equipped_item(world, slot)
        if not item:
            continue
        entrada = {**item, "slotNome": SLOT_NAMES[slot],
                   "efeitosTexto": [descrever_efeito(e) for e in item.get("efeitos") or []]}
        if slot in {"arma", "distancia"} and sheet is not None and attributes is not None:
            # Cartão 443: o dano que o golpe com essa arma soma de verdade, para o espaço dela no Inventário.
            entrada["danoNoGolpe"] = dano_no_golpe(world, slot, attributes, {**sheet, "classeId": sheet.get("classeId") or class_id})
        equipped_items.append(entrada)
        bonus_ca += int(item.get("bonusCA") or 0)

    # Toda peça equipável da mochila vira opção, inclusive para espaço ocupado (equipar troca).
    equip_options = []
    vistos: set[str] = set()
    for name in world.get("inventario") or []:
        item = EQUIPMENT.get(item_id(name))
        if not item or item["id"] in vistos:
            continue
        vistos.add(item["id"])
        motivo = requisito_para_equipar(item, class_id, attributes) or conflito_de_maos(world, item)
        comparacao = comparar(world, item, attributes, sheet)
        option = {"id": item["id"], "nome": str(name), "slot": item["slot"], "slotNome": SLOT_NAMES[item["slot"]],
                  "permitido": not motivo, "motivo": motivo,
                  "substitui": comparacao["atual"]["nome"] if comparacao["atual"] else "",
                  "comparacao": comparacao,
                  "efeitosTexto": [descrever_efeito(e) for e in item.get("efeitos") or []]}
        ca = next((linha for linha in comparacao["linhas"] if linha["rotulo"] == "Defesa"), None)
        if ca:
            option["caAtual"], option["caCom"] = int(ca["antes"]), int(ca["depois"])
        equip_options.append(option)

    return {
        "equipados": equipped_items,
        "paraEquipar": equip_options,
        "bonusCA": bonus_ca,
        "conjuntos": progresso_conjuntos(world),
    }


def equip_item(world: dict, name: object, class_id: str = "", attributes: dict | None = None, feitos: list | None = None) -> dict:
    """Equipa da mochila. Espaço ocupado: troca numa operação só (a peça antiga volta à mochila)."""
    requested_id = item_id(name)
    item = EQUIPMENT.get(requested_id)
    inventory = list(world.get("inventario") or [])
    matching = next((entry for entry in inventory if item_id(entry) == requested_id), None)
    if not item or matching is None:
        return {"ok": False, "linhas": ["Esse item não está na Mochila ou não tem regra de equipamento."]}
    motivo = requisito_para_equipar(item, class_id, attributes) or conflito_de_maos(world, item)
    if not motivo and item.get("feito") and item["feito"] not in (feitos or []):
        motivo = "Essa arma escolhe o dono: só aceita quem cumpriu o feito dela."
    if motivo:
        return {"ok": False, "linhas": [motivo]}

    equipped = dict(world.get("equipados") or {})
    slot = item["slot"]
    anterior = equipped_item(world, slot)
    from app.engine.effects import item_maldito

    if anterior is not None and item_maldito(anterior) and slot not in (world.get("maldicaoSolta") or []):
        return {"ok": False, "linhas": [f"{anterior['nome'][0].upper()}{anterior['nome'][1:]} não sai: é maldito."]}
    bruto = equipped.get(slot)
    if anterior is None and bruto:
        # Registro antigo que o motor não reconhece: volta à mochila pelo nome, nunca some.
        nome_bruto = str(bruto.get("nome") if isinstance(bruto, dict) else bruto or "").strip()
        anterior = {"nome": nome_bruto} if nome_bruto else None
    inventory.remove(matching)
    if anterior:
        inventory.append(anterior["nome"])
    _maldicao_usada(world, slot)
    equipped[slot] = {"id": item["id"], "nome": item["nome"]}
    world["inventario"] = inventory
    world["equipados"] = equipped
    from app.frases import frase, rotulo

    linha = frase("equipar", item["nome"], slot=slot)
    if anterior:
        linha += f" {rotulo(anterior['nome'])} voltou à mochila."
    return {"ok": True, "linhas": [linha], "trocou": anterior["nome"] if anterior else ""}


def _maldicao_usada(world: dict, slot: str) -> None:
    """Desfazer o Nó (Lote M4) solta o item maldito do espaço uma vez: tirado, a folga acaba."""
    soltos = [s for s in world.get("maldicaoSolta") or [] if s != slot]
    if soltos:
        world["maldicaoSolta"] = soltos
    else:
        world.pop("maldicaoSolta", None)


def unequip_item(world: dict, slot: object) -> dict:
    slot_id = str(slot or "").strip().casefold()
    item = equipped_item(world, slot_id)
    if not item:
        return {"ok": False, "linhas": ["Não há equipamento válido nesse espaço."]}
    from app.engine.effects import item_maldito

    if item_maldito(item) and slot_id not in (world.get("maldicaoSolta") or []):
        return {"ok": False, "linhas": [f"{item['nome'][0].upper()}{item['nome'][1:]} não sai: é maldito."]}

    _maldicao_usada(world, slot_id)
    equipped = dict(world.get("equipados") or {})
    equipped.pop(slot_id)
    inventory = list(world.get("inventario") or [])
    inventory.append(item["nome"])
    world["equipados"] = equipped
    world["inventario"] = inventory
    from app.frases import frase

    return {"ok": True, "linhas": [frase("desequipar", item["nome"])]}
