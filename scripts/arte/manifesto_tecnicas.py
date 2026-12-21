"""Gera static/img/tecnicas/manifesto.json: a arte de cada técnica do hub (docs/ux/hub-tecnicas.md).

- Ícone gravado próprio em static/img/tecnicas/<id com hífens>-{64,128,256}.webp, se existir.
- Técnica de pergaminho: o pergaminho do site (static/img/itens/pergaminhos/pergaminho-<id>-*.webp).
- Senão: glifo provisório próprio da técnica (static/tecnicas.js, GLIFOS) e "todo": true. Um glifo por
  técnica, escolhido pelo efeito, para duas técnicas nunca terem o mesmo ícone. Não é arte final.

Também escreve docs/arte/TODO-arte-tecnicas.md (o que ainda precisa de ícone gravado).

Uso: python scripts/arte/manifesto_tecnicas.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from app.catalog import VIAS  # noqa: E402
from app.techniques import ICONE_PROVISORIO, TECNICAS, TIPO_DO_NAIPE, naipe  # noqa: E402

# Gravuras de Via já usadas no site (static/arte-ia.js, seção "vias").
ARQUIVO_VIA = {"culinaria": "via-culinaria-batalha"}

# Glifo provisório de cada técnica sem gravura (nome em static/tecnicas.js, GLIFOS), pelo efeito.
GLIFO_PROVISORIO = {
    "trans_estilhaco_cristal": "cristal",
    "rancor_mao_ressentimento": "mao_sombra",
    "fe_lanca_aurora": "aurora",
    "fe_sol_julgador": "sol_julgador",
    "folego_lamina_vento": "vento",
    "folego_selo_fogo": "selo_fogo",
    "folego_respiracao_calma": "respiro",
    "aura_punho": "punho",
    "aura_impacto": "impacto",
    "aura_pele_ferro": "bigorna",
    "trans_respingo_acido": "gotas",
    "trans_lanca_pedra": "estaca",
    "trans_remendo": "agulha",
    "rancor_toque": "mao_rancor",
    "rancor_grito": "grito",
    "rancor_casca": "casca",
    "fe_chama_sagrada": "chama",
    "fe_lanca_luz": "sol",
    "fe_maos_curam": "cruz",
    "engenho_disparo": "bala",
    "engenho_granada": "bomba",
    "engenho_placa": "placa",
    "sangue_garra": "garras",
    "sangue_dreno": "dreno",
    "sangue_regeneracao": "coracao",
    "culinaria_tempero": "pimenta",
    "culinaria_caldo": "tigela",
    "culinaria_prato_forte": "prato",
    "energia_golpe": "raio",
    "energia_explosao": "explosao",
    "folego_selo_tempestade": "tempestade",
    "folego_lamina_vendaval": "vendaval",
    "folego_selo_sol": "sol_nascente",
    "aura_punho_partemuros": "partemuros",
    "aura_couraca": "couraca",
    "aura_onda_sismica": "sismo",
    "grimorio_bola_brasa": "bola_brasa",
    "grimorio_muralha_gelo": "muralha",
    "grimorio_cadeia_relampagos": "cadeia",
    "trans_pele_pedra": "pedra",
    "trans_chao_engole": "fenda",
    "trans_dissolucao": "dissolucao",
    "rancor_peso_culpa": "culpa",
    "rancor_coro_lamentos": "coro",
    "rancor_sentenca": "sentenca",
    "fe_bencao_restauradora": "bencao",
    "fe_coluna_luz": "coluna",
    "fe_milagre": "milagre",
    "engenho_torreta": "torreta",
    "engenho_escudo_bobinas": "bobinas",
    "engenho_bombarda": "bombarda",
    "sangue_sede_rubra": "sede",
    "sangue_coracao_incansavel": "incansavel",
    "sangue_furia_escarlate": "furia",
    "culinaria_banquete": "banquete",
    "culinaria_pimenta_dragao": "pimenta_dragao",
    "culinaria_prato_mestre": "prato_mestre",
    "energia_rajada": "rajada",
    "energia_barreira": "barreira",
    "energia_torrente": "torrente",
    # SRD 5.2.1, Etapa 4, Lote M1 (os truques).
    "folego_selo_brasa": "brasa",
    "aura_estalo": "estalo",
    "grimorio_sopro_geada": "geada",
    "rancor_escarnio": "escarnio",
    "fe_palavra_rumo": "rumo",
    "engenho_toque_bobina": "toque_bobina",
    "sangue_cuspe_peconha": "peconha",
    "trans_madeira_firme": "madeira",
    "magia_fagulha_vigilia": "fagulha",
    "magia_golpe_certo": "alvo",
    "magia_amparo": "amparo",
    "magia_gole_caldo": "gole",
    "magia_luzes_sinais": "lanterna",
    "magia_maos_oficio": "maos_oficio",
    "magia_sopro_mato": "folha",
    # SRD 5.2.1, Etapa 4, Lote M2 (círculo 1).
    "aura_onda_choque": "onda_choque",
    "culinaria_bagas_partilha": "bagas",
    "engenho_graxa": "graxa",
    "fe_bencao_lume": "lume",
    "folego_selo_golpe": "selo_golpe",
    "grimorio_dardos_tinta": "dardos",
    "rancor_mau_olhado": "olho_torto",
    "sangue_raio_nausea": "nausea",
    "trans_raizes_presas": "raizes",
    "magia_esfera_furta_cor": "esfera",
    "magia_casaca_tinta": "casaca",
    "magia_bicho_companheiro": "bicho",
    "magia_sussurro_torto": "sussurro",
    "magia_peso_ombro": "peso",
    "magia_revide_rancor": "revide",
    "magia_palavra_ergue": "ergue",
    "magia_halo_guarda": "halo",
    "magia_tregua": "tregua",
    "magia_golpe_consagrado": "consagrado",
    "magia_coragem_acesa": "coragem",
    "magia_gas_riso": "riso",
    "magia_golpe_espinho": "espinho",
    "magia_po_vaga_lume": "vaga_lume",
    "magia_leque_fogo": "leque",
    "magia_folego_nevoa": "nevoa",
    "magia_ler_oculto": "oculto",
    "magia_veu_tinta": "veu",
    "magia_criado_ninguem": "criado",
    "magia_despensa_limpa": "despensa",
    "magia_pernas_lebre": "lebre",
    "magia_conversa_bicho": "conversa",
    # SRD 5.2.1, Etapa 4, Lote M3 (círculo 2).
    "aura_brado_racha": "brado",
    "culinaria_caldo_animo": "caldo",
    "engenho_rede_arame": "rede",
    "fe_arma_lume": "arma_lume",
    "folego_corpo_turvo": "turvo",
    "grimorio_riscos_brasa": "riscos",
    "rancor_no_garganta": "no_garganta",
    "sangue_sangria_lenta": "sangria",
    "trans_casca_cerne": "casca_cerne",
    "magia_talento_aceso": "talento",
    "magia_sopro_empurra": "empurra",
    "magia_laco_guarda": "laco",
    "magia_cha_alivio": "cha",
    "magia_chapa_brasa": "chapa",
    "magia_gume_desperto": "gume",
    "magia_animo_sereno": "sereno",
    "magia_facho_palido": "facho",
    "magia_roda_cura": "roda_cura",
    "magia_golpe_aceso": "golpe_aceso",
    "magia_halito_fera": "halito",
    "magia_lamina_brasa": "lamina_brasa",
    "magia_passo_sem_rastro": "sem_rastro",
    "magia_pe_no_ar": "pe_no_ar",
    "magia_brasa_rolante": "brasa_rolante",
    "magia_agulha_mente": "agulha_mente",
    "magia_copias_tinta": "copias",
    "magia_veu_olhos": "veu_olhos",
    "magia_zona_muda": "zona_muda",
    "magia_palavra_mansa": "palavra_mansa",
    "magia_breu": "breu",
    "magia_olhos_abertos": "olhos_abertos",
    "magia_sumir_vista": "sumir",
    "magia_tamanho_trocado": "tamanho",
    "magia_chao_espinhos": "chao_espinhos",
    "magia_rastro_achado": "rastro",
    "magia_verdade_mostra": "verdade",
    "magia_feicao_trocada": "feicao",
    "magia_recado_alado": "recado",
    "magia_tranca_chave": "tranca",
    "magia_abrigo_dobrado": "abrigo",
    "magia_lume_perene": "lume_perene",
    "magia_voz_prende": "voz_prende",
    # SRD 5.2.1, Etapa 4, Lote M4 (círculo 3).
    "aura_pulso_acelerado": "pulso",
    "culinaria_fumaca_panela": "fumaca_panela",
    "engenho_descarga_linha": "descarga",
    "fe_guardas_lume": "guardas_lume",
    "folego_passo_piscante": "piscante",
    "grimorio_areia_relogio": "areia_relogio",
    "rancor_praga_rogada": "praga",
    "sangue_servo_osso": "servo_osso",
    "trans_mato_cerrado": "mato",
    "magia_parede_vento": "parede_vento",
    "magia_colherada_roda": "colherada",
    "magia_marca_armada": "marca_armada",
    "magia_forro_isolante": "forro",
    "magia_fio_esperanca": "esperanca",
    "magia_circulo_cinza": "circulo_cinza",
    "magia_sopro_volta": "sopro_volta",
    "magia_nuvem_raios": "nuvem_raios",
    "magia_corpo_nevoa": "corpo_nevoa",
    "magia_nevasca_curta": "nevasca",
    "magia_desfazer_no": "desfazer_no",
    "magia_palavra_engolida": "engolida",
    "magia_espiral_prende": "espiral",
    "magia_pavor_sangue": "pavor",
    "magia_matilha_chamada": "matilha",
    "magia_olho_distante": "olho_distante",
    "magia_pes_agua": "pes_agua",
    "magia_pedra_esconde": "pedra_esconde",
    "magia_sol_bolso": "sol_bolso",
}


def existe(base: str) -> bool:
    return all((RAIZ / (base.lstrip("/") + f"-{lado}.webp")).is_file() for lado in (64, 128, 256))


def gerar() -> dict:
    tecnicas = {}
    for tid, tecnica in TECNICAS.items():
        propria = "/static/img/tecnicas/" + tid.replace("_", "-")
        rolo = "/static/img/itens/pergaminhos/pergaminho-" + tid.replace("_", "-")
        if existe(propria):
            tecnicas[tid] = {"arte": propria, "origem": "gravura própria", "todo": False}
        elif tecnica["fonte"] == "pergaminho" and existe(rolo):
            tecnicas[tid] = {"arte": rolo, "origem": "pergaminho do site (ideal: ícone do efeito)", "todo": False}
        else:
            tecnicas[tid] = {"arte": None, "provisorio": GLIFO_PROVISORIO.get(tid) or ICONE_PROVISORIO[naipe(tecnica)], "todo": True,
                             "nota": "TODO arte: ícone gravado da técnica"}
    vias = {}
    for via in VIAS:
        base = "/static/img/itens/vias/" + ARQUIVO_VIA.get(via["id"], "via-" + via["id"].replace("_", "-"))
        if existe(base):
            vias[via["id"]] = base
    return {
        "nota": "Gerado por scripts/arte/manifesto_tecnicas.py. Cada arte tem 64, 128 e 256 px em WebP.",
        "tecnicas": tecnicas,
        "vias": vias,
    }


ASSUNTO_GLIFO = {
    "cristal": "estilhaço de cristal", "mao_sombra": "mão de sombra apertando", "aurora": "sol nascendo no horizonte",
    "sol_julgador": "sol com a cruz do juízo",
    "vento": "lufada cortante", "selo_fogo": "selo com chama", "respiro": "pulmões", "punho": "punho fechado",
    "impacto": "estrela de impacto", "bigorna": "bigorna (pele de ferro)", "gotas": "gotas de ácido", "estaca": "lança de pedra",
    "agulha": "agulha e linha", "mao_rancor": "mão espalmada com olho", "grito": "boca e ondas de som", "casca": "casca rachada",
    "chama": "chama", "sol": "sol de raios", "cruz": "cruz de cura", "bala": "projétil", "bomba": "granada com pavio",
    "placa": "placa rebitada", "garras": "três garras", "dreno": "gota com seta", "coracao": "coração com pulso",
    "pimenta": "pimenta", "tigela": "tigela fumegante", "prato": "prato e garfo", "raio": "raio", "explosao": "esfera explodindo",
    "tempestade": "nuvem com raio",
    "vendaval": "lâmina e redemoinho",
    "sol_nascente": "sol nascendo no horizonte",
    "partemuros": "punho quebrando tijolos",
    "couraca": "peitoral de armadura",
    "sismo": "chão rachado com ondas",
    "bola_brasa": "esfera em chamas",
    "muralha": "muro de cristais de gelo",
    "cadeia": "três elos com raio",
    "pedra": "escudo de pedra rachada",
    "fenda": "boca no chão",
    "dissolucao": "frasco derretendo",
    "culpa": "corrente com peso",
    "coro": "três máscaras chorando",
    "sentenca": "martelo de juiz com caveira",
    "bencao": "mãos em concha com brilho",
    "coluna": "feixe de luz vindo do alto",
    "milagre": "porta aberta com luz",
    "torreta": "canhão em tripé",
    "bobinas": "bobina com faíscas",
    "bombarda": "morteiro inclinado",
    "sede": "presas pingando",
    "incansavel": "coração com laço",
    "furia": "olho em fúria com garras",
    "banquete": "mesa posta",
    "pimenta_dragao": "pimenta soltando fogo",
    "prato_mestre": "cloche de prato",
    "rajada": "três setas de energia",
    "barreira": "domo hexagonal",
    "torrente": "jato largo de energia",
    "brasa": "chama pousada na palma da mão",
    "estalo": "estalo de energia saindo de um ponto",
    "geada": "floco de neve",
    "escarnio": "máscara com sorriso torto",
    "rumo": "bússola",
    "toque_bobina": "mão com faísca",
    "peconha": "presa pingando gotas",
    "madeira": "porrete de madeira",
    "fagulha": "estrela de quatro pontas e uma faísca",
    "alvo": "alvo com seta",
    "amparo": "escudo com cruz",
    "gole": "caneca fumegante",
    "lanterna": "lanterna acesa",
    "maos_oficio": "chave inglesa e mão",
    "folha": "folha com nervuras",
    "onda_choque": "ondas de choque saindo de um punho",
    "bagas": "três bagas com uma folha",
    "graxa": "almotolia pingando graxa",
    "lume": "chama de vela sobre duas mãos",
    "selo_golpe": "espada com um selo de fogo na lâmina",
    "dardos": "três dardos voando juntos",
    "olho_torto": "olho torto com sobrancelha franzida",
    "nausea": "raio em espiral verde",
    "raizes": "raízes se fechando em volta de um pé",
    "esfera": "esfera com faixas de cores",
    "casaca": "casaca de botões pintada",
    "bicho": "bichinho de orelhas pontudas",
    "sussurro": "boca com ondas tortas",
    "peso": "peso de ferro com alça",
    "revide": "seta que volta envolta em chama",
    "ergue": "balão de fala com seta para cima",
    "halo": "anel de luz sobre um escudo",
    "tregua": "bandeira branca num mastro",
    "consagrado": "espada erguida com raios de luz",
    "coragem": "coração com uma chama dentro",
    "riso": "rosto rindo com bolhas de gás",
    "espinho": "ramo com espinhos enrolado",
    "vaga_lume": "nuvem de pontos de luz",
    "leque": "leque aberto de chamas",
    "nevoa": "névoa em faixas saindo da boca",
    "oculto": "lupa sobre um olho",
    "veu": "véu de pano sobre um rosto",
    "criado": "luva vazia carregando uma bandeja",
    "despensa": "jarra com uma gota limpa",
    "lebre": "bota com asinha",
    "conversa": "balão de fala com uma pata",
    "brado": "boca aberta com rachaduras saindo",
    "caldo": "tigela de caldo fumegando",
    "rede": "rede de arame com nós",
    "arma_lume": "espada de luz flutuando",
    "turvo": "silhueta repetida e borrada",
    "riscos": "três riscos de fogo em leque",
    "no_garganta": "pescoço com um nó apertado",
    "sangria": "gota que pinga devagar de um braço",
    "casca_cerne": "escudo com textura de casca de árvore",
    "talento": "estrela acesa sobre um punho",
    "empurra": "rajada de vento empurrando",
    "laco": "dois anéis ligados por um fio",
    "cha": "xícara de chá com uma folha",
    "chapa": "placa de metal em brasa",
    "gume": "lâmina com um olho aberto",
    "sereno": "rosto calmo de olhos fechados",
    "facho": "feixe de luz caindo do céu",
    "roda_cura": "mãos em roda em volta de uma cruz",
    "golpe_aceso": "martelo com brilho na cabeça",
    "halito": "cabeça de fera soprando",
    "lamina_brasa": "lâmina feita de chama",
    "sem_rastro": "pegadas que somem",
    "pe_no_ar": "pé flutuando sobre o chão",
    "brasa_rolante": "bola de fogo rolando",
    "agulha_mente": "agulha entrando numa cabeça",
    "copias": "três silhuetas iguais lado a lado",
    "veu_olhos": "olho coberto por uma faixa",
    "zona_muda": "sino com um risco por cima",
    "palavra_mansa": "balão de fala com uma pena",
    "breu": "lua apagada num círculo escuro",
    "olhos_abertos": "olho bem aberto com raios",
    "sumir": "contorno pontilhado de uma pessoa",
    "tamanho": "figura pequena e figura grande",
    "chao_espinhos": "chão coberto de espinhos",
    "rastro": "bússola apontando para um objeto",
    "verdade": "balança com um olho no meio",
    "feicao": "máscara meio sorrindo meio séria",
    "recado": "carta com asas",
    "tranca": "cadeado com uma chave",
    "abrigo": "fresta no ar com uma tenda dentro",
    "lume_perene": "chama fria num castiçal",
    "voz_prende": "boca falando com ouvidos em volta",
    "pulso": "coração com linhas de velocidade",
    "fumaca_panela": "panela soltando fumaça grossa",
    "descarga": "raio reto saindo de uma bobina",
    "guardas_lume": "três chamas em roda de uma figura",
    "piscante": "figura pela metade, pontilhada",
    "areia_relogio": "ampulheta com areia caindo devagar",
    "praga": "dedo apontando com uma gota escura",
    "servo_osso": "osso de pé com uma mão erguida",
    "mato": "capim alto e embolado",
    "parede_vento": "parede de linhas de vento subindo",
    "colherada": "colher com uma cruz em cima",
    "marca_armada": "símbolo riscado no chão com faíscas",
    "forro": "manto dobrado com uma chama barrada",
    "esperanca": "fio de luz subindo de uma mão",
    "circulo_cinza": "círculo pontilhado de cinza no chão",
    "sopro_volta": "boca soprando sobre uma figura deitada",
    "nuvem_raios": "nuvem com dois raios caindo",
    "corpo_nevoa": "silhueta se desfazendo em névoa",
    "nevasca": "flocos de neve em vento forte",
    "desfazer_no": "nó se soltando em dois fios",
    "engolida": "boca fechada com um risco por cima",
    "espiral": "espiral de cores com um olho",
    "pavor": "rosto assustado com uma gota",
    "matilha": "três cabeças de lobo em fila",
    "olho_distante": "olho dentro de uma luneta",
    "pes_agua": "pés sobre linhas de água",
    "pedra_esconde": "rosto saindo de uma parede de pedra",
    "sol_bolso": "sol pequeno saindo de um bolso",
}


def lista_todo(manifesto: dict) -> str:
    """docs/arte/TODO-arte-tecnicas.md: o que ainda precisa de ícone gravado (sem inventar arte)."""
    nome_via = {v["id"]: v["nome"] for v in VIAS}
    linhas = [
        "# TODO arte: ícones das técnicas",
        "",
        "Gerado por `scripts/arte/manifesto_tecnicas.py` a partir de `static/img/tecnicas/manifesto.json`. Não edite à mão.",
        "",
        "Padrão do ícone: ART-BIBLE §14 (gravura em tinta sobre alfa, sem fundo, WebP 64/128/256 em",
        "`static/img/tecnicas/<id-com-hifens>-{64,128,256}.webp`, até ~100 KB). Ao salvar o arquivo, rode o script de novo.",
        "",
        "## O que já existe",
        "",
    ]
    tec = manifesto["tecnicas"]
    proprias = sorted(k for k, v in tec.items() if v["arte"] and "/img/tecnicas/" in v["arte"])
    rolos = sorted(k for k, v in tec.items() if v["arte"] and "/pergaminhos/" in v["arte"])
    todo = [k for k, v in tec.items() if v["todo"]]
    linhas += [
        f"- **Gravura própria ({len(proprias)}):** " + ", ".join(TECNICAS[k]["nome"] for k in proprias) + ".",
        f"- **Pergaminho do site ({len(rolos)}):** cada uma usa a gravura do seu pergaminho, com um selo de cera diferente."
        " Servem, mas o ideal é um ícone do efeito.",
        f"- **Sem arte ({len(todo)}):** usam um glifo provisório próprio (traço SVG em `static/tecnicas.js`, `GLIFOS`),"
        " um por técnica. Não é arte final.",
        "",
        "## Precisam de ícone gravado",
        "",
        "| Técnica | id | Via | Tipo (naipe) | Glifo provisório | Assunto sugerido |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for tid in todo:
        t = TECNICAS[tid]
        n = naipe(t)
        g = tec[tid].get("provisorio") or ""
        linhas.append(f"| {t['nome']} | `{tid}` | {nome_via.get(t['via'], 'Qualquer Via')} | {TIPO_DO_NAIPE[n]} ({n}) "
                      f"| `{g}` | {ASSUNTO_GLIFO.get(g, '')} |")
    linhas += ["", "## Pergaminhos que ganhariam um ícone do efeito", ""]
    linhas += [f"- {TECNICAS[k]['nome']} (`{k}`)" for k in rolos]
    return "\n".join(linhas) + "\n"


if __name__ == "__main__":
    destino = RAIZ / "static/img/tecnicas/manifesto.json"
    destino.write_text(json.dumps(gerar(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    dados = json.loads(destino.read_text(encoding="utf-8"))
    todo = sum(1 for t in dados["tecnicas"].values() if t["todo"])
    (RAIZ / "docs/arte/TODO-arte-tecnicas.md").write_text(lista_todo(dados), encoding="utf-8")
    print(f"{len(dados['tecnicas'])} técnicas, {todo} com TODO arte, {len(dados['vias'])} Vias")
