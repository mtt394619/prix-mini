import json

from app.search import normalize_offers, parse_offers_text

RAW_REPLY = """Voici les résultats :
```json
{
  "new": [
    {"title": "iPhone 15 128 Go", "price": 789.99, "site": "amazon.fr", "url": "https://www.amazon.fr/dp/ABC123"},
    {"title": "Offre sans URL", "price": 100, "site": "ebay.fr", "url": ""},
    {"title": "Prix invalide", "price": "gratis", "site": "ebay.fr", "url": "https://ebay.fr/x"},
    {"title": "iPhone 15 128 Go - Revered", "price": 749, "site": "ebay.fr", "url": "https://www.ebay.fr/itm/456"}
  ],
  "used": [
    {"title": "iPhone 15 occasion", "price": 610.5, "site": "leboncoin.fr", "url": "https://www.leboncoin.fr/ad/1"},
    {"title": "iPhone 15 occasion 2", "price": 599, "site": "ebay.fr", "url": "https://www.ebay.fr/itm/789"}
  ],
  "extra": "ignore"
}
```
Bonne chance !"""

NO_JSON = "Désolé, je n'ai trouvé aucune offre pour cet objet."


def test_parse_offers_text_extracts_and_sorts():
    result = parse_offers_text(RAW_REPLY)
    new_prices = [o["price"] for o in result["new"]]
    used_prices = [o["price"] for o in result["used"]]
    assert new_prices == sorted(new_prices)
    assert used_prices == sorted(used_prices)
    assert [o["price"] for o in result["new"]] == [749.0, 789.99]
    assert all(o["url"].startswith("http") for o in result["new"] + result["used"])


def test_parse_offers_text_without_json():
    assert parse_offers_text(NO_JSON) == {"new": [], "used": []}


def test_parse_offers_text_with_fenced_json_only():
    text = '```json\n{"new": [], "used": []}\n```'
    assert parse_offers_text(text) == {"new": [], "used": []}


def test_normalize_offers_fills_site_from_url():
    offers = normalize_offers(
        [{"title": "Vélo", "price": 199.999, "url": "https://www.ebay.fr/itm/1"}]
    )
    assert offers == [
        {"title": "Vélo", "price": 200.0, "site": "ebay.fr", "url": "https://www.ebay.fr/itm/1"}
    ]


def test_normalize_offers_rejects_bad_entries():
    offers = normalize_offers(
        [
            "not a dict",
            {"title": "", "price": 10, "url": "https://a.fr"},
            {"title": "x", "price": -5, "url": "https://a.fr"},
            {"title": "x", "price": True, "url": "https://a.fr"},
            {"title": "ok", "price": 12.5, "url": "https://a.fr/x"},
        ]
    )
    assert len(offers) == 1
    assert offers[0]["title"] == "ok"
    assert isinstance(offers[0]["price"], float)


def test_json_round_trip():
    payload = {
        "new": [{"title": "t", "price": 1.0, "site": "s", "url": "https://u"}],
        "used": [],
    }
    assert json.loads(json.dumps(payload)) == payload
