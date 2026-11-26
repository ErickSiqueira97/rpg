import json

import httpx
import pytest

from app.anilist import search_characters


@pytest.mark.asyncio
async def test_anilist_character_search_normalizes_reference_data():
    async def handler(request):
        body = json.loads(request.content)
        assert body["variables"] == {"search": "Luffy"}
        return httpx.Response(
            200,
            json={
                "data": {
                    "Page": {
                        "characters": [
                            {
                                "id": 40,
                                "name": {
                                    "full": "Luffy Monkey",
                                    "native": "モンキー・D・ルフィ",
                                    "alternative": ["Straw Hat Luffy"],
                                },
                                "description": "A pirate searching for adventure.",
                                "siteUrl": "https://anilist.co/character/40",
                                "media": {
                                    "nodes": [
                                        {
                                            "id": 21,
                                            "type": "ANIME",
                                            "title": {"english": "One Piece", "romaji": "One Piece"},
                                        }
                                    ]
                                },
                            },
                            {
                                "id": 41489,
                                "name": {
                                    "full": "Youko Morinomiya",
                                    "native": "森ノ宮羊子",
                                    "alternative": ["Fluffy"],
                                },
                                "media": {"nodes": []},
                            },
                        ]
                    }
                }
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        results = await search_characters("Luffy", client=client)

    assert results == [
        {
            "id": 40,
            "nome": "Luffy Monkey",
            "descricao": "A pirate searching for adventure.",
            "url": "https://anilist.co/character/40",
            "obras": [{"id": 21, "tipo": "ANIME", "titulo": "One Piece"}],
        }
    ]
