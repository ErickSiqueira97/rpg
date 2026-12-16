"""SRD 5.2.1, Etapa 2, Parte C: ferramentas, instrumentos, jogos, focos, equipamento de aventura e venenos de copo.

Três famílias, todas vendidas na aba Aventura da Loja do Porto pelo custo do SRD em ouro (mínimo 1 Runa):

- Ferramentas, instrumentos, jogos e focos (categoria "ferramenta"): `oficio` lista as perícias do ofício. Na
  mochila e citada na ação ("abro a fechadura com as gazuas"), a ferramenta dá vantagem no teste de uma delas
  (app/engine/itens_oficio.py). Não ocupa espaço de equipamento e não se gasta. Foco não dá bônus de técnica
  nem dano: só a vantagem no teste da perícia da Via.
- Equipamento de aventura comum (categoria "aventura"): o narrador usa em cena e citar o item já conta como
  abordagem nova num obstáculo (acao_testes._approach_marks). Cinco deles também têm `oficio` (kit de escalada,
  corda, gancho de escalada, luneta e lupa). Tocha, lanterna e lâmpada não mudam a regra do escuro.
- Venenos de copo (consumíveis com `copo`): fora da luta, "ponho o sangue amargo no copo do guarda". O motor
  acha a pessoa da cena, faz a salvaguarda de Vigor dela e marca o que o veneno faz (app/engine/itens_frasco.py).

Adaptações: o sangue amargo dá 2d6 (o SRD dá 1d12, e os dados de item são d4 a d10); o torpor deixa lento e as
lágrimas da meia-noite pesam 6d6 na hora (SRD: 9d6 à meia-noite), pelo teto de 6 dados.

A arte é provisória (gravuras que já existem); `origem_srd` diz de que registro do SRD cada item veio.
"""

from __future__ import annotations

from typing import Any

from app.engine.math import SKILL_NAMES

# Arte provisória por família (gravura já existente em static/img/itens/).
_ARTE = {
    "oficio": "acessorios/engrenagem-engenho", "estojo": "acessorios/saco-contador", "musica": "especiais/sino-de-bolso",
    "jogo": "acessorios/contas-serenas", "fe": "acessorios/simbolo-lume", "arcano": "acessorios/anel-giz",
    "cajado": "armas/bordao", "natureza": "acessorios/lenco-brigada", "papel": "especiais/livro-caixa",
    "carta": "especiais/carta-respira", "lente": "especiais/bussola-mente", "bolsa": "acessorios/saco-contador",
    "roupa": "mantos/manto-sereno", "luz": "consumiveis/agua-relento", "ferro": "acessorios/chaveiro-limiar",
    "chave": "especiais/chave-porteiro", "coisa": "especiais/pertence-pessoal", "copo": "consumiveis/tonico-tinta",
}


def _vantagem(oficio: tuple[str, ...]) -> str:
    nomes = [SKILL_NAMES[p] for p in oficio]
    return " ou ".join(nomes) if len(nomes) <= 2 else ", ".join(nomes[:-1]) + " ou " + nomes[-1]


def _ferramenta(nome: str, srd: str, arte: str, oficio: tuple[str, ...], uso: str) -> dict:
    return {"nome": nome, "categoria": "ferramenta", "raridade": "comum", "empilhavel": False,
            "descricao": f"{uso} Na mochila e citada na ação: vantagem em {_vantagem(oficio)}.",
            "origem": ["loja"], "mecanica": {"oficio": list(oficio)}, "origem_srd": f"equipment:{srd}",
            "arte": _ARTE[arte]}


def _aventura(nome: str, srd: str, arte: str, descricao: str, oficio: tuple[str, ...] = ()) -> dict:
    extra = f" Citado na ação: vantagem em {_vantagem(oficio)}." if oficio else ""
    return {"nome": nome, "categoria": "aventura", "raridade": "comum", "empilhavel": True,
            "descricao": descricao + extra, "origem": ["loja"], "mecanica": {"oficio": list(oficio)} if oficio else {},
            "origem_srd": f"equipment:{srd}", "arte": _ARTE[arte]}


def _copo(nome: str, srd: str, descricao: str, **efeito) -> dict:
    return {"nome": nome, "categoria": "consumivel", "raridade": "incomum", "empilhavel": True, "descricao": descricao,
            "origem": ["loja"], "mecanica": {"cura": None, "colateral": "", "copo": {"alvo": "inimigo", "salvaguarda": "vigor", **efeito}},
            "origem_srd": f"poisons:{srd}", "arte": _ARTE["copo"]}


_INSTRUMENTO = ("atuacao", "persuasao")
_JOGO = ("enganacao", "intuicao")

# (id, nome, índice do SRD, arte, perícias, uso, Runas)
_FERRAMENTAS = (
    ("gazuas", "Gazuas e Limas", "thieves-tools", "chave", ("prestidigitacao",), "Ganchos finos para fechaduras e armadilhas.", 25),
    ("estojo_falsificador", "Estojo de Falsificador", "forgery-kit", "estojo", ("enganacao",), "Tintas, selos e papéis para copiar um documento.", 15),
    ("estojo_disfarce", "Estojo de Disfarce", "disguise-kit", "estojo", ("enganacao",), "Pós, perucas e roupas para virar outra pessoa.", 25),
    ("estojo_venenos", "Estojo de Venenos", "poisoners-kit", "estojo", ("medicina",), "Frascos e pinças para preparar e reconhecer venenos.", 50),
    ("estojo_curandeiro", "Estojo de Curandeiro", "healers-kit", "estojo", ("medicina",), "Ataduras, unguentos e talas para cuidar de um ferido.", 5),
    ("estojo_ervas", "Estojo de Ervas", "herbalism-kit", "natureza", ("medicina", "natureza"), "Tesoura, almofariz e saquinhos para colher e secar ervas.", 5),
    ("bancada_alquimista", "Bancada de Alquimista", "alchemists-supplies", "estojo", ("arcano", "investigacao"), "Alambique, balança e reagentes.", 50),
    ("ferramentas_funileiro", "Ferramentas de Funileiro", "tinkers-tools", "oficio", ("investigacao", "prestidigitacao"), "Alicates, molas e parafusos para consertar engenhocas.", 50),
    ("ferramentas_ferreiro", "Ferramentas de Ferreiro", "smiths-tools", "oficio", ("investigacao",), "Martelo, tenaz e lima de forja.", 20),
    ("ferramentas_joalheiro", "Ferramentas de Joalheiro", "jewelers-tools", "oficio", ("investigacao",), "Lente, serra fina e pinças para pedras e metais.", 25),
    ("ferramentas_pedreiro", "Ferramentas de Pedreiro", "masons-tools", "oficio", ("investigacao",), "Colher, cinzel e prumo.", 10),
    ("ferramentas_carpinteiro", "Ferramentas de Carpinteiro", "carpenters-tools", "oficio", ("investigacao",), "Serrote, plaina e formão.", 8),
    ("ferramentas_vidreiro", "Ferramentas de Vidreiro", "glassblowers-tools", "oficio", ("investigacao",), "Cana de sopro e pinças para vidro quente.", 30),
    ("ferramentas_sapateiro", "Ferramentas de Sapateiro", "cobblers-tools", "oficio", ("investigacao",), "Forma, sovela e linha encerada.", 5),
    ("material_pintor", "Material de Pintor", "painters-supplies", "oficio", ("investigacao",), "Pincéis, tintas e uma tela enrolada.", 10),
    ("ferramentas_oleiro", "Ferramentas de Oleiro", "potters-tools", "oficio", ("historia",), "Espátulas e fios para o barro.", 10),
    ("material_caligrafo", "Material de Calígrafo", "calligraphers-supplies", "papel", ("historia",), "Penas, tintas e pergaminho bom.", 10),
    ("material_cervejeiro", "Material de Cervejeiro", "brewers-supplies", "oficio", ("natureza",), "Tachos, malte e um funil.", 20),
    ("utensilios_cozinha", "Utensílios de Cozinha", "cooks-utensils", "oficio", ("sobrevivencia",), "Panela, faca e colher de pau.", 1),
    ("ferramentas_couro", "Ferramentas de Couro", "leatherworkers-tools", "oficio", ("sobrevivencia",), "Faca curva, furador e linha grossa.", 5),
    ("ferramentas_entalhe", "Ferramentas de Entalhe", "woodcarvers-tools", "oficio", ("sobrevivencia",), "Goivas e uma faca de entalhar.", 1),
    ("instrumentos_cartografo", "Instrumentos de Cartógrafo", "cartographer-tools", "papel", ("sobrevivencia",), "Compasso, régua e papel de mapa.", 15),
    ("instrumentos_rumo", "Instrumentos de Rumo", "navigators-tools", "lente", ("sobrevivencia",), "Sextante, bússola e tabelas de estrelas.", 25),
    ("tear_mao", "Tear de Mão", "weavers-tools", "oficio", ("prestidigitacao",), "Fusos, agulhas e um pequeno tear.", 1),
    # Instrumentos musicais.
    ("alaude", "Alaúde", "lute", "musica", _INSTRUMENTO, "Cordas de tripa e um bojo de madeira.", 35),
    ("lira", "Lira", "lyre", "musica", _INSTRUMENTO, "Moldura curva com sete cordas.", 30),
    ("flauta", "Flauta", "flute", "musica", _INSTRUMENTO, "Madeira furada que canta fino.", 2),
    ("flauta_pa", "Flauta de Pã", "pan-flute", "musica", _INSTRUMENTO, "Canudos de tamanhos diferentes, amarrados.", 12),
    ("gaita_foles", "Gaita de Foles", "bagpipes", "musica", _INSTRUMENTO, "Fole de couro e tubos que se ouvem longe.", 30),
    ("tambor", "Tambor", "drum", "musica", _INSTRUMENTO, "Pele esticada num aro de madeira.", 6),
    ("trompa", "Trompa", "horn", "musica", _INSTRUMENTO, "Chifre de metal para dar o sinal.", 3),
    ("charamela", "Charamela", "shawm", "musica", _INSTRUMENTO, "Palheta dupla e som de feira.", 2),
    ("viola", "Viola", "viol", "musica", _INSTRUMENTO, "Arco e cordas, tocada no colo.", 30),
    ("salterio", "Saltério", "dulcimer", "musica", _INSTRUMENTO, "Caixa de cordas tocada com martelinhos.", 25),
    # Jogos.
    ("dados_jogo", "Dados de Osso", "dice", "jogo", _JOGO, "Para apostar numa taverna e ler quem blefa.", 1),
    ("baralho", "Baralho", "playing-cards", "jogo", _JOGO, "Cartas gastas de muitas mesas.", 1),
    ("tabuleiro_torres", "Tabuleiro das Torres", "dragonchess", "jogo", ("intuicao",), "Três tabuleiros empilhados; ganha quem lê o outro.", 1),
    ("trinca_coroas", "Trinca de Coroas", "three-dragon-ante", "jogo", _JOGO, "Jogo de cartas com três coroas e muita aposta.", 1),
    # Focos: item da Via, vantagem na perícia dela.
    ("amuleto_fe", "Amuleto de Fé", "amulet", "fe", ("crencas",), "Símbolo da fé pendurado no pescoço.", 5),
    ("emblema_fe", "Emblema de Fé", "emblem", "fe", ("crencas",), "Símbolo da fé pintado no escudo ou na roupa.", 5),
    ("relicario", "Relicário", "reliquary", "fe", ("crencas",), "Caixinha com um resto de santo.", 5),
    ("cristal_foco", "Cristal de Foco", "crystal", "arcano", ("arcano",), "Pedra clara que junta a atenção de quem conjura.", 10),
    ("orbe_foco", "Orbe de Foco", "orb", "arcano", ("arcano",), "Esfera lisa que cabe na palma.", 20),
    ("cetro_foco", "Cetro de Foco", "rod", "arcano", ("arcano",), "Bastão curto de metal gravado.", 10),
    ("cajado_foco", "Cajado de Foco", "staff", "cajado", ("arcano",), "Cajado gravado com as marcas da Via.", 5),
    ("varinha_foco", "Varinha de Foco", "wand", "arcano", ("arcano",), "Vareta fina de madeira escura.", 10),
    ("ramo_visco", "Ramo de Visco", "sprig-of-mistletoe", "natureza", ("natureza",), "Raminho colhido com foice de prata.", 1),
    ("varinha_teixo", "Varinha de Teixo", "yew-wand", "natureza", ("natureza",), "Vareta de teixo ainda com casca.", 10),
    ("bolsa_componentes", "Bolsa de Componentes", "component-pouch", "bolsa", ("arcano",), "Bolsinhas com pós, penas e pedrinhas.", 25),
)

_ATLETISMO = ("atletismo",)
# (id, nome, índice do SRD, arte, descrição, Runas, perícias)
_AVENTURA: tuple[tuple, ...] = (
    ("mochila", "Mochila", "backpack", "bolsa", "Couro e alças: cabe o que se leva.", 2),
    ("barril", "Barril", "barrel", "coisa", "Aduelas e aros de ferro.", 2),
    ("cesto", "Cesto", "basket", "bolsa", "Vime trançado com alça.", 1),
    ("saco_dormir", "Saco de Dormir", "bedroll", "roupa", "Para a noite no chão frio.", 1),
    ("sino", "Sino", "bell", "musica", "Pequeno, de bronze: avisa quem passa.", 1),
    ("cobertor", "Cobertor", "blanket", "roupa", "Lã grossa.", 1),
    ("talha", "Talha e Roldana", "block-and-tackle", "ferro", "Polias e corda para erguer peso.", 1),
    ("livro", "Livro", "book", "papel", "Capa de couro e páginas escritas.", 25),
    ("garrafa_vidro", "Garrafa de Vidro", "bottle-glass", "luz", "Vidro grosso com rolha.", 2),
    ("balde", "Balde", "bucket", "coisa", "Madeira e alça de corda.", 1),
    ("vela", "Vela", "candle", "luz", "Sebo e pavio: uma hora de luz fraca.", 1),
    ("estojo_virotes", "Estojo de Virotes", "case-crossbow-bolt", "bolsa", "Caixa de couro para virotes.", 1),
    ("estojo_mapas", "Estojo de Mapas", "case-map-or-scroll", "carta", "Tubo de couro para papéis enrolados.", 1),
    ("corrente", "Corrente", "chain", "ferro", "Três metros de elos de ferro.", 5),
    ("bau", "Baú", "chest", "coisa", "Madeira com ferragens e fechadura.", 5),
    ("kit_escalada", "Kit de Escalada", "climbers-kit", "ferro", "Cravos, luvas e arnês.", 25, _ATLETISMO),
    ("roupas_finas", "Roupas Finas", "clothes-fine", "roupa", "Para entrar onde a roupa de viagem não entra.", 15),
    ("roupas_viagem", "Roupas de Viagem", "clothes-travelers", "roupa", "Botas, capuz e tecido que aguenta estrada.", 2),
    ("fantasia", "Fantasia", "costume", "roupa", "Roupa de festa ou de palco.", 5),
    ("pe_de_cabra", "Pé de Cabra", "crowbar", "ferro", "Ferro curvo para forçar tampas e portas.", 2),
    ("frasco_vazio", "Frasco", "flask", "luz", "Frasco de barro para óleo ou bebida.", 1),
    ("gancho_escalada", "Gancho de Escalada", "grappling-hook", "ferro", "Três garras de ferro na ponta da corda.", 2, _ATLETISMO),
    ("tinta", "Tinta", "ink", "papel", "Vidrinho de tinta preta.", 10),
    ("pena_escrever", "Pena de Escrever", "ink-pen", "papel", "Pena de ganso aparada.", 1),
    ("jarro", "Jarro", "jug", "coisa", "Barro com bico.", 1),
    ("escada", "Escada", "ladder", "coisa", "Três metros de degraus.", 1),
    ("lampada", "Lâmpada", "lamp", "luz", "Óleo e pavio: luz por horas.", 1),
    ("lanterna_foco", "Lanterna de Foco", "lantern-bullseye", "luz", "Espelho atrás da chama: luz num cone.", 10),
    ("lanterna_tampa", "Lanterna com Tampa", "lantern-hooded", "luz", "A tampa abaixa a luz sem apagar.", 5),
    ("cadeado", "Cadeado", "lock", "chave", "Fechadura com a chave dela.", 10),
    ("lupa", "Lupa", "magnifying-glass", "lente", "Lente que mostra o que o olho não vê.", 100, ("investigacao",)),
    ("mapa", "Mapa", "map", "carta", "Caminhos de uma região, nem sempre certos.", 1),
    ("espelho", "Espelho", "mirror", "lente", "Aço polido do tamanho da mão.", 5),
    ("oleo", "Óleo", "oil", "luz", "Frasco de óleo para lâmpada.", 1),
    ("papel", "Papel", "paper", "papel", "Folha boa para escrever.", 1),
    ("pergaminho_branco", "Pergaminho em Branco", "parchment", "carta", "Couro fino para escrever.", 1),
    ("perfume", "Perfume", "perfume", "luz", "Vidrinho de essência.", 5),
    ("vara", "Vara", "pole", "cajado", "Três metros de madeira para cutucar o que não se toca.", 1),
    ("panela_ferro", "Panela de Ferro", "pot-iron", "ferro", "Pesada e boa para o fogo.", 2),
    ("bolsa", "Bolsa", "pouch", "bolsa", "Bolsinha de couro com cordão.", 1),
    ("aljava", "Aljava", "quiver", "bolsa", "Para levar as flechas nas costas.", 1),
    ("ariete", "Aríete Portátil", "ram-portable", "ferro", "Tora com alças para arrombar portas.", 4),
    ("manto_simples", "Manto Simples", "robe", "roupa", "Tecido longo com capuz.", 1),
    ("corda", "Corda", "rope", "bolsa", "Quinze metros de cânhamo.", 1, _ATLETISMO),
    ("saco", "Saco", "sack", "bolsa", "Saco de lona.", 1),
    ("pa", "Pá", "shovel", "ferro", "Para cavar.", 2),
    ("apito", "Apito", "signal-whistle", "musica", "Som agudo que se ouve longe.", 1),
    ("cravos_ferro", "Cravos de Ferro", "spikes-iron", "ferro", "Dez cravos para prender uma porta ou uma corda.", 1),
    ("luneta", "Luneta", "spyglass", "lente", "Tubo de lentes: o longe fica perto.", 1000, ("percepcao",)),
    ("barbante", "Barbante", "string", "bolsa", "Três metros de fio.", 1),
    ("barraca", "Barraca", "tent", "roupa", "Lona para duas pessoas.", 2),
    ("isqueiro", "Isqueiro de Pederneira", "tinderbox", "ferro", "Pedra, aço e mecha para acender fogo.", 1),
    ("tocha", "Tocha", "torch", "luz", "Uma hora de luz e fumaça.", 1),
    ("frasco_pequeno", "Frasco Pequeno", "vial", "luz", "Vidrinho com tampa.", 1),
)

# Venenos de copo: a pessoa da cena faz salvaguarda de Vigor; falhou, o motor marca o efeito.
VENENOS_DE_COPO: dict[str, Any] = {
    "sangue_amargo": _copo("Sangue Amargo", "assassins-blood", "No copo de alguém, fora da luta: salvaguarda de Vigor "
                           "CD 10 ou 2d6 de veneno e Envenenado por 3 rodadas.", cd=10, dano=[2, 6], tipoDano="veneno",
                           condicao="envenenado", rodadas=3),
    "tintura_palida": _copo("Tintura Pálida", "pale-tincture", "No copo de alguém, fora da luta: salvaguarda de Vigor CD 16 "
                            "ou 1d6 de veneno e Envenenado por 3 rodadas.", cd=16, dano=[1, 6], tipoDano="veneno",
                            condicao="envenenado", rodadas=3),
    "torpor": _copo("Torpor", "torpor", "No copo de alguém, fora da luta: salvaguarda de Vigor CD 15 ou fica lento "
                    "(não troca de zona) por 3 rodadas.", cd=15, condicao="lento", rodadas=3),
    "lagrimas_meia_noite": _copo("Lágrimas da Meia-Noite", "midnight-tears", "No copo de alguém, fora da luta: "
                                 "salvaguarda de Vigor CD 17 ou 6d6 de veneno.", cd=17, dano=[6, 6], tipoDano="veneno"),
    "soro_verdade": _copo("Soro da Verdade", "truth-serum", "No copo de alguém, fora da luta: salvaguarda de Vigor CD 11 "
                          "ou não consegue mentir até o fim da cena.", cd=11, verdade=True),
}

FERRAMENTAS: dict[str, Any] = {pid: _ferramenta(nome, srd, arte, oficio, uso) for pid, nome, srd, arte, oficio, uso, _p in _FERRAMENTAS}
AVENTURA: dict[str, Any] = {linha[0]: _aventura(*linha[1:5], *linha[6:]) for linha in _AVENTURA}

PRECOS: dict[str, int] = {
    **{linha[0]: max(1, int(linha[-1])) for linha in _FERRAMENTAS},
    **{linha[0]: max(1, int(linha[5])) for linha in _AVENTURA},
    "sangue_amargo": 150, "tintura_palida": 250, "torpor": 600, "lagrimas_meia_noite": 1500, "soro_verdade": 150,
}

ITENS: dict[str, Any] = {**FERRAMENTAS, **AVENTURA, **VENENOS_DE_COPO}
