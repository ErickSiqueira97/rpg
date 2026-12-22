"""Torre Infinita, PR 11: o serviço da Torre (o que as rotas chamam) sobre o motor dos PRs 01–10.

O serviço não tem regra de jogo nova: ele confere quem pede (a conta dona do herói, o herói na subida), escolhe o
caminho certo do motor e monta a vista da tela. As regras continuam nos módulos de cada PR:

- **Solo:** abrir (``torre_motor.abrir_subida_solo``) já abre o 1º andar, para o equipamento travar na entrada
  (PR 04, item 6); agir (``torre_motor.agir``); a derrota aplica a queda na hora (``torre_saida.cair``: 1 PV, metade
  dos marcos); seguir (``abrir_andar``); descansar (``torre_motor.descansar``); recuar (``torre_saida.recuar``).
- **Grupo:** a mesa da Torre (``app/torre_mesa.py``) abre a subida (``torre_grupo.abrir_subida_grupo``) e o 1º andar.
  Cada herói manda a ação dele; a rodada (``torre_grupo.rodada``) roda quando todos os que lutam mandaram, e as
  quedas são aplicadas no fechamento dela (``torre_grupo_saida.aplicar_quedas``, gancho do PR 08). O descanso é o
  voto (``torre_grupo_descanso.votar``, PR 09), nunca ``torre_motor.descansar``.
- **Temporada:** a subida grava o id que o painel lê (``torre_ranking.temporada_corrente(liga)``, gancho do PR 10).
  Antes da 1ª temporada da liga, a Torre não abre (o painel não teria onde pôr o recorde).
- **Painel:** os quadros Solo e Grupo e o histórico (``app/torre_ranking.py``).

As ações pendentes da rodada do grupo e o relato de cada ação ficam na trilha da subida (``torre_acoes``, com
chave), não em memória: um restart do processo não perde a rodada pela metade, e os outros da mesa leem o relato.
"""

from __future__ import annotations

import threading

from app import (torre_catalogo, torre_grupo, torre_grupo_descanso, torre_grupo_saida, torre_marcos, torre_mesa,
                 torre_motor, torre_ranking, torre_saida)
from app.torre_motor import DERROTA, EM_CURSO, VITORIA
from app.torre_store import ParticipacaoAtiva, RevisaoDesatualizada, TorreErro

# A linha do Chamado do Poço sai do relato da Torre: a luta da Torre nunca é persistida (R13), então nada é pago, e
# a linha "🕳️ O Poço chama: … (+108 XP)" seria uma promessa falsa (achado do PR 07, gancho do PR 08).
_RUIDO = ("O Poço chama",)
TEXTO_MAX = 600  # a ação na Torre é curta (a da mesa vai até 1500; aqui não há narrador)
ATAQUE = "ataco o guardião"
RELATO, PEDIDO = "relato", "pedido_rodada"
_TENTATIVAS = 4


class TorreServicoErro(Exception):
    def __init__(self, status: int, codigo: str, mensagem: str):
        super().__init__(mensagem)
        self.status, self.codigo, self.mensagem = status, codigo, mensagem


def _recusa(erro: Exception) -> TorreServicoErro:
    if isinstance(erro, ParticipacaoAtiva):
        return TorreServicoErro(409, "torre_ocupado", "Um dos heróis já está numa subida da Torre.")
    return TorreServicoErro(409, "torre", str(erro) or "A Torre recusou o pedido.")


def limpar_linhas(linhas) -> list[str]:
    """O relato da tela: as linhas do motor, sem o ruído do Poço."""
    return [str(linha) for linha in linhas or [] if not any(r in str(linha) for r in _RUIDO)]


class TorreService:
    def __init__(self, store, liga, settings, now):
        self.store, self.liga, self.settings, self.now = store, liga, settings, now
        self._travas: dict[str, threading.Lock] = {}
        self._travas_lock = threading.Lock()

    # ------------------------------------------------------------------ apoio
    def _trava(self, subida_id: str) -> threading.Lock:
        with self._travas_lock:
            return self._travas.setdefault(subida_id, threading.Lock())

    def _temporada(self) -> str:
        temporada = torre_ranking.temporada_corrente(self.liga)
        if temporada is None:
            raise TorreServicoErro(409, "torre_temporada", "A Torre abre junto com a temporada da liga.")
        return temporada

    def _ficha(self, user, personagem_id: str):
        ficha = self.store.get_character(user.id, str(personagem_id or ""))
        if ficha is None:
            raise TorreServicoErro(404, "personagem", "Escolha um dos seus heróis.")
        return ficha

    def _porteiro(self, user, ficha) -> None:
        if self.store.character_dormant(user.id, ficha.id, self.now()):
            from app.plans import dormant_message

            raise TorreServicoErro(403, "personagem_adormecido", dormant_message())
        motivo = torre_mesa.porteiro(ficha)
        if motivo:
            raise TorreServicoErro(409, "torre_nivel", motivo)

    def _minha_subida(self, user, subida_id: str, personagem_id: str) -> dict:
        """A subida ativa em que ESTE herói (da conta) está de pé; senão 404/409."""
        self._ficha(user, personagem_id)
        subida = self.store.torre_subida(str(subida_id or ""))
        p = next((p for p in (subida or {}).get("participantes") or [] if p["personagem_id"] == personagem_id), None)
        if subida is None or p is None or p["user_id"] != user.id:
            raise TorreServicoErro(404, "subida", "Subida não encontrada para este herói.")
        if subida["estado"] != "ativa":
            raise TorreServicoErro(409, "torre_encerrada", "Esta subida já acabou.")
        if p["estado"] != "ativo":
            raise TorreServicoErro(409, "torre_saiu", "Este herói já saiu desta subida.")
        return subida

    def _relatar(self, subida_id: str, linhas: list[str], *, andar: int, chave: str | None = None) -> None:
        """O relato fica na trilha (os outros da mesa e a retomada leem). Subida já encerrada não aceita: a resposta
        da própria ação leva o relato."""
        if not linhas:
            return
        try:
            self.store.torre_registrar_acao(subida_id, tipo=RELATO, now=self.now(), chave=chave,
                                            detalhe={"andar": andar, "linhas": linhas})
        except TorreErro:
            pass

    # ------------------------------------------------------------------ leitura: o estado da Torre para a conta
    def estado(self, user, personagem_id: str | None = None) -> dict:
        fichas = [f for f in self.store.list_characters(user.id)]
        herois = []
        for f in fichas:
            ativa = self.store.torre_subida_ativa_do_heroi(f.id)
            herois.append({"id": f.id, "nome": f.name, "nivel": torre_mesa.nivel_da_ficha(f),
                           "classe": str((f.sheet or {}).get("classe") or ""),
                           "subidaId": ativa["id"] if ativa else None,
                           "modalidade": ativa["modalidade"] if ativa else None,
                           "andar": int(ativa["andar_atual"]) if ativa else None,
                           "motivo": torre_mesa.porteiro(f)})
        escolhido = next((h for h in herois if h["id"] == personagem_id), None)
        if escolhido is None:
            escolhido = next((h for h in herois if h["subidaId"]), None) or (herois[0] if herois else None)
        temporada = self.liga.temporada() if self.liga is not None else None
        saida = {"temporada": {"id": temporada["id"], "nome": temporada.get("nome")} if temporada else None,
                 "catalogo": torre_catalogo.resumo(), "nivelMinimo": torre_mesa.NIVEL_MINIMO, "herois": herois,
                 "personagemId": escolhido["id"] if escolhido else None, "subida": None, "ultima": None,
                 "direitos": [], "mesa": self._mesa_da_conta(user)}
        if escolhido is None:
            return saida
        pid = escolhido["id"]
        if escolhido["subidaId"]:
            saida["subida"] = self.vista(self.store.torre_subida(escolhido["subidaId"]), pid)
        saida["ultima"] = self._ultima(pid)
        saida["direitos"] = torre_marcos.direitos(self.store, pid)
        return saida

    def _ultima(self, personagem_id: str) -> dict | None:
        """A última saída do herói (o retrato do PR 06/08), para a tela dizer como acabou."""
        ultima = self.store.torre_ultima_saida(personagem_id)
        subida = self.store.torre_subida(ultima["subida_id"]) if ultima else None
        if subida is None:
            return None
        if subida["modalidade"] == "solo":
            if subida["estado"] == "ativa":
                return None
            r = torre_saida.resultado(self.store, subida)
        else:
            r = torre_grupo_saida.resultado(self.store, subida, personagem_id)
        return self._resultado_publico(r)

    @staticmethod
    def _resultado_publico(r: dict) -> dict:
        recorde = r.get("recorde") or None
        return {"motivo": r["motivo"], "estado": r["heroi"]["estado"], "pv": r["heroi"]["pv"],
                "pvMax": r["heroi"]["pv_max"], "pe": r["heroi"]["pe"], "peMax": r["heroi"]["pe_max"],
                "andarSaida": r["heroi"]["andar_saida"], "marcos": r["marcos"], "runas": r["runas"],
                "recorde": {"andar": recorde["andar"], "turnos": recorde["turnos"]} if recorde else None,
                "modalidade": r["subida"]["modalidade"], "andarMaximo": int(r["subida"]["andar_maximo"])}

    def _mesa_da_conta(self, user) -> dict | None:
        """A mesa da Torre em que a conta está sentada no saguão (para o botão "Subir com a mesa")."""
        with self.store._lock:
            row = self.store._db.execute(
                """SELECT g.id, g.host_user_id FROM grupos g JOIN grupo_membros m ON m.grupo_id = g.id
                   WHERE m.user_id = ? AND m.state = 'aceito' AND g.state = 'lobby' AND g.script_id = ?
                   ORDER BY g.updated_at DESC LIMIT 1""", (user.id, torre_mesa.AVENTURA)).fetchone()
        if row is None:
            return None
        return {"id": row["id"], "anfitriao": row["host_user_id"] == user.id}

    # ------------------------------------------------------------------ a vista de uma subida
    def vista(self, subida: dict, personagem_id: str) -> dict:
        cat = torre_motor._catalogo_da_subida(subida)
        combate = subida.get("combate") or {}
        grupo = subida["modalidade"] == "grupo"
        fichas = torre_ranking._herois(self.store, {p["personagem_id"] for p in subida["participantes"]})
        pedidos = self._pedidos(subida) if grupo else {}
        caidos = set(torre_grupo.quedas_pendentes(subida)) if grupo else set()
        herois = []
        for p in subida["participantes"]:
            f = fichas.get(p["personagem_id"]) or {}
            herois.append({"id": p["personagem_id"], "nome": f.get("nome", ""), "classe": f.get("classe", ""),
                           "nivel": f.get("nivel", 1), "assento": p["assento"], "estado": p["estado"],
                           "pv": p["pv"], "pvMax": p["pv_max"], "pe": p["pe"], "peMax": p["pe_max"],
                           "consumiveis": self._consumiveis(p.get("consumiveis") or []),
                           "voce": p["personagem_id"] == personagem_id,
                           "pronto": p["personagem_id"] in pedidos, "caido": p["personagem_id"] in caidos})
        andar = int(subida["andar_atual"])
        luta = subida["etapa"] == "combate" and combate.get("estado") == EM_CURSO
        vista = {
            "id": subida["id"], "modalidade": subida["modalidade"], "mesaId": subida.get("mesa_id"),
            "estado": subida["estado"], "motivo": subida.get("motivo"), "etapa": subida["etapa"],
            "andar": andar if subida["estado"] == "ativa" else int(combate.get("andar") or andar),
            "andarMaximo": int(subida["andar_maximo"]), "topo": cat.topo, "turnos": int(subida["turnos"]),
            "temporada": subida["temporada"], "luta": luta, "herois": herois, "eu": personagem_id,
            "marcos": [{"andar": m.andar, "runas": m.runas, "extra": m.extra} for m in cat.marcos],
            "guardiao": self._guardiao(subida, combate, cat, luta), "inimigos": self._capangas(combate) if luta else [],
            "relato": self._relato(subida, int(combate.get("andar") or 0)),
            "escala": subida.get("escala") if grupo else None,
        }
        if grupo and luta:
            vista["rodada"] = {"numero": int(combate.get("rodadas") or 0) + 1,
                               "faltam": [h["id"] for h in herois
                                          if h["estado"] == "ativo" and not h["caido"] and not h["pronto"]]}
        if subida["estado"] == "ativa" and subida["etapa"] == "intervalo":
            vista["intervalo"] = self._intervalo(subida, personagem_id, cat)
        return vista

    @staticmethod
    def _consumiveis(nomes: list) -> list[dict]:
        from app.engine.pocao_texto import _bebivel

        contagem: dict[str, int] = {}
        for nome in nomes:
            contagem[str(nome)] = contagem.get(str(nome), 0) + 1
        return [{"nome": nome, "quantidade": n, "usar": _bebivel(nome)} for nome, n in contagem.items()]

    @staticmethod
    def _guardiao(subida: dict, combate: dict, cat, luta: bool) -> dict | None:
        """O guardião da luta (vivo) ou, no intervalo, o do próximo andar (o que espera depois da escada)."""
        if luta:
            g = torre_motor._guardiao_no_mundo(combate.get("mundo") or {})
            return {"nome": g.get("nome"), "andar": int(combate["andar"]), "vida": max(0, int(g.get("vida") or 0)),
                    "vidaMax": int(g.get("vidaMax") or 0), "ca": g.get("ca"), "invocador": bool(g.get("invocador")),
                    "proximo": False}
        andar = int(subida["andar_atual"])
        if subida["estado"] != "ativa" or andar > cat.topo:
            return None
        g = torre_motor.montar_guardiao(andar, cat.versao)
        if subida.get("escala"):
            g = torre_grupo.escalar_guardiao(g, subida["escala"])[0]  # a mesma conta da abertura do andar
        return {"nome": g["nome"], "andar": andar, "vida": int(g["vidaMax"]), "vidaMax": int(g["vidaMax"]),
                "ca": g["ca"], "invocador": bool(g.get("invocador")), "proximo": True}

    @staticmethod
    def _capangas(combate: dict) -> list[dict]:
        return [{"nome": e.get("nome"), "vida": max(0, int(e.get("vida") or 0)), "vidaMax": int(e.get("vidaMax") or 0)}
                for e in (combate.get("mundo") or {}).get("inimigos") or []
                if isinstance(e, dict) and not e.get("torre") and int(e.get("vida") or 0) > 0 and e.get("ativo")]

    def _relato(self, subida: dict, andar: int) -> list[str]:
        """O último relato do andar da luta (a vitória fica à vista no intervalo; o andar novo começa limpo)."""
        relatos = [a for a in self.store.torre_acoes(subida["id"])
                   if a["tipo"] == RELATO and (a.get("detalhe") or {}).get("andar") == andar]
        return list((relatos[-1].get("detalhe") or {}).get("linhas") or []) if relatos else []

    def _intervalo(self, subida: dict, personagem_id: str, cat) -> dict:
        """As escolhas reais do motor no intervalo, cada uma dizendo o que guarda e o que perde."""
        combate = subida.get("combate") or {}
        p = next(p for p in subida["participantes"] if p["personagem_id"] == personagem_id)
        abertos = sorted(int(m["marco"]) for m in torre_marcos.abertos(self.store, subida["id"], personagem_id))
        runas = {m.andar: m.runas for m in cat.marcos}
        vencida = torre_saida.escada_vencida(subida)
        venceu = combate.get("estado") == VITORIA
        perde = torre_saida.a_perder(abertos)
        info = {
            "abertos": [{"andar": a, "runas": runas.get(a, 0)} for a in abertos],
            "runasEmRisco": sum(runas.get(a, 0) for a in abertos),
            "seguir": {"pode": not vencida, "andar": int(subida["andar_atual"]),
                       "emRisco": [{"andar": a, "runas": runas.get(a, 0)} for a in perde]},
            "recuar": {"pode": True, "guarda": [{"andar": a, "runas": runas.get(a, 0)} for a in abertos],
                       "recorde": int(subida["andar_maximo"])},
        }
        pv, pe = torre_motor.valores_do_descanso(p["pv"], p["pv_max"], p["pe"], p["pe_max"])
        ganho = {"pv": pv - p["pv"], "pe": pe - p["pe"]}
        if subida["modalidade"] == "solo":
            pode = venceu and not combate.get("descanso") and not vencida
            info["descansar"] = {"pode": pode, "ganho": ganho, "feito": bool(combate.get("descanso"))}
        else:
            v = torre_grupo_descanso.votacao(subida)
            fichas = {h["id"]: h for h in torre_ranking._herois(self.store, set(v["eleitores"])).values()}
            meu = v["votos"].get(personagem_id)
            fechou = (combate.get("votacao") or {}).get("resultado")
            info["votacao"] = {
                "pode": venceu and not vencida and meu is None and not fechou, "ganho": ganho, "meuVoto": meu,
                "aberta": v["aberta"], "faltam": [fichas.get(pid, {}).get("nome", pid) for pid in v["faltam"]],
                "votos": {"descansar": sum(1 for x in v["votos"].values() if x == "descansar"),
                          "seguir": sum(1 for x in v["votos"].values() if x == "seguir")},
                "resultado": (fechou or {}).get("resultado"), "regra": torre_grupo_descanso.REGRA}
            info["seguir"]["pode"] = info["seguir"]["pode"] and not v["aberta"]
        return info

    # ------------------------------------------------------------------ solo
    def subir(self, user, personagem_id: str) -> dict:
        ficha = self._ficha(user, personagem_id)
        self._porteiro(user, ficha)
        temporada = self._temporada()
        if self.store.torre_subida_ativa_do_heroi(ficha.id):
            raise TorreServicoErro(409, "torre_ocupado", f"{ficha.name} já está numa subida da Torre.")
        now = self.now()
        try:
            subida = torre_motor.abrir_subida_solo(self.store, user.id, ficha.id, temporada=temporada, now=now)
            # O 1º andar abre junto: o equipamento trava na entrada (PR 04, item 6), não no primeiro golpe.
            subida = torre_motor.abrir_andar(self.store, subida["id"], now=now)
        except TorreErro as erro:
            raise _recusa(erro) from erro
        return self.estado(user, ficha.id) | {"subida": self.vista(subida, ficha.id)}

    def agir(self, user, subida_id: str, personagem_id: str, texto: str) -> dict:
        texto = " ".join(str(texto or "").split())
        if not texto:
            raise TorreServicoErro(400, "acao_vazia", "Escreva o que o herói faz.")
        if len(texto) > TEXTO_MAX:
            raise TorreServicoErro(400, "acao_longa", f"A ação na Torre pode ter até {TEXTO_MAX} caracteres.")
        with self._trava(subida_id):
            subida = self._minha_subida(user, subida_id, personagem_id)
            if subida["modalidade"] == "grupo":
                return self._pedir_rodada(user, subida, personagem_id, texto)
            now = self.now()
            try:
                r = torre_motor.agir(self.store, subida_id, personagem_id, texto, now=now)
            except TorreErro as erro:
                raise _recusa(erro) from erro
            linhas = limpar_linhas(r["linhas"])
            self._relatar(subida_id, linhas, andar=int((r["subida"].get("combate") or {}).get("andar") or 0))
            fim = r.get("conclusao")
            if r["estado"] == DERROTA:
                # PR 06: a queda vem na hora (1 PV, metade dos marcos abertos, recorde). Nada de "queda pendente"
                # esperando um clique: quem caiu já caiu.
                fim = torre_saida.cair(self.store, subida_id, now=now)
            return self._depois(user, personagem_id, subida_id, linhas, r["estado"], r.get("marcos"), fim)

    def _depois(self, user, personagem_id: str, subida_id: str, linhas, estado: str, marcos, fim) -> dict:
        subida = self.store.torre_subida(subida_id)
        saida = {"estado": estado, "linhas": linhas, "marcos": [m.get("marco") for m in marcos or []],
                 "subida": self.vista(subida, personagem_id) if subida["estado"] == "ativa" else None}
        if fim is not None:
            r = (fim["herois"][personagem_id] if "herois" in fim else fim)
            saida["fim"] = self._resultado_publico(r)
        return saida

    def seguir(self, user, subida_id: str, personagem_id: str) -> dict:
        with self._trava(subida_id):
            subida = self._minha_subida(user, subida_id, personagem_id)
            try:
                if subida["modalidade"] == "solo":
                    subida = torre_motor.abrir_andar(self.store, subida_id, now=self.now())
                else:
                    subida = torre_grupo.abrir_andar(self.store, subida_id, now=self.now())
            except TorreErro as erro:
                raise _recusa(erro) from erro
            return {"subida": self.vista(subida, personagem_id)}

    def descansar(self, user, subida_id: str, personagem_id: str) -> dict:
        with self._trava(subida_id):
            subida = self._minha_subida(user, subida_id, personagem_id)
            if subida["modalidade"] == "grupo":
                raise TorreServicoErro(409, "torre", "Na mesa, o descanso é votado: use o voto.")
            try:
                subida = torre_motor.descansar(self.store, subida_id, personagem_id, now=self.now())
            except TorreErro as erro:
                raise _recusa(erro) from erro
            return {"subida": self.vista(subida, personagem_id)}

    def votar(self, user, subida_id: str, personagem_id: str, descansar) -> dict:
        if not isinstance(descansar, bool):
            raise TorreServicoErro(400, "voto", "O voto é descansar (true) ou seguir (false).")
        with self._trava(subida_id):
            subida = self._minha_subida(user, subida_id, personagem_id)
            if subida["modalidade"] != "grupo":
                raise TorreServicoErro(409, "torre", "Sozinho, o herói descansa sem votação.")
            try:
                r = torre_grupo_descanso.votar(self.store, subida_id, personagem_id, descansar, now=self.now())
            except TorreErro as erro:
                raise _recusa(erro) from erro
            return {"subida": self.vista(r["subida"], personagem_id)}

    def recuar(self, user, subida_id: str, personagem_id: str) -> dict:
        with self._trava(subida_id):
            subida = self._minha_subida(user, subida_id, personagem_id)
            try:
                if subida["modalidade"] == "solo":
                    r = torre_saida.recuar(self.store, subida_id, personagem_id, now=self.now())
                else:
                    r = torre_grupo_saida.recuar(self.store, subida_id, personagem_id, now=self.now())
            except TorreErro as erro:
                raise _recusa(erro) from erro
            return {"fim": self._resultado_publico(r)}

    # ------------------------------------------------------------------ grupo
    def subir_mesa(self, user, mesa_id: str) -> dict:
        """O anfitrião da mesa da Torre começa a subida: todos os sentados entram juntos e o 1º andar abre."""
        with self.store._lock:
            grupo = self.store._db.execute("SELECT id, host_user_id, script_id, state FROM grupos WHERE id = ?",
                                           (str(mesa_id or ""),)).fetchone()
            membros = [] if grupo is None else self.store._db.execute(
                "SELECT user_id, character_id FROM grupo_membros WHERE grupo_id = ? AND state = 'aceito'",
                (grupo["id"],)).fetchall()
        if grupo is None or not torre_mesa.e_torre(grupo["script_id"]):
            raise TorreServicoErro(404, "mesa", "Mesa da Torre não encontrada.")
        if grupo["host_user_id"] != user.id:
            raise TorreServicoErro(403, "anfitriao", "Só quem abriu a mesa começa a subida.")
        temporada = self._temporada()
        for m in membros:
            ficha = self.store.get_character(m["user_id"], str(m["character_id"] or ""))
            if ficha is not None:
                motivo = torre_mesa.porteiro(ficha)
                if motivo:
                    raise TorreServicoErro(409, "torre_nivel", motivo)
        now = self.now()
        try:
            subida = torre_grupo.abrir_subida_grupo(self.store, grupo["id"], temporada=temporada, now=now)
            subida = torre_grupo.abrir_andar(self.store, subida["id"], now=now)
        except TorreErro as erro:
            raise _recusa(erro) from erro
        meu = next(p["personagem_id"] for p in subida["participantes"] if p["user_id"] == user.id)
        return self.estado(user, meu) | {"subida": self.vista(subida, meu)}

    def subida_da_mesa(self, mesa_id: str) -> str | None:
        ativa = self.store.torre_subida_ativa_da_mesa(mesa_id)
        return ativa["id"] if ativa else None

    def _pedidos(self, subida: dict) -> dict[str, str]:
        """As ações já mandadas para a rodada em curso (da trilha, com chave por andar + rodada + herói)."""
        combate = subida.get("combate") or {}
        if subida["etapa"] != "combate" or combate.get("estado") != EM_CURSO:
            return {}
        andar, rodada = int(combate["andar"]), int(combate.get("rodadas") or 0) + 1
        pedidos = {}
        for a in self.store.torre_acoes(subida["id"]):
            d = a.get("detalhe") or {}
            if a["tipo"] == PEDIDO and d.get("andar") == andar and d.get("rodada") == rodada:
                pedidos[a["personagem_id"]] = d.get("texto", "")
        return pedidos

    def _pedir_rodada(self, user, subida: dict, personagem_id: str, texto: str) -> dict:
        combate = subida.get("combate") or {}
        if subida["etapa"] != "combate" or combate.get("estado") != EM_CURSO:
            raise TorreServicoErro(409, "torre", "Não há luta em curso neste andar.")
        if personagem_id in torre_grupo.quedas_pendentes(subida):
            raise TorreServicoErro(409, "torre", "Quem caiu não age mais nesta luta.")
        andar, rodada = int(combate["andar"]), int(combate.get("rodadas") or 0) + 1
        try:
            torre_grupo._conferir_pedidos(combate, subida, {personagem_id: texto})
        except TorreErro as erro:
            raise _recusa(erro) from erro
        # A ação dada não muda dentro da rodada (como o voto): repetir não grava de novo.
        self.store.torre_registrar_acao(subida["id"], tipo=PEDIDO, personagem_id=personagem_id, now=self.now(),
                                        chave=f"pedido:{andar}:{rodada}:{personagem_id}",
                                        detalhe={"andar": andar, "rodada": rodada, "texto": texto})
        return self._talvez_rodar(personagem_id, subida["id"])

    def _talvez_rodar(self, personagem_id: str, subida_id: str) -> dict:
        """Com a ação de todos os que lutam, a rodada roda; no fechamento, as quedas pendentes são aplicadas."""
        for _ in range(_TENTATIVAS):
            subida = self.store.torre_subida(subida_id)
            combate = subida.get("combate") or {}
            pedidos = self._pedidos(subida)
            caidos = set(torre_grupo.quedas_pendentes(subida))
            lutando = [pid for pid in (combate.get("mundo") or {}).get("grupo", {}).get("ordem", [])
                       if pid not in caidos and pid in {p["personagem_id"] for p in torre_grupo.de_pe(subida)}]
            if not lutando or any(pid not in pedidos for pid in lutando):
                return {"estado": "aguardando", "linhas": [], "marcos": [],
                        "subida": self.vista(subida, personagem_id)}
            now = self.now()
            try:
                r = torre_grupo.rodada(self.store, subida_id, {pid: pedidos[pid] for pid in lutando}, now=now)
            except RevisaoDesatualizada:
                continue
            except TorreErro as erro:
                raise _recusa(erro) from erro
            linhas = limpar_linhas(r["linhas"])
            self._relatar(subida_id, linhas, andar=int(combate["andar"]),
                          chave=f"relato:{combate['andar']}:{int(combate.get('rodadas') or 0) + 1}")
            fim = r.get("conclusao")
            if r["caidos"] or r["estado"] == DERROTA:
                fim = torre_grupo_saida.aplicar_quedas(self.store, subida_id, now=now)  # gancho do PR 08
            atual = self.store.torre_subida(subida_id)
            meu = next(p for p in atual["participantes"] if p["personagem_id"] == personagem_id)
            saida = {"estado": r["estado"], "linhas": linhas, "marcos": [m.get("marco") for m in r.get("marcos") or []],
                     "subida": self.vista(atual, personagem_id) if atual["estado"] == "ativa" and meu["estado"] == "ativo"
                     else None}
            if meu["estado"] != "ativo" or (fim is not None and atual["estado"] != "ativa"):
                saida["fim"] = self._resultado_publico(torre_grupo_saida.resultado(self.store, atual, personagem_id))
            return saida
        raise TorreServicoErro(409, "torre", "A mesa mudou enquanto a rodada fechava: tente de novo.")

    # ------------------------------------------------------------------ painel público
    def painel(self, user, quadro: str, periodo: str = "temporada", limite: int = torre_ranking.TOPO,
               personagem_id: str | None = None) -> dict:
        if quadro not in (torre_ranking.SOLO, torre_ranking.GRUPO):
            raise TorreServicoErro(404, "quadro", "Quadro desconhecido (são solo e grupo).")
        if periodo not in ("temporada", torre_ranking.HISTORICO):
            raise TorreServicoErro(400, "periodo", "Período desconhecido (são temporada e historico).")
        meus = {c.id for c in self.store.list_characters(user.id)}
        dono = personagem_id if quadro == torre_ranking.SOLO and personagem_id in meus else None
        try:
            limite = int(limite)
        except (TypeError, ValueError):
            limite = torre_ranking.TOPO
        if periodo == torre_ranking.HISTORICO:
            q = torre_ranking.quadro_historico(self.store, quadro, limite=limite, dono_id=dono)
        else:
            q = torre_ranking.quadro(self.store, quadro, liga=self.liga, limite=limite, dono_id=dono)
        for linha in q["linhas"] + ([q["eu"]] if q.get("eu") else []):
            herois = linha.get("elenco") or ([linha["heroi"]] if linha.get("heroi") else [])
            linha["minha"] = any(h.get("id") in meus for h in herois)
        temporada = self.liga.temporada() if self.liga is not None else None
        return {**q, "quadro": quadro, "periodo": periodo,
                "temporadaNome": temporada.get("nome") if temporada and periodo != torre_ranking.HISTORICO else None}
