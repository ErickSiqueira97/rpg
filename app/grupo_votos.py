"""Mesa em grupo (app/grupo.py), parte do GrupoService: a votação da escolha da missão (Fase 4.2+4.4, estudo §2.4).

A escolha consequente da missão (app/escolhas.py), que no solo o jogador escreve, na mesa é uma votação de botões:
cada assento vota, e ela fecha quando todos votaram ou quando o anfitrião encerra. Empate vale o voto do anfitrião;
se ele não votou numa das opções empatadas, vale o do assento mais antigo que votou nelas. Votar não gasta turno e
não chama a IA: a consequência aparece na próxima rodada narrada. O voto de cada um só aparece depois de fechar.
"""

from __future__ import annotations

import json

from app import escolhas
from app.grupo_comum import GrupoErro

CAMPO_VOTOS = "votos"


def contar(votos: dict[str, str], opcoes: list[str], ordem: list[str]) -> str:
    """A opção vencedora. `ordem` é quem desempata, do primeiro ao último: o anfitrião e depois os assentos."""
    total = {o: sum(1 for v in votos.values() if v == o) for o in opcoes}
    maior = max(total.values(), default=0)
    empatadas = [o for o in opcoes if total[o] == maior]
    if len(empatadas) == 1:
        return empatadas[0]
    return next((votos[uid] for uid in ordem if votos.get(uid) in empatadas), empatadas[0])


def aplicar(mundo: dict, opcao: dict, votos: dict[str, str]) -> list[str]:
    """A escolha vencedora no mundo da mesa: o efeito comum uma vez e o custo em PV para cada herói de pé."""
    registro = {"tipo": "consequente", "id": opcao["id"], "rotulo": opcao["rotulo"], "texto": opcao["diario"],
                "eco": opcao["eco"], "turno": int(mundo.get("turnosNaMissao") or 0), "votos": dict(votos)}
    mundo["escolhasFeitas"] = [*(mundo.get("escolhasFeitas") or []), registro]
    escolha = escolhas.da_missao(mundo) or {}
    escolhas._cumprir_marco(mundo, escolha)
    escolhas.conhecer(mundo, escolha, opcao)  # cartão 394: quem a escolha pôs em cena, como no solo
    efeito = dict(opcao.get("efeito") or {})
    custo = int(efeito.pop("vida", 0) or 0)
    linhas = []
    if custo:
        for heroi in mundo["grupo"]["herois"].values():
            if int(heroi.get("vida") or 0) > 0:
                heroi["vida"] = max(1, int(heroi["vida"]) - custo)
        linhas.append(f"−{custo} PV para cada herói pela escolha.")
    return [*linhas, *escolhas._aplicar_efeito(mundo, efeito)]


def no_mundo_do_heroi(visao: dict | None, user_id: str, rotulos_de_voto: dict[str, str]) -> None:
    """No Diário de cada herói: o que a mesa escolheu e como ele votou. Os votos dos outros não saem daqui."""
    if not isinstance(visao, dict):
        return
    feitas = []
    for feita in visao.get("escolhasFeitas") or []:
        if not isinstance(feita, dict) or "votos" not in feita:
            feitas.append(feita)
            continue
        feita = dict(feita)
        voto = (feita.pop("votos") or {}).get(user_id)
        seu = rotulos_de_voto.get(str(voto)) or "Você não votou."
        texto = f"A mesa escolheu: {feita.get('rotulo')}. {seu}"
        visao["eventos"] = [*(visao.get("eventos") or []), {"estado": "registrado", "tipo": "escolha",
                                                             "titulo": "Escolha da mesa", "descricao": texto}]
        feitas.append({**feita, "texto": f"{feita.get('texto')} {seu}", "voto": voto})
    if feitas:
        visao["escolhasFeitas"] = feitas


def rotulos_de_voto(roteiro_id: str) -> dict[str, str]:
    """A frase do voto de cada opção ("Você votou por partir o espelho."), declarada no roteiro ou montada do botão."""
    from app.mesa_missoes import molde

    opcoes = (escolhas.ESCOLHAS.get(roteiro_id) or {}).get("opcoes") or []
    declarados = (molde(roteiro_id).get("escolha") or {}).get("eco_voto") or {}
    return {o["id"]: str(declarados.get(o["id"]) or f"Você votou em: {o['rotulo']}.") for o in opcoes}


class VotacaoDaMesa:
    """Parte do GrupoService (mixin): votar, encerrar a votação e o que a tela mostra dela."""

    def _escolha_da_mesa(self, grupo, mundo: dict) -> dict | None:
        """A escolha em votação agora: existe, ainda não foi feita e não há luta em curso."""
        if grupo["state"] != "ativo" or escolhas.aberta(mundo) is None:
            return None
        return escolhas.da_missao(mundo)

    def _votos_validos(self, dados: dict, escolha: dict, sentados: list[str]) -> dict[str, str]:
        ids = {o["id"] for o in escolha["opcoes"]}
        return {uid: v for uid, v in (dados.get(CAMPO_VOTOS) or {}).items() if uid in sentados and v in ids}

    def votar(self, user, grupo_id: str, opcao_id: str) -> dict:
        """Guarda (ou troca) o voto. O último voto que falta fecha a votação."""
        with self.store._lock:
            grupo, mundo, dados, escolha = self._votacao_aberta(user, grupo_id)
            if opcao_id not in {o["id"] for o in escolha["opcoes"]}:
                raise GrupoErro(400, "opcao", "Essa opção não está na votação.")
            dados[CAMPO_VOTOS] = {**(dados.get(CAMPO_VOTOS) or {}), user.id: opcao_id}
            with self.db:
                self.db.execute("UPDATE grupos SET dados_json = ?, updated_at = ? WHERE id = ?",
                                (json.dumps(dados, ensure_ascii=False), self.now(), grupo_id))
            sentados = self._jogando(grupo_id)
            if len(self._votos_validos(dados, escolha, sentados)) >= len(sentados):
                self._fechar_votacao(grupo, mundo, dados, escolha)
        return self.ver(user, grupo_id)

    def encerrar_votacao(self, user, grupo_id: str) -> dict:
        """O anfitrião fecha com os votos que já chegaram."""
        with self.store._lock:
            grupo, mundo, dados, escolha = self._votacao_aberta(user, grupo_id)
            if grupo["host_user_id"] != user.id:
                raise GrupoErro(403, "anfitriao", "Só o anfitrião encerra a votação.")
            if not self._votos_validos(dados, escolha, self._jogando(grupo_id)):
                raise GrupoErro(400, "sem_votos", "Ninguém votou ainda.")
            self._fechar_votacao(grupo, mundo, dados, escolha)
        return self.ver(user, grupo_id)

    def _votacao_aberta(self, user, grupo_id: str):
        grupo = self._grupo(grupo_id)
        membro = self._membro(grupo_id, user.id)
        if grupo["state"] != "ativo" or membro["state"] != "aceito":
            raise GrupoErro(409, "estado", "Esta mesa não está em jogo.")
        self._barrar_pausada(grupo)
        if grupo_id in self._ocupado:
            raise GrupoErro(429, "ocupado", "O mestre está narrando a rodada. Espere um instante.")
        mundo = json.loads(grupo["world_json"] or "{}")
        escolha = self._escolha_da_mesa(grupo, mundo)
        if escolha is None:
            raise GrupoErro(409, "sem_votacao", "Não há votação aberta agora.")
        return grupo, mundo, self._dados(grupo), escolha

    def _fechar_votacao(self, grupo, mundo: dict, dados: dict, escolha: dict) -> None:
        sentados = self._jogando(grupo["id"])  # na ordem dos assentos
        votos = self._votos_validos(dados, escolha, sentados)
        ordem = sorted(sentados, key=lambda uid: uid != grupo["host_user_id"])  # o anfitrião primeiro
        vencedora = contar(votos, [o["id"] for o in escolha["opcoes"]], ordem)
        opcao = next(o for o in escolha["opcoes"] if o["id"] == vencedora)
        linhas = [f"⚖️ A mesa escolheu: {opcao['rotulo']}. {opcao['diario']}", *aplicar(mundo, opcao, votos)]
        dados.pop(CAMPO_VOTOS, None)
        now = self.now()
        with self.db:
            self.db.execute("UPDATE grupos SET world_json = ?, dados_json = ?, updated_at = ? WHERE id = ?",
                            (json.dumps(mundo, ensure_ascii=False), json.dumps(dados, ensure_ascii=False), now, grupo["id"]))
            for linha in linhas:
                self._mensagem(grupo["id"], int(grupo["round"]), "sistema", None, linha, now)

    def fechar_votacao_se_completa(self, grupo_id: str) -> None:
        """Quem saiu era o único voto que faltava: a votação fecha com os que ficaram."""
        with self.store._lock:
            grupo = self._grupo(grupo_id)
            mundo, dados = json.loads(grupo["world_json"] or "{}"), self._dados(grupo)
            escolha = self._escolha_da_mesa(grupo, mundo)
            sentados = self._jogando(grupo_id)
            if escolha is None or not sentados or grupo_id in self._ocupado:
                return
            if len(self._votos_validos(dados, escolha, sentados)) >= len(sentados):
                self._fechar_votacao(grupo, mundo, dados, escolha)

    def _votacao_publica(self, user, grupo, mundo: dict, dados: dict) -> dict | None:
        """Para a tela: pergunta, opções, quem já votou (sem dizer em quê) e o seu voto."""
        escolha = self._escolha_da_mesa(grupo, mundo)
        if escolha is None:
            return None
        sentados = self._jogando(grupo["id"])
        votos = self._votos_validos(dados, escolha, sentados)
        # Auditoria de UX (A10): "Faltam: Mira, Taro." com o herói de cada assento, nunca o login.
        nomes = {uid: self._nome_na_mesa(grupo["id"], uid) for uid in sentados}
        return {"pergunta": escolha["pergunta"], "opcoes": [{"id": o["id"], "rotulo": o["rotulo"]} for o in escolha["opcoes"]],
                "votaram": [nomes[uid] for uid in sentados if uid in votos],
                "faltam": [nomes[uid] for uid in sentados if uid not in votos],
                "meuVoto": votos.get(user.id, ""), "podeEncerrar": grupo["host_user_id"] == user.id and bool(votos)}
