"""Mesa em grupo: constantes, esquema do banco, o erro da mesa e as funções puras que o GrupoService usa."""

from __future__ import annotations

import json
import re

from app.link_sala import LINK_SEGUNDOS as _LINK_SEGUNDOS, LinkErro
from app.story import repete_abertura

MIN_JOGADORES, MAX_JOGADORES = 2, 8


CONVITE_SEGUNDOS = 48 * 3600


MAX_MESAS_ABERTAS = 1  # mesas ativas (sala, em jogo ou pausada) em que uma conta participa ao mesmo tempo


# Mesma resposta para nome inexistente e para quem não pode ser convidado: não revela se a conta existe.
CONVITE_NEUTRO = "Não deu para convidar {nome}. Confira o nome exato do jogador."


MAX_INVOCADOS = 5  # com até 2 heróis; mesa maior chama mais (app/mesa_escala.teto_de_invocados)


# O que o sino da Grande Contenção chama a cada rodada (modelo padrão de AtoGrupo.invocado).
_INVOCADO_SINO = {"nome": "Eco chamado pelo sino", "vida": 8, "ca": 12, "ataque": 3, "dado": 6, "danoMod": 1,
                  "tipoDano": "necrotico", "eco": True, "anuncio": "O sino toca: um Eco se levanta {onde}.",
                  "chamada": "um Eco"}


# Saguão (a mesa em lobby): sala parada fecha sozinha; link da sala para mandar no WhatsApp; chat curto.
SALA_INATIVA_SEGUNDOS = 30 * 60


CAMPANHA_INATIVA_SEGUNDOS = 30 * 60  # campanha em jogo sem nenhuma ação por 30 min pausa (Fase 1d; antes era encerrada)
# Campanha pausada (Fase 1d): {"desde": epoch, "motivo": "inativa" | "anfitriao"} no dados_json da mesa.
CAMPO_PAUSA = "pausa"
# Anfitrião que saiu no meio da campanha (Bambu, cartão 11): {"para": user_id de quem assumiu, "de": herói de quem
# saiu} no dados_json, até quem assumiu abrir a mesa. É o aviso dele no saguão.
CAMPO_ANFITRIAO_PASSOU = "anfitriaoPassou"
# A mesma troca para todos que ficaram (cartão 140): {"para", "de", "rodada"}; a mesa a mostra durante aquela rodada.
CAMPO_ANFITRIAO_TROCA = "anfitriaoTroca"
TEXTO_PAUSA = {
    "inativa": ("A {que} foi pausada depois de 30 minutos sem nenhuma ação na mesa. Tudo fica salvo: "
                "qualquer jogador da mesa pode tocar em \"Retomar de onde parou\" para seguir da mesma rodada."),
    "anfitriao": ("{quem} pausou a {que}. Tudo fica salvo: qualquer jogador da mesa pode tocar em "
                  "\"Retomar de onde parou\" para seguir da mesma rodada."),
}


SALA_TOQUE_SEGUNDOS = 60  # quem está olhando a sala mantém ela aberta (no máximo 1 gravação por minuto)


# A sala se entra por link (app/link_sala.py): o token mora nas colunas grupos.codigo / grupos.codigo_expira, que
# antes guardavam o código de 6 letras (sem migração nos dois bancos). O código digitado não existe mais.
LINK_SEGUNDOS = _LINK_SEGUNDOS


CHAT_MAX, CHAT_POR_MINUTO, CHAT_GUARDAR = 300, 5, 50


# Aviso de convite na tela do amigo (contra spam): "Agora não" conta como recusa e a pessoa não recebe convite
# de ninguém por 5 min; "Recusar" segura um novo convite do mesmo anfitrião por 5 min. "Convidar de novo",
# para convite ainda não visto, no máximo 1 vez por minuto.
PAUSA_CONVITE_SEGUNDOS = 5 * 60


RECONVITE_SEGUNDOS = 60


# A concentração é de cada herói: cada um sustenta a sua, e perder o foco não derruba a do outro. Só existe no
# herói: a cópia que mesas antigas guardaram no mundo comum não tem dono (era de quem agiu por último), não vaza
# para a visão de ninguém e o primeiro _devolver a apaga.
# Cartão 296: o acúmulo do Forjado na Luta também; no mundo comum a falha de um dava "forjado +N" ao ataque do outro.
# Cartão 355: a memória da última ação (o "nada mudou" de app/engine/acao_fontes.acao_repetida) também; no mundo comum
# o texto de um herói, com a falha de outro, saía como a falha repetida dele, sem dado.
# Cartão 212 (o "bônus instável" da prova da mesa; correção do PR #673): o bônus/vantagem do próximo teste (Bússola,
# Manual, Forja, tinta) também; no mundo comum o próximo teste de outro herói consumia o bônus de quem usou o item.
SO_DO_HEROI = ("furtivo", "concentracao", "_danoConcentracao", "aliadosDaMesa", "forjadoAcumulo",
               "ultimaAcao", "ultimaSemTeste", "ultimaLinhas", "ultimaResolucao", "ultimaAcaoEscopo",
               "bonusProximoTeste", "vantagemProximoTeste", "chamado")  # chamado: o Poço é de cada um (cartão 390)

# Números de cada herói: ficam fora do mundo comum ("local" é a frente onde ele está).
VITAIS = ("vida", "vidaMax", "vidaTemp", "furiaAtiva", "dadosVida", "pe", "peMax", "energia", "energiaMax", "exaustao", "condicoes",
          "condicaoRodadas", "condicaoSalvar", "condicaoFonte", "condicaoMagica", "usos", "reacaoUsada", "morte", "morto", "causaMorte", "inventario", "equipados", "formas", "zona", "runas",
          "kitInicial", "maiorUsada", "descansoCurto", "elixir", "membroTravado", "local",
          "ultimaRolagem", "turno", "dadosBonus", "amparo", "armaDaVia", "golpeCerto", "bencao", "marcaAlvo", "halo", "coragem",
          "companheiro", "casacaTinta", "tregua", "proximoGolpe", "turvo", "casca", "talento", "laco", "semRastro", "copias",
          "sumido", "tamanho", "noAr", "resisteVeneno", "pulso", "piscante", "paredeVento", "forro", "esperanca", "circulo",
          "nevoa", "maldicaoSolta",
          "pergaminhosProntos",  # reação lida de pergaminho: é de quem leu (app/engine/pergaminhos.py)
          "fugaHeroi", "caca",  # Fase 4.2+4.4: o progresso na fuga e os sinais de caça percebidos são de cada um
          "ofertaInspiracao", "salvaguardaFalhou",  # Fase 2, Prompt 1: a oferta de Inspiração é do herói que rolou
          *SO_DO_HEROI)


# Ecos de reserva para quem ainda não derrubou ninguém (personagem novo).
ECOS_RESERVA = (
    ("Contrabandista de Sal", "caiu no armazém alagado do cais"),
    ("Guardião do Farol de Véspera", "foi superado diante do farol"),
    ("Afogado sem nome", "morreu no naufrágio de anos atrás"),
    ("Caranguejo-Rei do Corvo-Marinho", "caiu no porão do Corvo-Marinho"),
)


SCHEMA = """
CREATE TABLE IF NOT EXISTS grupos (
    id TEXT PRIMARY KEY,
    host_user_id TEXT NOT NULL REFERENCES users(id),
    script_id TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('lobby', 'ativo', 'encerrado', 'cancelado')),
    round INTEGER NOT NULL DEFAULT 0,
    world_json TEXT NOT NULL DEFAULT '{}',
    rolagens_json TEXT NOT NULL DEFAULT '[]',
    resultado TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS grupo_membros (
    grupo_id TEXT NOT NULL REFERENCES grupos(id),
    user_id TEXT NOT NULL REFERENCES users(id),
    seat INTEGER NOT NULL CHECK (seat BETWEEN 0 AND 7),
    character_id TEXT,
    state TEXT NOT NULL CHECK (state IN ('convidado', 'aceito', 'recusado', 'saiu')),
    invited_at INTEGER NOT NULL,
    PRIMARY KEY (grupo_id, user_id),
    UNIQUE (grupo_id, seat)
);
CREATE TABLE IF NOT EXISTS grupo_acoes (
    grupo_id TEXT NOT NULL REFERENCES grupos(id),
    round INTEGER NOT NULL,
    user_id TEXT NOT NULL,
    texto TEXT NOT NULL DEFAULT '',
    pronto INTEGER NOT NULL DEFAULT 0,
    turno_dia TEXT NOT NULL DEFAULT '',
    updated_at INTEGER NOT NULL,
    PRIMARY KEY (grupo_id, round, user_id)
);
CREATE TABLE IF NOT EXISTS grupo_mensagens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    grupo_id TEXT NOT NULL REFERENCES grupos(id),
    round INTEGER NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('jogador', 'narrador', 'sistema')),
    user_id TEXT,
    content TEXT NOT NULL,
    created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS grupo_chat (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    grupo_id TEXT NOT NULL REFERENCES grupos(id),
    user_id TEXT,
    nome_heroi TEXT,
    texto TEXT NOT NULL,
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS grupo_chat_grupo ON grupo_chat(grupo_id, id);
CREATE INDEX IF NOT EXISTS grupo_membros_user ON grupo_membros(user_id, state);
CREATE TABLE IF NOT EXISTS grupo_pausas (
    de_user_id TEXT NOT NULL,
    para_user_id TEXT NOT NULL,
    ate INTEGER NOT NULL,
    motivo TEXT NOT NULL DEFAULT 'recusou',
    PRIMARY KEY (de_user_id, para_user_id)
);
CREATE INDEX IF NOT EXISTS grupo_mensagens_grupo ON grupo_mensagens(grupo_id, id);
"""


GRUPO_NOTA = """
MESA EM GRUPO
- Há vários protagonistas: o GRUPO listado abaixo, cada um com o nome da própria ficha. Narre apenas as ações declaradas nesta rodada em <acao_do_jogador>, na ordem dada, com o RESULTADO_TRAVADO de cada uma, e a resposta da cena.
- A lista GRUPO indica presença. Na abertura e para quem não enviou ação nesta rodada, não invente ações, falas, votos ou decisões. Não repita como nova uma ação do histórico.
- Continue a partir da última cena sem repetir a abertura. Só atribua fala direta ao herói se ele escreveu essas palavras na própria ação. NPCs podem falar.
- Quem está escondido ao fim da rodada continua sem ser visto. Um aliado à vista não denuncia automaticamente os demais.
- Chame cada herói pelo nome. Não decida o que nenhum deles faz depois; termine com a cena aberta para a próxima rodada do grupo.
- Heróis podem se ajudar, discordar e agir em lugares diferentes da mesma cena. Respeite o que cada um declarou.
- FRENTES: quando os heróis estão em frentes diferentes, narre em cortes, um parágrafo por frente ("No cais, ..."; "Enquanto isso, nas salinas, ..."). Quem está na mesma frente aparece junto. Inimigos de uma frente só agem nela.
- ECOS: são mortos que voltaram com a lembrança de como caíram. Um Eco só sabe o que viveu e a cena da própria queda. Quando um herói perdoa, provoca ou destrói um Eco, registre no <estado> "ecos": {"nome do Eco": "perdoado" | "provocado" | "destruido"}.
- No <estado>, "beat" resume a rodada com os nomes. Não mande "local": a frente de cada herói é escolha do jogador.
- Prosa de 2 a 5 parágrafos curtos, ritmo de mesa ao vivo.
"""


# O CHECK do assento de antes da mesa de 8 (Fase 4.2+4.4), como cada banco o escreve.
_ASSENTO_ANTIGO = "seat BETWEEN 0 AND 5"
_ASSENTO_PG = "SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conname = 'grupo_membros_seat_check'"


def migrar_assentos(db) -> bool:
    """Mesa de até 8 heróis: banco criado quando a mesa tinha 6 lugares aceita os assentos 6 e 7, sem mexer em
    nenhuma linha. Idempotente; devolve se migrou. Chame com store._lock."""
    if not hasattr(db, "create_function"):  # PostgreSQL (app/db_postgres.py): troca só a regra da coluna
        regra = db.execute(_ASSENTO_PG).fetchone()
        if regra is None or "5" not in str(regra[0]):
            return False
        db.execute("ALTER TABLE grupo_membros DROP CONSTRAINT grupo_membros_seat_check")
        db.execute("ALTER TABLE grupo_membros ADD CONSTRAINT grupo_membros_seat_check CHECK (seat BETWEEN 0 AND 7)")
        return True
    # SQLite não troca o CHECK de uma tabela: cria a nova, copia as linhas e troca o nome, numa transação só.
    antiga = db.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'grupo_membros'").fetchone()[0]
    if _ASSENTO_ANTIGO not in antiga:
        return False
    nova = antiga.replace(_ASSENTO_ANTIGO, "seat BETWEEN 0 AND 7").replace("grupo_membros", "grupo_membros_8", 1)
    db.commit()
    db.execute("BEGIN IMMEDIATE")
    try:
        db.execute(nova)
        db.execute("INSERT INTO grupo_membros_8 SELECT * FROM grupo_membros")
        db.execute("DROP TABLE grupo_membros")
        db.execute("ALTER TABLE grupo_membros_8 RENAME TO grupo_membros")
        db.execute("CREATE INDEX IF NOT EXISTS grupo_membros_user ON grupo_membros(user_id, state)")
        db.commit()
    except BaseException:
        db.rollback()
        raise
    return True


class GrupoErro(LinkErro):
    """Erro da mesa (status HTTP, código curto, mensagem). Herda do erro do link: a rota /api/salas/entrar o mostra."""


def _copia(valor):
    return json.loads(json.dumps(valor))


def _visao(mundo: dict, heroi: dict) -> dict:
    """O mundo como o motor vê para um herói: o comum, os números dele e só os inimigos da frente dele."""
    # A última rolagem e a rodada de ações são de cada herói (bug 21, 15/12): a do mundo comum é de antes.
    v = _copia({k: val for k, val in mundo.items() if k not in {"grupo", "ultimaRolagem", "turno", *SO_DO_HEROI}})
    v.update(_copia(heroi))
    frente = heroi.get("local") or ""
    if (mundo.get("grupo") or {}).get("frentes"):
        v["inimigos"] = [i for i in v.get("inimigos") or [] if not i.get("frente") or i.get("frente") == frente]
        if frente:
            v["local"] = frente
    return v


def aliados_da_mesa(mundo: dict, heroi_id: str, nomes: dict[str, str]) -> list[dict]:
    """Os outros heróis da mesa para o motor (cartão 150): id, nome, se estão na mesma frente de quem age e se estão
    de pé (cartão 313: sem ninguém de pé na luta, o caído estável não espera por ela). Quem saiu da mesa não entra."""
    grupo = mundo.get("grupo") or {}
    herois = grupo.get("herois") or {}
    local = (herois.get(heroi_id) or {}).get("local") or ""
    return [{"id": uid, "nome": nomes.get(uid) or "", "perto": not grupo.get("frentes") or (h.get("local") or "") == local,
             "dePe": int(h.get("vida") or 0) > 0}
            for uid, h in herois.items() if uid != heroi_id and nomes.get(uid)]


def _devolver(mundo: dict, heroi_id: str, resolvido: dict, frente: str) -> None:
    """Depois da ação: os números voltam para o herói, os inimigos vistos voltam ao mundo comum (por id) e o resto
    (marcos, objetos, NPCs) fica com o mundo comum."""
    grupo = mundo["grupo"]
    antes = grupo["herois"].get(heroi_id) or {}
    novo = {k: resolvido[k] for k in VITAIS if k in resolvido}
    if grupo.get("frentes"):
        novo["local"] = antes.get("local") or frente  # a frente é escolha do jogador, não do motor
    grupo["herois"][heroi_id] = novo
    vistos = {i.get("id"): i for i in resolvido.get("inimigos") or [] if isinstance(i, dict)}
    comuns = []
    for inimigo in mundo.get("inimigos") or []:
        comuns.append(vistos.pop(inimigo.get("id"), inimigo))
    for novo_inimigo in vistos.values():  # surgiu na ação: fica na frente de quem agiu
        if grupo.get("frentes") and not novo_inimigo.get("frente"):
            novo_inimigo["frente"] = frente
        comuns.append(novo_inimigo)
    for k, val in resolvido.items():
        if k not in VITAIS and k not in {"grupo", "inimigos"}:
            mundo[k] = val
    mundo["inimigos"] = comuns
    for k in SO_DO_HEROI:
        mundo.pop(k, None)


def entregar_auxilios(mundo: dict, nomes: dict[str, str]) -> list[str]:
    """Palavra de Rumo, Amparo e Gole de Caldo (SRD 5.2.1, Etapa 4) usados nesta ação: o motor deixa o pedido em
    `auxilios` e aqui ele chega ao herói citado pelo nome na ação. Sem nome: fica com quem usou, ou, no Gole de
    Caldo, vai para o primeiro aliado caído na mesma frente. Devolve as linhas para a mesa."""
    from app.engine.magias_srd import aplicar_auxilio

    herois = (mundo.get("grupo") or {}).get("herois") or {}
    linhas = _dano_do_laco(mundo, herois, nomes)
    for aux in mundo.pop("auxilios", None) or []:
        alvos = _alvos_do_auxilio(aux, herois, nomes, bool((mundo.get("grupo") or {}).get("frentes")))
        fonte = str(aux.get("fonte") or "Auxílio")
        if not alvos and aux.get("tipo") in {"estabilizar", "revive"}:
            linhas.append(f"{fonte}: nenhum aliado caído perto para receber.")
        linhas.extend(f"{fonte}: {nomes.get(alvo) or 'o aliado'} {_entregar(herois[alvo], aux, aplicar_auxilio)}." for alvo in alvos)
    return linhas


def _entregar(heroi: dict, aux: dict, aplicar_auxilio) -> str:
    if aux.get("tipo") == "fuga_ajuda":  # distrair a ameaça na cena de fuga
        from app.engine.fuga import receber_ajuda

        return receber_ajuda(heroi, int(aux.get("valor") or 0))
    return aplicar_auxilio(heroi, aux)


def _alvos_do_auxilio(aux: dict, herois: dict, nomes: dict[str, str], frentes: bool) -> list[str]:
    """Quem recebe: o citado (sem nome, quem usou); no Gole de Caldo, o primeiro caído; na Bênção do Lume (Lote M2),
    até N aliados citados (quem usou já tem a dele); nas Bagas da Partilha, quem usou e todos na mesma frente."""
    from app.story import _fold_text

    de = str(aux.get("de") or "")
    texto = " " + " ".join(re.findall(r"\w+", _fold_text(str(aux.get("texto") or "")))) + " "
    local = (herois.get(de) or {}).get("local") or ""
    perto = [uid for uid in herois if uid != de and (not frentes or (herois[uid].get("local") or "") == local)]
    citados = [uid for uid in perto if _citado(nomes.get(uid) or "", texto)]
    proprio = [de] if de in herois else []
    tipo = str(aux.get("tipo") or "")
    if tipo == "fuga_ajuda":
        from app.engine import fuga

        return fuga.quem_recebe(herois, de, citados, perto)
    if tipo == "cura":
        return _quem_a_cura_alcanca(aux, herois, nomes, perto, proprio, texto)
    if tipo in _QUEM_RECEBE:
        return _QUEM_RECEBE[tipo](citados, perto, proprio, aux)
    if tipo not in {"estabilizar", "revive"}:
        return citados[:1] or proprio
    caidos = [uid for uid in citados or perto if int(herois[uid].get("vida") or 0) <= 0 and not herois[uid].get("morto")]
    return caidos[:1]


def _quem_a_cura_alcanca(aux: dict, herois: dict, nomes: dict[str, str], perto: list[str], proprio: list[str],
                         texto: str) -> list[str]:
    """Cartão 150: a cura vai para o aliado nomeado na ação (o escolhido pelo motor, ou o primeiro nome depois da
    técnica); "em mim" ou sem nome, fica com quem usou. Nunca cai num terceiro só por vir antes na ordem da mesa."""
    from app.engine.intencao import alvo_da_cura

    if str(aux.get("alvo") or "") in herois:
        return [str(aux["alvo"])]
    aliados = [{"id": uid, "nome": nomes.get(uid) or ""} for uid in perto]
    alvo = alvo_da_cura(texto, aliados, str(aux.get("fonte") or ""))
    return [alvo] if alvo else proprio


# Quem recebe cada auxílio: (citados, perto, quem usou, auxílio) -> heróis. Os outros: o citado, ou quem usou.
_QUEM_RECEBE = {
    "bencao": lambda citados, perto, proprio, aux: citados[: int(aux.get("aliados") or 2)],
    "cura_frente": lambda citados, perto, proprio, aux: [*proprio, *perto],
    # Lote M3: Caldo de Ânimo e Roda de Cura (quem usou e mais 2), Ânimo Sereno (a frente toda) e Passo sem Rastro
    # (quem usou já tem o dele).
    "animo": lambda citados, perto, proprio, aux: [*proprio, *(citados or perto)[:2]],
    "cura_roda": lambda citados, perto, proprio, aux: [*proprio, *(citados or perto)[:2]],
    "sereno": lambda citados, perto, proprio, aux: [*proprio, *perto],
    "sem_rastro": lambda citados, perto, proprio, aux: perto,
    # Lote M4: Parede de Vento, Fio de Esperança e Círculo de Cinza (quem usou já tem o dele) vão para a frente toda.
    "estado_m4": lambda citados, perto, proprio, aux: perto,
}


def _dano_do_laco(mundo: dict, herois: dict, nomes: dict[str, str]) -> list[str]:
    """Laço de Guarda (Lote M3): a metade do dano que o aliado mandou chega a quem lançou o laço. O laço nunca
    derruba: quem lançou fica com 1 PV no mínimo."""
    linhas = []
    for parte in mundo.pop("lacoDano", None) or []:
        heroi = herois.get(str(parte.get("de") or ""))
        if not heroi or int(heroi.get("vida") or 0) <= 0:
            continue
        antes = int(heroi.get("vida") or 0)
        heroi["vida"] = max(1, antes - int(parte.get("valor") or 0))
        quem = nomes.get(str(parte.get("de"))) or "quem lançou o laço"
        linhas.append(f"{parte.get('fonte') or 'Laço de Guarda'}: {quem} leva {antes - heroi['vida']} pelo laço "
                      f"(vida {heroi['vida']}/{heroi.get('vidaMax') or heroi['vida']}).")
    return linhas


def _citado(nome: str, texto: str) -> bool:
    """O nome inteiro ou o primeiro nome (3 letras ou mais) aparece como palavra na ação."""
    from app.story import _fold_text

    nome = " ".join(re.findall(r"\w+", _fold_text(nome)))
    if not nome:
        return False
    primeiro = nome.split()[0]
    return f" {nome} " in texto or (len(primeiro) >= 3 and f" {primeiro} " in texto)


def _eco(nome: str, como: str, heroi: str, nivel: int, frente: str, seq: int, importancia: int = 3) -> dict:
    vida = 6 + 2 * max(1, nivel)
    return {"id": f"eco_{seq}", "nome": f"Eco de {nome}", "origem": nome, "como": como, "heroi": heroi,
            "vida": vida, "vidaMax": vida, "ca": 12, "ataque": 2 + max(1, nivel) // 2, "dado": 6, "danoMod": 1,
            "tipoDano": "necrotico", "ativo": False, "frente": frente, "eco": True, "importancia": importancia}


def _paragrafos(texto: str) -> list[str]:
    return [p.strip() for p in str(texto or "").split("\n") if p.strip()]


def _sem_repeticao(texto: str, anteriores: list[str]) -> str:
    """Tira da narração nova os parágrafos que repetem a abertura ou uma cena anterior do ato (o mesmo
    texto ou o mesmo com pequenas variações). O resto da cena fica como veio."""
    if not anteriores:
        return texto
    antigos = [p for t in anteriores for p in _paragrafos(t)]
    if any(repete_abertura(texto, t) for t in anteriores):
        # A cena inteira reconta a abertura (mesmo texto com variações): compara parágrafo a parágrafo
        # abaixo e fica só o que for novo de verdade.
        antigos += [" ".join(_paragrafos(t)) for t in anteriores]
    import difflib

    from app.story import _fold_text

    def igual(a: str, b: str) -> bool:
        fa, fb = " ".join(_fold_text(a).split()), " ".join(_fold_text(b).split())
        if not fa or not fb:
            return False
        if fa == fb:
            return True
        if min(len(fa), len(fb)) < 60:
            return False
        return difflib.SequenceMatcher(None, fa, fb, autojunk=False).ratio() >= 0.75

    # Às vezes a novidade vem colada ao fim da abertura, no mesmo parágrafo.
    novos = []
    for p in _paragrafos(texto):
        for antigo in antigos:
            if len(antigo) >= 60 and p.startswith(antigo + " "):
                p = p[len(antigo):].strip()
        if p and not any(igual(p, a) for a in antigos):
            novos.append(p)
    return "\n".join(novos).strip()


def _sem_falas_inventadas(texto: str, travados: list[tuple[str, str, str]]) -> str:
    """Confere citações atribuídas aos jogadores. Uma fala de NPC não depende das ações."""
    declaracoes: dict[str, list[str]] = {}
    for nome, acao, _ in travados:
        declaracoes.setdefault(nome.split(" (na frente")[0].casefold(), []).append(acao.casefold())
    if not declaracoes:
        return texto
    nomes = "|".join(re.escape(n) for n in sorted(declaracoes, key=len, reverse=True))
    fala = re.compile(
        rf'(?:^|(?<=[.!?]) +)(?P<nome>{nomes})\s+(?:diz|disse|grita|gritou|responde|respondeu|sussurra|sussurrou|pergunta|perguntou)'
        r'\s*[:,]\s*["“](?P<fala>[^"”\n]+)["”][.!?]?', re.I | re.M,
    )

    def declarada(m: re.Match) -> bool:
        frase = m["fala"].casefold().strip(" .!?…")
        return any(frase in acao for acao in declaracoes.get(m["nome"].casefold(), ()))

    # Só corte uma sentença autônoma. Preserve a ação seguinte, mesmo no mesmo parágrafo.
    def conferir(m: re.Match) -> str:
        return m[0] if declarada(m) else ""

    return "\n".join(_paragrafos(fala.sub(conferir, texto)))


def _narracao_de_reserva(travados: list[tuple[str, str, str]], resolvidos: list[dict], antes: dict) -> str:
    """Nenhum provedor narrou a rodada: uma frase por herói com o que o motor resolveu (acerto, dano, teste),
    no formato do narrador (<narrativa>), sem estado novo. A rodada segue em vez de cair."""
    from app.memory import narrativa_de_reserva

    linhas = []
    for (nome, texto, _trava), resolvido in zip(travados, resolvidos):
        quem = nome.split(" (na frente")[0]
        frase = narrativa_de_reserva(resolvido, antes, texto).strip()
        linhas.append(f"{quem}: {frase}" if frase else "")
    corpo = "\n\n".join(linha for linha in linhas if linha) or _cena_de_reserva(travados)
    return f"<narrativa>\n{corpo}\n\nO que o grupo faz agora?\n</narrativa>"


def _cena_de_reserva(travados: list[tuple[str, str, str]]) -> str:
    """Quando a narração só recontou a abertura: uma cena curta com o que o motor resolveu, sem nova chamada."""
    if not travados:
        return "A cena segue. O que o grupo faz agora?"
    nomes = ", ".join(nome.split(" (na frente")[0] for nome, _t, _r in travados)
    return f"{nomes} {'age' if len(travados) == 1 else 'agem'}, e a cena responde. O que o grupo faz agora?"


def _prompt_arbitro() -> str:
    from app.narrator import ARBITER_PROMPT

    return ARBITER_PROMPT


def _prompt_narrador() -> str:
    from app.story import SYSTEM_PROMPT

    return SYSTEM_PROMPT


def _teto_narracao(settings) -> int:
    from app.narrator import teto_narracao

    return teto_narracao(settings)
