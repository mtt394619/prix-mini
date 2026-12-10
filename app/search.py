import json
import re
from typing import Any

import httpx

from . import config

INSTRUCTIONS = (
    "Tu es un comparateur de prix. Pour l'objet demandé, tu cherches sur le web les"
    " meilleures offres actuellement disponibles en France sur les sites"
    f" {', '.join(config.SITES)} (et sites officiels si pertinent),"
    " en distinguant les offres NEUVES et les offres D'OCCASION."
    " Réponds UNIQUEMENT avec un objet JSON valide, sans texte autour, au format :"
    ' {"new": [{"title": "...", "price": 12.34, "site": "ebay.fr", "url": "https://..."}],'
    ' "used": [{"title": "...", "price": 12.34, "site": "leboncoin.fr", "url": "https://..."}]}'
    f" Maximum {config.MAX_OFFERS_PER_CONDITION} offres par liste, triées par prix croissant."
    " Les prix sont en euros (nombre, sans symbole). Chaque offre doit avoir une URL réelle"
    " vers l'annonce ou la page produit. N'invente aucune offre : si tu ne trouves rien pour"
    ' une catégorie, mets une liste vide. Écarte les accessoires, coques et pièces détachées'
    " sans rapport avec l'objet recherché."
)


def extract_json_text(content: list[dict[str, Any]] | str) -> str:
    if isinstance(content, str):
        return content
    return "".join(
        chunk.get("text", "") for chunk in content if isinstance(chunk, dict) and chunk.get("type") == "text"
    )


def parse_offers_text(text: str) -> dict[str, list[dict]]:
    text = text.strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return {"new": [], "used": []}
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return {"new": [], "used": []}
    result = {}
    for key in ("new", "used"):
        offers = data.get(key) if isinstance(data, dict) else None
        result[key] = normalize_offers(offers if isinstance(offers, list) else [])
    return result


def normalize_offers(raw: list[Any]) -> list[dict]:
    offers = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip()
        url = str(item.get("url") or "").strip()
        site = str(item.get("site") or "").strip()
        price = item.get("price")
        if not title or not url.startswith("http"):
            continue
        if not isinstance(price, (int, float)) or isinstance(price, bool) or price <= 0:
            continue
        if not site:
            match = re.match(r"https?://(?:www\.)?([^/]+)", url)
            site = match.group(1) if match else "web"
        offers.append(
            {
                "title": title[:300],
                "price": round(float(price), 2),
                "site": site[:120],
                "url": url,
            }
        )
    offers.sort(key=lambda o: o["price"])
    return offers[: config.MAX_OFFERS_PER_CONDITION]


async def search_offers(query: str) -> dict[str, list[dict]]:
    if not config.MISTRAL_API_KEY:
        raise RuntimeError("MISTRAL_API_KEY n'est pas configurée.")
    payload = {
        "model": config.MISTRAL_MODEL,
        "instructions": INSTRUCTIONS,
        "inputs": [
            {
                "role": "user",
                "content": f"Trouve les meilleures offres neuves et d'occasion pour : {query}",
            }
        ],
        "tools": [{"type": "web_search"}],
        "stream": False,
    }
    headers = {
        "Authorization": f"Bearer {config.MISTRAL_API_KEY}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    async with httpx.AsyncClient(timeout=180) as client:
        response = await client.post(
            f"{config.MISTRAL_BASE_URL}/v1/conversations",
            json=payload,
            headers=headers,
        )
        response.raise_for_status()
        data = response.json()
    text = ""
    for output in data.get("outputs", []):
        if output.get("type") == "message.output":
            text += extract_json_text(output.get("content", ""))
    return parse_offers_text(text)
