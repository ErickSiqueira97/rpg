"""Mesa em grupo (app/grupo.py), parte do GrupoService: ecos, montar o ato, começar, a rodada de ações e o limite de turnos com narrador."""

from __future__ import annotations

import json

from app import termo_conduta
from app.engine.equipment import grant_starting_kit
from app import caca, mesa_escala, mesa_missoes
from app.engine.resolve import fresh_world, resolve_action
from app.engine.world import apply_satchel
from app.grupo_comum import (
    CAMPO_PAUSA,
    ECOS_RESERVA,
    MIN_JOGADORES,
    VITAIS,
    GrupoErro,
    _copia,
    _devolver,
    _eco,
    _visao,
)
from app.grupo_historias import CampanhaGrupo, historia_por_id
from app.limite_ia import limite_unico, mensagem_limite
from app.plans import day_key


CAMPO_DIARIO = "diario"  # Diário da campanha (Fase 1d): NPCs e pistas que atravessam as noites
DIARIO_PISTAS = 30
DIARIO_NPCS = 24


def guardar_diario(dados: dict, mundo: dict) -> None:
    """Fim de uma noite: as pessoas conhecidas e as pistas achadas vão para o Diário da campanha (na mesa).
    Antes cada noite criava um mundo novo e só levava a mochila; o Diário ficava vazio na noite seguinte."""
    diario = dict(dados.get(CAMPO_DIARIO) or {})
    pistas = [str(p) for p in diario.get("pistas") or []]
    for pista in mundo.get("pistas") or []:
        if str(pista) not in pistas:
            pistas.append(str(pista))
    npcs = {str(n.get("nome")).casefold(): n for n in diario.get("npcs") or [] if isinstance(n, dict) and n.get("nome")}
    for npc in mundo.get("npcs") or []:
        if isinstance(npc, dict) and npc.get("nome"):
            npcs[str(npc["nome"]).casefold()] = {k: v for k, v in npc.items() if k not in {"presente", "acompanha", "chegou"}}
    diario["pistas"] = pistas[-DIARIO_PISTAS:]
    diario["npcs"] = list(npcs.values())[-DIARIO_NPCS:]
    dados[CAMPO_DIARIO] = diario


def juntar_diario(mundo: dict, diario: dict | None) -> None:
    """Começo de uma noite: o Diário da campanha entra no mundo novo (pistas antes, NPCs conhecidos fora de cena)."""
    if not isinstance(diario, dict):
        return
    novas = [str(p) for p in mundo.get("pistas") or []]
    mundo["pistas"] = [*[p for p in diario.get("pistas") or [] if p not in novas], *novas][-DIARIO_PISTAS:]
    conhecidos = {str(n.get("nome")).casefold() for n in mundo.get("npcs") or [] if isinstance(n, dict) and n.get("nome")}
    # "recorrente": a mesa já o conhece de outra noite, então ele fica no painel mesmo antes de reaparecer na narração.
    antigos = [{**n, "recorrente": True} for n in diario.get("npcs") or [] if isinstance(n, dict) and str(n.get("nome")).casefold() not in conhecidos]
    mundo["npcs"] = [*antigos, *(mundo.get("npcs") or [])]


class RodadaDaMesa:
    """Parte do GrupoService (mixin): ecos, montar o ato, começar, a rodada de ações e o limite de turnos com narrador."""

    # ------------------------------------------------------------------ Ecos (memória ECHO)
    def _ecos_de(self, ficha) -> list[tuple[str, str, int]]:
        """Até 2 NPCs que ESTE herói derrubou (escolhas "matar" confirmadas), mais importantes primeiro."""
        vistos, saida = set(), []
        escolhas = sorted(self.store.echo_choices(ficha.id, limite=80, importancia_min=3),
                          key=lambda e: -int(e.get("importancia") or 0))
        for e in escolhas:
            alvo = str(e.get("alvo") or "").strip()
            if e.get("tipo") != "matar" or not alvo or e.get("estado") not in {"confirmada", "confirmado"} or alvo.casefold() in vistos:
                continue
            vistos.add(alvo.casefold())
            saida.append((alvo, str(e.get("executado") or f"{alvo} caiu diante de {ficha.name}"), int(e.get("importancia") or 3)))
            if len(saida) == 2:
                break
        return saida

    def _preparar_ecos(self, fichas: dict, ordem: list[str]) -> dict:
        ecos, reserva = {}, list(ECOS_RESERVA)
        for i, uid in enumerate(ordem):
            proprios = self._ecos_de(fichas[uid])
            if not proprios:  # personagem novo: um morto da cidade no lugar
                nome, como = reserva[i % len(reserva)]
                proprios = [(nome, como, 2)]
            ecos[uid] = [{"nome": n, "como": c, "importancia": imp, "estado": ""} for n, c, imp in proprios]
        return ecos

    # ------------------------------------------------------------------ montar um ato
    @staticmethod
    def _herois_da_noite(fichas: dict, ordem: list[str], script, frentes: list[str], herois_antes: dict | None,
                         manter_local: bool = False, entrada: str = "") -> dict:
        """Heróis: números cheios a cada noite (descansaram de dia); mochila e equipamento seguem."""
        herois = {}
        for i, uid in enumerate(ordem):
            ficha = fichas[uid]
            proprio = fresh_world(ficha, script.place, script.objective)
            apply_satchel(proprio, ficha.satchel)
            grant_starting_kit(proprio, str((ficha.sheet or {}).get("classeId") or ""), ficha.attributes)
            heroi = {k: proprio[k] for k in VITAIS if k in proprio}
            if herois_antes and uid in herois_antes:
                heroi["inventario"] = herois_antes[uid].get("inventario", heroi.get("inventario"))
                if manter_local and herois_antes[uid].get("local"):
                    heroi["local"] = herois_antes[uid]["local"]
            if frentes and not heroi.get("local"):
                heroi["local"] = frentes[i % len(frentes)]
            elif entrada and not heroi.get("local"):
                heroi["local"] = entrada  # missão em mesa: todos começam na entrada do mapa, como no solo
            herois[uid] = heroi
        return herois

    def _reler_fichas_da_noite(self, grupo_id: str) -> None:
        """Ficha congelada na mesa (Fase 1d): a noite seguinte era montada antes de pagar a anterior, com a ficha
        velha. Depois do pagamento, os heróis da noite nova são refeitos com a ficha relida (nível, PV, PE)."""
        grupo = self._grupo(grupo_id)
        campanha = historia_por_id(grupo["script_id"])
        if campanha is None or grupo["state"] != "ativo":
            return
        mundo = json.loads(grupo["world_json"] or "{}")
        ordem = list((mundo.get("grupo") or {}).get("ordem") or [])
        membros = {m["user_id"]: m for m in self._membros(grupo_id) if m["state"] == "aceito" and m["character_id"]}
        fichas = {uid: self._personagem(uid, membros[uid]["character_id"]) for uid in ordem if uid in membros}
        if not fichas:
            return
        ato = campanha.atos[int(grupo["ato"] or 0)]
        antes = mundo["grupo"]["herois"]
        novos = self._herois_da_noite(fichas, [u for u in ordem if u in fichas], ato.script, ato.frentes_de_partida(len(fichas)), antes,
                                      manter_local=True)
        mundo["grupo"]["herois"] = {**antes, **novos}
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(mundo, ensure_ascii=False), grupo_id))

    @staticmethod
    def _aplicar_ecos_recebidos(mundo: dict, fichas: dict, ordem: list[str], script) -> None:
        """Ecos de ganchos que algum herói da mesa traz de outro conteúdo entram no mundo do ato."""
        from app.ganchos import ecos_para

        recebidos = list(dict.fromkeys(e for uid in ordem for e in ecos_para(fichas[uid].sheet, script.id)))
        if recebidos:
            mundo["ecosRecebidos"] = recebidos
        else:
            mundo.pop("ecosRecebidos", None)

    @staticmethod
    def _preparar_missao(mundo: dict, campanha: CampanhaGrupo, script, ficha) -> str:
        """Missão em mesa: prepara o mundo dela e devolve a entrada do mapa ("" se não é missão)."""
        if not mesa_missoes.e_missao(campanha):
            return ""
        mesa_missoes.preparar_mundo(mundo, script, ficha)
        return str(mundo.get("local") or "")

    def _montar_ato(self, campanha: CampanhaGrupo, indice: int, fichas: dict, ordem: list[str], dados: dict,
                    herois_antes: dict | None = None) -> dict:
        ato = campanha.atos[indice]
        script = ato.script
        from app.narrator import new_saga_world

        mundo = new_saga_world(fichas[ordem[0]], script)
        entrada = self._preparar_missao(mundo, campanha, script, fichas[ordem[0]])
        for k in VITAIS:
            mundo.pop(k, None)
        # Ecos de ganchos (app/ganchos.py): decisões que qualquer herói da mesa tomou sozinho em outro conteúdo.
        self._aplicar_ecos_recebidos(mundo, fichas, ordem, script)
        frentes = [f for f, _nome in ato.frentes]
        n = len(ordem)
        nivel = max(1, round(sum(int((fichas[u].sheet or {}).get("nivel") or 1) for u in ordem) / max(1, n)))
        for inimigo in mundo.get("inimigos") or []:
            if ato.final_frente:
                inimigo["frente"] = ato.final_frente
            if ato.final_invocador and inimigo.get("final"):
                inimigo["invocador"] = True
        from app.bestiario import afinidades

        for extra in ato.inimigos_frente:
            mundo.setdefault("inimigos", []).append({**afinidades(extra.get("id")), **_copia(extra),
                                                     "vidaMax": extra["vida"], "ativo": False})
        herois = self._herois_da_noite(fichas, ordem, script, ato.frentes_de_partida(len(ordem)), herois_antes, entrada=entrada)
        # A escala do tamanho do grupo (Fase 4.2+4.4, app/mesa_escala.py), antes dos Ecos, que já são um por herói.
        mesa_escala.aplicar(mundo, n, {f: sum(1 for h in herois.values() if h.get("local") == f) for f in frentes},
                            mesa_missoes.capanga(script.id))
        # O eixo nível (só na mesa que declara a referência, o Krampus): depois da quantidade, antes dos Ecos.
        escala_nivel = mesa_escala.aplicar_nivel(mundo, [int((fichas[u].sheet or {}).get("nivel") or 1) for u in ordem],
                                                 ato.nivel_referencia, ato.teto_golpe)
        for uid, heroi in herois.items():
            caca.lembrar(self.db, uid, script.id, heroi)
        # Ecos pessoais: cada herói encontra os seus, na frente onde ele começa.
        seq = 0
        if ato.ecos == "pessoais":
            for uid in ordem:
                for eco in (dados.get("ecos") or {}).get(uid) or []:
                    seq += 1
                    mundo["inimigos"].append(_eco(eco["nome"], eco["como"], fichas[uid].name, nivel,
                                                  herois[uid].get("local", ""), seq, eco["importancia"]))
            campeao = max(((e, uid) for uid in ordem for e in (dados.get("ecos") or {}).get(uid) or []),
                          key=lambda par: par[0]["importancia"], default=None)
            final = next((i for i in mundo["inimigos"] if i.get("final")), None)
            if campeao and final:
                final["nome"] = f"Eco de {campeao[0]['nome']}, o Campeão"
                final["como"] = campeao[0]["como"]
                final["origem"] = campeao[0]["nome"]
                final["eco"] = True
        if ato.ecos == "aliados":
            provocados = [(uid, e) for uid in ordem for e in (dados.get("ecos") or {}).get(uid) or [] if e.get("estado") == "provocado"]
            for uid, eco in provocados:
                seq += 1
                mundo["inimigos"].append(_eco(eco["nome"], eco["como"], fichas[uid].name, nivel, frentes[0] if frentes else "", seq))
            dados["aliadosRestantes"] = sum(1 for uid in ordem for e in (dados.get("ecos") or {}).get(uid) or []
                                            if e.get("estado") == "perdoado")
        # "n" fica fixo no ato: quem sai no meio não muda o chefe, os reforços nem o prêmio.
        mundo["grupo"] = {"herois": herois, "ordem": list(ordem), "frentes": [list(f) for f in ato.frentes], "n": n,
                          **escala_nivel}
        juntar_diario(mundo, dados.get(CAMPO_DIARIO))
        return mundo

    # ------------------------------------------------------------------ começar
    async def jogar_solo(self, user, historia_id: str, personagem_id: str) -> dict:
        from app.grupo_historias import HISTORIAS

        if historia_id not in HISTORIAS:
            raise GrupoErro(400, "historia", "Use a entrada solo da missão.")
        gid = self.criar(user, historia_id, personagem_id, [], solo=True)["id"]
        try:
            self.aceitar(user, gid, personagem_id, solo=True)
            return await self.iniciar(user, gid, solo=True)
        except Exception:
            if self._grupo(gid)["state"] == "lobby":
                self.sair(user, gid)
            raise

    async def iniciar(self, user, grupo_id: str, *, solo: bool = False) -> dict:
        self._expirar(grupo_id)
        grupo = self._grupo(grupo_id)
        if grupo["host_user_id"] != user.id:
            raise GrupoErro(403, "anfitriao", f"Só quem abriu a mesa começa a {self._que(grupo)}.")
        if grupo["state"] != "lobby":
            raise GrupoErro(409, "estado", f"A {self._que(grupo)} já começou.")
        self._barrar_comeco_no_teto(user.id)
        aceitos = [m for m in self._membros(grupo_id) if m["state"] == "aceito"]
        if all(m["user_id"] != user.id for m in aceitos):  # cartão 147: sem o anfitrião dentro, a partida não começa
            raise GrupoErro(409, "anfitriao_fora", f"Entre na mesa com o seu herói antes de começar a {self._que(grupo)}.")
        campanha = self._campanha(grupo)
        if not solo and len(aceitos) < max(MIN_JOGADORES, campanha.minimo):
            raise GrupoErro(400, "poucos", f"Precisa de pelo menos {max(MIN_JOGADORES, campanha.minimo)} jogadores que aceitaram.")
        # 457: a ficha ou a janela do evento pode mudar entre aceitar e começar.
        fichas = {m["user_id"]: self._personagem(m["user_id"], m["character_id"], grupo["script_id"],
                                                 abrindo=m["user_id"] == user.id) for m in aceitos}
        ordem = [m["user_id"] for m in aceitos]
        # Os links de cada pronto seguem com a mesa em jogo: o !narrar do Discord aceita qualquer um (cartão 147, parte 2).
        dados = {"rodadaInicioAto": 1, "escolhas": {}, "invocados": 0, "links": self._dados(grupo).get("links") or {}}
        if solo:
            dados["sozinho"] = user.id
            dados["solo"] = True
        if any(a.ecos for a in campanha.atos):
            dados["ecos"] = self._preparar_ecos(fichas, ordem)
        mundo = self._montar_ato(campanha, 0, fichas, ordem, dados)
        now = self.now()
        self._liga_abrir(grupo, dados, campanha, 0, fichas, now)
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET state = 'ativo', round = 1, ato = 0, world_json = ?, dados_json = ?, updated_at = ? WHERE id = ?",
                            (json.dumps(mundo, ensure_ascii=False), json.dumps(dados, ensure_ascii=False), now, grupo_id))
            self.db.execute("UPDATE grupo_membros SET state = 'recusado' WHERE grupo_id = ? AND state = 'convidado'", (grupo_id,))
            self._mensagem(grupo_id, 1, "sistema", None, f"A {self._que(grupo)} começou: " + ", ".join(f.name for f in fichas.values()) + ".", now)
        try:
            await self._narrar(grupo_id, abertura=True)
        except GrupoErro:
            pass  # sem a abertura, a mesa segue: a primeira rodada abre a cena
        return self.ver(user, grupo_id)

    # ------------------------------------------------------------------ rodada
    async def acao(self, user, grupo_id: str, texto: str, pronto: bool, frente: str = "", *,
                   rodada_esperada: int | None = None) -> dict:
        grupo = self._grupo(grupo_id)
        membro = self._membro(grupo_id, user.id)
        if grupo["state"] != "ativo" or membro["state"] != "aceito":
            raise GrupoErro(409, "estado", "Esta mesa não está em jogo.")
        self._barrar_pausada(grupo)
        if grupo_id in self._ocupado:
            raise GrupoErro(429, "ocupado", "O mestre está narrando a rodada. Espere um instante.")
        if rodada_esperada is not None and rodada_esperada != int(grupo["round"]):
            raise GrupoErro(409, "rodada_mudou", "A rodada mudou. Confira a cena antes de enviar sua ação.")
        texto = " ".join(str(texto or "").split())
        if len(texto) > 1500:
            raise GrupoErro(400, "acao_longa", "A ação pode ter até 1500 caracteres.")
        if pronto and not texto:
            raise GrupoErro(400, "acao_vazia", "Escreva o que seu personagem faz antes de marcar pronto.")
        if frente:
            self._mudar_frente(grupo, user.id, frente)
        if pronto and self._responder_inspiracao(grupo, user, texto):
            return self.ver(user, grupo_id)  # Fase 2, Prompt 1: resposta à oferta, fora da rodada e sem gastar turno
        rodada = int(grupo["round"])
        atual = self._rows("SELECT * FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND user_id = ?", (grupo_id, rodada, user.id))
        now = self.now()
        pago = ""  # o turno que ESTA chamada consumiu (só no "Marcar pronto" de quem ainda não estava pronto)
        if pronto and not (atual and atual[0]["pronto"]):
            pago = await self._entrar_na_rodada(user, texto, now)
        self._gravar_acao(grupo_id, rodada, user.id, texto, pronto, pago, now)
        if pronto and self._todos_prontos(grupo_id, rodada):
            await self._rodada_completa(grupo_id, quem=user.id)
        return self.ver(user, grupo_id)

    def _gravar_acao(self, grupo_id: str, rodada: int, user_id: str, texto: str, pronto: bool, pago: str, now: int) -> None:
        """Grava a ação do herói, atômica por herói (cartão 353). A moderação do "Marcar pronto" espera (await), e nesse
        meio a mesa pode ter mudado (a rodada andou, a narração começou, a mesa pausou) ou outro envio do mesmo herói
        já ter gravado. Por isso a decisão e a gravação saem juntas, sob a trava, do estado consolidado de agora, nunca
        da leitura de antes da espera. ``pago`` é o dia do turno que esta chamada consumiu ("" se não consumiu): se ele
        não virar pronto, volta. Mesa mudou: nada é gravado e a resposta é 409 (o jogador manda de novo)."""
        devolver: list[str] = []
        with self.store._lock, self.db:
            vivo = self.db.execute("SELECT state, round, dados_json FROM grupos WHERE id = ?", (grupo_id,)).fetchone()
            mudou = (vivo is None or vivo["state"] != "ativo" or int(vivo["round"]) != rodada or grupo_id in self._ocupado
                     or json.loads(vivo["dados_json"] or "{}").get(CAMPO_PAUSA))
            if not mudou:
                linha = self.db.execute("SELECT pronto, turno_dia FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND user_id = ?",
                                        (grupo_id, rodada, user_id)).fetchone()
                ja_pronto = bool(linha and linha["pronto"])
                dia = linha["turno_dia"] if ja_pronto else ""
                if pronto and not ja_pronto:
                    dia, pago = pago, ""
                elif not pronto and ja_pronto:
                    devolver.append(dia)  # desmarcou: o turno desta rodada volta
                    dia = ""
                self.db.execute(
                    """INSERT INTO grupo_acoes (grupo_id, round, user_id, texto, pronto, turno_dia, updated_at) VALUES (?,?,?,?,?,?,?)
                       ON CONFLICT(grupo_id, round, user_id) DO UPDATE SET texto = excluded.texto, pronto = excluded.pronto,
                       turno_dia = excluded.turno_dia, updated_at = excluded.updated_at""",
                    (grupo_id, rodada, user_id, texto, 1 if pronto else 0, dia, now))
                self.db.execute("UPDATE grupos SET updated_at = ? WHERE id = ?", (now, grupo_id))  # houve ação: não está parada
        if pago:
            devolver.append(pago)  # o turno pago não virou pronto (a mesa mudou, ou outro envio já tinha pago)
        for dia_pago in devolver:
            self.store.refund_turn(user_id, dia_pago)
        if mudou:
            raise GrupoErro(409, "rodada", "A mesa mudou enquanto sua ação era conferida. Ela não foi gravada: "
                                           "leia a cena e mande de novo.")

    async def _entrar_na_rodada(self, user, texto: str, now: int) -> str:
        """A ação marcada como pronta: termo de conduta, moderação, limite do narrador e o turno do dia. Devolve o dia."""
        termo_conduta.exigir(self.store, user.id, GrupoErro)  # Fase 2, item 24
        recusa = await self.narrator.moderator.check(texto, "input")
        if recusa:
            raise GrupoErro(400, "moderacao", recusa)
        # Limite diário de turnos com narrador (opção A): no limite, a ação não entra na rodada, nada é
        # gasto e a mesa segue sem esperar este jogador (_todos_prontos o deixa de fora).
        aviso = self._aviso_limite_ia(user.id)
        if aviso is not None:
            raise GrupoErro(429, "limite_ia", aviso["mensagem"])
        dia = day_key(now, self.settings.day_offset_hours)
        # Contador único (Fase 1d): o mesmo teto da missão e do lobby.
        permitido, _usados = self.store.consume_turn(user.id, dia, self._limite_ia(user.id))
        if not permitido:
            raise GrupoErro(402, "cota", "Seus turnos de hoje acabaram. Eles voltam no próximo reset.")
        return dia

    def _responder_inspiracao(self, grupo, user, texto: str) -> bool:
        """Fase 2, Prompt 1: "Uso minha inspiração" ou "Mantenho o resultado" logo depois da rolagem que falhou é parte
        dela, não a ação da próxima rodada: o motor resolve na hora (como a poção da mochila, `usar_item`), sem
        narrador, sem gastar turno do dia e sem marcar pronto. Devolve se era resposta."""
        from app.engine.oferta_inspiracao import resposta
        from app.grupo_narracao import _guardar_ficha_da_acao

        mundo = json.loads(grupo["world_json"] or "{}")
        heroi = ((mundo.get("grupo") or {}).get("herois") or {}).get(user.id)
        membro = self._membro(grupo["id"], user.id)
        ficha = self.store.get_character(user.id, membro["character_id"]) if membro["character_id"] else None
        if ficha is None or not isinstance(heroi, dict) or not resposta(heroi, texto):
            return False
        frente = heroi.get("local") or ""
        visao = _visao(mundo, heroi)
        visao["heroiChave"] = user.id
        now = self.now()
        resolvido = resolve_action(character=ficha, world=visao, action=texto, intent={"tipo": "nenhum"},
                                   seed=f"{grupo['id']}|{grupo['round']}|{user.id}|inspiracao", mode="missao",
                                   profile="normal", abertura=False, now=now)
        _guardar_ficha_da_acao(self.store, ficha, resolvido)
        _devolver(mundo, user.id, resolvido["mundo"], frente)
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET world_json = ?, updated_at = ? WHERE id = ?",
                            (json.dumps(mundo, ensure_ascii=False), now, grupo["id"]))
            self._mensagem(grupo["id"], int(grupo["round"]), "sistema", None,
                           f"{ficha.name}: " + " ".join(resolvido.get("linhas") or []), now)
        return True

    def _mudar_frente(self, grupo, user_id: str, frente: str) -> None:
        mundo = json.loads(grupo["world_json"] or "{}")
        validas = {f for f, _n in (mundo.get("grupo") or {}).get("frentes") or []}
        if frente not in validas:
            raise GrupoErro(400, "frente", "Essa frente não existe neste ato.")
        heroi = mundo["grupo"]["herois"].get(user_id)
        if heroi is None or heroi.get("local") == frente:
            return
        heroi["local"] = frente
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(mundo, ensure_ascii=False), grupo["id"]))

    def usar_item(self, user, grupo_id: str, item: str, chave: str = "") -> dict:
        """Consumível da mochila usado pela tela da mesa, como na missão (/api/sagas/{id}/usar): o motor aplica o efeito
        na hora e tira uma unidade. Antes, o "Usar" só escrevia "Uso X." no campo e o efeito dependia do classificador."""
        from app.inventory import usar

        grupo = self._grupo(grupo_id)
        membro = self._membro(grupo_id, user.id)
        if grupo["state"] != "ativo" or membro["state"] != "aceito":
            raise GrupoErro(409, "estado", "Esta mesa não está em jogo.")
        self._barrar_pausada(grupo)
        if grupo_id in self._ocupado:
            raise GrupoErro(429, "ocupado", "O mestre está narrando a rodada. Espere um instante.")
        mundo = json.loads(grupo["world_json"] or "{}")
        heroi = ((mundo.get("grupo") or {}).get("herois") or {}).get(user.id)
        if not isinstance(heroi, dict):
            raise GrupoErro(409, "estado", "Seu herói ainda não está na mesa.")
        frente = heroi.get("local") or ""
        visao = _visao(mundo, heroi)
        resultado = usar(visao, str(item or "")[:80], f"{grupo_id}|{grupo['round']}|{user.id}|usar|{self.now()}", str(chave or "")[:80])
        if not resultado.get("ok"):
            raise GrupoErro(400, "item", " ".join(resultado.get("linhas") or ["Não deu para usar esse item."]))
        if resultado.get("repetida"):
            return self.ver(user, grupo_id)
        _devolver(mundo, user.id, visao, frente)
        nome = self._ficha_nome(grupo_id, user.id)
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET world_json = ?, updated_at = ? WHERE id = ?",
                            (json.dumps(mundo, ensure_ascii=False), self.now(), grupo_id))
            self._mensagem(grupo_id, int(grupo["round"]), "sistema", None,
                           (nome + ": " if nome else "") + " ".join(resultado.get("linhas") or []), self.now())
        return self.ver(user, grupo_id)

    def _ficha_nome(self, grupo_id: str, user_id: str) -> str:
        membro = self._membro(grupo_id, user_id)
        ficha = self.store.get_character(user_id, membro["character_id"]) if membro["character_id"] else None
        return ficha.name if ficha else ""

    async def narrar_agora(self, user, grupo_id: str) -> dict:
        """O anfitrião narra com quem já está pronto (alguém saiu da call ou demorou)."""
        grupo = self._grupo(grupo_id)
        if grupo["host_user_id"] != user.id:
            raise GrupoErro(403, "anfitriao", "Só o anfitrião pode narrar antes de todos ficarem prontos.")
        prontos = self._rows("SELECT 1 FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND pronto = 1", (grupo_id, grupo["round"]))
        if not prontos:
            raise GrupoErro(400, "ninguem_pronto", "Ninguém marcou pronto nesta rodada.")
        self._barrar_pausada(grupo)
        await self._rodada_completa(grupo_id)
        return self.ver(user, grupo_id)

    def _barrar_pausada(self, grupo) -> None:
        if json.loads(grupo["dados_json"] or "{}").get(CAMPO_PAUSA):
            raise GrupoErro(409, "pausada", f"A {self._que(grupo)} está pausada. Toque em \"Retomar de onde parou\" para seguir.")

    async def _rodada_completa(self, grupo_id: str, quem: str = "") -> None:
        """Narra a rodada. ``quem`` é o jogador cuja confirmação disparou a narração: se ela cair, só a ação dele volta
        para editar (ele recebe o erro); as dos outros seguem prontas (cartão 353)."""
        resultado = await self._narrar(grupo_id, quem=quem)
        if resultado == "proximo_ato":
            try:
                await self._narrar(grupo_id, abertura=True)
            except GrupoErro:
                pass

    def _todos_prontos(self, grupo_id: str, rodada: int) -> bool:
        mundo = json.loads(self._grupo(grupo_id)["world_json"])
        de_pe = [uid for uid in self._jogando(grupo_id) if int((mundo["grupo"]["herois"].get(uid) or {}).get("vida") or 0) > 0]
        prontos = {r["user_id"] for r in self._rows("SELECT user_id FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND pronto = 1",
                                                     (grupo_id, rodada))}
        # Contador único (Fase 1d): quem já marcou pronto pagou o turno desta rodada, mesmo que tenha sido o último.
        no_limite = {uid for uid in de_pe if uid not in prontos and self._aviso_limite_ia(uid) is not None}
        # Quem está no limite de turnos com narrador não trava a mesa: a rodada segue sem a ação dele.
        prontos |= no_limite
        return bool(prontos - no_limite) and all(uid in prontos for uid in de_pe)

    # ------------------------------------------------------------------ limite de turnos com narrador
    def _limite_ia(self, user_id: str) -> int | None:
        """O teto do contador único de turnos para este jogador (Fase 1d); None = sem teto (Pro sem teto)."""
        dono = self._usuario(user_id)
        return limite_unico(self.store, self.settings, dono, self.now()) if dono else None

    def _aviso_limite_ia(self, user_id: str) -> dict | None:
        """O aviso do solo (mensagem_limite) quando o jogador já usou os turnos de hoje (contador único)."""
        limite = self._limite_ia(user_id)
        if limite is None:
            return None
        now = self.now()
        if self.store.daily_turns(user_id, day_key(now, self.settings.day_offset_hours)) < limite:
            return None
        texto, reset = mensagem_limite(limite, now, self.settings.day_offset_hours)
        return {"mensagem": texto, "limite": limite, "resetEm": reset}

    def _barrar_comeco_no_teto(self, user_id: str) -> None:
        """Orçamento de turnos, válvula 1 (25/12): no teto do dia, o anfitrião não cria nem começa mesa nova (o mesmo
        aviso do solo). Mesa já em jogo não passa por aqui: quem está no teto só fica fora da rodada (_todos_prontos)."""
        aviso = self._aviso_limite_ia(user_id)
        if aviso is not None:
            raise GrupoErro(402, "cota", aviso["mensagem"])

    def _devolver_sem_ia(self, acoes: list) -> None:
        """Rodada narrada pela reserva (sem IA): o turno de cada um volta, como no solo (contador único, Fase 1d)."""
        for acao in acoes:
            if acao["turno_dia"]:
                self.store.refund_turn(acao["user_id"], acao["turno_dia"])

    def _jogando(self, grupo_id: str) -> list[str]:
        return [m["user_id"] for m in self._membros(grupo_id) if m["state"] == "aceito"]

    def _contexto_ecos(self, ato, dados: dict, nomes: dict) -> str:
        ecos = dados.get("ecos") or {}
        if not ecos or not ato.ecos:
            return ""
        linhas = []
        for uid, lista in ecos.items():
            for e in lista:
                estado = f" [{e['estado']}]" if e.get("estado") else ""
                linhas.append(f"- Eco de {e['nome']} (derrubado por {nomes.get(uid, 'um herói')}): {e['como']}{estado}")
        titulo = "ECOS PESSOAIS" if ato.ecos == "pessoais" else "ECOS (perdoados ajudam como ECOS ALIADOS; provocados lutam contra)"
        return f"\n\n{titulo}\n" + "\n".join(linhas)
