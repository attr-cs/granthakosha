"""Shared helpers for the cosmogony data modules."""
from __future__ import annotations


def sb(*refs: str) -> list[str]:
    return [f"https://vedabase.cc/sb/{r.replace('.', '/')}/" for r in refs]


def wk(*titles: str) -> list[str]:
    return [f"https://en.wikipedia.org/wiki/{t}" for t in titles]


def ram_url(kanda: str, sarga: int) -> str:
    return f"https://valmikiramayan.net/{kanda}/sarga{sarga}/"


def B(id, name, name_sa, aliases, type, description, generation=None, source_urls=()):
    return {
        "id": id,
        "name": name,
        "name_sa": name_sa,
        "aliases": list(aliases),
        "type": type,
        "description": description,
        "generation": generation,
        "source_urls": list(source_urls),
    }


def R(from_id, to_id, relation, cite, confidence="high"):
    return (from_id, to_id, relation, cite, confidence)


def S(id, name, name_sa, type, description, source_urls=(), aliases=(), generation=None):
    return B(id, name, name_sa, list(aliases), type, description, generation, source_urls)


EXTRA_FEMALE = {
    "diti", "danu", "vinata", "kadru", "tamra", "krodhavasha", "surasa", "arishta", "kashta", "ila",
    "muni", "sarama", "timi", "patangi", "yamini", "kala", "purnima", "devahuti", "akuti", "prasuti",
    "shatarupa", "asikni", "khyati", "urja", "shraddha", "havirbhu", "gati", "kriya", "citti", "ayati",
    "niyati", "kayadhu", "kriti", "dhamani", "surya-anuhlada", "ashana", "simhika", "racana",
    "upadanavi", "hayashira", "puloma-danavi", "kalaka", "suprabha", "sharmishtha", "idavida",
    "kaikasi", "mahishi", "akuti-sarvateja", "nadvala", "akriti", "shanti", "merudevi", "shyeni",
    "sati-angira", "arcis", "dhishana", "abhimati", "urjasvati", "dharani-vasu", "vasana", "dhara",
    "sharvari", "usha-vasu", "angirasi", "tushita", "harini", "vikuntha", "devasambhuti",
    "sarasvati-manvantara", "ambudhara", "vishuchi", "vaidhrita-devi", "brihati", "vitana",
    "shraddha-manu", "anjana", "devaki",
    "ashvini", "bharani", "krittika", "rohini", "mrigashira", "ardra", "punarvasu", "pushya",
    "ashlesha", "magha", "purva-phalguni", "uttara-phalguni", "hasta", "chitra", "swati", "vishakha",
    "anuradha", "jyeshtha", "mula", "purva-ashadha", "uttara-ashadha", "shravana", "dhanishtha",
    "shatabhisha", "purva-bhadrapada", "uttara-bhadrapada", "revati",
}
