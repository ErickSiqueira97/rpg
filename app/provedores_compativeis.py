"""Cartão 439, item 2: adaptador genérico dos provedores compatíveis com a OpenAI, dirigido por configuração.

Cada provedor é uma linha de ``app/dados/provedores_compativeis.json``: URL base, variável da chave, modelo, peso do
rodízio e teto diário. Nada de código por provedor. A chamada usa o caminho ``openai/<modelo>`` + ``api_base`` do
LiteLLM, o mesmo que o Hugging Face e o Z.ai já usam.

Desligado por padrão: o slot só entra na fila do narrador se o nome estiver em NARRADOR_PROVEDORES **e** a chave
estiver definida. Linha com estado ``fora`` nunca gera slot.

Este módulo só usa a biblioteca padrão, porque ``app.config`` o importa para ler as chaves.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ARQUIVO = Path(__file__).resolve().parent / "dados" / "provedores_compativeis.json"

ESTADOS = ("pronto", "fora")
TIPOS = ("gratis", "credito", "trial")
_NOME = re.compile(r"^[a-z][a-z0-9]{1,19}$")
_ENV = re.compile(r"^[A-Z][A-Z0-9_]{2,63}$")
# Nomes que já têm adaptador próprio em app/llm_provedores.py: o catálogo não pode sombreá-los.
RESERVADOS = frozenset({"gemini", "groq", "huggingface", "openrouter", "cloudflare", "zai", "fake", "deepseek"})


class CatalogoInvalido(ValueError):
    """Linha ruim no catálogo. A mensagem diz qual linha e por quê, sem chave."""


@dataclass(frozen=True)
class ProvedorCompativel:
    nome: str
    rotulo: str
    estado: str
    tipo: str = ""
    base: str = ""
    chave_env: str = ""
    modelo: str = ""
    peso: float = 0.0
    teto_dia: int = 0
    rpm: int = 0
    conferir: bool = False
    motivo: str = ""
    nota: str = ""

    @property
    def fora(self) -> bool:
        return self.estado == "fora"

    @property
    def env_base(self) -> str:
        return f"LLM_{self.nome.upper()}_BASE"

    @property
    def env_modelo(self) -> str:
        return f"LLM_{self.nome.upper()}_MODEL"


def _linha(bruta: dict, indice: int) -> ProvedorCompativel:
    if not isinstance(bruta, dict):
        raise CatalogoInvalido(f"linha {indice}: não é um objeto")
    nome = str(bruta.get("nome") or "").strip()
    onde = f"linha {indice} ({nome or '?'})"
    if not _NOME.match(nome):
        raise CatalogoInvalido(f"{onde}: nome precisa ser minúsculo, sem espaço nem ':' ou '/'")
    if nome in RESERVADOS:
        raise CatalogoInvalido(f"{onde}: nome reservado a um adaptador próprio")
    estado = str(bruta.get("estado") or "")
    if estado not in ESTADOS:
        raise CatalogoInvalido(f"{onde}: estado precisa ser um de {ESTADOS}")
    rotulo = str(bruta.get("rotulo") or "").strip() or nome
    if estado == "fora":
        motivo = str(bruta.get("motivo") or "").strip()
        if not motivo:
            raise CatalogoInvalido(f"{onde}: provedor fora precisa de motivo")
        return ProvedorCompativel(nome=nome, rotulo=rotulo, estado=estado, motivo=motivo)
    return _linha_pronta(bruta, onde, nome, rotulo)


def _numeros(bruta: dict, onde: str) -> tuple[float, int, int]:
    """(peso, teto_dia, rpm) validados: peso conservador, teto obrigatório, rpm não negativo."""
    try:
        peso = float(bruta.get("peso"))
        teto = int(bruta.get("teto_dia"))
        rpm = int(bruta.get("rpm") or 0)
    except (TypeError, ValueError):
        raise CatalogoInvalido(f"{onde}: peso, teto_dia e rpm precisam ser números") from None
    # Peso conservador: nenhum slot novo passa do Groq (100) antes de provar turnos bons em produção.
    if not 0 < peso <= 100:
        raise CatalogoInvalido(f"{onde}: peso precisa ficar entre 0 e 100 (conservador)")
    if teto <= 0:
        raise CatalogoInvalido(f"{onde}: todo slot novo precisa de teto diário (teto_dia > 0)")
    if rpm < 0:
        raise CatalogoInvalido(f"{onde}: rpm não pode ser negativo")
    return peso, teto, rpm


def _linha_pronta(bruta: dict, onde: str, nome: str, rotulo: str) -> ProvedorCompativel:
    base = str(bruta.get("base") or "").strip().rstrip("/")
    if not base.startswith("https://"):
        raise CatalogoInvalido(f"{onde}: base precisa ser https://")
    chave_env = str(bruta.get("chave_env") or "").strip()
    if not _ENV.match(chave_env):
        raise CatalogoInvalido(f"{onde}: chave_env precisa ser o nome de uma variável de ambiente")
    modelo = str(bruta.get("modelo") or "").strip()
    if not modelo:
        raise CatalogoInvalido(f"{onde}: falta o modelo")
    tipo = str(bruta.get("tipo") or "")
    if tipo not in TIPOS:
        raise CatalogoInvalido(f"{onde}: tipo precisa ser um de {TIPOS}")
    peso, teto, rpm = _numeros(bruta, onde)
    return ProvedorCompativel(nome=nome, rotulo=rotulo, estado="pronto", tipo=tipo, base=base, chave_env=chave_env,
                              modelo=modelo, peso=peso, teto_dia=teto, rpm=rpm,
                              conferir=bool(bruta.get("conferir")), nota=str(bruta.get("nota") or ""))


def ler_catalogo(texto: str) -> dict[str, ProvedorCompativel]:
    """JSON do catálogo -> {nome: provedor}, validado. Erro de qualquer linha recusa o catálogo inteiro."""
    try:
        dados = json.loads(texto)
    except json.JSONDecodeError as exc:
        raise CatalogoInvalido(f"JSON inválido: {exc.msg} (linha {exc.lineno})") from None
    linhas = dados.get("provedores") if isinstance(dados, dict) else None
    if not isinstance(linhas, list):
        raise CatalogoInvalido("falta a lista 'provedores'")
    saida: dict[str, ProvedorCompativel] = {}
    envs: set[str] = set()
    for indice, bruta in enumerate(linhas, 1):
        item = _linha(bruta, indice)
        if item.nome in saida:
            raise CatalogoInvalido(f"linha {indice} ({item.nome}): nome repetido")
        if item.chave_env and item.chave_env in envs:
            raise CatalogoInvalido(f"linha {indice} ({item.nome}): chave_env repetida")
        envs.add(item.chave_env)
        saida[item.nome] = item
    return saida


@lru_cache(maxsize=1)
def catalogo() -> dict[str, ProvedorCompativel]:
    """O catálogo do repositório, lido uma vez."""
    return ler_catalogo(ARQUIVO.read_text(encoding="utf-8"))


def prontos() -> tuple[ProvedorCompativel, ...]:
    return tuple(p for p in catalogo().values() if not p.fora)


def pesos_padrao() -> dict[str, float]:
    return {p.nome: p.peso for p in prontos()}


def tetos_padrao() -> dict[str, float]:
    return {p.nome: float(p.teto_dia) for p in prontos()}


def rpm_padrao() -> dict[str, float]:
    return {p.nome: float(p.rpm) for p in prontos() if p.rpm}


def ler_do_ambiente(get) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    """(chaves, bases, modelos) por nome de provedor, lidos com ``get(nome_da_env)``. Só entra o que está
    definido; a base e o modelo do catálogo valem quando a env está vazia."""
    chaves: dict[str, str] = {}
    bases: dict[str, str] = {}
    modelos: dict[str, str] = {}
    for p in prontos():
        chave = (get(p.chave_env) or "").strip()
        if chave:
            chaves[p.nome] = chave
        base = (get(p.env_base) or "").strip().rstrip("/")
        if base:
            bases[p.nome] = base
        modelo = (get(p.env_modelo) or "").strip()
        if modelo:
            modelos[p.nome] = modelo
    return chaves, bases, modelos
