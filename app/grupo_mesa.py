"""Mesa em grupo (app/grupo.py), parte do GrupoService: o que a tela vê, o saguão, a Liga Ranqueada, a gestão da sala, o chat e as consultas para amigos e ADM."""

from __future__ import annotations

import json

from app.grupo_comum import (
    CAMPANHA_INATIVA_SEGUNDOS,
    CAMPO_ANFITRIAO_PASSOU,
    CAMPO_ANFITRIAO_TROCA,
    CAMPO_PAUSA,
    CHAT_GUARDAR,
    CHAT_MAX,
    CHAT_POR_MINUTO,
    CONVITE_SEGUNDOS,
    MAX_JOGADORES,
    MIN_JOGADORES,
    SALA_INATIVA_SEGUNDOS,
    SALA_TOQUE_SEGUNDOS,
    TEXTO_PAUSA,
    GrupoErro,
    _visao,
)
from app.grupo_historias import historia_por_id
from app.link_sala import LINK_COMECOU, LINK_ENCERROU, LINK_FECHOU, LINK_VENCIDO
from app.mesa_cosmeticos import equipada as mesa_equipada
from app.mesa_missoes import e_missao

# A lista traz todas as mesas em aberto e as últimas encerradas (o histórico em Aventuras, Fase 4.2+4.4).
ENCERRADAS_NA_LISTA = 60


class TelaDaMesa:
    """Parte do GrupoService (mixin): o que a tela vê, o saguão, a Liga Ranqueada, a gestão da sala, o chat e as consultas para amigos e ADM."""

    # ------------------------------------------------------------------ o que a tela vê
    def noites_alcancadas(self, user_id: str, character_id: str) -> dict[str, int]:
        """Índice da última noite alcançada em mesas aceitas por esta ficha."""
        linhas = self._rows("""SELECT g.script_id, MAX(g.ato) AS noite FROM grupos g
                               JOIN grupo_membros m ON m.grupo_id = g.id
                               WHERE m.user_id = ? AND m.character_id = ? AND m.state = 'aceito'
                               AND g.state IN ('ativo', 'encerrado') GROUP BY g.script_id""",
                            (user_id, character_id))
        return {r["script_id"]: int(r["noite"] or 0) for r in linhas}

    def listar(self, user) -> dict:
        self._fechar_paradas()
        # Em aberto vêm todas: antes um corte único de 20 deixava a campanha pausada fora da lista de quem
        # jogou 20 mesas depois dela.
        minhas = """SELECT g.* FROM grupos g JOIN grupo_membros m ON m.grupo_id = g.id
                    WHERE m.user_id = ? AND m.state IN ('convidado', 'aceito') AND """
        abertas = self._rows(minhas + "g.state IN ('lobby', 'ativo') ORDER BY g.updated_at DESC", (user.id,))
        encerradas = self._rows(minhas + "g.state = 'encerrado' ORDER BY g.updated_at DESC LIMIT ?", (user.id, ENCERRADAS_NA_LISTA))
        return {"mesas": [self._resumo(user, r) for r in [*abertas, *encerradas]],
                "discordUrl": self.settings.discord_url or None}

    def _resumo(self, user, grupo) -> dict:
        membros = self._membros(grupo["id"])
        campanha = historia_por_id(grupo["script_id"])
        eu = next((m for m in membros if m["user_id"] == user.id), None)
        nomes = {r["id"]: r["username"] for r in self._rows(
            f"SELECT id, username FROM users WHERE id IN ({','.join('?' * len(membros))})", [m["user_id"] for m in membros])} if membros else {}
        pronto = self._rows("SELECT 1 FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND user_id = ? AND pronto = 1",
                            (grupo["id"], grupo["round"], user.id))
        indice = int(grupo["ato"] or 0)
        dados = json.loads(grupo["dados_json"] or "{}")
        total = len(campanha.atos) if campanha else 1
        return {
            "solo": bool(dados.get("solo")),
            "id": grupo["id"], "historiaId": grupo["script_id"],
            # Fase 4.2+4.4: "campanha" (história feita para grupo) ou "missao" (qualquer missão aberta como mesa).
            "tipo": "missao" if e_missao(campanha) else "campanha",
            "atualizada": int(grupo["updated_at"]), "lugares": self._lugares(campanha),
            "titulo": campanha.title if campanha else grupo["script_id"], "estado": grupo["state"],
            "rodada": max(1, int(grupo["round"]) - int(dados.get("rodadaInicioAto") or 1) + 1) if grupo["state"] != "lobby" else 0,
            "rodadaGeral": grupo["round"], "resultado": grupo["resultado"], "anfitriao": grupo["host_user_id"] == user.id,
            # Auditoria de UX (A10): "Convite de Taro" com o herói de quem chama, nunca o login da conta.
            "anfitriaoNome": self._nome_na_mesa(grupo["id"], grupo["host_user_id"]), "meuEstado": eu["state"] if eu else "",
            # O herói desta conta na mesa (cartões 153/156): a progressão é do herói, e a tela só conta a mesa
            # para o herói que sentou nela. Convite ainda não aceito: nenhum, salvo o da própria sala (cartão 147), que já é
            # a mesa de quem abriu, com o herói escolhido ao abrir.
            "personagemId": str(eu["character_id"] or "") if eu and (eu["state"] == "aceito" or (
                eu["state"] == "convidado" and grupo["host_user_id"] == user.id)) else "",
            "suaVez": grupo["state"] == "ativo" and not pronto and not dados.get(CAMPO_PAUSA),
            # Campanha pausada (Fase 1d): a lista mostra "Retomar de onde parou".
            "pausada": grupo["state"] == "ativo" and bool(dados.get(CAMPO_PAUSA)),
            # A anfitriã saiu no meio e esta conta assumiu: o herói de quem saiu, até abrir a mesa (Bambu, cartão 11).
            "anfitriaoPassou": self._anfitriao_passou(user, grupo, dados),
            # Sala fechada: "anfitriao" ou "inatividade" (a tela escolhe o aviso); sala antiga sem o campo, "".
            "fechamento": str(dados.get("fechamento") or "") if grupo["state"] == "cancelado" else "",
            "ato": {"numero": indice + 1, "total": total,
                    "titulo": (campanha.resumo_atos[indice] if campanha and indice < len(campanha.resumo_atos) else "")},
            "jogadores": [{"usuario": nomes.get(m["user_id"], ""), "estado": m["state"],
                           "nome": self._nome_na_mesa(grupo["id"], m["user_id"], generico="")}
                          for m in membros if m["state"] in {"convidado", "aceito"}],
        }

    def ver(self, user, grupo_id: str) -> dict:
        self._fechar_paradas()
        self._expirar(grupo_id)
        grupo = self._grupo(grupo_id)
        eu_membro = self._membro_ou_fechou(grupo, user.id)
        if eu_membro["state"] == "convidado" and not eu_membro["visto_at"]:
            with self.store._lock, self.db:  # abriu a sala: no saguão deixa de ser "Convite pendente"
                self.db.execute("UPDATE grupo_membros SET visto_at = ? WHERE grupo_id = ? AND user_id = ?", (self.now(), grupo_id, user.id))
        # Quem abriu a sala a mantém aberta enquanto olha, mesmo antes de aceitar o próprio convite (cartão 147).
        sentado = eu_membro["state"] == "aceito" or grupo["host_user_id"] == user.id
        if grupo["state"] == "lobby" and sentado and self.now() - int(grupo["updated_at"]) >= SALA_TOQUE_SEGUNDOS:
            self._tocar(grupo_id)  # alguém está na sala: ela não fecha por inatividade
        if self._anfitriao_passou(user, grupo, json.loads(grupo["dados_json"] or "{}")):
            self._limpar_anfitriao_passou(grupo_id)  # abriu a mesa: lê na crônica quem saiu, o saguão não avisa de novo
            grupo = self._grupo(grupo_id)
        mundo = json.loads(grupo["world_json"] or "{}")
        dados = json.loads(grupo["dados_json"] or "{}")
        herois = (mundo.get("grupo") or {}).get("herois") or {}
        frentes = [{"id": f, "nome": n} for f, n in (mundo.get("grupo") or {}).get("frentes") or []]
        nome_frente = {f["id"]: f["nome"] for f in frentes}
        rodada = int(grupo["round"])
        acoes = {a["user_id"]: a for a in self._rows("SELECT * FROM grupo_acoes WHERE grupo_id = ? AND round = ?", (grupo_id, rodada))}
        jogadores, nomes, usuarios = [], {}, {}
        for m in self._membros(grupo_id):
            ficha = self.store.get_character(m["user_id"], m["character_id"]) if m["character_id"] else None
            nomes[m["user_id"]] = ficha.name if ficha else ""
            dono = self._usuario(m["user_id"])
            usuarios[m["user_id"]] = dono.username if dono else ""
            if m["state"] not in {"convidado", "aceito"}:
                continue
            u = self._usuario(m["user_id"])
            h = herois.get(m["user_id"]) or {}
            jogadores.append({
                "assento": m["seat"], "usuario": u.username if u else "", "voce": m["user_id"] == user.id, "estado": m["state"],
                "nome": ficha.name if ficha else "", "classe": (ficha.sheet or {}).get("classe") if ficha else "",
                "retrato": (ficha.sheet or {}).get("retrato") if ficha else None,
                # Avatar redondo do assento (só tela): a gravura da raça quando não há retrato enviado.
                "racaId": str((ficha.sheet or {}).get("racaId") or "") if ficha else "",
                "corpo": str((ficha.sheet or {}).get("corpo") or "") if ficha else "",
                "vida": h.get("vida"), "vidaMax": h.get("vidaMax"), "vidaTemp": int(h.get("vidaTemp") or 0),
                "furia": bool(h.get("furiaAtiva")),  # selo "Em Fúria" na campanha (Fase 1d)
                "pe": h.get("pe"), "peMax": h.get("peMax"),
                "frente": h.get("local") if frentes else None, "frenteNome": nome_frente.get(h.get("local") or "", ""),
                "pronto": bool(acoes.get(m["user_id"]) and acoes[m["user_id"]]["pronto"]),
                # Sem turnos com narrador hoje: a mesa não espera por ele ("Faltam" não o lista).
                # Quem já marcou pronto pagou o turno desta rodada (contador único, Fase 1d).
                "limiteIa": (grupo["state"] == "ativo" and m["state"] == "aceito"
                             and not (acoes.get(m["user_id"]) and acoes[m["user_id"]]["pronto"])
                             and self._aviso_limite_ia(m["user_id"]) is not None),
                "anfitriao": m["user_id"] == grupo["host_user_id"],
                # Convite que a pessoa ainda não abriu: o saguão mostra "Convite pendente" e "Convidar de novo".
                "pendente": m["state"] == "convidado" and not m["visto_at"] and m["user_id"] != user.id,
                "reconvidarEm": self._reconvidar_em(grupo, m) if m["state"] == "convidado" and not m["visto_at"] else 0,
                # "Adicionar amigo" (fim da campanha e saguão): amigo, enviado, recebido, bloqueado ou vazio.
                "relacao": self.amigos.relacao(user.id, m["user_id"]) if self.amigos is not None else "",
                "personagemId": m["character_id"] if m["user_id"] == user.id else None,
                # Selo de pronto de cada um: os outros veem o lacre que a pessoa escolheu.
                "selo": mesa_equipada(self.store.user_prefs(m["user_id"]), self.store.owned_cosmetics(m["user_id"])).get("selo", "padrao"),
            })
        mensagens = [{"id": r["id"], "rodada": r["round"], "papel": r["role"], "nome": nomes.get(r["user_id"] or "", ""),
                      "usuario": usuarios.get(r["user_id"] or "", ""), "texto": r["content"]}
                     for r in self._rows("SELECT * FROM grupo_mensagens WHERE grupo_id = ? ORDER BY id DESC LIMIT 60", (grupo_id,))][::-1]
        minha = acoes.get(user.id)
        progresso = mundo.get("progressoConclusao") or {}
        from app.mapas import falta_guardada, objetivo_do_marco

        roteiro = str(mundo.get("roteiroId") or "")
        from app.story_progresso import falta_do_marco

        # "falta": o que o marco aberto pede (Fase 1d): identificar alguém, chegar ao lugar, vencer um teste...
        marcos = [{"rotulo": m.get("rotulo"), "feito": bool(progresso.get(m.get("id"))),
                   "objetivo": objetivo_do_marco(roteiro, str(m.get("id") or ""), str(m.get("rotulo") or ""), progresso, mundo),
                   "falta": (falta_guardada(roteiro, str(m.get("id") or ""), progresso, mundo)
                             or falta_do_marco(mundo, m, progresso))}
                  for m in mundo.get("marcosConclusao") or []]
        meus_ecos = [{"nome": e["nome"], "como": e["como"], "estado": e.get("estado", "")}
                     for e in (dados.get("ecos") or {}).get(user.id) or []]
        ia = dados.get("ia") or {}
        aceitos = [j for j in jogadores if j["estado"] == "aceito"]
        return {
            **self._resumo(user, grupo),
            "lugar": mundo.get("local") or mundo.get("lugar") or "",
            "objetivo": mundo.get("objetivo") or "",
            "marcos": marcos,
            "frentes": frentes,
            "inimigosPorFrente": [{"nome": i.get("nome"), "frente": nome_frente.get(i.get("frente") or "", ""),
                                   "vida": i.get("vida"), "vidaMax": i.get("vidaMax")}
                                  for i in mundo.get("inimigos") or [] if frentes and int(i.get("vida") or 0) > 0 and i.get("ativo")],
            "meusEcos": meus_ecos,
            # Escolha da missão em votação (Fase 4.2+4.4): pergunta, opções, quem falta e o seu voto.
            "votacao": self._votacao_publica(user, grupo, mundo, dados),
            "jogadores": jogadores,
            # Amigos que pediram um tempo a você ("Agora não" ou "Recusar"): o botão deles espera.
            "pausasConvite": (self.pausas_do_anfitriao(user.id)
                              if grupo["state"] == "lobby" and grupo["host_user_id"] == user.id else []),
            "minhaAcao": {"texto": minha["texto"] if minha else "", "pronto": bool(minha and minha["pronto"])},
            "narrando": grupo_id in self._ocupado,
            "mensagens": mensagens,
            # O mundo como o seu herói vê (como na missão): vida, inimigos da sua frente, NPCs, mapa e as sugestões de
            # combate. A tela da mesa usa para a ficha, a mochila, o mapa e a faixa de ideias.
            "meuMundo": self._meu_mundo(grupo, user.id),
            # A ficha do seu herói com os números desta noite (vida, PE, mochila e equipamento do mundo da mesa), a mesma
            # conta que a missão manda em "detalhamentoFicha": a tela da mesa usa na Ficha e na Mochila (Fase 0).
            "meuDetalhamento": self._meu_detalhamento(grupo, user.id),
            "podeRerrolar": self._pode_rerrolar(grupo, user.id),
            # "voce": a sua rolagem tem o botão de lançar (como na missão); as dos outros rolam sozinhas.
            "rolagens": [{**r, "voce": r.get("userId") == user.id} for r in json.loads(grupo["rolagens_json"] or "[]")],
            "discordUrl": self.settings.discord_url or None,
            # Quem narrou a última rodada (igual ao turno solo): provedor, modelo e o motivo do fallback.
            "provedor": ia.get("provedor", ""), "modelo": ia.get("modelo", ""), "motivo": ia.get("motivo", ""),
            "rodadaNarrada": ia.get("rodada"),
            # Sobrou só você na campanha: a tela oferece encerrar ou continuar sozinho (a mesa não trava).
            "sozinho": grupo["state"] == "ativo" and len(aceitos) == 1 and aceitos[0]["voce"],
            "sozinhoDecidido": dados.get("sozinho") == user.id,
            # Campanha pausada (Fase 1d): o estado está salvo; qualquer jogador sentado retoma de onde parou.
            "pausa": (dados.get(CAMPO_PAUSA) if grupo["state"] == "ativo" else None),
            # A anfitriã saiu no meio (cartão 140): quem ficou lê a troca na linha de estado, durante aquela rodada.
            "anfitriaoTroca": self._anfitriao_troca(grupo, dados),
            # Você usou os turnos com narrador de hoje: o aviso do solo; a mesa segue sem a sua ação.
            "limiteIa": (self._aviso_limite_ia(user.id)
                         if grupo["state"] == "ativo" and not (minha and minha["pronto"]) else None),
            # Contador único de turnos (Fase 1d): o mesmo número do lobby e da missão, a cada resposta da mesa.
            "cota": self._cota_da_mesa(user),
            # Cabeçalho (Fase 1d): saldo, PV, nível e cota atualizam a cada rodada, não só no solo.
            "meuTopo": self._meu_topo(grupo, user),
            # Liga Ranqueada: há resultado de noite ranqueada que você ainda não viu (a tela abre o pós-partida).
            "ligaPendente": bool(self.liga is not None and self.liga.tem_pendente(user.id)),
            **self._saguao(user, grupo),
        }

    def _membro_ou_fechou(self, grupo, user_id: str):
        """O membro que abre a sala. Sala fechada (`cancelado`): todos saíram da mesa, mas quem estava nela no
        fechamento (`fechamentoMesa`) ainda abre a sala para ler o aviso do fim (o polling do convidado vira sozinho)."""
        if grupo["state"] == "cancelado" and user_id in (self._dados(grupo).get("fechamentoMesa") or []):
            rows = self._rows("SELECT * FROM grupo_membros WHERE grupo_id = ? AND user_id = ?", (grupo["id"], user_id))
            if rows:
                return rows[0]
        return self._membro(grupo["id"], user_id)

    def narracao_desde(self, grupo_id: str, desde: int) -> list[dict]:
        """As narrações da mesa depois do id dado, em ordem (bot do Discord, app/rotas_bot.py): só a prosa do
        narrador, sem as linhas dos jogadores e do sistema — a mesma fonte que a tela lê em ``ver``."""
        self._grupo(grupo_id)
        return [{"id": r["id"], "rodada": r["round"], "texto": r["content"]}
                for r in self._rows(
                    "SELECT id, round, content FROM grupo_mensagens WHERE grupo_id = ? AND role = 'narrador'"
                    " AND id > ? ORDER BY id LIMIT 20", (grupo_id, max(0, int(desde))))]

    def resolver_mesa(self, identificador: str) -> str | None:
        """O id da mesa que o bot do Discord pediu (app/rotas_bot.py): o próprio id, se a mesa existe, ou o
        código da sala — o token do link do saguão (o do anfitrião em ``grupos.codigo`` ou o de qualquer pronto),
        ainda válido, com a mesa em lobby ou em jogo e o dono do token ainda pronto na mesa. Diferente da entrada pelo
        link (``entrar_link``), aqui a mesa em jogo vale: a narração é pedida com a partida rolando. None: não é mesa
        nenhuma."""
        identificador = (identificador or "").strip()
        if not identificador:
            return None
        if self._rows("SELECT id FROM grupos WHERE id = ?", (identificador,)):
            return identificador
        # Cartão 147 (parte 2): qualquer pronto cola o próprio link no !narrar (app/grupo_links.py), e o link morre
        # com o dono: o de quem saiu da mesa (ou voltou só como convidado) não aponta mais a narração.
        achado = self._sala_do_token(identificador)
        if achado is None:
            return None
        grupo, dono, expira = achado
        if grupo["state"] in {"lobby", "ativo"} and expira > self.now() and self._dono_pronto(grupo, self._membros(grupo["id"]), dono):
            return grupo["id"]
        return None

    def _cota_da_mesa(self, user) -> dict:
        from app.limite_ia import turnos_do_dia

        dono = self._usuario(user.id)
        return turnos_do_dia(self.store, self.settings, dono, self.now()) if dono else {"usados": 0, "limite": None}

    def _meu_topo(self, grupo, user) -> dict | None:
        """O que o topo da tela mostra do seu herói nesta mesa: Runas da carteira, PV desta noite, nível e cota."""
        membro = next((m for m in self._membros(grupo["id"]) if m["user_id"] == user.id), None)
        ficha = self.store.get_character(user.id, membro["character_id"]) if membro and membro["character_id"] else None
        if ficha is None:
            return None
        mundo = json.loads(grupo["world_json"] or "{}")
        heroi = ((mundo.get("grupo") or {}).get("herois") or {}).get(user.id) or {}
        sheet = ficha.sheet or {}
        # Fase 2, item 9: o mesmo topo do lobby (/api/topo), mais os PV desta noite.
        from app.rotas_conta import topo_do_jogador

        dono = self._usuario(user.id) or user
        topo = topo_do_jogador(self.store, self.settings, dono, ficha, self.now())
        topo.update({"vida": heroi.get("vida", sheet.get("vida")), "vidaMax": heroi.get("vidaMax", sheet.get("vidaMax"))})
        from app.engine.sheet import niveis_pendentes

        # Dado de vida por rolar (23/12): a tela da mesa abre o mesmo momento do solo.
        topo.update({"personagemId": ficha.id, "vidaPendente": niveis_pendentes(sheet)})
        return topo

    # ------------------------------------------------------------------ saguão (sala de espera)
    def _meu_detalhamento(self, grupo, user_id: str) -> dict | None:
        if grupo["state"] not in {"ativo", "encerrado"}:
            return None
        mundo = json.loads(grupo["world_json"] or "{}")
        heroi = ((mundo.get("grupo") or {}).get("herois") or {}).get(user_id)
        membro = self._membro(grupo["id"], user_id)
        ficha = self.store.get_character(user_id, membro["character_id"]) if membro["character_id"] else None
        if not isinstance(heroi, dict) or ficha is None:
            return None
        from app.rotas_comum import _character_detail

        return _character_detail(ficha.attributes, ficha.sheet or {}, ficha.archetype, name=ficha.name, origin=ficha.origin,
                                 concept=ficha.concept, world=_visao(mundo, heroi))

    def _pode_rerrolar(self, grupo, user_id: str) -> bool:
        """Bug 21 (15/12): com a última rolagem de cada herói guardada, a mesa oferece a rerrolagem como no solo."""
        from app.engine.acao_testes import pode_rerrolar

        if grupo["state"] != "ativo":
            return False
        mundo = json.loads(grupo["world_json"] or "{}")
        heroi = ((mundo.get("grupo") or {}).get("herois") or {}).get(user_id)
        membro = self._membro(grupo["id"], user_id)
        ficha = self.store.get_character(user_id, membro["character_id"]) if membro["character_id"] else None
        return isinstance(heroi, dict) and ficha is not None and pode_rerrolar(ficha.sheet or {}, heroi)

    def _meu_mundo(self, grupo, user_id: str) -> dict | None:
        if grupo["state"] not in {"ativo", "encerrado"}:
            return None
        mundo = json.loads(grupo["world_json"] or "{}")
        heroi = ((mundo.get("grupo") or {}).get("herois") or {}).get(user_id)
        if not isinstance(heroi, dict):
            return None
        from app.engine.npcs import mundo_publico
        from app.grupo_votos import no_mundo_do_heroi, rotulos_de_voto

        visao = _visao(mundo, heroi)
        visao["heroiChave"] = user_id  # na mesa, a cena de fuga oferece distrair a ameaça por um colega
        visao.update(self._paginas_do_diario(grupo, user_id, visao))  # cartão 319: o Diário-livro de quem lê
        no_mundo_do_heroi(visao, user_id, rotulos_de_voto(str(mundo.get("roteiroId") or "")))
        membro = self._membro(grupo["id"], user_id)
        ficha = self.store.get_character(user_id, membro["character_id"]) if membro and membro["character_id"] else None
        if ficha is not None:
            # Cartão 390: o Poço da ficha de quem olha, pelo mesmo chamado.publico do solo (app/engine/resolve.py).
            from app.engine import chamado
            from app.engine.resolve import _in_combat

            visao["chamado"] = chamado.publico(visao, ficha.sheet or {}, _in_combat(visao), self.now())
        return mundo_publico(visao)

    def _paginas_do_diario(self, grupo, user_id: str, visao: dict) -> dict:
        """Cartão 319: as páginas do Diário-livro que o solo já recebe, pelos mesmos módulos: a biografia da criação
        do herói deste assento (app/biografia.py) e as decisões da mesa no formato do Diário da Guilda."""
        from app import diario_guilda
        from app.biografia import paginas

        membro = self._membro(grupo["id"], user_id)
        ficha = self.store.get_character(user_id, membro["character_id"]) if membro and membro["character_id"] else None
        decisoes = [e for e in diario_guilda.entradas_do_mundo(visao) if e["tipo"] == "decisao"]
        return {"biografia": paginas(ficha), "diarioGuilda": diario_guilda.publico(decisoes)}

    def _saguao(self, user, grupo) -> dict:
        campanha = historia_por_id(grupo["script_id"])
        link, link_expira = "", 0
        eu = next((m for m in self._membros(grupo["id"]) if m["user_id"] == user.id), None)
        if grupo["state"] == "lobby" and eu is not None and self._dono_pronto(grupo, [eu], user.id):
            # Cartão 147 (parte 2): cada pronto tem o próprio link, anfitrião ou convidado (app/grupo_links.py); o
            # anfitrião, desde que abre a sala (cartão 332).
            link, link_expira = self._garantir_link(grupo, user.id)
        nomes: dict[str, str] = {}
        chat = []
        for r in self._rows("SELECT * FROM grupo_chat WHERE grupo_id = ? ORDER BY id DESC LIMIT ?", (grupo["id"], CHAT_GUARDAR))[::-1]:
            if r["user_id"] and r["user_id"] not in nomes:
                u = self._usuario(r["user_id"])
                nomes[r["user_id"]] = u.username if u else ""
            chat.append({"id": r["id"], "usuario": nomes.get(r["user_id"] or "", ""), "texto": r["texto"],
                         # A10: quem fala na conversa da sala aparece pelo herói (ou "Um herói"), nunca pelo login.
                         "nome": (r["nome_heroi"] or "Um herói") if r["user_id"] else "",
                         "sistema": not r["user_id"], "voce": r["user_id"] == user.id})
        return {
            "maxJogadores": self._lugares(campanha),
            "minimo": max(MIN_JOGADORES, campanha.minimo if campanha else MIN_JOGADORES),
            # O link pessoal de quem olha (só quem está pronto; o convidado pendente não tem): a tela monta /?sala=<link>.
            "link": link,
            "linkExpira": link_expira,
            "chat": chat,
            "fechaEm": int(grupo["updated_at"]) + SALA_INATIVA_SEGUNDOS if grupo["state"] == "lobby" else 0,
            "ranqueado": self._liga_saguao(user, grupo, campanha),
            # Cartões 351/349 (app/grupo_salas.py): a sala na lista pública e os pedidos de entrada para o anfitrião.
            "publica": bool(self._dados(grupo).get("publica")),
            "pedidos": self._pedidos_do_saguao(user, grupo),
        }

    # ------------------------------------------------------------------ Liga Ranqueada (app/liga.py)
    def _liga_abrir(self, grupo, dados: dict, campanha, indice: int, fichas: dict, now: int) -> None:
        if self.liga is not None:
            self.liga.abrir_noite(dados, ranqueado=bool(grupo["ranqueado"]), campanha=campanha, indice=indice, fichas=fichas, now=now)

    def _liga_fechar(self, grupo, dados: dict, resultado: str, now: int) -> None:
        """Fim da noite ranqueada, dentro da transação que grava o fim (antes de a tela mostrar a narração)."""
        if self.liga is None or not dados.get("liga"):
            return
        sentados = [r["user_id"] for r in self.db.execute(
            "SELECT user_id FROM grupo_membros WHERE grupo_id = ? AND state = 'aceito'", (grupo["id"],)).fetchall()]
        self.liga.fechar_noite_sem_lock(dados, grupo_id=grupo["id"], script_id=grupo["script_id"], resultado=resultado,
                                        sentados=sentados, now=now)

    def _liga_saguao(self, user, grupo, campanha) -> dict | None:
        if self.liga is None or campanha is None or e_missao(campanha):
            return None  # a Liga vale para as campanhas feitas para grupo, como sempre
        membro = next((m for m in self._membros(grupo["id"]) if m["user_id"] == user.id), None)
        ficha = self.store.get_character(user.id, membro["character_id"]) if membro and membro["character_id"] else None
        return self.liga.saguao(user.id, ranqueado=bool(grupo["ranqueado"]), campanha=campanha, sheet=ficha.sheet if ficha else None)

    def ranqueado(self, user, grupo_id: str, ligado: bool) -> dict:
        """Liga ou desliga o modo ranqueado: só o anfitrião, só no saguão (depois de começar, não muda)."""
        grupo = self._grupo(grupo_id)
        if grupo["host_user_id"] != user.id:
            raise GrupoErro(403, "anfitriao", "Só quem abriu a mesa liga o modo ranqueado.")
        if grupo["state"] != "lobby":
            raise GrupoErro(409, "estado", "O modo ranqueado só muda antes de a campanha começar.")
        if ligado and e_missao(historia_por_id(grupo["script_id"])):
            raise GrupoErro(409, "liga", "O modo ranqueado vale só para as campanhas.")
        if ligado and (self.liga is None or self.liga.temporada() is None):
            raise GrupoErro(409, "liga", "A liga ainda não começou.")
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET ranqueado = ?, updated_at = ? WHERE id = ?", (1 if ligado else 0, self.now(), grupo_id))
        return self.ver(user, grupo_id)

    @staticmethod
    def _anfitriao_passou(user, grupo, dados: dict) -> str:
        """O herói da anfitriã que saiu no meio, se esta conta assumiu a mesa e ainda não a abriu; senão ""."""
        passou = dados.get(CAMPO_ANFITRIAO_PASSOU) or {}
        if grupo["state"] != "ativo" or passou.get("para") != user.id or grupo["host_user_id"] != user.id:
            return ""
        return str(passou.get("de") or "")

    def _anfitriao_troca(self, grupo, dados: dict) -> dict | None:
        """{de, para} (heróis) se a anfitriã saiu nesta rodada e quem assumiu ainda é o anfitrião; senão None."""
        troca = dados.get(CAMPO_ANFITRIAO_TROCA) or {}
        if (grupo["state"] != "ativo" or troca.get("rodada") != int(grupo["round"])
                or troca.get("para") != grupo["host_user_id"]):
            return None
        return {"de": str(troca.get("de") or ""), "para": self._nome_na_mesa(grupo["id"], grupo["host_user_id"])}

    def _limpar_anfitriao_passou(self, grupo_id: str) -> None:
        with self.store._lock, self.db:
            row = self.db.execute("SELECT dados_json FROM grupos WHERE id = ?", (grupo_id,)).fetchone()
            dados = json.loads((row["dados_json"] if row else "") or "{}")
            if dados.pop(CAMPO_ANFITRIAO_PASSOU, None) is not None:
                self.db.execute("UPDATE grupos SET dados_json = ? WHERE id = ?", (json.dumps(dados, ensure_ascii=False), grupo_id))

    def _tocar(self, grupo_id: str) -> None:
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupos SET updated_at = ? WHERE id = ? AND state = 'lobby'", (self.now(), grupo_id))

    def _fechar_paradas(self) -> None:
        """Sala (mesa em lobby) sem atividade por 30 min fecha sozinha; o link e os convites vencem junto (o token fica
        gravado para quem abrir o link ouvir "Essa sala fechou").
        Campanha em jogo sem ninguém na mesa é encerrada (sai do painel). Campanha sem nenhuma ação por 30 min
        pausa (Fase 1d): o estado fica salvo, a Liga não registra derrota e qualquer jogador da mesa retoma de
        onde parou. A pausa mora no dados_json (sem estado novo na coluna, então sem migração nos dois bancos)."""
        now = self.now()
        with self.store._lock, self.db:
            for g in self.db.execute("SELECT id FROM grupos WHERE state = 'lobby' AND updated_at < ?",
                                     (now - SALA_INATIVA_SEGUNDOS,)).fetchall():
                self._cancelar_sala_sem_lock(g["id"], "inatividade", now)  # fecha pra todos, como o anfitrião
            paradas = self.db.execute(
                """SELECT g.id, g.script_id, g.round, g.updated_at, g.dados_json,
                          (SELECT COUNT(*) FROM grupo_membros m WHERE m.grupo_id = g.id AND m.state = 'aceito') AS jogando,
                          (SELECT MAX(a.updated_at) FROM grupo_acoes a WHERE a.grupo_id = g.id) AS ultima_acao
                   FROM grupos g WHERE g.state = 'ativo'""").fetchall()
            encerradas = []
            for g in paradas:
                if g["id"] in self._ocupado:
                    continue  # o mestre está narrando agora
                ultima = max(int(g["updated_at"] or 0), int(g["ultima_acao"] or 0))
                dados = json.loads(g["dados_json"] or "{}")
                if int(g["jogando"] or 0) == 0:
                    self._encerrar_sem_lock(g["id"], g["round"], "abandonada", f"Todos deixaram a mesa. A {self._que(g)} foi encerrada.", now)
                    encerradas.append((g["id"], int(g["round"])))
                elif dados.get(CAMPO_PAUSA) or now - ultima < CAMPANHA_INATIVA_SEGUNDOS:
                    continue
                else:
                    # Cartão 353: a pausa por inatividade guarda a ação pendente (pronta e paga). Na retomada, a
                    # rodada segue dela (seguir_rodada_pendente); antes, o pronto zerava aqui e a ação se perdia.
                    self._pausar_campanha_sem_lock(g, dados, "inativa", None, now)
        for gid, rodada in encerradas:
            self._devolver_prontos(gid, rodada)

    def _pausar_campanha_sem_lock(self, grupo, dados: dict, motivo: str, quem: str | None, now: int) -> None:
        """Pausa a campanha com o estado salvo. Chame com store._lock e a transação abertos."""
        dados[CAMPO_PAUSA] = {"desde": now, "motivo": motivo}
        self.db.execute("UPDATE grupos SET dados_json = ?, updated_at = ? WHERE id = ?",
                        (json.dumps(dados, ensure_ascii=False), now, grupo["id"]))
        self._mensagem(grupo["id"], int(grupo["round"]), "sistema", None,
                       TEXTO_PAUSA[motivo].format(quem=quem or "", que=self._que(grupo)), now)

    def pausar(self, user, grupo_id: str) -> dict:
        """O anfitrião pausa a campanha (por exemplo, alguém ficou sem turnos hoje e o grupo prefere esperar)."""
        grupo = self._grupo(grupo_id)
        if grupo["host_user_id"] != user.id:
            raise GrupoErro(403, "anfitriao", f"Só o anfitrião pode pausar a {self._que(grupo)}.")
        if grupo["state"] != "ativo":
            raise GrupoErro(409, "estado", "Esta mesa não está em jogo.")
        if grupo_id in self._ocupado:
            raise GrupoErro(429, "ocupado", "O mestre está narrando a rodada. Pause depois da cena.")
        dados = self._dados(grupo)
        if not dados.get(CAMPO_PAUSA):
            with self.store._lock, self.db:
                self._pausar_campanha_sem_lock(grupo, dados, "anfitriao", self._nome_na_mesa(grupo_id, user.id), self.now())
            self._devolver_prontos(grupo_id, int(grupo["round"]))
        return self.ver(user, grupo_id)

    def retomar(self, user, grupo_id: str) -> dict:
        """Qualquer jogador sentado retoma a campanha pausada de onde parou (mesma rodada, mesmo mundo)."""
        grupo = self._grupo(grupo_id)
        membro = self._membro_ou_fechou(grupo, user.id)
        if grupo["state"] != "ativo" or membro["state"] != "aceito":
            raise GrupoErro(409, "estado", f"Esta {self._que(grupo)} não pode ser retomada.")
        dados = self._dados(grupo)
        if dados.pop(CAMPO_PAUSA, None):
            now = self.now()
            with self.store._lock, self.db:
                if dados.get("solo"):  # cartão 431: a solo pausada não segurava a mesa em grupo; retomada, ela volta a contar
                    self._exigir_mesa_unica(user.id, grupo_id, solo=True)
                self.db.execute("UPDATE grupos SET dados_json = ?, updated_at = ? WHERE id = ?",
                                (json.dumps(dados, ensure_ascii=False), now, grupo_id))
                self._mensagem(grupo_id, int(grupo["round"]), "sistema", None,
                               f"{self._nome_na_mesa(grupo_id, user.id)} retomou a {self._que(grupo)} de onde parou.", now)
        return self.ver(user, grupo_id)

    def _bloqueia(self, a: str, b: str) -> bool:
        return bool(self.amigos is not None and self.amigos.bloqueado(a, b))

    def _anfitriao_em_lobby(self, user, grupo_id: str, acao: str):
        grupo = self._grupo(grupo_id)
        if grupo["host_user_id"] != user.id:
            raise GrupoErro(403, "anfitriao", f"Só o anfitrião pode {acao}.")
        if grupo["state"] != "lobby":
            raise GrupoErro(409, "estado", "A sala já não está esperando jogadores.")
        return grupo

    def _alvo_na_mesa(self, grupo_id: str, nome: str, estados: set[str]):
        alvo = self.store.user_by_username(" ".join(str(nome or "").split()))
        membro = next((m for m in self._membros(grupo_id) if alvo and m["user_id"] == alvo.id and m["state"] in estados), None)
        if membro is None:
            raise GrupoErro(404, "nao_na_mesa", "Esse jogador não está na sala.")
        return alvo, membro

    def _chat_sistema(self, grupo_id: str, texto: str) -> None:
        with self.store._lock, self.db:
            self.db.execute("INSERT INTO grupo_chat (grupo_id, user_id, texto, created_at) VALUES (?, NULL, ?, ?)",
                            (grupo_id, texto, self.now()))
        self._podar_chat(grupo_id)

    def _podar_chat(self, grupo_id: str) -> None:
        with self.store._lock, self.db:
            self.db.execute("""DELETE FROM grupo_chat WHERE grupo_id = ? AND id NOT IN (
                                   SELECT id FROM grupo_chat WHERE grupo_id = ? ORDER BY id DESC LIMIT ?)""",
                            (grupo_id, grupo_id, CHAT_GUARDAR))

    def _dados(self, grupo) -> dict:
        return json.loads(grupo["dados_json"] or "{}")

    def _des_remover(self, grupo, user_id: str) -> None:
        dados = self._dados(grupo)
        if user_id in (dados.get("removidos") or []):
            dados["removidos"] = [u for u in dados["removidos"] if u != user_id]
            with self.store._lock, self.db:
                self.db.execute("UPDATE grupos SET dados_json = ? WHERE id = ?", (json.dumps(dados), grupo["id"]))

    def remover(self, user, grupo_id: str, nome: str) -> dict:
        grupo = self._anfitriao_em_lobby(user, grupo_id, "remover alguém da sala")
        alvo, _membro = self._alvo_na_mesa(grupo_id, nome, {"convidado", "aceito"})
        if alvo.id == user.id:
            raise GrupoErro(400, "anfitriao", "Para sair, feche a sala ou passe o papel de anfitrião antes.")
        dados = self._dados(grupo)
        dados["removidos"] = sorted(set(dados.get("removidos") or []) | {alvo.id})  # o mesmo link não serve mais
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupo_membros SET state = 'saiu' WHERE grupo_id = ? AND user_id = ?", (grupo_id, alvo.id))
            self.db.execute("UPDATE grupos SET dados_json = ?, updated_at = ? WHERE id = ?", (json.dumps(dados), self.now(), grupo_id))
        self._chat_sistema(grupo_id, f"{self._nome_na_mesa(grupo_id, alvo.id, generico='um convidado')} saiu da sala.")
        return self.ver(user, grupo_id)

    def passar_anfitriao(self, user, grupo_id: str, nome: str) -> dict:
        grupo = self._grupo(grupo_id)
        if grupo["host_user_id"] != user.id:
            raise GrupoErro(403, "anfitriao", "Só o anfitrião pode passar o papel.")
        if grupo["state"] not in {"lobby", "ativo"}:
            raise GrupoErro(409, "estado", "Esta mesa já terminou.")
        alvo, _membro = self._alvo_na_mesa(grupo_id, nome, {"aceito"})
        if alvo.id == user.id:
            return self.ver(user, grupo_id)
        now = self.now()
        with self.store._lock, self.db:
            # Os links não mudam: cada pronto segue com o seu, e o novo anfitrião pode gerar um link novo se quiser.
            self.db.execute("UPDATE grupos SET host_user_id = ?, updated_at = ? WHERE id = ?", (alvo.id, now, grupo_id))
        self._limpar_anfitriao_passou(grupo_id)  # o aviso de saída era de outro anfitrião
        self._chat_sistema(grupo_id, f"{self._nome_na_mesa(grupo_id, alvo.id)} agora é o anfitrião.")
        return self.ver(user, grupo_id)

    def trocar_heroi(self, user, grupo_id: str, character_id: str) -> dict:
        grupo = self._grupo(grupo_id)
        membro = self._membro_ou_fechou(grupo, user.id)
        if grupo["state"] != "lobby" or membro["state"] != "aceito":
            raise GrupoErro(409, "estado", "Só dá para trocar o herói na sala, antes de começar.")
        self._personagem(user.id, character_id, grupo["script_id"], abrindo=grupo["host_user_id"] == user.id)
        with self.store._lock, self.db:
            self.db.execute("UPDATE grupo_membros SET character_id = ? WHERE grupo_id = ? AND user_id = ?",
                            (str(character_id), grupo_id, user.id))
            self.db.execute("UPDATE grupos SET updated_at = ? WHERE id = ?", (self.now(), grupo_id))
        return self.ver(user, grupo_id)

    def entrar_link(self, user, token: str) -> dict | None:
        """Entra na sala pelo link (app/link_sala.py; precisa estar logado). None: o token não é de mesa nenhuma."""
        self._fechar_paradas()
        achado = self._sala_do_token(token)  # o token do anfitrião ou o de qualquer pronto (cartão 147, parte 2)
        if achado is None:
            return None
        grupo, dono, expira = achado
        # Bloqueio contra qualquer sentado, removido, dono do token fora da mesa, quem já saiu: a mesma mensagem neutra.
        self._barrar_link(user, grupo, dono)
        membro = next((m for m in self._membros(grupo["id"]) if m["user_id"] == user.id), None)
        if membro is not None and membro["state"] in {"convidado", "aceito"} and grupo["state"] in {"lobby", "ativo"}:
            return self._pelo_link(user, grupo["id"])  # já está na mesa: o link leva até ela
        if grupo["state"] == "ativo":
            raise GrupoErro(409, "link_comecou", LINK_COMECOU)
        if grupo["state"] != "lobby":  # a mesa encerrada tem texto próprio; a sala fechada antes de começar, o do CB10
            raise GrupoErro(410, "link_fechou", LINK_ENCERROU if grupo["state"] == "encerrado" else LINK_FECHOU)
        if expira <= self.now():
            raise GrupoErro(410, "link_vencido", LINK_VENCIDO)
        return self._entrar_sentando(user, grupo, "entrou pelo link.")

    def _entrar_sentando(self, user, grupo, recado: str) -> dict:
        """Senta quem chega sem convite (link, lista de salas públicas ou pedido aceito) e já aceita com um herói que serve."""
        ativos = [m for m in self._membros(grupo["id"]) if m["state"] in {"convidado", "aceito"}]
        if len(ativos) >= self._lugares(historia_por_id(grupo["script_id"])):
            raise GrupoErro(409, "lotada", "Essa sala já está cheia.")
        self._exigir_mesa_unica(user.id, grupo["id"])  # antes de sentar: não deixa convite nem recado para trás
        heroi = self._heroi_para_a_sala(user.id, grupo["script_id"])
        self._sentar(grupo["id"], user.id, visto=True)  # entrou sozinho: já está escolhendo o herói
        # "Entrou pelo link" aparece uma vez por pessoa nesta sala: entrar de novo (duas abas, link
        # aberto duas vezes, voltar depois de sair) não repete o recado no chat.
        with self.store._lock, self.db:
            atual = self.db.execute("SELECT dados_json FROM grupos WHERE id = ?", (grupo["id"],)).fetchone()
            dados = json.loads(atual["dados_json"] or "{}")
            ja_avisado = user.id in (dados.get("entrouCodigo") or [])
            if not ja_avisado:
                dados["entrouCodigo"] = [*(dados.get("entrouCodigo") or []), user.id][-MAX_JOGADORES * 4:]
                self.db.execute("UPDATE grupos SET dados_json = ? WHERE id = ?", (json.dumps(dados, ensure_ascii=False), grupo["id"]))
        # Quem entra pelo link já senta com um herói que pode jogar esta aventura (o primeiro que serve); dá para
        # trocar o herói no saguão até começar. Sem herói que sirva, fica como convidado e escolhe na tela.
        if heroi is not None:
            self.aceitar(user, grupo["id"], heroi)
        if not ja_avisado:
            # Auditoria de UX (A10): o recado sai depois de sentar, com o nome do herói ("Lia entrou pelo link.");
            # sem herói que sirva, "Um herói entrou pelo link." O login da conta nunca aparece.
            self._chat_sistema(grupo["id"], f"{self._nome_na_mesa(grupo['id'], user.id)} {recado}")
        return self._pelo_link(user, grupo["id"])

    def _pelo_link(self, user, grupo_id: str) -> dict:
        """A resposta da rota do link para a mesa: que sala é ("sala": "mesa") e a mesa como a tela vê."""
        return {"sala": "mesa", **self.ver(user, grupo_id)}

    def _heroi_para_a_sala(self, user_id: str, script_id: str) -> str | None:
        # 411: não ocupar vaga nem publicar entrada se o rank impedir todas as opções.
        barrada = None
        for ficha in self.store.list_characters(user_id):
            try:
                self._personagem(user_id, ficha.id, script_id)
            except GrupoErro as erro:
                if erro.codigo == "rank_insuficiente":
                    barrada = erro
                continue
            return ficha.id
        if barrada is not None:
            raise barrada
        return None

    async def chat(self, user, grupo_id: str, texto: str) -> dict:
        grupo = self._grupo(grupo_id)
        self._membro_ou_fechou(grupo, user.id)
        if grupo["state"] not in {"lobby", "ativo"}:
            raise GrupoErro(409, "estado", "Esta sala já fechou.")
        texto = " ".join(str(texto or "").split())
        if not texto:
            raise GrupoErro(400, "chat_vazio", "Escreva alguma coisa.")
        if len(texto) > CHAT_MAX:
            raise GrupoErro(400, "chat_longo", f"A mensagem pode ter até {CHAT_MAX} caracteres.")
        now = self.now()
        recentes = self._rows("SELECT COUNT(*) FROM grupo_chat WHERE grupo_id = ? AND user_id = ? AND created_at > ?",
                              (grupo_id, user.id, now - 60))[0][0]
        if recentes >= CHAT_POR_MINUTO:
            raise GrupoErro(429, "chat_rapido", f"Calma: até {CHAT_POR_MINUTO} mensagens por minuto.")
        nome = self._nome_na_mesa(grupo_id, user.id)  # antes de a ficha poder mudar durante a moderação
        if await self.narrator.moderator.check(texto, "input"):  # a mesma moderação das ações
            raise GrupoErro(400, "moderacao", "Essa mensagem não pode ser enviada no chat.")
        with self.store._lock, self.db:
            self.db.execute("INSERT INTO grupo_chat (grupo_id, user_id, nome_heroi, texto, created_at) VALUES (?,?,?,?,?)",
                            (grupo_id, user.id, nome, texto, now))
            self.db.execute("UPDATE grupos SET updated_at = ? WHERE id = ? AND state IN ('lobby', 'ativo')", (now, grupo_id))
        self._podar_chat(grupo_id)
        return self.ver(user, grupo_id)

    # ------------------------------------------------------------------ consultas para amigos, avisos e ADM
    def ids_em_campanha(self, ids) -> set[str]:
        ids = list(ids)
        if not ids:
            return set()
        # A campanha pausada (Fase 1d) não conta como "em campanha" para os amigos.
        return {r["user_id"] for r in self._rows(
            f"""SELECT m.user_id, g.dados_json FROM grupo_membros m JOIN grupos g ON g.id = m.grupo_id
                WHERE g.state = 'ativo' AND m.state = 'aceito' AND m.user_id IN ({','.join('?' * len(ids))})""", ids)
                if not json.loads(r["dados_json"] or "{}").get(CAMPO_PAUSA)}

    def companheiros(self, user_id: str, desde: int) -> list[tuple[str, str]]:
        """Quem jogou uma campanha em grupo comigo (começada), mais recente primeiro."""
        rows = self._rows(
            """SELECT o.user_id, u.username FROM grupo_membros eu
               JOIN grupos g ON g.id = eu.grupo_id
               JOIN grupo_membros o ON o.grupo_id = g.id AND o.user_id != eu.user_id
               JOIN users u ON u.id = o.user_id
               WHERE eu.user_id = ? AND eu.state IN ('aceito', 'saiu') AND o.state IN ('aceito', 'saiu')
                 AND o.character_id IS NOT NULL AND eu.character_id IS NOT NULL
                 AND g.state IN ('ativo', 'encerrado') AND g.updated_at >= ?
               ORDER BY g.updated_at DESC""", (user_id, desde))
        vistos, saida = set(), []
        for r in rows:
            if r["user_id"] not in vistos:
                vistos.add(r["user_id"])
                saida.append((r["user_id"], r["username"]))
        return saida

    def convites_pendentes(self, user_id: str) -> int:
        self._fechar_paradas()
        return int(self._rows(
            """SELECT COUNT(*) FROM grupo_membros m JOIN grupos g ON g.id = m.grupo_id
               WHERE m.user_id = ? AND m.state = 'convidado' AND g.state = 'lobby' AND m.invited_at >= ?
                 AND g.host_user_id != m.user_id""",
            (user_id, self.now() - CONVITE_SEGUNDOS))[0][0])

    def em_andamento(self, user_id: str) -> dict | None:
        """A campanha em grupo rodando desta conta (para o "Voltar" de quem caiu da internet)."""
        rows = self._rows(
            """SELECT g.* FROM grupos g JOIN grupo_membros m ON m.grupo_id = g.id
               WHERE m.user_id = ? AND m.state = 'aceito' AND g.state = 'ativo' ORDER BY g.updated_at DESC""", (user_id,))
        if not rows:
            return None
        # Cartão 431: com a solo pausada e uma mesa em grupo, o "Voltar" leva à mesa que não está pausada.
        rows = sorted(rows, key=lambda r: bool(json.loads(r["dados_json"] or "{}").get(CAMPO_PAUSA)))
        campanha = historia_por_id(rows[0]["script_id"])
        return {"id": rows[0]["id"], "titulo": campanha.title if campanha else rows[0]["script_id"],
                "tipo": "missao" if e_missao(campanha) else "campanha",
                "pausada": bool(json.loads(rows[0]["dados_json"] or "{}").get(CAMPO_PAUSA))}

    def contadores_admin(self) -> dict:
        self._fechar_paradas()
        salas = campanhas = pausadas = 0
        for r in self._rows("SELECT state, dados_json FROM grupos WHERE state IN ('lobby', 'ativo')"):
            if r["state"] == "lobby":
                salas += 1
            elif json.loads(r["dados_json"] or "{}").get(CAMPO_PAUSA):
                pausadas += 1  # Fase 1d: pausada fica salva, mas não conta como campanha rodando
            else:
                campanhas += 1
        return {"salasAbertas": salas, "campanhasGrupo": campanhas, "campanhasPausadas": pausadas}
