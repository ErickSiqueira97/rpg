"""Torre Infinita: o serviço da subida SOLO (o que ``app/rotas_torre.py`` chama) sobre o motor dos PRs 01–10.

Portado do "PR 11" (branch ``caju/torre-pr11-interface``, nunca publicada), só a parte solo: o grupo da Torre é a
frente seguinte. O serviço não tem regra de jogo nova: confere quem pede (a conta dona do herói, o herói na subida),
chama o motor e monta a vista da tela.

- Porteiro: o mesmo cadeado das Aventuras (``guilda.acesso``: sem rank, antes da Prova da Guilda, trancado; conta
  ADM passa) e o nível mínimo do lote piloto ("Entrada: nível 3+", 21/12).
- Abrir (``torre_motor.abrir_subida_solo``) já abre o 1º andar: o equipamento trava na entrada (PR 04, item 6).
- Agir (``torre_motor.agir``) e, depois, a cena do narrador das missões (``torre_narracao``, cartão 392); a derrota aplica a queda na hora (``torre_saida.cair``: 1 PV, metade dos marcos).
- Seguir (``abrir_andar``), descansar (``torre_motor.descansar``, régua do PR 04/#415), recuar (``torre_saida.recuar``).
- Cartão 299: a subida nova liga as provas dos andares 1–3 (``torre_provas``); abrir o andar grava a cena de chegada
  como narração do andar (o narrador continua dela), e a vista leva a prova e os prêmios por andar.
- Temporada: a subida grava o id da liga (``torre_ranking.temporada_corrente``); antes da 1ª temporada, não abre.
"""

from __future__ import annotations

import asyncio
import copy
import logging
import threading
import time

from app.engine import npcs
from app.engine.math import XP_BY_LEVEL
from app import guilda, torre_catalogo, torre_marcos, torre_motor, torre_narracao, torre_provas, torre_ranking, torre_saida
from app.torre_motor import DERROTA, EM_CURSO, VITORIA
from app.torre_store import ParticipacaoAtiva, TorreErro

# A luta da Torre nunca é persistida (R13): nada é pago, e a linha "🕳️ O Poço chama: … (+108 XP)" seria promessa falsa.
_RUIDO = ("O Poço chama",)
TEXTO_MAX = 600  # a ação na Torre é curta (a luta de um andar)
RELATO = "relato"  # as linhas do motor (o registro)
NARRACAO = "narracao"  # a cena do narrador (cartão 392)
# Lote piloto aprovado (21/12/2026): "Entrada: nível 3+". O motor não tem porteiro; a entrada é daqui.
NIVEL_MINIMO = 3
log = logging.getLogger("uvicorn.error")  # o mesmo do log do turno solo (app/narrator.py)


class TorreServicoErro(Exception):
    def __init__(self, status: int, codigo: str, mensagem: str):
        super().__init__(mensagem)
        self.status, self.codigo, self.mensagem = status, codigo, mensagem


def _recusa(erro: Exception) -> TorreServicoErro:
    if isinstance(erro, ParticipacaoAtiva):
        return TorreServicoErro(409, "torre_ocupado", "Este herói já está numa subida da Torre.")
    return TorreServicoErro(409, "torre", str(erro) or "A Torre recusou o pedido.")


def limpar_linhas(linhas) -> list[str]:
    return [str(linha) for linha in linhas or [] if not any(r in str(linha) for r in _RUIDO)]


def _nivel(ficha) -> int:
    return int((ficha.sheet or {}).get("nivel") or 1)


def porteiro(ficha, *, adm: bool) -> dict | None:
    """Por que o herói não entra na Torre (``{"motivo", "cadeado"}``), ou ``None``. ``cadeado``: é a trava da Guilda
    (a mesma das Aventuras), não a do nível."""
    acesso = guilda.acesso(ficha.sheet, None, adm=adm, alvo="Torre")
    if not acesso["liberada"]:
        return {"motivo": acesso["motivo"], "cadeado": True}
    if not adm and _nivel(ficha) < NIVEL_MINIMO:
        return {"motivo": f"A Torre recebe heróis a partir do nível {NIVEL_MINIMO} ({ficha.name} está no "
                          f"{_nivel(ficha)}).", "cadeado": False}
    return None


class TorreService:
    def __init__(self, store, liga, settings, now, narrator=None):
        self.store, self.liga, self.settings, self.now = store, liga, settings, now
        self.narrator = narrator  # o mesmo das missões (cartão 392); sem ele, a narração sai pela reserva do motor
        self._travas: dict[str, threading.Lock] = {}
        self._travas_lock = threading.Lock()
        # shortcut: a cena em escrita vive neste processo (o servidor roda 1 worker, app/main.py); com vários
        # workers, a entrega da cena precisa ler da trilha (torre_acoes) em vez desta tarefa.
        self._narrando: dict[str, tuple[int, asyncio.Task]] = {}  # subida → (andar, a cena em escrita)

    # ------------------------------------------------------------------ apoio
    def _trava(self, subida_id: str) -> threading.Lock:
        with self._travas_lock:
            return self._travas.setdefault(subida_id, threading.Lock())

    def _adm(self, user) -> bool:
        from app.admin import eh_admin

        return eh_admin(self.settings, user.username)

    def _ficha(self, user, personagem_id: str):
        ficha = self.store.get_character(user.id, str(personagem_id or ""))
        if ficha is None:
            raise TorreServicoErro(404, "personagem", "Escolha um dos seus heróis.")
        return ficha

    def _minha_subida(self, user, subida_id: str, personagem_id: str) -> dict:
        """A subida solo ativa em que ESTE herói (da conta) está de pé; senão 404/409."""
        self._ficha(user, personagem_id)
        subida = self.store.torre_subida(str(subida_id or ""))
        p = next((p for p in (subida or {}).get("participantes") or [] if p["personagem_id"] == personagem_id), None)
        if subida is None or p is None or p["user_id"] != user.id or subida["modalidade"] != "solo":
            raise TorreServicoErro(404, "subida", "Subida não encontrada para este herói.")
        if subida["estado"] != "ativa":
            raise TorreServicoErro(409, "torre_encerrada", "Esta subida já acabou.")
        if p["estado"] != "ativo":
            raise TorreServicoErro(409, "torre_saiu", "Este herói já saiu desta subida.")
        return subida

    def _relatar(self, subida_id: str, linhas: list[str], *, andar: int) -> None:
        """O relato fica na trilha (a retomada lê). Subida já encerrada não aceita: a resposta da ação leva o relato."""
        if linhas:
            self._registrar(subida_id, RELATO, {"andar": andar, "linhas": linhas})

    def _chegada(self, subida: dict) -> None:
        """Cartão 299: a cena de chegada do andar com prova (a porta, a escada, o andar novo) fica como a narração do
        andar: a tela mostra e o narrador continua dela. Reabrir o mesmo andar não grava de novo."""
        combate = subida.get("combate") or {}
        andar = int(combate.get("andar") or 0)
        texto = torre_provas.chegada(andar) if combate.get("prova") else ""
        if texto and not self._narracao(subida, andar):
            self._registrar(subida["id"], NARRACAO, {"andar": andar, "texto": texto})

    def _registrar(self, subida_id: str, tipo: str, detalhe: dict) -> None:
        try:
            self.store.torre_registrar_acao(subida_id, tipo=tipo, now=self.now(), detalhe=detalhe)
        except TorreErro:
            pass

    # ------------------------------------------------------------------ leitura: o estado da Torre para a conta
    def estado(self, user, personagem_id: str | None = None) -> dict:
        adm = self._adm(user)
        herois = []
        for f in self.store.list_characters(user.id):
            ativa = self.store.torre_subida_ativa_do_heroi(f.id)
            solo = ativa if ativa and ativa["modalidade"] == "solo" else None
            trava = porteiro(f, adm=adm)
            nivel = _nivel(f)
            herois.append({"id": f.id, "nome": f.name, "nivel": nivel,
                           # O XP da ficha, como a missão mostra no HUD (a Torre não dá XP: R13).
                           "xp": int((f.sheet or {}).get("xp") or 0),
                           "xpProximoNivel": XP_BY_LEVEL[nivel] if nivel < 20 else None,
                           "subidaId": solo["id"] if solo else None,
                           "andar": int(solo["andar_atual"]) if solo else None,
                           "emGrupo": bool(ativa and not solo),
                           "motivo": trava["motivo"] if trava else None,
                           "cadeado": bool(trava and trava["cadeado"])})
        escolhido = next((h for h in herois if h["id"] == personagem_id), None)
        if escolhido is None:
            escolhido = next((h for h in herois if h["subidaId"]), None) or (herois[0] if herois else None)
        temporada = self.liga.temporada() if self.liga is not None else None
        saida = {"temporada": {"id": temporada["id"], "nome": temporada.get("nome")} if temporada else None,
                 "catalogo": torre_catalogo.resumo(), "nivelMinimo": NIVEL_MINIMO, "herois": herois,
                 # Cartão 412: a regra da metade na queda, para a tela dizer o que acontece com um marco só.
                 "queda": {"arredondamento": torre_saida.QUEDA_ARREDONDAMENTO, "perde": torre_saida.QUEDA_PERDE},
                 "personagemId": escolhido["id"] if escolhido else None, "subida": None, "ultima": None}
        if escolhido is None:
            return saida
        pid = escolhido["id"]
        if escolhido["subidaId"]:
            saida["subida"] = self.vista(self.store.torre_subida(escolhido["subidaId"]), pid)
        saida["ultima"] = self._ultima(pid)
        # Cartão 412: o que a escada ainda paga a este herói nesta temporada (o pago e o perdido não voltam).
        saida["marcosTemporada"] = self.marcos_da_temporada(pid, torre_ranking.temporada_corrente(self.liga))
        return saida

    def _ultima(self, personagem_id: str) -> dict | None:
        """A última saída solo do herói (o retrato do PR 06), para a tela dizer como acabou."""
        ultima = self.store.torre_ultima_saida(personagem_id)
        subida = self.store.torre_subida(ultima["subida_id"]) if ultima else None
        if subida is None or subida["modalidade"] != "solo" or subida["estado"] == "ativa":
            return None
        return self._resultado_publico(torre_saida.resultado(self.store, subida))

    def _resultado_publico(self, r: dict) -> dict:
        recorde = r.get("recorde") or None
        subida = r["subida"]
        return {"motivo": r["motivo"], "estado": r["heroi"]["estado"], "pv": r["heroi"]["pv"],
                "pvMax": r["heroi"]["pv_max"], "pe": r["heroi"]["pe"], "peMax": r["heroi"]["pe_max"],
                "andarSaida": r["heroi"]["andar_saida"], "marcos": r["marcos"], "runas": r["runas"],
                "recorde": {"andar": recorde["andar"], "turnos": recorde["turnos"]} if recorde else None,
                "andarMaximo": int(subida["andar_maximo"]),
                # Cartão 412: os marcos que a subida cruzou mas que já tinham sido pagos (ou perdidos) antes, nesta
                # temporada. Sem isto, "recuou no 12º" sem Runas parece marco sem pagamento.
                "anteriores": self._marcos_anteriores(subida, r["heroi"]["personagem_id"])}

    def marcos_da_temporada(self, personagem_id: str, temporada: str | None, *, subida: dict | None = None) -> list[dict]:
        """Cartão 412: cada marco da escada e como ele está para o herói na temporada. ``pago`` e ``perdido`` não
        voltam nesta temporada (``torre_marcos``: uma vez por temporada; perdido bloqueia, decisão aberta nº 3);
        ``em_risco`` é o alcançado na subida em curso (paga na saída); ``livre`` ainda paga quando for alcançado."""
        cat = torre_motor._catalogo_da_subida(subida) if subida else torre_catalogo.catalogo()
        registros = {int(m["marco"]): m for m in self.store.torre_marcos(personagem_id, temporada)} if temporada else {}
        estados = {"liquidado": "pago", "perdido": "perdido", "alcancado": "em_risco", "pendente": "em_risco"}
        saida = []
        for m in cat.marcos:
            r = registros.get(m.andar)
            saida.append({"andar": m.andar, "runas": int(r["runas"]) if r else m.runas,
                          "estado": estados.get(r["estado"], "livre") if r else "livre"})
        return saida

    def _marcos_anteriores(self, subida: dict, personagem_id: str) -> list[dict]:
        """Os marcos até o andar mais alto vencido na subida que já estavam pagos ou perdidos por OUTRA subida."""
        vencido = int(subida["andar_maximo"])
        registros = self.store.torre_marcos(personagem_id, subida["temporada"])
        return [{"andar": int(m["marco"]), "runas": int(m["runas"]),
                 "estado": "pago" if m["estado"] == "liquidado" else "perdido"}
                for m in registros if m["subida_id"] != subida["id"] and int(m["marco"]) <= vencido
                and m["estado"] in ("liquidado", "perdido")]

    # ------------------------------------------------------------------ a vista de uma subida
    def vista(self, subida: dict, personagem_id: str) -> dict:
        cat = torre_motor._catalogo_da_subida(subida)
        combate = subida.get("combate") or {}
        p = next(p for p in subida["participantes"] if p["personagem_id"] == personagem_id)
        andar = int(subida["andar_atual"])
        luta = subida["etapa"] == "combate" and combate.get("estado") == EM_CURSO
        vista = {
            "id": subida["id"], "estado": subida["estado"], "etapa": subida["etapa"],
            "andar": andar if subida["estado"] == "ativa" else int(combate.get("andar") or andar),
            "andarMaximo": int(subida["andar_maximo"]), "topo": cat.ultimo, "infinita": cat.infinita is not None,
            "turnos": int(subida["turnos"]),
            "luta": luta,
            "heroi": {"id": personagem_id, "pv": p["pv"], "pvMax": p["pv_max"], "pe": p["pe"], "peMax": p["pe_max"],
                      # Cartão 412: os PV temporários (Vida Falsa) absorvem o golpe antes da vida. Sem eles na tela,
                      # o herói apanhava e o PV ficava parado. Só existem na luta (não atravessam o andar, PR 04).
                      "pvTemp": max(0, int((combate.get("mundo") or {}).get("vidaTemp") or 0)) if luta else 0,
                      "consumiveis": self._consumiveis(p.get("consumiveis") or [])},
            "marcos": [{"andar": m.andar, "runas": m.runas, "extra": m.extra} for m in cat.marcos],
            "guardiao": self._guardiao(subida, combate, cat, luta),
            "inimigos": self._capangas(combate) if luta else [],
            "narracao": self._narracao(subida, int(combate.get("andar") or 0)),
            "relato": self._relato(subida, int(combate.get("andar") or 0)),
            # Cartão 448: a cena do último turno deste andar ainda está sendo escrita (a tela pede em ``narracao``).
            "narrando": self._em_escrita(subida["id"], int(combate.get("andar") or 0)) is not None,
        }
        if subida["estado"] == "ativa" and subida["etapa"] == "intervalo":
            vista["intervalo"] = self._intervalo(subida, p, cat)
        vista["marcosTemporada"] = self.marcos_da_temporada(personagem_id, subida["temporada"], subida=subida)
        vista["prova"] = torre_provas.vista(combate.get("prova")) if luta else None
        # Cartão 299: a tela é o componente de missão; ele lê o mesmo mundo público do solo (chips, golpes, ideias).
        vista["mundo"] = npcs.mundo_publico(copy.deepcopy(combate.get("mundo") or {})) if luta else None
        vista["premios"] = torre_provas.premios_da_temporada(self.store, subida, personagem_id) if combate.get("provas") else []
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
            if not g:  # cartão 299: a prova do andar vem antes; o guardião espera fora da cena
                g = combate["guardiao"]
                return {"nome": g.get("nome"), "andar": int(combate["andar"]), "vida": int(g.get("vidaMax") or 0),
                        "vidaMax": int(g.get("vidaMax") or 0), "ca": g.get("ca"), "invocador": bool(g.get("invocador")),
                        "proximo": False, "espera": True}
            return {"nome": g.get("nome"), "andar": int(combate["andar"]), "vida": max(0, int(g.get("vida") or 0)),
                    "vidaMax": int(g.get("vidaMax") or 0), "ca": g.get("ca"), "invocador": bool(g.get("invocador")),
                    "proximo": False}
        andar = int(subida["andar_atual"])
        if subida["estado"] != "ativa" or not cat.existe(andar):
            return None
        g = torre_motor.montar_guardiao(andar, cat.versao)
        return {"nome": g["nome"], "andar": andar, "vida": int(g["vidaMax"]), "vidaMax": int(g["vidaMax"]),
                "ca": g["ca"], "invocador": bool(g.get("invocador")), "proximo": True}

    @staticmethod
    def _capangas(combate: dict) -> list[dict]:
        return [{"nome": e.get("nome"), "vida": max(0, int(e.get("vida") or 0)), "vidaMax": int(e.get("vidaMax") or 0)}
                for e in (combate.get("mundo") or {}).get("inimigos") or []
                if isinstance(e, dict) and not e.get("torre") and int(e.get("vida") or 0) > 0 and e.get("ativo")]

    def _ultimo(self, subida: dict, tipo: str, andar: int) -> dict:
        achados = [a for a in self.store.torre_acoes(subida["id"])
                   if a["tipo"] == tipo and (a.get("detalhe") or {}).get("andar") == andar]
        return (achados[-1].get("detalhe") or {}) if achados else {}

    def _relato(self, subida: dict, andar: int) -> list[str]:
        """O último relato do andar da luta (a vitória fica à vista no intervalo; o andar novo começa limpo)."""
        return list(self._ultimo(subida, RELATO, andar).get("linhas") or [])

    def _narracao(self, subida: dict, andar: int) -> str:
        """A última cena narrada do andar (cartão 392): a tela mostra, e o narrador continua dela."""
        return str(self._ultimo(subida, NARRACAO, andar).get("texto") or "")

    def _intervalo(self, subida: dict, p: dict, cat) -> dict:
        """As escolhas reais do motor no intervalo, cada uma dizendo o que guarda e o que perde."""
        combate = subida.get("combate") or {}
        abertos = sorted(int(m["marco"]) for m in torre_marcos.abertos(self.store, subida["id"], p["personagem_id"]))
        runas = {m.andar: m.runas for m in cat.marcos}
        vencida = torre_saida.escada_vencida(subida)
        pv, pe = torre_motor.valores_do_descanso(p["pv"], p["pv_max"], p["pe"], p["pe_max"])
        return {
            "seguir": {"pode": not vencida, "andar": int(subida["andar_atual"]),
                       "emRisco": [{"andar": a, "runas": runas.get(a, 0)} for a in torre_saida.a_perder(abertos)]},
            "descansar": {"pode": combate.get("estado") == VITORIA and not combate.get("descanso") and not vencida,
                          "ganho": {"pv": pv - p["pv"], "pe": pe - p["pe"]}, "feito": bool(combate.get("descanso"))},
            "recuar": {"guarda": [{"andar": a, "runas": runas.get(a, 0)} for a in abertos],
                       "recorde": int(subida["andar_maximo"])},
        }

    # ------------------------------------------------------------------ ações
    def subir(self, user, personagem_id: str) -> dict:
        ficha = self._ficha(user, personagem_id)
        if self.store.character_dormant(user.id, ficha.id, self.now()):
            from app.plans import dormant_message

            raise TorreServicoErro(403, "personagem_adormecido", dormant_message())
        trava = porteiro(ficha, adm=self._adm(user))
        if trava:
            raise TorreServicoErro(409, "torre_trancada", trava["motivo"])
        temporada = torre_ranking.temporada_corrente(self.liga)
        if temporada is None:
            raise TorreServicoErro(409, "torre_temporada", "A Torre abre junto com a temporada da liga.")
        if self.store.torre_subida_ativa_do_heroi(ficha.id):
            raise TorreServicoErro(409, "torre_ocupado", f"{ficha.name} já está numa subida da Torre.")
        now = self.now()
        try:
            subida = torre_motor.abrir_subida_solo(self.store, user.id, ficha.id, temporada=temporada, now=now)
            subida = torre_motor.abrir_andar(self.store, subida["id"], now=now, provas=True)
        except TorreErro as erro:
            raise _recusa(erro) from erro
        self._chegada(subida)
        return self.estado(user, ficha.id) | {"subida": self.vista(subida, ficha.id)}

    async def agir(self, user, subida_id: str, personagem_id: str, texto: str) -> dict:
        """O motor resolve e grava o turno (dentro da trava) e a resposta sai já. A cena do narrador das missões
        (cartão 392) é escrita em seguida, fora do botão (cartão 448): ``narracao`` a entrega quando fica pronta."""
        texto = " ".join(str(texto or "").split())
        if not texto:
            raise TorreServicoErro(400, "acao_vazia", "Escreva o que o herói faz.")
        if len(texto) > TEXTO_MAX:
            raise TorreServicoErro(400, "acao_longa", f"A ação na Torre pode ter até {TEXTO_MAX} caracteres.")
        t0 = time.perf_counter()
        pendente = self._narrando.get(subida_id, (0, None))[1]
        if pendente is not None:  # a cena do turno anterior entra na trilha antes (ordem da trilha e "Última cena")
            await asyncio.shield(pendente)
        t1 = time.perf_counter()
        with self._trava(subida_id):
            subida = self._minha_subida(user, subida_id, personagem_id)
            now = self.now()
            anterior = self._narracao(subida, int((subida.get("combate") or {}).get("andar") or 0))
            try:
                r = torre_motor.agir(self.store, subida_id, personagem_id, texto, now=now)
            except TorreErro as erro:
                raise _recusa(erro) from erro
            t2 = time.perf_counter()
            linhas = limpar_linhas(r["linhas"])
            andar = int((r["subida"].get("combate") or {}).get("andar") or 0)
            self._relatar(subida_id, linhas, andar=andar)
            fim = r.get("conclusao")
            if r["estado"] == DERROTA:
                fim = torre_saida.cair(self.store, subida_id, now=now)  # PR 06: quem caiu já caiu
        t3 = time.perf_counter()
        # Fora da trava (ela é de thread): o motor já gravou o turno; a narração não muda nada dele (o patch é
        # ignorado), então o botão não espera por ela.
        nota = torre_provas.nota_do_narrador((r["subida"].get("combate") or {}).get("prova"))
        tarefa = asyncio.create_task(self._narrar(user, subida_id, r, texto=texto, andar=andar, anterior=anterior,
                                                  now=now, nota=nota))
        self._narrando[subida_id] = (andar, tarefa)
        tarefa.add_done_callback(lambda t: self._narrando.pop(subida_id, None)
                                 if self._narrando.get(subida_id, (0, None))[1] is t else None)
        subida = self.store.torre_subida(subida_id)
        saida = {"estado": r["estado"], "narracao": None, "linhas": linhas,
                 "subida": self.vista(subida, personagem_id) if subida["estado"] == "ativa" else None}
        # A linha "torre turno" é o relógio do botão (log do servidor, como a linha "turno" do solo); o narrador sai
        # na linha "torre narracao". Motor = resolver e gravar o turno; persistência = relato e queda.
        log.info("torre turno subida=%s espera=%.3fs motor=%.3fs persistencia=%.3fs resposta=%.3fs", subida_id[:8],
                 t1 - t0, t2 - t1, t3 - t2, time.perf_counter() - t0)
        if fim is not None:
            saida["fim"] = self._resultado_publico(fim)
        if r.get("premio"):
            saida["premio"] = r["premio"]  # cartão 299: as Runas do andar vencido, na hora
        return saida

    async def _narrar(self, user, subida_id: str, r: dict, *, texto: str, andar: int, anterior: str, now: int,
                      nota: str) -> str:
        t = time.perf_counter()
        try:
            narracao = await torre_narracao.narrar(self.narrator, self.store, self.settings, user, r["heroi"],
                                                   texto=texto, res=r["resolvido"], antes=r["antes"], andar=andar,
                                                   anterior=anterior, now=now, nota=nota)
        except Exception:  # noqa: BLE001 - sem o botão esperando, ninguém mais veria o erro: cai na reserva do motor
            log.exception("torre: a narração do turno falhou (subida=%s)", subida_id[:8])
            narracao = torre_narracao._reserva(r["resolvido"], r["antes"], texto)
        self._registrar(subida_id, NARRACAO, {"andar": andar, "texto": narracao})
        log.info("torre narracao subida=%s narrador=%.3fs", subida_id[:8], time.perf_counter() - t)
        return narracao

    async def narracao(self, user, subida_id: str, personagem_id: str) -> dict:
        """A cena do último turno (cartão 448): espera a que ainda está sendo escrita; pronta, lê da trilha."""
        subida = self._minha_subida(user, subida_id, personagem_id)
        andar = int((subida.get("combate") or {}).get("andar") or 0)
        pendente = self._em_escrita(subida_id, andar)
        if pendente is not None:
            return {"narracao": await asyncio.shield(pendente)}  # shield: quem desiste não cancela a cena
        return {"narracao": self._narracao(subida, andar)}

    def _em_escrita(self, subida_id: str, andar: int) -> asyncio.Task | None:
        em, tarefa = self._narrando.get(subida_id, (0, None))
        return tarefa if em == andar else None

    def seguir(self, user, subida_id: str, personagem_id: str) -> dict:
        with self._trava(subida_id):
            self._minha_subida(user, subida_id, personagem_id)
            try:
                subida = torre_motor.abrir_andar(self.store, subida_id, now=self.now())
            except TorreErro as erro:
                raise _recusa(erro) from erro
            self._chegada(subida)
            return {"subida": self.vista(subida, personagem_id)}

    def descansar(self, user, subida_id: str, personagem_id: str) -> dict:
        with self._trava(subida_id):
            self._minha_subida(user, subida_id, personagem_id)
            try:
                subida = torre_motor.descansar(self.store, subida_id, personagem_id, now=self.now())
            except TorreErro as erro:
                raise _recusa(erro) from erro
            return {"subida": self.vista(subida, personagem_id)}

    def recuar(self, user, subida_id: str, personagem_id: str) -> dict:
        with self._trava(subida_id):
            self._minha_subida(user, subida_id, personagem_id)
            try:
                r = torre_saida.recuar(self.store, subida_id, personagem_id, now=self.now())
            except TorreErro as erro:
                raise _recusa(erro) from erro
            return {"fim": self._resultado_publico(r)}
