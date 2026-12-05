"""Lista os modelos que a GEMINI_API_KEY enxerga (endpoint de listagem da API do Google) e marca os slots
gemini: de NARRADOR_PROVEDORES que não aparecem lá. Uso, no servidor (com o .env carregado):

    python scripts/listar_modelos_gemini.py

A chave vai só no cabeçalho x-goog-api-key; nunca é impressa nem gravada.
"""

from __future__ import annotations

import os
import sys

import httpx

URL = "https://generativelanguage.googleapis.com/v1beta/models"


def main() -> int:
    chave = os.environ.get("GEMINI_API_KEY", "").strip()
    if not chave:
        print("GEMINI_API_KEY não está no ambiente.")
        return 1
    nomes: list[str] = []
    pagina = ""
    while True:
        params = {"pageSize": 1000, **({"pageToken": pagina} if pagina else {})}
        resp = httpx.get(URL, params=params, headers={"x-goog-api-key": chave}, timeout=20)
        if resp.status_code != 200:
            print(f"Erro HTTP {resp.status_code} ao listar os modelos.")
            return 1
        dados = resp.json()
        for modelo in dados.get("models", []):
            if "generateContent" in modelo.get("supportedGenerationMethods", []):
                nomes.append(modelo.get("name", "").removeprefix("models/"))
        pagina = dados.get("nextPageToken") or ""
        if not pagina:
            break
    for nome in sorted(nomes):
        print(nome)
    fila = [p.strip() for p in os.environ.get("NARRADOR_PROVEDORES", "").split(",") if p.strip()]
    faltando = [p for p in fila if p.lower().startswith("gemini:") and p.split(":", 1)[1] not in nomes]
    if faltando:
        print("\nSlots do NARRADOR_PROVEDORES que esta chave não enxerga:", ", ".join(faltando))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
