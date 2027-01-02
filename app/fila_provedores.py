"""Fila inteligente do narrador, por SLOT (provedor:modelo): pausa, rodízio ponderado, limites por minuto e
por dia, concorrência e validação de formato.

RELATORIO-AJUSTES.md, "Fila de provedores" e "Fila multimodelo". O estado vive em memória (um processo só);
as pausas longas (cota do dia ou do mês, chave recusada, formato) também vão para o banco quando o app liga
``guardar_pausa``/``carregar_pausas``: um reinício ou deploy não gasta uma chamada (e segundos do turno)
redescobrindo cada slot esgotado.

Cada modelo do Google e do Groq tem cota grátis própria com a MESMA chave, então o estado é por slot
("gemini:gemma-4-31b-it", "groq:openai/gpt-oss-120b"): a pausa de um modelo não pausa os outros.

- **Pausa**: um slot que respondeu cota (429/402) fica fora da fila até a próxima janela: Retry-After
  quando o provedor manda; limite diário até o reset (Gemini à meia-noite do Pacífico, OpenRouter e Cloudflare
  21:00 de Brasília, Groq pelo tempo que ele mesmo informa, Hugging Face no 1º dia do mês). Sem pista
  nenhuma: 60 s. Chave recusada ou modelo inexistente: 15 min. 3 respostas fora do formato nas 5 últimas:
  30 min ("formato").
- **Rodízio**: a ordem de cada pedido vem da fração da capacidade diária já gasta por slot
  (NARRADOR_PESOS, por slot ou por provedor). O 1º slot da fila tem uma folga (NARRADOR_PREFERENCIA).
- **Minuto e dia**: antes de mandar, a entrada estimada + o max_tokens entram na janela de 60 s do slot
  (NARRADOR_TPM); pedidos por minuto e por dia (NARRADOR_RPM, NARRADOR_RPD). Não cabe: vai ao próximo.
- **Concorrência** (NARRADOR_CONCORRENCIA, zai:1 por padrão): slot cheio vai na hora ao próximo.

Nenhuma chave passa por aqui: só nome do provedor, modelo e números.
"""

from __future__ import annotations

import calendar
import re
import time
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable

# Turnos por dia que cada slot grátis aguenta, estimados (peso do rodízio; ajuste em NARRADOR_PESOS).
# Chave "provedor:modelo" vale só para aquele slot; chave "provedor" vale para todos os slots dele.
# Cada modelo do Google e do Groq tem cota própria com a mesma chave, então cada slot tem seu peso.
PESOS_PADRAO = {
    "gemini": 250, "groq": 100, "huggingface": 90, "openrouter": 25, "cloudflare": 220, "zai": 100,
    "groq:openai/gpt-oss-120b": 60, "groq:openai/gpt-oss-20b": 40, "groq:qwen/qwen3.8-27b": 40,
    "gemini:gemini-3.5-flash-lite": 250, "gemini:gemini-3.1-flash-lite": 250,
    # Gemma 31b: 63 sucessos em 922 chamadas em 01/01 (581 timeouts); o 26b, 609 em 894. O peso segue os turnos
    # bons do dia (cartão 438): o 26b é o Gemma principal e o 31b fica atrás dele.
    "gemini:gemma-4-31b-it": 60, "gemini:gemma-4-26b-a4b-it": 350,
    # Flash 3.x: cota grátis pequena (~20/dia). Peso baixo: entra pouco, só pela qualidade.
    "gemini:gemini-3.8-flash": 15, "gemini:gemini-3.6-flash": 15,
    "cloudflare:@cf/qwen/qwen3-30b-a3b-fp8": 220, "zai:glm-4.7-flash": 100,
}
PESO_SEM_CONFIG = 100
# Tokens por minuto de cada slot (limites grátis conhecidos). Groq: 8.000 por modelo; Gemma 4: 16.000 por
# modelo; Flash-Lite: 250.000.
TPM_PADRAO = {
    "groq": 8000,
    "gemini:gemma-4-31b-it": 16000, "gemini:gemma-4-26b-a4b-it": 16000,
    "gemini:gemini-3.5-flash-lite": 250000, "gemini:gemini-3.1-flash-lite": 250000,
}
# Pedidos por minuto e por dia (Groq grátis: 30 RPM e 1.000 RPD por modelo).
RPM_PADRAO = {"groq": 30}
RPD_PADRAO = {"groq": 1000}
# Chamadas simultâneas por slot: o Z.ai grátis aceita 1 requisição por vez. Os outros, sem limite.
CONCORRENCIA_PADRAO = {"zai": 1}
# Slots lentos (começo da chave "provedor:modelo"): no fim da fila, atrás de todo slot rápido livre.
# Os Gemma 4 do Gemini levam 14-20 s no 1º texto; os Flash-Lite, 2-5 s (log do staging, 14/12/2026).
LENTOS_PADRAO = "gemini:gemma-"


def ler_lentos(texto: str | None) -> tuple[str, ...]:
    """NARRADOR_LENTOS: "gemini:gemma-,openrouter" -> prefixos em minúsculas. "nenhum" desliga."""
    texto = (texto or "").strip().lower()
    if texto in {"nenhum", "-", "0"}:
        return ()
    return tuple(p.strip() for p in texto.split(",") if p.strip())


# Validação de formato por slot: 3 respostas inválidas nas 5 últimas pausam o slot por 30 min.
FORMATO_JANELA = 5
FORMATO_LIMITE = 3
PAUSA_FORMATO = 30 * 60.0

# Reset diário: OpenRouter e Cloudflare à meia-noite UTC (21:00 de Brasília). O Gemini zera à meia-noite
# do Pacífico (docs do Gemini, "Rate limits"): 08:00 UTC no inverno de lá e 07:00 UTC no horário de verão.
RESET_UTC = {"openrouter": 0, "cloudflare": 0}
RESET_PACIFICO = {"gemini"}
# Pausas a partir deste tamanho vão para o banco (as de minuto não valem a escrita).
PAUSA_GUARDADA_MIN = 5 * 60.0
PAUSA_SEM_PISTA = 60.0
PAUSA_CHAVE = 15 * 60.0
PAUSA_GROQ_DIA = 3600.0

MARCAS_DIARIAS = {
    "gemini": ("perday", "per day", "per_day", "daily"),
    "openrouter": ("per-day", "per day", "perday", "daily"),
    "cloudflare": ("daily", "4006", "neurons", "per day"),
    "groq": ("per day", "(rpd)", "(tpd)", "perday"),
    "huggingface": ("credits", "monthly", "payment required"),
}


def ler_mapa(texto: str, padrao: dict[str, float]) -> dict[str, float]:
    """"gemini:250, groq:100, gemini:gemma-4-31b-it:60" -> {"gemini": 250.0, "groq": 100.0,
    "gemini:gemma-4-31b-it": 60.0}, por cima dos padrões. O número é o que vem depois do último ":";
    antes dele, um provedor ou um slot provedor:modelo (modelo pode ter "/" e "@"). Item ruim é ignorado."""
    mapa = dict(padrao)
    for parte in (texto or "").split(","):
        nome, _, valor = parte.rpartition(":")
        nome = nome.strip().lower()
        try:
            numero = float(valor.strip())
        except ValueError:
            continue
        if nome and numero >= 0:
            mapa[nome] = numero
    return mapa


def proximo_reset_utc(agora: float, hora_utc: int) -> float:
    """Próximo horário hora_utc:00 depois de agora (epoch)."""
    atual = datetime.fromtimestamp(agora, timezone.utc)
    alvo = atual.replace(hour=hora_utc, minute=0, second=0, microsecond=0)
    if alvo <= atual:
        alvo += timedelta(days=1)
    return alvo.timestamp()


def _domingo(ano: int, mes: int, ordem: int) -> int:
    """Dia do mês do n-ésimo domingo (ordem 1 = primeiro)."""
    primeiro = calendar.weekday(ano, mes, 1)  # segunda = 0
    return 1 + (6 - primeiro) % 7 + 7 * (ordem - 1)


def _verao_pacifico(instante: datetime) -> bool:
    """Horário de verão dos EUA no Pacífico: do 2º domingo de março (10:00 UTC) ao 1º domingo de
    novembro (09:00 UTC). Regra fixa, sem depender da base de fusos do sistema (a imagem slim pode
    não ter tzdata)."""
    ano = instante.year
    inicio = datetime(ano, 3, _domingo(ano, 3, 2), 10, tzinfo=timezone.utc)
    fim = datetime(ano, 11, _domingo(ano, 11, 1), 9, tzinfo=timezone.utc)
    return inicio <= instante < fim


def proxima_meia_noite_pacifico(agora: float) -> float:
    """Próxima meia-noite do Pacífico (epoch): 08:00 UTC no horário padrão, 07:00 UTC no de verão.
    É quando zera a cota diária do Gemini."""
    atual = datetime.fromtimestamp(agora, timezone.utc)
    for dias in range(0, 3):
        dia = (atual + timedelta(days=dias)).date()
        # 07:00 UTC é meia-noite lá só no horário de verão; 08:00 UTC, só no padrão.
        for hora, verao in ((7, True), (8, False)):
            alvo = datetime(dia.year, dia.month, dia.day, hora, tzinfo=timezone.utc)
            if alvo > atual and _verao_pacifico(alvo) == verao:
                return alvo.timestamp()
    return proximo_reset_utc(agora, 8)


def proximo_mes_utc(agora: float) -> float:
    atual = datetime.fromtimestamp(agora, timezone.utc)
    ano, mes = (atual.year + 1, 1) if atual.month == 12 else (atual.year, atual.month + 1)
    return calendar.timegm((ano, mes, 1, 0, 0, 0))


_ESPERA_GROQ = re.compile(r"try again in\s*(?:(\d+)h)?\s*(?:(\d+)m(?!s))?\s*(?:([0-9.]+)(ms|s))?")


def espera_no_texto(texto: str) -> float | None:
    """"Please try again in 7m54.3s" (Groq) -> 474.3. None se não houver."""
    achado = _ESPERA_GROQ.search(texto or "")
    if not achado or not any(achado.group(i) for i in (1, 2, 3)):
        return None
    horas, minutos, valor, unidade = achado.groups()
    segundos = float(valor or 0) / (1000 if unidade == "ms" else 1)
    return int(horas or 0) * 3600 + int(minutos or 0) * 60 + segundos


@dataclass
class Pausa:
    ate: float  # epoch
    motivo: str  # cota_minuto | cota_diaria | cota_mensal | chave | modelo | formato


def provedor_da_chave(chave: str) -> str:
    """"gemini:gemma-4-31b-it" -> "gemini"; "groq/openai/gpt-oss-120b" -> "groq"; "groq" -> "groq"."""
    chave = chave or ""
    dois, barra = chave.find(":"), chave.find("/")
    if dois >= 0 and (barra < 0 or dois < barra):
        return chave[:dois].lower()
    return chave.split("/", 1)[0].lower()


# Campos do contador do dia (painel ADM). O nome é o da API; no banco a coluna usa underscore.
CAMPOS_USO = ("chamadas", "sucessos", "falhasCota", "falhasTimeout", "falhasFormato", "tokens", "tokensCache")


def chave_de_uso(bruta: str) -> str:
    """Chave gravada no contador do dia -> slot "provedor:modelo", quando o modelo está na chave.

    "Gemini:Gemma-4-31B-it" e o id do LiteLLM "groq/openai/gpt-oss-120b" viram o mesmo slot que a fila
    usa. "gemini" (contagem antiga, só o provedor) continua "gemini": o modelo não foi gravado.
    """
    chave = (bruta or "").strip().lower()
    if not chave:
        return "?"
    provedor = provedor_da_chave(chave)
    if chave.startswith(provedor + ":"):
        return chave
    if chave.startswith(provedor + "/"):
        return f"{provedor}:{chave[len(provedor) + 1:]}"
    return chave


def _somar_uso(destino: dict, origem: dict) -> None:
    for campo in CAMPOS_USO:
        destino[campo] = int(destino.get(campo) or 0) + int(origem.get(campo) or 0)


def repartir_uso(linhas: list[dict], slots: list[dict]) -> dict[str, dict]:
    """Uso do dia por chave de painel.

    A linha antiga só com o provedor ("huggingface") soma no único slot desse provedor. Com vários
    slots ("gemini"), fica na chave do provedor: não dá para saber qual modelo atendeu. Uma chave
    que não está na lista (openrouter, ou um modelo que saiu da fila) continua no resultado, para
    o painel mostrar a linha em vez de deixar a tabela em zero.
    """
    por: dict[str, dict] = {}
    for linha in linhas:
        _somar_uso(por.setdefault(chave_de_uso(str(linha.get("provedor") or "")), {}), linha)
    unicos: dict[str, str] = {}
    varios: set[str] = set()
    for slot in slots:
        nome = slot.get("provedor") or ""
        if nome in varios:
            continue
        if nome in unicos:
            varios.add(nome)
            unicos.pop(nome, None)
        else:
            unicos[nome] = slot["slot"]
    for provedor, slot in list(unicos.items()):
        if provedor in por and slot != provedor:
            _somar_uso(por.setdefault(slot, {}), por.pop(provedor))
    return por


def _carregar(carregar: Callable[[str], dict[str, int]] | None, dia: str) -> dict[str, int]:
    """O contador do dia guardado no banco ({slot: número}); vazio sem banco ou com erro (nunca derruba um turno)."""
    if carregar is None:
        return {}
    try:
        return {k: int(v) for k, v in (carregar(dia) or {}).items()}
    except Exception:
        return {}


def chave_da_tentativa(tentativa) -> str:
    """O slot de uma tentativa (provedor:modelo). Tentativas antigas sem slot usam o modelo."""
    bruta = getattr(tentativa, "slot", "") or getattr(tentativa, "model", "")
    return chave_de_uso(bruta)


class FilaProvedores:
    """Estado por slot (provedor:modelo): pausa, janela de tokens e pedidos por minuto, pedidos do dia,
    chamadas em andamento e as últimas respostas (formato). A pausa de um slot não pausa os outros
    slots da mesma chave. Os métodos recebem a chave do slot; uma chave só com o provedor ("groq")
    também funciona (os limites por provedor valem para ela)."""

    def __init__(self, settings, *, relogio: Callable[[], float] = time.time,
                 monotonic: Callable[[], float] = time.monotonic, dia: Callable[[], str] | None = None):
        # Cada mapa junta os padrões e o .env; _config guarda só o que veio do .env, que vence os padrões
        # (um "gemini:20" no .env vale para todos os slots do Gemini, mesmo os que têm padrão próprio).
        self._config: dict[int, dict[str, float]] = {}
        self.pesos = self._ler(settings, "narrador_pesos", PESOS_PADRAO)
        self.tpm = self._ler(settings, "narrador_tpm", TPM_PADRAO)
        self.rpm = self._ler(settings, "narrador_rpm", RPM_PADRAO)
        self.rpd = self._ler(settings, "narrador_rpd", RPD_PADRAO)
        self.concorrencia = self._ler(settings, "narrador_concorrencia", CONCORRENCIA_PADRAO)
        self.preferencia = max(0.0, float(getattr(settings, "narrador_preferencia", 0.25) or 0.0))
        self.lentos = ler_lentos(getattr(settings, "narrador_lentos", LENTOS_PADRAO))
        self.relogio = relogio
        self.monotonic = monotonic
        self.dia = dia or (lambda: time.strftime("%Y-%m-%d"))
        self.pausas: dict[str, Pausa] = {}  # por slot
        self.janela: dict[str, deque] = {}  # por slot: (monotonic, tokens)
        self.pedidos: dict[str, deque] = {}  # por slot: monotonic de cada pedido (RPM)
        self.ocupados: dict[str, int] = {}  # por slot: chamadas em andamento agora
        self.formato: dict[str, deque] = {}  # por slot: últimas respostas (True = formato bom)
        self.uso: dict[str, int] = {}  # chamadas do dia por slot (rodízio e RPD)
        self.bons: dict[str, int] = {}  # cartão 439: turnos bons do dia por slot (escalonamento por importância)
        self._dia_uso = ""
        # Uso do dia guardado no banco (sobrevive a reinício): dia -> {slot: chamadas}. E os sucessos do dia
        # (o mesmo contador do painel ADM): dia -> {slot: sucessos}.
        self.carregar_uso: Callable[[str], dict[str, int]] | None = None
        self.carregar_bons: Callable[[str], dict[str, int]] | None = None
        # Pausas longas no banco (sobrevivem a reinício): guardar(slot, ate, motivo) e carregar(agora) ->
        # {slot: (ate, motivo)}. Erros do banco nunca derrubam um turno.
        self.guardar_pausa: Callable[[str, float, str], None] | None = None
        self.carregar_pausas: Callable[[float], dict[str, tuple[float, str]]] | None = None
        self._pausas_lidas = False

    # ------------------------------------------------------------------ limites por slot ou provedor

    def _ler(self, settings, campo: str, padrao: dict[str, float]) -> dict[str, float]:
        mapa = ler_mapa(getattr(settings, campo, ""), padrao)
        self._config[id(mapa)] = ler_mapa(getattr(settings, campo, ""), {})
        return mapa

    def _limite(self, mapa: dict[str, float], chave: str, padrao=None):
        """Ordem: slot no .env > provedor no .env > slot nos padrões > provedor nos padrões."""
        chave = (chave or "").lower()
        provedor = provedor_da_chave(chave)
        config = self._config.get(id(mapa), {})
        for fonte, nome in ((config, chave), (config, provedor), (mapa, chave), (mapa, provedor)):
            if nome in fonte:
                return fonte[nome]
        return padrao

    def lento(self, chave: str) -> bool:
        """Slot lento (NARRADOR_LENTOS): só entra depois dos rápidos e com menos tempo por tentativa."""
        chave = (chave or "").lower()
        return any(chave.startswith(prefixo) for prefixo in self.lentos)

    def peso(self, chave: str) -> float:
        return float(self._limite(self.pesos, chave, PESO_SEM_CONFIG))

    def limite_tpm(self, chave: str) -> int:
        return int(self._limite(self.tpm, chave, 0) or 0)

    def limite_rpm(self, chave: str) -> int:
        return int(self._limite(self.rpm, chave, 0) or 0)

    def limite_rpd(self, chave: str) -> int:
        return int(self._limite(self.rpd, chave, 0) or 0)

    def limite_concorrencia(self, chave: str) -> int:
        return int(self._limite(self.concorrencia, chave, 0) or 0)

    # ------------------------------------------------------------------ uso do dia (rodízio e RPD)

    def _uso(self) -> dict[str, int]:
        hoje = self.dia()
        if hoje != self._dia_uso:
            self._dia_uso = hoje
            self.uso = _carregar(self.carregar_uso, hoje)
            self.bons = _carregar(self.carregar_bons, hoje)
        return self.uso

    def registrar_bom(self, chave: str) -> None:
        """Um turno bom (resposta no formato) neste slot hoje: entra na qualidade do escalonamento."""
        self._uso()
        self.bons[chave] = self.bons.get(chave, 0) + 1

    def qualidade(self, chave: str) -> float:
        """Turnos bons ÷ chamadas do slot hoje, suavizado (+1 bom, +2 chamadas): slot sem dado vale 0,5, e um
        acerto isolado não passa na frente de quem acertou 95 de 100."""
        chamadas = self._uso().get(chave, 0)
        bons = min(self.bons.get(chave, 0), chamadas)
        return (bons + 1) / (chamadas + 2)

    def pedidos_do_dia(self, chave: str) -> int:
        return self._uso().get(chave, 0)

    def fracao(self, chave: str) -> float:
        peso = self.peso(chave)
        if peso <= 0:
            return float("inf")  # peso 0: só entra se todos os outros estiverem fora
        return self._uso().get(chave, 0) / peso

    # ------------------------------------------------------------------ pausa

    def _ler_pausas_guardadas(self) -> None:
        if self._pausas_lidas or self.carregar_pausas is None:
            return
        self._pausas_lidas = True
        try:
            guardadas = self.carregar_pausas(self.relogio()) or {}
        except Exception:
            return
        for chave, (ate, motivo) in guardadas.items():
            atual = self.pausas.get(chave)
            if ate > self.relogio() and (atual is None or atual.ate < ate):
                self.pausas[chave] = Pausa(float(ate), str(motivo))

    def pausa(self, chave: str) -> Pausa | None:
        self._ler_pausas_guardadas()
        p = self.pausas.get(chave)
        if p is None:
            return None
        if p.ate <= self.relogio():
            self.pausas.pop(chave, None)
            return None
        return p

    def pausar(self, chave: str, segundos: float, motivo: str) -> None:
        self._ler_pausas_guardadas()
        segundos = max(1.0, segundos)
        ate = self.relogio() + segundos
        atual = self.pausas.get(chave)
        if atual is None or atual.ate < ate:
            self.pausas[chave] = Pausa(ate, motivo)
            if segundos >= PAUSA_GUARDADA_MIN and self.guardar_pausa is not None:
                try:
                    self.guardar_pausa(chave, ate, motivo)
                except Exception:
                    pass

    def pausar_ate(self, chave: str, ate: float, motivo: str) -> None:
        self.pausar(chave, ate - self.relogio(), motivo)

    def registrar_falha(self, provedor: str, chave: str, motivo: str, texto: str = "",
                        retry_after: float | None = None) -> None:
        """Decide a pausa do slot depois de uma falha. ``texto`` é o erro já em minúsculas, sem chave."""
        agora = self.relogio()
        if motivo in {"chave", "modelo"}:
            self.pausar(chave, PAUSA_CHAVE, motivo)
            return
        if motivo != "cota":
            return
        diario = any(m in texto for m in MARCAS_DIARIAS.get(provedor, ()))
        if provedor == "huggingface" and (diario or "402" in texto):
            self.pausar_ate(chave, proximo_mes_utc(agora), "cota_mensal")
            return
        if diario and provedor in RESET_PACIFICO:
            self.pausar_ate(chave, proxima_meia_noite_pacifico(agora), "cota_diaria")
            return
        if diario and provedor in RESET_UTC:
            self.pausar_ate(chave, proximo_reset_utc(agora, RESET_UTC[provedor]), "cota_diaria")
            return
        espera = retry_after if retry_after is not None else espera_no_texto(texto)
        if diario:  # Groq (janela móvel): o próprio provedor diz quanto falta
            self.pausar(chave, espera if espera is not None else PAUSA_GROQ_DIA, "cota_diaria")
            return
        self.pausar(chave, espera if espera is not None else PAUSA_SEM_PISTA, "cota_minuto")

    # ------------------------------------------------------------------ formato (JSON válido)

    def registrar_formato(self, chave: str, bom: bool) -> bool:
        """Guarda se a resposta do slot veio no formato. 3 inválidas nas 5 últimas: pausa o slot por
        30 min ("falha de formato" no painel) e devolve True. Timeout e cota não entram na conta."""
        ultimas = self.formato.setdefault(chave, deque(maxlen=FORMATO_JANELA))
        ultimas.append(bool(bom))
        if not bom and sum(1 for r in ultimas if not r) >= FORMATO_LIMITE:
            self.pausar(chave, PAUSA_FORMATO, "formato")
            ultimas.clear()
            return True
        return False

    def falhas_de_formato(self, chave: str) -> int:
        return sum(1 for r in self.formato.get(chave, ()) if not r)

    # ------------------------------------------------------------------ concorrência

    def ocupado(self, chave: str) -> bool:
        limite = self.limite_concorrencia(chave)
        return bool(limite) and self.ocupados.get(chave, 0) >= limite

    def ocupar(self, chave: str) -> bool:
        """Reserva uma vaga do slot. False = slot cheio (quem chama vai na hora ao próximo slot)."""
        if self.ocupado(chave):
            return False
        self.ocupados[chave] = self.ocupados.get(chave, 0) + 1
        return True

    def liberar(self, chave: str) -> None:
        atual = self.ocupados.get(chave, 0) - 1
        if atual > 0:
            self.ocupados[chave] = atual
        else:
            self.ocupados.pop(chave, None)

    # ------------------------------------------------------------------ tokens e pedidos por minuto

    def _janela(self, chave: str) -> deque:
        janela = self.janela.setdefault(chave, deque())
        limite = self.monotonic() - 60.0
        while janela and janela[0][0] <= limite:
            janela.popleft()
        return janela

    def _pedidos(self, chave: str) -> deque:
        pedidos = self.pedidos.setdefault(chave, deque())
        limite = self.monotonic() - 60.0
        while pedidos and pedidos[0] <= limite:
            pedidos.popleft()
        return pedidos

    def tokens_no_minuto(self, chave: str) -> int:
        return sum(t for _, t in self._janela(chave))

    def pedidos_no_minuto(self, chave: str) -> int:
        return len(self._pedidos(chave))

    def cabe_no_minuto(self, chave: str, tokens: int) -> bool:
        limite = self.limite_tpm(chave)
        if not limite:
            return True
        return self.tokens_no_minuto(chave) + tokens <= limite

    def cabe_rpm(self, chave: str) -> bool:
        limite = self.limite_rpm(chave)
        return not limite or self.pedidos_no_minuto(chave) < limite

    def cabe_rpd(self, chave: str) -> bool:
        limite = self.limite_rpd(chave)
        return not limite or self.pedidos_do_dia(chave) < limite

    def espera_minuto(self, chave: str, tokens: int) -> float:
        """Segundos até o pedido caber na janela de 60 s (tokens e pedidos por minuto)."""
        espera = 0.0
        limite_rpm = self.limite_rpm(chave)
        if limite_rpm:
            pedidos = self._pedidos(chave)
            if len(pedidos) >= limite_rpm:
                espera = max(espera, pedidos[len(pedidos) - limite_rpm] + 60.0 - self.monotonic())
        limite = self.limite_tpm(chave)
        if not limite:
            return max(0.0, espera)
        if tokens > limite:
            return 60.0
        janela = self._janela(chave)
        sobra = limite - sum(t for _, t in janela)
        agora = self.monotonic()
        for instante, t in janela:
            if sobra >= tokens:
                break
            sobra += t
            if sobra >= tokens:
                return max(0.0, espera, instante + 60.0 - agora)
        return max(espera, 0.0 if sobra >= tokens else 60.0)

    def registrar_envio(self, chave: str, tokens: int) -> None:
        self._uso()[chave] = self._uso().get(chave, 0) + 1
        if self.limite_tpm(chave):
            self._janela(chave).append((self.monotonic(), max(0, int(tokens))))
        if self.limite_rpm(chave):
            self._pedidos(chave).append(self.monotonic())

    # ------------------------------------------------------------------ ordem

    def motivo_fora(self, chave: str, tokens: int) -> str:
        """Por que o slot não entra agora ("" = livre): pausa, ocupado, rpd, rpm ou tpm."""
        if self.pausa(chave) is not None:
            return "pausa"
        if self.ocupado(chave):
            return "ocupado"
        if not self.cabe_rpd(chave):
            return "rpd"
        if not self.cabe_rpm(chave):
            return "rpm"
        if not self.cabe_no_minuto(chave, tokens):
            return "tpm"
        return ""

    def ordenar(self, cadeia: list, tokens: int, *, importante: bool = False) -> tuple[list, list[tuple[object, str]]]:
        """(fila desta chamada, [(tentativa, motivo)] puladas). Cada slot vale por si: sai da fila se
        estiver em pausa, ocupado (concorrência) ou sem folga no minuto/dia, sem esperar. Os livres vão
        pela fração da capacidade do dia já gasta (NARRADOR_PESOS); o 1º slot configurado tem a folga
        NARRADOR_PREFERENCIA. Slots lentos (NARRADOR_LENTOS) vão depois de todos os rápidos livres, qualquer
        que seja o rodízio: continuam na fila como última reserva, mas não gastam o prazo do turno à frente
        de um Flash-Lite que responde em 2-5 s.

        Cartão 439 (dieta): ``importante`` (clímax, fechamento) troca o rodízio pela qualidade do dia: o slot
        livre com mais turnos bons por chamada vai primeiro (empate: a ordem de NARRADOR_PROVEDORES). Lentos
        seguem no fim."""
        pulados: list[tuple[object, str]] = []
        livres = []
        preferido = chave_da_tentativa(cadeia[0]) if cadeia else ""
        for indice, tentativa in enumerate(cadeia):
            chave = chave_da_tentativa(tentativa)
            motivo = self.motivo_fora(chave, tokens)
            if motivo:
                pulados.append((tentativa, motivo))
                continue
            if importante:
                nota = -self.qualidade(chave)
            else:
                nota = self.fracao(chave) - (self.preferencia if chave == preferido else 0.0)
            livres.append((self.lento(chave), nota, indice, tentativa))
        livres.sort(key=lambda item: (item[0], item[1], item[2]))
        return [t for _, _, _, t in livres], pulados

    def espera_estimada(self, cadeia: list, tokens: int) -> float | None:
        """Segundos até algum slot da cadeia voltar (pausa, minuto ou ocupado). None = cadeia vazia."""
        esperas: list[float] = []
        agora = self.relogio()
        for tentativa in cadeia:
            chave = chave_da_tentativa(tentativa)
            p = self.pausa(chave)
            if p is not None:
                esperas.append(max(0.0, p.ate - agora))
            elif not self.cabe_rpd(chave):
                esperas.append(PAUSA_GROQ_DIA)
            elif self.ocupado(chave):
                esperas.append(5.0)
            else:
                esperas.append(self.espera_minuto(chave, tokens))
        return min(esperas) if esperas else None

    # ------------------------------------------------------------------ painel

    def estado_slot(self, chave: str) -> dict:
        """Um slot para o painel: pausa, minuto, dia e ocupação. Sem chave de API."""
        p = self.pausa(chave)
        return {
            "pausaAte": int(p.ate) if p else None,
            "pausaMotivo": p.motivo if p else "",
            "tokensMinuto": self.tokens_no_minuto(chave),
            "limiteMinuto": self.limite_tpm(chave) or None,
            "pedidosMinuto": self.pedidos_no_minuto(chave),
            "limiteRpm": self.limite_rpm(chave) or None,
            "pedidosHoje": self.pedidos_do_dia(chave),
            "limiteRpd": self.limite_rpd(chave) or None,
            "peso": self.peso(chave),
            "ocupadoAgora": self.ocupados.get(chave, 0),
            "concorrencia": self.limite_concorrencia(chave) or None,
            "formatoRuim": self.falhas_de_formato(chave),
        }

    def estado(self, cadeia: list) -> dict[str, dict]:
        """Por provedor (resumo dos slots dele): pausa (só quando todos os slots estão em pausa), tokens
        no minuto somados e o limite por provedor. Sem chave."""
        saida: dict[str, dict] = {}
        for tentativa in cadeia:
            chave = chave_da_tentativa(tentativa)
            prov = tentativa.provedor or provedor_da_chave(chave)
            item = saida.setdefault(prov, {"modelos": [], "pausaAte": None, "pausaMotivo": "",
                                           "tokensMinuto": 0,
                                           "limiteMinuto": int(self._limite(self.tpm, prov, 0) or 0) or None,
                                           "peso": self.peso(prov), "_todos": True})
            p = self.pausa(chave)
            item["tokensMinuto"] += self.tokens_no_minuto(chave)
            item["modelos"].append({"modelo": tentativa.model, "slot": chave,
                                    "pausaAte": int(p.ate) if p else None, "pausaMotivo": p.motivo if p else ""})
            if p is None:
                item["_todos"] = False
        for item in saida.values():
            pausados = [m for m in item["modelos"] if m["pausaAte"]]
            if item.pop("_todos") and pausados:
                primeiro = min(pausados, key=lambda m: m["pausaAte"])
                item["pausaAte"], item["pausaMotivo"] = primeiro["pausaAte"], primeiro["pausaMotivo"]
        return saida
