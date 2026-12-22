"""Prova de ponta a ponta SEM o Discord: o pipeline do bot contra um servidor do jogo de verdade.

Uso (com o jogo rodando — local ou produção — e o segredo conferindo):
    JOGO_URL=http://127.0.0.1:8123 JOGO_BOT_SEGREDO=... MESA_ID=... .venv/bin/python prova.py

Ele busca as narrações da mesa, quebra em frases, sintetiza cada uma com a voz do jogo e grava os
MP3 em prova/, na ordem — exatamente o que o bot faria antes de tocar na call. A primeira síntese do
Kokoro pode responder "voz_baixando" enquanto o modelo baixa (uma vez só): a prova espera e tenta
de novo, como o bot faz com a frase seguinte.
"""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
from pathlib import Path

from frases import frases_para_falar
from jogo import ClienteJogo, JogoErro

PASTA = Path(__file__).resolve().parent


def _duracao(caminho: Path) -> float:
    saida = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(caminho)],
        capture_output=True, text=True, check=True)
    return float(saida.stdout.strip())


async def _falar_com_espera(jogo: ClienteJogo, frase: str) -> bytes:
    for _ in range(60):  # até ~5 min: o download do modelo do Kokoro, na primeira vez
        try:
            return await jogo.falar(frase)
        except JogoErro as erro:
            if "voz_baixando" not in str(erro) and "503" not in str(erro):
                raise
            await asyncio.sleep(5)
    raise JogoErro("a voz não ficou pronta a tempo")


async def main() -> None:
    jogo = ClienteJogo(os.environ.get("JOGO_URL") or "http://127.0.0.1:8123",
                       os.environ.get("JOGO_BOT_SEGREDO", ""),
                       os.environ.get("VOZ_MOTOR") or "kokoro",
                       os.environ.get("VOZ_NOME") or "santa_narrador")
    mesa = os.environ.get("MESA_ID") or "mesa-prova"
    mensagens, ultimo = await jogo.narracoes_novas(mesa, 0)
    print(f"mesa {mesa}: {len(mensagens)} narrações (ultimoId={ultimo})")
    destino = PASTA / "prova"
    destino.mkdir(exist_ok=True)
    numero = 0
    for mensagem in mensagens:
        for frase in frases_para_falar(mensagem["texto"]):
            numero += 1
            mp3 = await _falar_com_espera(jogo, frase)
            caminho = destino / f"{numero:02d}.mp3"
            caminho.write_bytes(mp3)
            print(f"  [{numero:02d}] {len(mp3)} bytes, {_duracao(caminho):.1f}s — {frase[:70]}")
    await jogo.fechar()
    print(f"prova gravada em {destino} ({numero} frases)")


if __name__ == "__main__":
    asyncio.run(main())
