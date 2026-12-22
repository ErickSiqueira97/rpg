"""Descoberta e prova de presença do bot do Discord (uso único, manual).

Subcomandos:
    listar    — faz login, lista os servidores que o bot enxerga e os canais de voz
                (nome + id) de cada um. Não entra em canal nenhum.
    presenca  — faz login, entra no canal de voz configurado no .env
                (DISCORD_CANAL_VOZ_ID) por alguns segundos, sem tocar áudio, e sai.

O token é lido do .env ao lado deste arquivo e nunca é impresso.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

import aiohttp
import discord
from dotenv import load_dotenv

PASTA = Path(__file__).resolve().parent
load_dotenv(PASTA / ".env")

TOKEN = os.environ.get("DISCORD_TOKEN", "").strip()
CANAL_VOZ_ID = int(os.environ.get("DISCORD_CANAL_VOZ_ID") or 0)
# Nesta VM a saída é só pelo proxy HTTP do ambiente; sem ele, o discord.py tenta
# conexão direta e morre no TLS. Em máquina com saída direta, a variável não
# existe e o proxy fica None. (O valor nunca é impresso.)
PROXY = (os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
         or os.environ.get("ALL_PROXY") or os.environ.get("all_proxy") or None)

if not discord.opus.is_loaded():
    try:
        discord.opus.load_opus("libopus.so.0")
    except Exception as erro:  # noqa: BLE001
        print(f"aviso: libopus não carregou: {erro}")


async def listar() -> None:
    cliente = discord.Client(intents=discord.Intents.default(), proxy=PROXY)

    @cliente.event
    async def on_ready() -> None:
        try:
            print(f"login ok: {cliente.user} (id {cliente.user.id})")
            for guild in cliente.guilds:
                canais = [
                    {
                        "id": canal.id,
                        "nome": canal.name,
                        "categoria": canal.category.name if canal.category else None,
                        "membros_agora": len(canal.members),
                    }
                    for canal in guild.voice_channels
                ]
                print(json.dumps(
                    {"guild_id": guild.id, "guild_nome": guild.name,
                     "membros": guild.member_count, "canais_voz": canais},
                    ensure_ascii=False))
        finally:
            await cliente.close()

    await cliente.start(TOKEN)


async def listar_rest() -> None:
    """Descoberta só por REST (sem gateway): lista servidores e canais de voz.

    Serve quando o websocket do gateway não atravessa o proxy da VM — a API REST
    atravessa. Usa o token do bot direto nas rotas oficiais.
    """
    import aiohttp as _aiohttp  # já importado no topo; mantido pelo fluxo REST

    base = "https://discord.com/api/v10"
    headers = {"Authorization": f"Bot {TOKEN}"}
    async with aiohttp.ClientSession(headers=headers) as sessao:
        async with sessao.get(f"{base}/users/@me", proxy=PROXY) as resp:
            eu = await resp.json()
            print(f"login REST ok: {eu.get('username')}#{eu.get('discriminator')} (id {eu.get('id')})")
        async with sessao.get(f"{base}/users/@me/guilds", proxy=PROXY) as resp:
            guilds = await resp.json()
        for guild in guilds:
            async with sessao.get(f"{base}/guilds/{guild['id']}/channels", proxy=PROXY) as resp:
                canais = await resp.json()
            voz = [
                {"id": c["id"], "nome": c["name"],
                 "categoria_id": c.get("parent_id")}
                for c in canais if c.get("type") == 2
            ]
            categorias = {c["id"]: c["name"] for c in canais if c.get("type") == 4}
            for canal in voz:
                canal["categoria"] = categorias.get(canal["categoria_id"])
            print(json.dumps(
                {"guild_id": int(guild["id"]), "guild_nome": guild["name"],
                 "canais_voz": [{**c, "id": int(c["id"])} for c in voz]},
                ensure_ascii=False))


def _normalizar_conexao_101() -> None:
    """Contorno só desta prova (não entra no bot.py): o proxy desta VM devolve o
    101 do websocket com o cabeçalho 'Connection: upgrade, close', e o aiohttp
    3.14 exige exatamente 'upgrade' — sem normalizar, ele rejeita o handshake
    ('Invalid connection header') mesmo com o túnel funcionando (provado via
    curl: o 101 e o Hello do gateway chegam). Normaliza o cabeçalho nas
    respostas 101 dentro deste processo."""
    original = aiohttp.ClientSession._request

    async def enrolado(self, method, url, **kwargs):  # noqa: ANN001, ANN202
        resp = await original(self, method, url, **kwargs)
        conexao = resp.headers.get("Connection", "")
        if resp.status == 101 and "upgrade" in conexao.lower():
            # No aiohttp 3.14 os cabeçalhos da resposta são proxies imutáveis;
            # troca-se o objeto inteiro por uma cópia mutável já normalizada.
            from multidict import CIMultiDict

            novos = CIMultiDict(resp.headers)
            novos["Connection"] = "upgrade"
            resp._headers = novos
        return resp

    aiohttp.ClientSession._request = enrolado  # type: ignore[method-assign]


async def presenca() -> None:
    _normalizar_conexao_101()
    if not CANAL_VOZ_ID:
        print("DISCORD_CANAL_VOZ_ID vazio no .env — rode a descoberta antes.")
        sys.exit(2)
    cliente = discord.Client(intents=discord.Intents.default(), proxy=PROXY)

    @cliente.event
    async def on_ready() -> None:
        voz = None
        try:
            canal = cliente.get_channel(CANAL_VOZ_ID)
            if not isinstance(canal, discord.VoiceChannel):
                print(f"canal {CANAL_VOZ_ID} não é um canal de voz visível para o bot")
                return
            print(f"entrando no canal de voz '{canal.name}' ({canal.id}) "
                  f"do servidor '{canal.guild.name}' ({canal.guild.id})", flush=True)
            try:
                voz = await canal.connect(timeout=90.0, reconnect=False)
            except Exception as erro:  # noqa: BLE001 - a prova registra o estágio da falha
                print(f"FALHA na conexão de voz: {type(erro).__name__}: {erro}", flush=True)
                return
            print(f"conectado: {voz.is_connected()}; aguardando 5s em silêncio (sem tocar áudio)",
                  flush=True)
            await asyncio.sleep(5)
        finally:
            if voz is not None:
                await voz.disconnect()
                print("desconectado do canal de voz", flush=True)
            await cliente.close()

    await cliente.start(TOKEN)


if __name__ == "__main__":
    comando = sys.argv[1] if len(sys.argv) > 1 else "listar"
    if not TOKEN:
        print("DISCORD_TOKEN vazio no .env.")
        sys.exit(2)
    if comando == "listar":
        asyncio.run(listar())
    elif comando == "listar-rest":
        asyncio.run(listar_rest())
    else:
        asyncio.run(presenca())
