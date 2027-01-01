"""Mesa em grupo (app/grupo.py), parte do GrupoService: salas públicas (cartão 351) e o "Pedir pra entrar" (cartão 349).

Tudo mora no ``dados_json`` da mesa, sem tabela nova:
- ``publica``: o anfitrião deixou a sala na lista de Aventuras, Salas (padrão: privada, sem o campo);
- ``pedidos``: ``{user_id: quando}`` de quem pediu para entrar, vale ``PEDIDO_SEGUNDOS``;
- ``respostas``: ``{user_id: {"r": "recusado" | "erro", "em", "msg"}}``, o que quem pediu lê na própria tela.

A sala privada nunca aparece: nem na lista, nem como "em sala" na lista de amigos. ``iniciar`` reescreve o
``dados_json``: a sala que começa sai da lista e os pedidos em aberto caem como "a missão já começou".
"""

from __future__ import annotations

import json
from functools import lru_cache

from app.grupo_comum import PAUSA_CONVITE_SEGUNDOS, GrupoErro
from app.grupo_historias import historia_por_id
from app.grupo_links import SENTADOS

PEDIDO_SEGUNDOS = 120  # prazo curto: o pedido some sozinho
SALAS_NA_LISTA = 60
SALA_SUMIU = "Essa sala não está mais aberta."


@lru_cache(maxsize=1)
def _ranks() -> dict[str, str]:
    """O rank de cada roteiro que abre mesa, o mesmo do cartão em Aventuras (o ato de uma saga fica no rank da saga)."""
    from app.aventuras import itens

    saida: dict[str, str] = {}
    for item in itens():
        saida.setdefault(item["id"], item["rank"])
        for ato in item.get("atos") or []:
            saida.setdefault(ato["id"], item["rank"])
    return saida


class SalasDaMesa:
    """Parte do GrupoService (mixin): a sala pública, a lista de salas e os pedidos de entrada."""

    # ------------------------------------------------------------------ pública ou privada
    def publica(self, user, grupo_id: str, ligada: bool) -> dict:
        self._anfitriao_em_lobby(user, grupo_id, "abrir a sala para todos")

        def mudar(dados: dict) -> None:
            if ligada:
                dados["publica"] = True
            else:  # privada de novo: some da lista e os pedidos em aberto caem
                for campo in ("publica", "pedidos"):
                    dados.pop(campo, None)
        self._mexer_dados(grupo_id, mudar)
        return self.ver(user, grupo_id)

    def _mexer_dados(self, grupo_id: str, mudar) -> None:
        """Lê o dados_json fresco, aplica ``mudar`` e grava, na mesma transação."""
        with self.store._lock, self.db:
            row = self.db.execute("SELECT dados_json FROM grupos WHERE id = ?", (grupo_id,)).fetchone()
            dados = json.loads(row["dados_json"] or "{}")
            mudar(dados)
            self.db.execute("UPDATE grupos SET dados_json = ?, updated_at = ? WHERE id = ?",
                            (json.dumps(dados, ensure_ascii=False), self.now(), grupo_id))

    def _aberta_para(self, user_id: str, grupo, membros) -> bool:
        """A sala pública em lobby que esta conta pode ver: não foi removida nem saiu dela e não tem bloqueio com ninguém sentado."""
        dados = self._dados(grupo)
        if grupo["state"] != "lobby" or not dados.get("publica"):
            return False
        estado = {m["user_id"]: m["state"] for m in membros}
        if user_id in (dados.get("removidos") or []) or estado.get(user_id) in {"saiu", "recusado"} or (
                estado.get(user_id) not in SENTADOS and user_id in (dados.get("saidos") or [])):
            return False
        sentados = {m["user_id"] for m in membros if m["state"] in SENTADOS} - {user_id}
        return not any(self._bloqueia(user_id, outro) for outro in sentados)

    def _vagas(self, grupo, membros) -> tuple[int, int]:
        return sum(1 for m in membros if m["state"] in SENTADOS), self._lugares(historia_por_id(grupo["script_id"]))

    # ------------------------------------------------------------------ a lista de Aventuras, Salas
    def _candidatas_publicas(self):
        # 403: uma página inteira pode estar lotada. O limite é de salas visíveis.
        cursor = None
        while True:
            sql = """SELECT * FROM grupos WHERE state = 'lobby' AND dados_json LIKE '%"publica"%' """
            args = []
            if cursor:
                sql += "AND (updated_at < ? OR (updated_at = ? AND id < ?)) "
                args.extend([cursor["updated_at"], cursor["updated_at"], cursor["id"]])
            pagina = self._rows(sql + "ORDER BY updated_at DESC, id DESC LIMIT ?", (*args, SALAS_NA_LISTA))
            yield from pagina
            if len(pagina) < SALAS_NA_LISTA:
                return
            cursor = pagina[-1]

    def salas_publicas(self, user) -> dict:
        self._fechar_paradas()
        saida = []
        for g in self._candidatas_publicas():
            membros = self._membros(g["id"])
            na_mesa, lugares = self._vagas(g, membros)
            campanha = historia_por_id(g["script_id"])
            if campanha is None or na_mesa >= lugares or not self._aberta_para(user.id, g, membros):
                continue  # cheia some da lista, como a que já começou
            saida.append({"id": g["id"], "historiaId": g["script_id"], "titulo": campanha.title,
                          "rank": _ranks().get(g["script_id"], "E"), "anfitriaoNome": self._nome_na_mesa(g["id"], g["host_user_id"]),
                          "naMesa": na_mesa, "lugares": lugares,
                          "minha": any(m["user_id"] == user.id and m["state"] in SENTADOS for m in membros)})
            if len(saida) >= SALAS_NA_LISTA:
                break
        return {"salas": saida}

    def entrar_publica(self, user, grupo_id: str) -> dict:
        """Tocar numa sala da lista: entra direto, sem link nem pedido."""
        self._fechar_paradas()
        grupo = self._grupo(grupo_id)
        membros = self._membros(grupo_id)
        if any(m["user_id"] == user.id and m["state"] in SENTADOS for m in membros) and grupo["state"] in {"lobby", "ativo"}:
            return self.ver(user, grupo_id)  # já está nela
        if not self._aberta_para(user.id, grupo, membros):
            raise GrupoErro(404, "sala", SALA_SUMIU)
        return self._entrar_sentando(user, grupo, "entrou pela lista de salas.")

    # ------------------------------------------------------------------ amigo em sala (lista de amigos)
    def salas_dos_amigos(self, user_id: str, ids) -> dict[str, dict]:
        """{amigo: {id, titulo, cheia}} de quem está sentado numa sala PÚBLICA em lobby. Sala privada nunca aparece."""
        ids = list(ids)
        if not ids:
            return {}
        rows = self._rows(
            f"""SELECT m.user_id AS amigo, g.* FROM grupo_membros m JOIN grupos g ON g.id = m.grupo_id
                WHERE g.state = 'lobby' AND m.user_id IN ({','.join('?' * len(ids))})
                  AND (m.state = 'aceito' OR (m.state = 'convidado' AND g.host_user_id = m.user_id))""", ids)
        saida = {}
        for g in rows:
            if not self._dados(g).get("publica"):
                continue
            membros = self._membros(g["id"])
            campanha = historia_por_id(g["script_id"])
            if campanha is None or not self._aberta_para(user_id, g, membros):
                continue
            na_mesa, lugares = self._vagas(g, membros)
            saida[g["amigo"]] = {"id": g["id"], "titulo": campanha.title, "cheia": na_mesa >= lugares,
                                 "voce": any(m["user_id"] == user_id and m["state"] in SENTADOS for m in membros)}
        return saida

    # ------------------------------------------------------------------ pedidos
    def _pedidos_vivos(self, dados: dict) -> dict[str, int]:
        return {uid: int(em) for uid, em in (dados.get("pedidos") or {}).items() if self.now() - int(em) < PEDIDO_SEGUNDOS}

    def pedir(self, user, grupo_id: str) -> dict:
        self._fechar_paradas()
        grupo = self._grupo(grupo_id)
        membros = self._membros(grupo_id)
        sentados = [m["user_id"] for m in membros if m["state"] in SENTADOS]
        if user.id in sentados:
            raise GrupoErro(409, "ja_na_mesa", "Você já está nessa sala.")
        amigo = self.amigos is not None and any(self.amigos.sao_amigos(user.id, s) for s in sentados)
        if not amigo or not self._aberta_para(user.id, grupo, membros):
            raise GrupoErro(404, "sala", SALA_SUMIU)  # a sala privada responde igual à que não existe
        na_mesa, lugares = self._vagas(grupo, membros)
        if na_mesa >= lugares:
            raise GrupoErro(409, "lotada", "Essa sala já está cheia.")
        resposta = (self._dados(grupo).get("respostas") or {}).get(user.id) or {}
        espera = PAUSA_CONVITE_SEGUNDOS - (self.now() - int(resposta.get("em") or 0))
        if resposta.get("r") == "recusado" and espera > 0:
            raise GrupoErro(429, "pausa", f"O anfitrião recusou agora há pouco. Dá para pedir de novo em {max(1, -(-espera // 60))} min.")
        self._exigir_mesa_unica(user.id, grupo_id)  # avisa já ao pedir, não só ao aceitar

        def mudar(dados: dict) -> None:
            dados["pedidos"] = {**self._pedidos_vivos(dados), user.id: self.now()}
            (dados.get("respostas") or {}).pop(user.id, None)
        self._mexer_dados(grupo_id, mudar)
        return {"ok": True, "estado": "pendente", "segundos": PEDIDO_SEGUNDOS}

    def pedido(self, user, grupo_id: str) -> dict:
        """Como está o pedido desta conta: pendente, aceito, recusado, expirado, comecou ou fechou (a tela de quem pediu)."""
        grupo = self._grupo(grupo_id)
        if any(m["user_id"] == user.id and m["state"] in SENTADOS for m in self._membros(grupo_id)):
            return {"estado": "aceito", "id": grupo_id}
        if grupo["state"] == "ativo" or grupo["state"] == "encerrado":
            return {"estado": "comecou", "mensagem": f"A {self._que(grupo)} já começou."}
        if grupo["state"] != "lobby":
            return {"estado": "fechou", "mensagem": "A sala fechou."}
        dados = self._dados(grupo)
        if user.id in self._pedidos_vivos(dados):
            return {"estado": "pendente"}
        resposta = (dados.get("respostas") or {}).get(user.id) or {}
        if resposta.get("r") == "recusado":
            return {"estado": "recusado", "mensagem": "O anfitrião não aceitou o pedido desta vez."}
        if resposta.get("r") == "erro":
            return {"estado": "recusado", "mensagem": str(resposta.get("msg") or "Não deu para entrar na sala.")}
        return {"estado": "expirado", "mensagem": "O pedido venceu sem resposta."}

    def _pedidos_do_saguao(self, user, grupo) -> list[dict]:
        """Os pedidos em aberto, só para o anfitrião da sala em lobby."""
        if grupo["state"] != "lobby" or grupo["host_user_id"] != user.id:
            return []
        saida = []
        for uid, em in sorted(self._pedidos_vivos(self._dados(grupo)).items(), key=lambda par: par[1]):
            conta = self._usuario(uid)
            if conta is None:
                continue
            heroi = self.amigos.heroi_principal(uid) if self.amigos is not None else None
            saida.append({"usuario": conta.username, "heroi": heroi["nome"] if heroi else "",
                          "segundos": PEDIDO_SEGUNDOS - (self.now() - em)})
        return saida

    def responder_pedido(self, user, grupo_id: str, nome: str, aceitar: bool) -> dict:
        grupo = self._anfitriao_em_lobby(user, grupo_id, "responder um pedido")
        alvo = self.store.user_by_username(" ".join(str(nome or "").split()))
        if alvo is None or alvo.id not in self._pedidos_vivos(self._dados(grupo)):
            raise GrupoErro(410, "pedido", "Esse pedido já venceu.")
        agora = self.now()

        def fechar_pedido(resposta: dict | None):
            def mudar(dados: dict) -> None:
                (dados.get("pedidos") or {}).pop(alvo.id, None)
                if resposta is not None:
                    dados["respostas"] = {**(dados.get("respostas") or {}), alvo.id: {**resposta, "em": agora}}
            self._mexer_dados(grupo_id, mudar)

        if not aceitar:
            fechar_pedido({"r": "recusado"})
            return self.ver(user, grupo_id)
        try:
            self._entrar_sentando(alvo, grupo, "entrou a pedido.")
        except GrupoErro as exc:  # sala cheia ou quem pediu já sentou em outra mesa: os dois ficam sabendo
            fechar_pedido({"r": "erro", "msg": exc.mensagem})
            if exc.codigo == "rank_insuficiente":
                raise GrupoErro(409, exc.codigo, "O jogador ainda não tem o rank necessário para esta sala.") from None
            raise GrupoErro(409, exc.codigo, "Não deu para sentar esse jogador: a sala encheu ou ele entrou em outra mesa.") from None
        fechar_pedido(None)
        return self.ver(user, grupo_id)
