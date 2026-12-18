"""Mesa em grupo (app/grupo.py), parte do GrupoService: ecos, montar o ato, começar, a rodada de ações e o limite de turnos com narrador."""

from __future__ import annotations

import json

from app.engine.equipment import grant_starting_kit
from app.engine.resolve import fresh_world
from app.engine.world import apply_satchel
from app.grupo_comum import (
    ECOS_RESERVA,
    MIN_JOGADORES,
    VITAIS,
    GrupoErro,
    _copia,
    _devolver,
    _eco,
    _visao,
)
from app.grupo_historias import CampanhaGrupo
from app.limite_ia import cota_do_jogador, limite_do_jogador, sem_turnos
from app.plans import daily_limit, day_key, effective_plan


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
    def _montar_ato(self, campanha: CampanhaGrupo, indice: int, fichas: dict, ordem: list[str], dados: dict,
                    herois_antes: dict | None = None) -> dict:
        ato = campanha.atos[indice]
        script = ato.script
        from app.narrator import new_saga_world

        mundo = new_saga_world(fichas[ordem[0]], script)
        for k in VITAIS:
            mundo.pop(k, None)
        # Ecos de ganchos (app/ganchos.py): decisões que qualquer herói da mesa tomou sozinho em outro conteúdo.
        from app.ganchos import ecos_para

        recebidos = list(dict.fromkeys(e for uid in ordem for e in ecos_para(fichas[uid].sheet, script.id)))
        if recebidos:
            mundo["ecosRecebidos"] = recebidos
        else:
            mundo.pop("ecosRecebidos", None)
        frentes = [f for f, _nome in ato.frentes]
        n = len(ordem)
        nivel = max(1, round(sum(int((fichas[u].sheet or {}).get("nivel") or 1) for u in ordem) / max(1, n)))
        # O inimigo final cresce com o grupo (2 heróis = 1,5x; 6 heróis = 3,5x) e fica na frente dele.
        for inimigo in mundo.get("inimigos") or []:
            vida = int(inimigo.get("vida") or 1) * (n + 1) // 2
            inimigo["vida"] = inimigo["vidaMax"] = max(int(inimigo.get("vida") or 1), vida)
            if ato.final_frente:
                inimigo["frente"] = ato.final_frente
            if ato.final_invocador and inimigo.get("final"):
                inimigo["invocador"] = True
        from app.bestiario import afinidades

        for extra in ato.inimigos_frente:
            mundo.setdefault("inimigos", []).append({**afinidades(extra.get("id")), **_copia(extra),
                                                     "vidaMax": extra["vida"], "ativo": False})
        # Heróis: números cheios a cada noite (descansaram de dia); mochila e equipamento seguem.
        herois = {}
        for i, uid in enumerate(ordem):
            ficha = fichas[uid]
            proprio = fresh_world(ficha, script.place, script.objective)
            apply_satchel(proprio, ficha.satchel)
            grant_starting_kit(proprio, str((ficha.sheet or {}).get("classeId") or ""), ficha.attributes)
            heroi = {k: proprio[k] for k in VITAIS if k in proprio}
            if herois_antes and uid in herois_antes:
                heroi["inventario"] = herois_antes[uid].get("inventario", heroi.get("inventario"))
            if frentes:
                heroi["local"] = frentes[i % len(frentes)]
            herois[uid] = heroi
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
        mundo["grupo"] = {"herois": herois, "ordem": list(ordem), "frentes": [list(f) for f in ato.frentes]}
        return mundo

    # ------------------------------------------------------------------ começar
    async def iniciar(self, user, grupo_id: str) -> dict:
        self._expirar(grupo_id)
        grupo = self._grupo(grupo_id)
        if grupo["host_user_id"] != user.id:
            raise GrupoErro(403, "anfitriao", "Só quem abriu a mesa começa a campanha.")
        if grupo["state"] != "lobby":
            raise GrupoErro(409, "estado", "A campanha já começou.")
        aceitos = [m for m in self._membros(grupo_id) if m["state"] == "aceito"]
        campanha = self._campanha(grupo)
        if len(aceitos) < max(MIN_JOGADORES, campanha.minimo):
            raise GrupoErro(400, "poucos", f"Precisa de pelo menos {max(MIN_JOGADORES, campanha.minimo)} jogadores que aceitaram.")
        fichas = {m["user_id"]: self._personagem(m["user_id"], m["character_id"]) for m in aceitos}
        ordem = [m["user_id"] for m in aceitos]
        dados = {"rodadaInicioAto": 1, "escolhas": {}, "invocados": 0}
        if any(a.ecos for a in campanha.atos):
            dados["ecos"] = self._preparar_ecos(fichas, ordem)
        mundo = self._montar_ato(campanha, 0, fichas, ordem, dados)
        now = self.now()
        self._liga_abrir(grupo, dados, campanha, 0, fichas, now)
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET state = 'ativo', round = 1, ato = 0, world_json = ?, dados_json = ?, updated_at = ? WHERE id = ?",
                            (json.dumps(mundo, ensure_ascii=False), json.dumps(dados, ensure_ascii=False), now, grupo_id))
            self.db.execute("UPDATE grupo_membros SET state = 'recusado' WHERE grupo_id = ? AND state = 'convidado'", (grupo_id,))
            self._mensagem(grupo_id, 1, "sistema", None, "A campanha começou: " + ", ".join(f.name for f in fichas.values()) + ".", now)
        try:
            await self._narrar(grupo_id, abertura=True)
        except GrupoErro:
            pass  # sem a abertura, a mesa segue: a primeira rodada abre a cena
        return self.ver(user, grupo_id)

    # ------------------------------------------------------------------ rodada
    async def acao(self, user, grupo_id: str, texto: str, pronto: bool, frente: str = "") -> dict:
        grupo = self._grupo(grupo_id)
        membro = self._membro(grupo_id, user.id)
        if grupo["state"] != "ativo" or membro["state"] != "aceito":
            raise GrupoErro(409, "estado", "Esta mesa não está em jogo.")
        if grupo_id in self._ocupado:
            raise GrupoErro(429, "ocupado", "O mestre está narrando a rodada. Espere um instante.")
        texto = " ".join(str(texto or "").split())
        if len(texto) > 1500:
            raise GrupoErro(400, "acao_longa", "A ação pode ter até 1500 caracteres.")
        if pronto and not texto:
            raise GrupoErro(400, "acao_vazia", "Escreva o que seu personagem faz antes de marcar pronto.")
        if frente:
            self._mudar_frente(grupo, user.id, frente)
        self._retomar(grupo_id, user)  # agir numa campanha pausada a retoma de onde parou (Fase 1d, bug 7)
        rodada = int(grupo["round"])
        atual = self._rows("SELECT * FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND user_id = ?", (grupo_id, rodada, user.id))
        ja_pronto = bool(atual and atual[0]["pronto"])
        now = self.now()
        dia = atual[0]["turno_dia"] if ja_pronto else ""
        if pronto and not ja_pronto:
            recusa = await self.narrator.moderator.check(texto, "input")
            if recusa:
                raise GrupoErro(400, "moderacao", recusa)
            # Limite diário de turnos com narrador (opção A): no limite, a ação não entra na rodada, nada é
            # gasto e a mesa segue sem esperar este jogador (_todos_prontos o deixa de fora).
            aviso = self._aviso_limite_ia(user.id)
            if aviso is not None:
                raise GrupoErro(429 if aviso["codigo"] == "limite_ia" else 402, aviso["codigo"], aviso["mensagem"])
            plano = effective_plan(user.plan, user.trial_ends_at, now, user.pro_ate)
            dia = day_key(now, self.settings.day_offset_hours)
            limite = daily_limit(plano, self.settings)
            permitido, usados = self.store.consume_turn(user.id, dia, limite)
            if not permitido:
                raise GrupoErro(402, "cota", f"Você usou {usados} de {limite} turnos de hoje. Eles voltam no próximo reset.")
        if not pronto and ja_pronto:
            self.store.refund_turn(user.id, dia)
            dia = ""
        with self.store._lock, self.db:
            self.db.execute(
                """INSERT INTO grupo_acoes (grupo_id, round, user_id, texto, pronto, turno_dia, updated_at) VALUES (?,?,?,?,?,?,?)
                   ON CONFLICT(grupo_id, round, user_id) DO UPDATE SET texto = excluded.texto, pronto = excluded.pronto,
                   turno_dia = excluded.turno_dia, updated_at = excluded.updated_at""",
                (grupo_id, rodada, user.id, texto, 1 if pronto else 0, dia, now))
            self.db.execute("UPDATE grupos SET updated_at = ? WHERE id = ?", (now, grupo_id))  # houve ação: não está parada
        if pronto and self._todos_prontos(grupo_id, rodada):
            await self._rodada_completa(grupo_id)
        return self.ver(user, grupo_id)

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
        await self._rodada_completa(grupo_id)
        return self.ver(user, grupo_id)

    async def _rodada_completa(self, grupo_id: str) -> None:
        resultado = await self._narrar(grupo_id)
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
        no_limite = {uid for uid in de_pe if uid not in prontos and self._aviso_limite_ia(uid) is not None}
        # Quem está no limite de turnos com narrador não trava a mesa: a rodada segue sem a ação dele.
        prontos |= no_limite
        return bool(prontos - no_limite) and all(uid in prontos for uid in de_pe)

    # ------------------------------------------------------------------ limite de turnos com narrador
    def _limite_ia(self, user_id: str) -> int | None:
        """NARRADOR_TURNOS_IA_DIA para este jogador; None = sem limite (admin, conta de teste, 0)."""
        dono = self._usuario(user_id)
        return limite_do_jogador(self.store, self.settings, dono, self.now()) if dono else None

    def _cota(self, user_id: str) -> dict | None:
        """Os turnos de hoje deste jogador (app/limite_ia.cota_do_jogador), a mesma conta do chip do topo."""
        dono = self._usuario(user_id)
        return cota_do_jogador(self.store, self.settings, dono, self.now()) if dono else None

    def _aviso_limite_ia(self, user_id: str, ja_pronto: bool = False) -> dict | None:
        """O aviso de quem não tem mais turno hoje (Fase 1d, bug 6): o do narrador (turnos_ia) ou o do plano
        (daily_turns), lidos da mesma cota que a tela mostra. Antes só o do narrador contava aqui: com a cota do plano
        no fim, o pronto era recusado e a mesa ficava esperando a pessoa para sempre (bug 5). ``ja_pronto``: a ação
        desta rodada já gastou o turno do plano, então ele não conta contra ela."""
        cota = self._cota(user_id)
        if cota is None:
            return None
        if ja_pronto and cota.get("usados"):
            cota = {**cota, "usados": int(cota["usados"]) - 1}
        return sem_turnos(cota, self.now(), self.settings.day_offset_hours)

    def _contar_turnos_ia(self, quem: list[str]) -> None:
        """Rodada narrada com IA: 1 turno com narrador para cada um (sem repetir; admin e teste ficam fora)."""
        dia = day_key(self.now(), self.settings.day_offset_hours)
        for uid in dict.fromkeys(quem):
            limite = self._limite_ia(uid)
            # A contagem nunca passa do teto (a abertura do ato do anfitrião no limite não conta): o aviso e o chip
            # mostram a conta real (Fase 1d, bug 6).
            if limite is not None and self.store.turnos_ia_do_dia(uid, dia) < limite:
                self.store.contar_turno_ia(uid, dia)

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
