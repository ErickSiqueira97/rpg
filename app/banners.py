"""Banner de cada história (missão, ato de saga, campanha em grupo): gerado a partir do texto PÚBLICO.

Com centenas de histórias, ninguém desenha um por um: o banner é a descrição de uma gravura
(cenário, até 3 elementos e a paleta do mundo) que o navegador desenha (static/banner.js).
Só entra texto que o jogador já pode ver (título, lugar, objetivo, resumo); ato fechado vira névoa.
Uma ilustração especial pode substituir o banner gerado em ``BANNERS_FIXOS``.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from app import dados_missoes as _dados_missoes

# Elementos: (id, palavras que o chamam). A ordem decide a prioridade quando há muitos.
MOTIVOS = (
    ("rasgo", ("rasgo", "rasgos", "ruptura", "fenda", "cicatriz", "multiverso", "mundos")),
    ("farol", ("farol",)),
    ("sino", ("sino",)),
    ("serpente", ("serpente", "serpe", "dragao", "wyrm")),
    ("caranguejo", ("caranguejo",)),
    ("navio", ("navio", "barco", "naufragio", "casco", "conves", "tripulacao", "corvo-marinho")),
    ("caveira", ("morto", "mortos", "eco", "ecos", "fantasma", "afogado", "cemiterio", "tumba")),
    ("livro", ("livro", "diario", "caderno", "registro", "livro-caixa", "carta")),
    ("coroa", ("coroa", "rei", "rainha", "trono", "nobre", "conde")),
    ("espada", ("espada", "guerra", "duelo", "batalha", "guarda", "torneio", "exercito")),
    ("chama", ("fogo", "chama", "brasa", "incendio", "forja", "fundicao")),
    ("caixa", ("caixa", "cofre", "bau", "carga", "tesouro", "caixotes")),
    ("relogio", ("relogio", "ampulheta", "metronomo", "tempo", "ponteiro")),
    ("lua", ("noite", "lua", "eclipse", "mare")),
    ("mascara", ("mascara", "disfarce", "segredo", "ladrao", "contrabandista")),
    ("olho", ("olho", "visao", "vigia", "observador")),
    ("chave", ("chave", "porta", "fechadura", "portal")),
)
# Cenário (fundo): o primeiro que bater, nesta ordem.
CENAS = (
    ("abismo", ("poco", "abismo", "fundo", "camada", "avesso", "masmorra", "dungeon")),
    ("torre", ("torre", "farol", "campanario")),
    ("mar", ("mar", "praia", "cais", "porto", "mare", "navio", "naufragio", "costa", "ilha")),
    ("cidade", ("mercado", "cidade", "rua", "bairro", "guilda", "vila")),
    ("ruina", ("ruina", "templo", "santuario", "cripta", "altar")),
)
# Paleta pelo mundo.
PALETAS = (
    ("avesso", ("avesso", "poco do avesso")),
    ("cinza", ("cinzario", "cinza", "cinzas")),
    ("aquarela", ("aquarela", "tinta", "cores")),
    ("bronze", ("metronomo", "relogio", "engrenagem")),
)

BANNERS_FIXOS: dict[str, dict] = {
    # A saga principal: o farol de Véspera diante do rasgo no fundo do mundo.
    "cicatriz-do-multiverso": {"cena": "abismo", "motivos": ["farol", "rasgo", "olho"], "paleta": "vespera"},
    # A mesa do Krampus antes de jogar: a vila na noite, os sinos e as candeias, sem a figura dele.
    "grupo-krampus": {"cena": "cidade", "motivos": ["sino", "lua", "chama"], "paleta": "cinza"},
    # A Longa Geada antes de jogar (cartão 159): a vila das velas na noite mais longa, sem o cervo da geada.
    "longa-geada-de-vau-das-candeias": {"cena": "cidade", "motivos": ["chama", "lua"], "paleta": "cinza"},
}
# Pintura que mostra o chefe inteiro, o que a missão só revela jogando (a do Krampus: o rosto dele enche a capa; a da
# Longa Geada: o cervo luminoso no lago, achado da Sol no cartão 159). Ela segue registrada em IMAGENS (o arquivo e a
# licença ficam), mas o banner não a manda antes da revelação: o cartão, a lista de noites e o evento mostram a gravura
# de BANNERS_FIXOS. Depois da revelação (quem já concluiu a missão), banner(..., revelado=True) devolve a pintura.
PINTURAS_GUARDADAS: frozenset[str] = frozenset({"grupo-krampus", "longa-geada-de-vau-das-candeias"})

# Ilustrações pintadas (docs/arte/banners.md): id da história -> arquivo em static/art/banners/.
# O navegador desenha o banner gerado por baixo; a pintura cobre e, se não carregar, a gravura aparece.
PASTA_IMAGENS = "/static/art/banners/"
_DISCO = Path(__file__).resolve().parent.parent / "static" / "art" / "banners"
# Fase C4: as sagas novas, cada uma com capa e 6 atos pintados.
_SAGAS_C4 = ("cerco-de-urdume", "avesso-da-costura", "seis-eras-de-vespera", "herdeiro-da-areia-lenta", "coroa-de-ferrugem")
_PREVISTAS: dict[str, str] = {
    "cicatriz-do-multiverso": "cicatriz-do-multiverso.webp",
    **{f"cicatriz-do-multiverso:{n}": f"cicatriz-do-multiverso-{n}.webp" for n in range(1, 7)},
    "colmeia-de-bronze": "colmeia-de-bronze.webp",
    **{f"colmeia-de-bronze:{n}": f"colmeia-de-bronze-{n}.webp" for n in range(1, 7)},
    "cidade-sem-retrato": "cidade-sem-retrato.webp",
    **{f"cidade-sem-retrato:{n}": f"cidade-sem-retrato-{n}.webp" for n in range(1, 7)},
    # Fase C4: as 5 sagas novas, capa e atos (scripts/arte/banners_d4.py).
    **{s: f"{s}.webp" for s in _SAGAS_C4},
    # A capa usa o Arquivo e o relógio do primeiro ato, em vez do barco semelhante ao Corvo-Marinho.
    "seis-eras-de-vespera": "seis-eras-de-vespera-1.webp",
    **{f"{s}:{n}": f"{s}-{n}.webp" for s in _SAGAS_C4 for n in range(1, 7)},
    # Referências F4: As Fendas do Chamado, capa e atos (pinturas pendentes, assunto separado).
    "fendas-do-chamado": "fendas-do-chamado.webp",
    **{f"fendas-do-chamado:{n}": f"fendas-do-chamado-{n}.webp" for n in range(1, 7)},
    # Referências F4: Os Herdeiros do Inverno Parado, capa e atos (pinturas pendentes, assunto separado).
    "herdeiros-do-inverno-parado": "herdeiros-do-inverno-parado.webp",
    **{f"herdeiros-do-inverno-parado:{n}": f"herdeiros-do-inverno-parado-{n}.webp" for n in range(1, 7)},
    # Plano de 15/12, item 1c: Os Quatro Mestres Antes do Ocaso, capa e atos (pinturas pendentes).
    "quatro-mestres-antes-do-ocaso": "quatro-mestres-antes-do-ocaso.webp",
    **{f"quatro-mestres-antes-do-ocaso:{n}": f"quatro-mestres-antes-do-ocaso-{n}.webp" for n in range(1, 7)},
    # Plano de 15/12, item 1c: A Companhia que Bebe a Terra, capa e atos (pinturas pendentes).
    "companhia-que-bebe-a-terra": "companhia-que-bebe-a-terra.webp",
    **{f"companhia-que-bebe-a-terra:{n}": f"companhia-que-bebe-a-terra-{n}.webp" for n in range(1, 7)},
    # Plano de 15/12, item 1c: O Dia em que Véspera Caiu, capa e atos (pinturas pendentes).
    "dia-em-que-vespera-caiu": "dia-em-que-vespera-caiu.webp",
    **{f"dia-em-que-vespera-caiu:{n}": f"dia-em-que-vespera-caiu-{n}.webp" for n in range(1, 7)},
    # Plano de 15/12, item 1c: O Pacto das Lanternas Acesas, capa e atos (pinturas pendentes).
    "pacto-das-lanternas-acesas": "pacto-das-lanternas-acesas.webp",
    **{f"pacto-das-lanternas-acesas:{n}": f"pacto-das-lanternas-acesas-{n}.webp" for n in range(1, 7)},
    # Plano de 15/12, item 1c: A Legião que Ninguém Conta, capa e atos (pinturas pendentes).
    "legiao-que-ninguem-conta": "legiao-que-ninguem-conta.webp",
    **{f"legiao-que-ninguem-conta:{n}": f"legiao-que-ninguem-conta-{n}.webp" for n in range(1, 7)},
    # Plano de 15/12 (segunda rodada), item 3: A Descida das Sete Cobranças, capa e atos.
    "descida-das-sete-cobrancas": "descida-das-sete-cobrancas.webp",
    **{f"descida-das-sete-cobrancas:{n}": f"descida-das-sete-cobrancas-{n}.webp" for n in range(1, 7)},
    "farol-de-vespera": "farol-de-vespera.webp",
    "livro-do-sal": "livro-do-sal.webp",
    # Pacote comprado (19/12/2026): a arte da carta entra em invólucro SVG (o canal de push só leva texto);
    # o frontend usa o .svg direto e a versão -768 só é pedida para nomes .webp (banner.js).
    "cripta-de-khorval": "cripta-de-khorval.svg",
    "grupo-corvo-marinho": "grupo-corvo-marinho.webp",
    "grupo-grande-contencao": "grupo-grande-contencao.webp",
    **{f"grupo-contencao-{n}": f"grupo-contencao-{n}.webp" for n in range(1, 4)},
    # Fase C5: as campanhas em grupo novas, capa e noites (scripts/arte/banners_d4.py).
    "grupo-leilao-ponteiro": "grupo-leilao-ponteiro.webp",
    **{f"grupo-leilao-{n}": f"grupo-leilao-{n}.webp" for n in range(1, 3)},
    "grupo-cacada-cervo": "grupo-cacada-cervo.webp",
    **{f"grupo-cacada-{n}": f"grupo-cacada-{n}.webp" for n in range(1, 3)},
    "grupo-cerco-bastiao": "grupo-cerco-bastiao.webp",
    **{f"grupo-bastiao-{n}": f"grupo-bastiao-{n}.webp" for n in range(1, 4)},
    # Fase C6: 3 missões solo e 2 campanhas em grupo das Referências.
    **{m: f"{m}.webp" for m in ("missao-urna-da-companhia", "missao-familia-de-rufino", "missao-hora-que-se-repete")},
    # Fase C8: travessias no Corvo-Marinho.
    **{m: f"{m}.webp" for m in ("travessia-livro-de-contas", "travessia-fruto-que-nao-apodrece", "travessia-imediato-partido")},
    "grupo-resgate-da-re": "grupo-resgate-da-re.webp",
    **{f"grupo-re-{n}": f"grupo-re-{n}.webp" for n in range(1, 3)},
    "grupo-escadaria-doze-horas": "grupo-escadaria-doze-horas.webp",
    **{f"grupo-horas-{n}": f"grupo-horas-{n}.webp" for n in range(1, 3)},
    # Fase C10: arcos restantes das Referências, um por PR.
    "missao-estalagem-nomes-riscados": "missao-estalagem-nomes-riscados.webp",
    "missao-correio-que-entrega-ontem": "missao-correio-que-entrega-ontem.webp",
    "missao-exame-dos-cartografos": "missao-exame-dos-cartografos.webp",
    "missao-torneio-da-taca-rachada": "missao-torneio-da-taca-rachada.webp",
    "missao-muralha-de-brumal": "missao-muralha-de-brumal.webp",
    # Plano de 15/12, item 1: missões solo dos ranks A e S (pinturas pendentes; prompts em scripts/arte/banners_d4.py).
    **{m: f"{m}.webp" for m in (
        "missao-casa-das-criancas-de-ferro",
        "missao-menina-que-segura-a-tempestade",
        "missao-homem-que-desfia-os-anos",
        "missao-casa-que-anda-sobre-a-tinta",
        "missao-palavra-que-o-comendador-levou",
        "missao-tres-que-cavam-a-cinza",
        "missao-camaras-do-relogio-que-testa",
        "missao-escada-que-fura-o-teto-do-rasgo",
        "missao-pedido-que-vira-vidro",
    )},
    "grupo-caravana-sono-lento": "grupo-caravana-sono-lento.webp",
    **{f"grupo-sono-{n}": f"grupo-sono-{n}.webp" for n in range(1, 3)},
    "grupo-feira-virou-pedra": "grupo-feira-virou-pedra.webp",
    **{f"grupo-feira-{n}": f"grupo-feira-{n}.webp" for n in range(1, 3)},
    "grupo-serpe-debaixo-da-prata": "grupo-serpe-debaixo-da-prata.webp",
    **{f"grupo-serpe-{n}": f"grupo-serpe-{n}.webp" for n in range(1, 3)},
    "grupo-viveiro-apagou-vale": "grupo-viveiro-apagou-vale.webp",
    **{f"grupo-viveiro-{n}": f"grupo-viveiro-{n}.webp" for n in range(1, 3)},
    "grupo-seis-lentes-rasgo": "grupo-seis-lentes-rasgo.webp",
    **{f"grupo-lentes-{n}": f"grupo-lentes-{n}.webp" for n in range(1, 3)},
    # Referências F4: As Provas dos Novatos (pinturas pendentes, assunto separado).
    "grupo-provas-dos-novatos": "grupo-provas-dos-novatos.webp",
    **{f"grupo-provas-{n}": f"grupo-provas-{n}.webp" for n in range(1, 3)},
    # Referências F4: O Festival das Academias (pinturas pendentes, assunto separado).
    "grupo-festival-das-academias": "grupo-festival-das-academias.webp",
    **{f"grupo-festival-{n}": f"grupo-festival-{n}.webp" for n in range(1, 3)},
    # Plano de 15/12, item 1: as 6 campanhas em grupo do topo (pinturas pendentes; prompts em scripts/arte/banners_d4.py).
    "grupo-torre-das-cartas-vivas": "grupo-torre-das-cartas-vivas.webp",
    "grupo-torre-cartas-1": "grupo-torre-cartas-1.webp",
    "grupo-torre-cartas-2": "grupo-torre-cartas-2.webp",
    "grupo-semente-que-cobra": "grupo-semente-que-cobra.webp",
    "grupo-semente-1": "grupo-semente-1.webp",
    "grupo-semente-2": "grupo-semente-2.webp",
    "grupo-saloes-do-avesso": "grupo-saloes-do-avesso.webp",
    "grupo-saloes-1": "grupo-saloes-1.webp",
    "grupo-saloes-2": "grupo-saloes-2.webp",
    "grupo-saloes-3": "grupo-saloes-3.webp",
    "grupo-horas-vazias-do-areal": "grupo-horas-vazias-do-areal.webp",
    "grupo-horas-vazias-1": "grupo-horas-vazias-1.webp",
    "grupo-horas-vazias-2": "grupo-horas-vazias-2.webp",
    "grupo-horas-vazias-3": "grupo-horas-vazias-3.webp",
    "grupo-rachadura-na-bigorna": "grupo-rachadura-na-bigorna.webp",
    "grupo-bigorna-1": "grupo-bigorna-1.webp",
    "grupo-bigorna-2": "grupo-bigorna-2.webp",
    "grupo-bigorna-3": "grupo-bigorna-3.webp",
    "grupo-fiandeira-atras-das-linhas": "grupo-fiandeira-atras-das-linhas.webp",
    "grupo-fiandeira-1": "grupo-fiandeira-1.webp",
    "grupo-fiandeira-2": "grupo-fiandeira-2.webp",
    # Plano de 15/12 (segunda rodada), item 3: A Praça do Patíbulo, capa e noites.
    "grupo-praca-do-patibulo": "grupo-praca-do-patibulo.webp",
    "grupo-patibulo-1": "grupo-patibulo-1.webp",
    "grupo-patibulo-2": "grupo-patibulo-2.webp",
    "grupo-patibulo-3": "grupo-patibulo-3.webp",
    # Evento Grimdale, batida 2: a mesa do Krampus (banner-krampus-v2, aprovado; docs/fases/fase-grimdale-krampus-mesa.md).
    "grupo-krampus": "grupo-krampus.webp",
    # Fase D4: a Prova, os contratos e as rotinas da Guilda, cada um com a sua pintura.
    "prova-da-guilda": "prova-da-guilda.webp",
    **{c: f"{c}.webp" for c in (
        "contrato-horto-borrado", "contrato-feira-horas-vagas", "contrato-ninho-raso", "contrato-estrada-de-brasa",
        "contrato-masmorra-contrapeso", "contrato-vale-desbotado", "contrato-poco-segundo", "contrato-torres-de-cinza",
        "contrato-fenda-rubra",
        # Fase C2
        "contrato-lote-sem-mundo", "contrato-caderno-de-cinzas", "contrato-cartas-ao-ontem",
        "contrato-estalagem-sem-nome", "contrato-cacada-do-rasgo",
        # Plano de 15/12, item 6 (pintura pendente: até ela subir, o contrato usa a gravura gerada)
        "contrato-pedagio-da-vila-seca",
    )},
    **{f"rotina-{tipo}-{mundo}": f"rotina-{tipo}-{mundo}.webp"
       for tipo in ("praga", "escolta", "achado", "recado")
       for mundo in ("vespera", "metronomo", "aquarela", "cinzario", "avesso")},
}
# Rotina: a pintura é do tipo e do mundo; o rank (sufixo "-e" ... "-s") não muda o lugar nem o serviço.
_RANK_DA_ROTINA = re.compile(r"^(rotina-[a-z]+-[a-z]+)-[edcbas]$")
# Caçada (rotina-caca-<mundo>-<rank>-<criatura>): enquanto não tem pintura própria, usa a da praga do mesmo mundo.
_CACADA = re.compile(r"^rotina-caca-([a-z]+)-[edcbas]-[a-z0-9_]+$")


def chave_da_imagem(chave: str) -> str:
    m = _RANK_DA_ROTINA.match(chave)
    if m:
        return m.group(1)
    c = _CACADA.match(chave)
    return f"rotina-praga-{c.group(1)}" if c else chave
# Missões geradas pelo importador (scripts/gerar_missao.py): o banner mora no data/missoes/<id>.json.
_PREVISTAS.update(_dados_missoes.banners())

# Só entra o que já existe no disco: história sem pintura fica com a gravura gerada.
IMAGENS: dict[str, str] = {chave: arq for chave, arq in _PREVISTAS.items() if (_DISCO / arq).is_file()}


@lru_cache(maxsize=None)
def versao_da_imagem(arquivo: str) -> str:
    """Hash do arquivo que o cartão baixa (a versão de 768 px ou, sem ela, o original), igual ao ?v= do app/estaticos.py.
    Vai na URL da pintura: arte trocada é URL nova, e o navegador nunca mostra a antiga que tinha guardada."""
    original = _DISCO / arquivo
    leve = original.with_name(original.stem + "-768.webp")
    usado = leve if original.suffix == ".webp" and leve.is_file() else original
    return hashlib.sha256(usado.read_bytes()).hexdigest()[:10]


def _fold(texto: str) -> str:
    sem = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    return " " + re.sub(r"[^a-z0-9-]+", " ", sem.lower()) + " "


def _tem(fold: str, palavras) -> bool:
    return any(f" {p} " in fold for p in palavras)


def banner(chave: str, *textos: str, fechado: bool = False, revelado: bool = False) -> dict:
    """Descrição do banner: cenário, motivos (até 3), paleta e semente (variação estável por história).

    ``revelado``: o jogador já viveu a revelação da história (concluiu a missão); só então a pintura guardada
    (PINTURAS_GUARDADAS) volta ao banner. Sem isso, nem a URL dela sai para o navegador."""
    semente = int(hashlib.sha1(chave.encode()).hexdigest()[:8], 16)
    if fechado:
        return {"cena": "nevoa", "motivos": [], "paleta": "nevoa", "semente": semente, "fechado": True}
    guardada = chave_da_imagem(chave) in PINTURAS_GUARDADAS and not revelado
    if chave in BANNERS_FIXOS:
        desc = {**BANNERS_FIXOS[chave], "semente": semente}
    else:
        fold = _fold(" ".join(t for t in textos if t))
        motivos = [mid for mid, palavras in MOTIVOS if _tem(fold, palavras)][:3]
        cena = next((cid for cid, palavras in CENAS if _tem(fold, palavras)), "campo")
        paleta = next((pid for pid, palavras in PALETAS if _tem(fold, palavras)), "vespera")
        desc = {"cena": cena, "motivos": motivos or ["chave"], "paleta": paleta, "semente": semente}
    if guardada and chave_da_imagem(chave) == "longa-geada-de-vau-das-candeias":
        desc["previaGeada"] = True
    imagem = None if guardada else IMAGENS.get(chave_da_imagem(chave))
    if imagem:
        desc["imagem"] = PASTA_IMAGENS + imagem
        desc["versao"] = versao_da_imagem(imagem)
    return desc
