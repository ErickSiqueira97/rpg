"""Fila inteligente do narrador: pausa por provedor, rodízio ponderado e limite de tokens por minuto.

RELATORIO-AJUSTES.md, "Fila de provedores". Tudo em memória (um processo só): reiniciar o servidor
esquece as pausas, e o primeiro pedido a um provedor esgotado volta a pausá-lo (custa 1 chamada).

- **Pausa**: um provedor que respondeu cota (429/402) fica fora da fila até a próxima janela:
  Retry-After quando o provedor manda; limite diário até o reset (Gemini 05:00 de Brasília, OpenRouter e
  Cloudflare 21:00 de Brasília, Groq pelo tempo que ele mesmo informa, Hugging Face no 1º dia do mês,
  porque os créditos grátis são mensais). Sem pista nenhuma: 60 s (limite por minuto). Chave recusada ou
  modelo inexistente: 15 min (não adianta insistir a cada turno).
- **Rodízio**: a ordem de cada pedido vem da fração da capacidade diária já gasta (NARRADOR_PESOS):
  quem gastou menos vai primeiro, então todos acabam perto da mesma hora em vez de um esgotar e os
  outros ficarem parados. O 1º provedor da fila (Gemini) tem uma folga (NARRADOR_PREFERENCIA).
- **Tokens por minuto**: antes de mandar, a entrada estimada + o max_tokens do pedido entram numa janela
  de 60 s por provedor (NARRADOR_TPM, Groq 8.000 por padrão). Se não couber, vai direto ao próximo.

A pausa é por modelo (o Gemini tem cota separada por modelo); o rodízio e os tokens/minuto, por provedor.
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

# Turnos por dia que cada conta grátis aguenta, estimados (peso do rodízio; ajuste em NARRADOR_PESOS).
# Groq gpt-oss-120b: 200 mil tokens/dia ÷ ~1.800 por turno. OpenRouter :free sem crédito: 50 pedidos/dia.
# Cloudflare: 10 mil neurônios/dia, Llama 8B fast ~17 por turno. Hugging Face: créditos mensais pequenos.
PESOS_PADRAO = {"gemini": 250, "groq": 100, "huggingface": 10, "openrouter": 50, "cloudflare": 300}
PESO_SEM_CONFIG = 100
TPM_PADRAO = {"groq": 8000}

# Reset diário em hora UTC (05:00 e 21:00 de Brasília = 08:00 e 00:00 UTC).
RESET_UTC = {"gemini": 8, "openrouter": 0, "cloudflare": 0}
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
    """"gemini:250, groq:100" -> {"gemini": 250.0, "groq": 100.0}, por cima dos padrões. Item ruim é ignorado."""
    mapa = dict(padrao)
    for parte in (texto or "").split(","):
        nome, _, valor = parte.partition(":")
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
    motivo: str  # cota_minuto | cota_diaria | chave | modelo


class FilaProvedores:
    def __init__(self, settings, *, relogio: Callable[[], float] = time.time,
                 monotonic: Callable[[], float] = time.monotonic, dia: Callable[[], str] | None = None):
        self.pesos = ler_mapa(getattr(settings, "narrador_pesos", ""), PESOS_PADRAO)
        self.tpm = ler_mapa(getattr(settings, "narrador_tpm", ""), TPM_PADRAO)
        self.preferencia = max(0.0, float(getattr(settings, "narrador_preferencia", 0.25) or 0.0))
        self.relogio = relogio
        self.monotonic = monotonic
        self.dia = dia or (lambda: time.strftime("%Y-%m-%d"))
        self.pausas: dict[str, Pausa] = {}  # por modelo
        self.janela: dict[str, deque] = {}  # por provedor: (monotonic, tokens)
        self.uso: dict[str, int] = {}  # chamadas do dia por provedor (rodízio)
        self._dia_uso = ""
        # Uso do dia guardado no banco (sobrevive a reinício): dia -> {provedor: chamadas}.
        self.carregar_uso: Callable[[str], dict[str, int]] | None = None

    # ------------------------------------------------------------------ uso do dia (rodízio)

    def _uso(self) -> dict[str, int]:
        hoje = self.dia()
        if hoje != self._dia_uso:
            self._dia_uso = hoje
            self.uso = {}
            if self.carregar_uso is not None:
                try:
                    self.uso = {k: int(v) for k, v in (self.carregar_uso(hoje) or {}).items()}
                except Exception:  # o banco nunca derruba um turno
                    self.uso = {}
        return self.uso

    def fracao(self, provedor: str) -> float:
        peso = self.pesos.get(provedor, PESO_SEM_CONFIG)
        if peso <= 0:
            return float("inf")  # peso 0: só entra se todos os outros estiverem fora
        return self._uso().get(provedor, 0) / peso

    # ------------------------------------------------------------------ pausa

    def pausa(self, modelo: str) -> Pausa | None:
        p = self.pausas.get(modelo)
        if p is None:
            return None
        if p.ate <= self.relogio():
            self.pausas.pop(modelo, None)
            return None
        return p

    def pausar(self, modelo: str, segundos: float, motivo: str) -> None:
        ate = self.relogio() + max(1.0, segundos)
        atual = self.pausas.get(modelo)
        if atual is None or atual.ate < ate:
            self.pausas[modelo] = Pausa(ate, motivo)

    def pausar_ate(self, modelo: str, ate: float, motivo: str) -> None:
        self.pausar(modelo, ate - self.relogio(), motivo)

    def registrar_falha(self, provedor: str, modelo: str, motivo: str, texto: str = "",
                        retry_after: float | None = None) -> None:
        """Decide a pausa depois de uma falha. ``texto`` é o erro já em minúsculas, sem chave."""
        agora = self.relogio()
        if motivo in {"chave", "modelo"}:
            self.pausar(modelo, PAUSA_CHAVE, motivo)
            return
        if motivo != "cota":
            return
        diario = any(m in texto for m in MARCAS_DIARIAS.get(provedor, ()))
        if provedor == "huggingface" and (diario or "402" in texto):
            self.pausar_ate(modelo, proximo_mes_utc(agora), "cota_mensal")
            return
        if diario and provedor in RESET_UTC:
            self.pausar_ate(modelo, proximo_reset_utc(agora, RESET_UTC[provedor]), "cota_diaria")
            return
        espera = retry_after if retry_after is not None else espera_no_texto(texto)
        if diario:  # Groq (janela móvel): o próprio provedor diz quanto falta
            self.pausar(modelo, espera if espera is not None else PAUSA_GROQ_DIA, "cota_diaria")
            return
        self.pausar(modelo, espera if espera is not None else PAUSA_SEM_PISTA, "cota_minuto")

    # ------------------------------------------------------------------ tokens por minuto

    def _janela(self, provedor: str) -> deque:
        janela = self.janela.setdefault(provedor, deque())
        limite = self.monotonic() - 60.0
        while janela and janela[0][0] <= limite:
            janela.popleft()
        return janela

    def tokens_no_minuto(self, provedor: str) -> int:
        return sum(t for _, t in self._janela(provedor))

    def cabe_no_minuto(self, provedor: str, tokens: int) -> bool:
        limite = self.tpm.get(provedor)
        if not limite:
            return True
        return self.tokens_no_minuto(provedor) + tokens <= limite

    def espera_minuto(self, provedor: str, tokens: int) -> float:
        """Segundos até o pedido caber na janela de 60 s."""
        limite = self.tpm.get(provedor)
        if not limite or tokens > limite:
            return 60.0 if limite else 0.0
        janela = self._janela(provedor)
        sobra = limite - sum(t for _, t in janela)
        agora = self.monotonic()
        for instante, t in janela:
            if sobra >= tokens:
                break
            sobra += t
            espera = instante + 60.0 - agora
            if sobra >= tokens:
                return max(0.0, espera)
        return 0.0 if sobra >= tokens else 60.0

    def registrar_envio(self, provedor: str, tokens: int) -> None:
        self._uso()[provedor] = self._uso().get(provedor, 0) + 1
        if self.tpm.get(provedor):
            self._janela(provedor).append((self.monotonic(), max(0, int(tokens))))

    # ------------------------------------------------------------------ ordem

    def ordenar(self, cadeia: list, tokens: int) -> tuple[list, list[tuple[object, str]]]:
        """(fila desta chamada, [(tentativa, motivo)] puladas). Mantém juntos os modelos de um provedor,
        na ordem configurada; os provedores vão pela fração da capacidade gasta hoje."""
        grupos: dict[str, list] = {}
        ordem: list[str] = []
        pulados: list[tuple[object, str]] = []
        for tentativa in cadeia:
            prov = tentativa.provedor or tentativa.model.split("/", 1)[0]
            if prov not in grupos:
                grupos[prov] = []
                ordem.append(prov)
            if self.pausa(tentativa.model) is not None:
                pulados.append((tentativa, "pausa"))
                continue
            grupos[prov].append(tentativa)
        preferido = ordem[0] if ordem else ""
        livres = []
        for indice, prov in enumerate(ordem):
            if not grupos[prov]:
                continue
            if not self.cabe_no_minuto(prov, tokens):
                pulados.extend((t, "tpm") for t in grupos[prov])
                continue
            nota = self.fracao(prov) - (self.preferencia if prov == preferido else 0.0)
            livres.append((nota, indice, prov))
        livres.sort()
        return [t for _, _, prov in livres for t in grupos[prov]], pulados

    def espera_estimada(self, cadeia: list, tokens: int) -> float | None:
        """Segundos até algum provedor da cadeia voltar (pausa ou janela de tokens). None = cadeia vazia."""
        esperas: list[float] = []
        agora = self.relogio()
        for tentativa in cadeia:
            prov = tentativa.provedor or tentativa.model.split("/", 1)[0]
            p = self.pausa(tentativa.model)
            esperas.append(max(0.0, p.ate - agora) if p else self.espera_minuto(prov, tokens))
        return min(esperas) if esperas else None

    # ------------------------------------------------------------------ painel

    def estado(self, cadeia: list) -> dict[str, dict]:
        """Por provedor: pausa (até quando, epoch, e motivo) e tokens no minuto. Sem chave."""
        saida: dict[str, dict] = {}
        for tentativa in cadeia:
            prov = tentativa.provedor or tentativa.model.split("/", 1)[0]
            item = saida.setdefault(prov, {"modelos": [], "pausaAte": None, "pausaMotivo": "",
                                           "tokensMinuto": self.tokens_no_minuto(prov),
                                           "limiteMinuto": int(self.tpm.get(prov) or 0) or None,
                                           "peso": self.pesos.get(prov, PESO_SEM_CONFIG),
                                           "_todos": True})
            p = self.pausa(tentativa.model)
            item["modelos"].append({"modelo": tentativa.model, "pausaAte": int(p.ate) if p else None,
                                    "pausaMotivo": p.motivo if p else ""})
            if p is None:
                item["_todos"] = False
        for item in saida.values():
            pausados = [m for m in item["modelos"] if m["pausaAte"]]
            if item.pop("_todos") and pausados:
                primeiro = min(pausados, key=lambda m: m["pausaAte"])
                item["pausaAte"], item["pausaMotivo"] = primeiro["pausaAte"], primeiro["pausaMotivo"]
        return saida
