"""Busca de referências públicas no catálogo AniList."""

from __future__ import annotations

import re

import httpx

ANILIST_URL = "https://graphql.anilist.co"
CHARACTER_SEARCH = """
query ($search: String!) {
  Page(page: 1, perPage: 8) {
    characters(search: $search, sort: [SEARCH_MATCH]) {
      id
      name { full native alternative }
      description(asHtml: false)
      media(perPage: 3, sort: POPULARITY_DESC) {
        nodes {
          id
          type
          title { romaji english }
        }
      }
    }
  }
}
"""


class AniListError(RuntimeError):
    """Falha segura ao consultar o catálogo externo."""


async def search_characters(
    query: str,
    client: httpx.AsyncClient | None = None,
) -> list[dict]:
    owns_client = client is None
    active_client = client or httpx.AsyncClient(timeout=8)
    try:
        response = await active_client.post(
            ANILIST_URL,
            json={"query": CHARACTER_SEARCH, "variables": {"search": query}},
            headers={"Accept": "application/json"},
        )
        if response.status_code == 429:
            raise AniListError("O AniList limitou as buscas. Aguarde um pouco e tente novamente.")
        response.raise_for_status()
        payload = response.json()
    except AniListError:
        raise
    except (httpx.HTTPError, ValueError) as exc:
        raise AniListError("Não foi possível consultar o AniList agora.") from exc
    finally:
        if owns_client:
            await active_client.aclose()

    if not isinstance(payload, dict) or payload.get("errors"):
        raise AniListError("O AniList não conseguiu concluir a busca.")

    data = payload.get("data")
    page = data.get("Page") if isinstance(data, dict) else None
    characters = page.get("characters") if isinstance(page, dict) else None
    if not isinstance(characters, list):
        raise AniListError("O AniList retornou uma resposta de busca inválida.")
    results = []
    for character in characters:
        if not isinstance(character, dict) or not character.get("id"):
            continue
        try:
            character_id = int(character["id"])
        except (TypeError, ValueError):
            continue
        if character_id < 1:
            continue
        name_data = character.get("name")
        name = name_data.get("full") if isinstance(name_data, dict) else None
        if not isinstance(name, str) or not name.strip():
            continue
        alternative_names = name_data.get("alternative") or []
        if not isinstance(alternative_names, list):
            alternative_names = []
        searchable_names = [name, name_data.get("native") or "", *alternative_names]
        folded_query = query.casefold()
        if not any(
            isinstance(candidate, str)
            and re.search(rf"(?<!\w){re.escape(folded_query)}(?!\w)", candidate.casefold())
            for candidate in searchable_names
        ):
            continue
        media = []
        media_data = character.get("media")
        nodes = media_data.get("nodes") if isinstance(media_data, dict) else []
        media_nodes = nodes if isinstance(nodes, list) else []
        for item in media_nodes:
            if not isinstance(item, dict):
                continue
            title = item.get("title") or {}
            display_title = title.get("english") or title.get("romaji")
            try:
                media_id = int(item["id"])
            except (KeyError, TypeError, ValueError):
                continue
            if display_title and media_id > 0:
                media.append(
                    {
                        "id": media_id,
                        "tipo": str(item.get("type") or ""),
                        "titulo": str(display_title)[:160],
                    }
                )
        results.append(
            {
                "id": character_id,
                "nome": name.strip()[:160],
                "descricao": str(character.get("description") or "").strip()[:1500],
                "url": f"https://anilist.co/character/{character_id}",
                "obras": media[:3],
            }
        )
    return results[:8]
