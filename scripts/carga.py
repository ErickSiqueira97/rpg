"""Uso: python scripts/carga.py [jogadores]
       python scripts/carga.py --provedores [jogadores] [--reserva]

Sem --provedores, o narrador é falso: mede se o servidor aguenta muitos jogadores ao mesmo tempo (cadastro,
ficha, saga, dois turnos, leitura da memória).

Com --provedores (cartão 366), sobe o app com o roteador e a fila de verdade e provedores grátis SIMULADOS com os
limites das contas grátis (app/carga_provedores.py). Mostra quantos turnos a IA narrou, quantos a reserva do motor
fechou e quantos foram recusados com o aviso de limite, e as chamadas e os 429 por slot. --reserva liga a rota de
reserva paga simulada (NARRADOR_ROTA_RESERVA=paga). Nada sai para a rede.
"""

from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.carga import simular


def main() -> None:
    argumentos = [a for a in sys.argv[1:] if not a.startswith("--")]
    jogadores = int(argumentos[0]) if argumentos else 100
    if "--provedores" in sys.argv:
        from app.carga_provedores import CHAVE_PAGA_FALSA, PAGO_SIMULADO, simular_provedores

        logging.getLogger("uvicorn.error").setLevel(logging.ERROR)
        extra = {}
        if "--reserva" in sys.argv:
            extra = dict(paid_api_key=CHAVE_PAGA_FALSA, paid_model=PAGO_SIMULADO, narrador_rota_reserva="paga",
                         narrador_rota_reserva_por_dia=10_000)
        print(asyncio.run(simular_provedores(jogadores, **extra)).resumo())
        return
    result = asyncio.run(simular(jogadores))
    print(
        f"ok={result.ok}/{result.jogadores} falhas={result.falhas} "
        f"p50={result.p50_ms:.0f}ms p95={result.p95_ms:.0f}ms max={result.max_ms:.0f}ms"
    )


if __name__ == "__main__":
    main()
