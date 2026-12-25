#!/usr/bin/env python3
"""Stage 0 — expand the curated subject taxonomy into data/topics/subject_taxonomy.yaml.

Reads:  pipeline/topics/taxonomy_data_{a,b,c}.py, data/canon/topics.yaml
Writes: data/topics/subject_taxonomy.yaml, data/topics/taxonomy_stats.json

The taxonomy adds provisional subject topics on top of the canonical topics in
data/canon/topics.yaml. Canon topics always win: a taxonomy topic is skipped when
its id or its primary name/name_sa alias collides with a canon topic, and any
secondary alias that collides is dropped from the taxonomy topic.

Usage:
  python pipeline/topics/build_taxonomy.py
  python pipeline/topics/build_taxonomy.py --status
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_topics import (  # noqa: E402
    DATA, TAXONOMY_YAML, alias_key, load_canon_topics, load_json, log, now_iso,
    save_json_atomic, slugify,
)
import taxonomy_data_a as TA  # noqa: E402
import taxonomy_data_b as TB  # noqa: E402
import taxonomy_data_c as TC  # noqa: E402

STATS_PATH = DATA / "taxonomy_stats.json"

# Domains whose id differs from the canonical topic that already covers them.
DOMAIN_CANON_MAP = {
    "vastu": "architecture",
}

# Preferred parent ids for derived topics whose base slug is not itself a topic.
SCHOOL_PARENT_MAP = {
    "yoga-darshana": "yoga",
    "vishishtadvaita": "vishishtadvaita-vedanta",
    "dvaita": "dvaita-vedanta",
    "natha": "nath",
    "pancharatra": "pancharatra-agama",
}
SCIENCE_PARENT_MAP = {
    "jyotisha": "astrology",
    "vastu": "architecture",
    "vyakarana": "grammar",
    "ganita": "mathematics",
    "khagola-shastra": "astronomy",
    "sangita": "music",
    "nritya": "dance",
    "natya": "drama",
    "kavya-shastra": "poetics",
    "dharmashastra": "dharma-shastra",
    "kama-shastra": "love",
    "krishi-shastra": "krishi",
    "pashu-ayurveda": "pashuvaidya",
    "ratna-shastra": "ratnashastra",
    "dhatu-shastra": "dhatuvada",
    "megha-shastra": "weather",
    "chandas": "chandas-corpus",
    "nirukta": "nirukta-corpus",
    "shiksha": "shiksha-corpus",
    "kalpa": "kalpa-corpus",
    "tarka": "logic",
}

# Child type defaults per curated domain (curated tuples may override with a 6th field).
DOMAIN_CHILD_TYPE = {
    "scriptures": "text",
    "ritual": "ritual",
    "festivals": "festival",
    "mythology": "concept",
    "literature": "concept",
}

DEITY_IDS = {
    "shiva", "vishnu", "brahma", "devi", "durga", "lakshmi", "saraswati", "parvati",
    "ganesha", "hanuman", "krishna", "rama", "radha", "sita", "agni", "indra",
    "varuna", "surya", "chandra", "yama", "kubera", "skanda", "nandi", "garuda",
    "narasimha", "kali", "tara", "lalita", "bhairavi", "bagalamukhi", "matangi",
    "kamala", "dhanvantari", "ashvins", "kartikeya", "ganga", "yamuna", "tulasi",
    "vishvakarma", "dattatreya", "hayagriva", "mohini", "parashurama", "kalki",
    "matsya", "kurma", "varaha", "vamana", "buddha",
}


def _split_aliases(raw) -> list[str]:
    if not raw:
        return []
    if isinstance(raw, (list, tuple)):
        return [str(x).strip() for x in raw if str(x).strip()]
    return [x.strip() for x in str(raw).split(",") if x.strip()]


class Builder:
    def __init__(self, canon: list[dict]):
        self.topics: list[dict] = []
        self.used_ids: set[str] = {t["id"] for t in canon}
        self.used_alias_keys: set[str] = set()
        for t in canon:
            for a in t.get("aliases") or []:
                self.used_alias_keys.add(alias_key(a))
            self.used_alias_keys.add(alias_key(t["name"]))
            if t.get("name_sa"):
                self.used_alias_keys.add(alias_key(t["name_sa"]))
        self.canon_ids = {t["id"] for t in canon}
        self.stats = Counter()
        self.skipped: list[dict] = []

    def add(self, tid: str, name: str, name_sa: str | None, aliases, desc: str | None,
            typ: str, parent: str | None, domain: str, kind: str,
            part_of: list[str] | None = None) -> str | None:
        tid = slugify(tid or name)
        name = (name or "").strip()
        if not tid or not name:
            self.stats["skipped_empty"] += 1
            return None
        if tid in self.used_ids:
            self.stats["skipped_id"] += 1
            self.skipped.append({"id": tid, "reason": "id", "domain": domain, "kind": kind})
            return None
        name_sa = (name_sa or "").strip() or None
        primary = {alias_key(name)}
        if name_sa:
            primary.add(alias_key(name_sa))
        if primary & self.used_alias_keys:
            self.stats["skipped_alias"] += 1
            self.skipped.append({"id": tid, "name": name, "reason": "primary_alias", "domain": domain, "kind": kind})
            return None
        out_aliases: list[str] = []
        own_keys: set[str] = set()
        for a in [name] + ([name_sa] if name_sa else []) + _split_aliases(aliases):
            a = (a or "").strip()
            if not a:
                continue
            k = alias_key(a)
            if k in own_keys:
                continue
            if k in self.used_alias_keys:
                self.stats["dropped_secondary_alias"] += 1
                continue
            own_keys.add(k)
            out_aliases.append(a)
        if parent and parent not in self.used_ids:
            parent = None
        rec = {
            "id": tid,
            "name": name,
            "name_sa": name_sa,
            "aliases": out_aliases,
            "type": typ,
            "description": (desc or "").strip() or None,
            "parent_topic_id": parent,
            "source_url": None,
            "status": "provisional",
            "part_of": [p for p in (part_of or []) if p in self.used_ids and p != tid],
            "taxonomy_domain": domain,
            "taxonomy_kind": kind,
        }
        self.topics.append(rec)
        self.used_ids.add(tid)
        self.used_alias_keys.update(own_keys)
        self.stats["added"] += 1
        self.stats[f"added:{kind}"] += 1
        return tid

    def pick(self, *candidates: str | None) -> str | None:
        for c in candidates:
            if c and c in self.used_ids:
                return c
        return None


def _child_type(domain_id: str, cid: str, explicit: str | None) -> str:
    if explicit:
        return explicit
    if domain_id == "mythology":
        if cid.endswith("-mythology") or cid.endswith("-avatara") or cid in DEITY_IDS:
            return "deity"
        return "concept"
    return DOMAIN_CHILD_TYPE.get(domain_id, "concept")


def _add_domains(b: Builder, domains: list[dict], part: str) -> None:
    for d in domains:
        did = slugify(d["id"])
        mapped = DOMAIN_CANON_MAP.get(did)
        if did in b.used_ids:
            domain_parent = did
        elif mapped and mapped in b.used_ids:
            domain_parent = mapped
        else:
            added = b.add(did, d["name"], d.get("name_sa"), d.get("aliases"), d.get("desc"),
                          d.get("type") or "concept", None, did, "domain")
            domain_parent = added or (mapped if mapped in b.used_ids else None)
        for ch in d.get("children") or []:
            cid, cname, cname_sa, caliases, cdesc = ch[0], ch[1], ch[2], ch[3], ch[4]
            ctype = _child_type(did, slugify(cid), ch[5] if len(ch) > 5 else None)
            b.add(cid, cname, cname_sa, caliases, cdesc, ctype, domain_parent, did, "curated")


EXTRA_TOPICS = [
    ("hinduism", "Hinduism", "हिन्दू धर्म",
     "Hinduism, Hindu Dharma, Hindu Religion, Sanatan Dharma, सनातन धर्म, हिन्दू धर्म",
     "The Hindu tradition as a whole.", "concept", None, "related-traditions", "base"),
    ("adhyatma", "Adhyatma", "अध्यात्म",
     "Adhyatma, Adhyatm, Spirituality, Spiritual, आध्यात्म, आध्यात्मिक",
     "Spiritual life and self-realization.", "concept", "philosophy", "philosophy", "base"),
]


def _add_extras(b: Builder) -> None:
    for tid, name, name_sa, aliases, desc, typ, parent, domain, kind in EXTRA_TOPICS:
        b.add(tid, name, name_sa, aliases, desc, typ, b.pick(parent) if parent else None, domain, kind)


def _add_base_texts(b: Builder) -> None:
    for slug, name, name_sa in TC.TEXT_DERIVATIONS:
        part_of = ["mahabharata"] if slug == "bhagavad-gita" else None
        b.add(slug, name, name_sa, None, f"A classical text of the Hindu tradition: {name}.",
              "text", b.pick("scriptures"), "texts", "text-base", part_of=part_of)


def _add_base_places(b: Builder) -> None:
    for slug, name, name_sa in TC.PLACE_DERIVATIONS:
        b.add(slug, name, name_sa, None, f"A sacred place and pilgrimage site: {name}.",
              "place", b.pick("pilgrimage", "geography"), "places", "place-base")


def _add_derived(b: Builder) -> None:
    # Deities: temples, worship, mantras, stotras, festivals, iconography
    for slug, name, _sa in TC.DEITY_DERIVATIONS:
        b.add(f"{slug}-temples", f"{name} Temples",
              None, f"{name} temples, {name} temple, {name} mandir, {name} shrines",
              f"Temples and sacred sites dedicated to {name}.", "place",
              b.pick("temple"), "deities", "derived")
        b.add(f"{slug}-worship", f"{name} Worship",
              None, f"{name} worship, {name} puja, {name} pooja, worship of {name}, {name} upasana, {name} archana",
              f"Ritual worship and devotion directed to {name}.", "ritual",
              b.pick("ritual"), "deities", "derived")
        b.add(f"{slug}-mantras", f"{name} Mantras",
              None, f"{name} mantra, {name} mantras, {name} japa, {name} invocation",
              f"Mantras and invocations addressed to {name}.", "mantra",
              b.pick("mantra"), "deities", "derived")
        b.add(f"{slug}-stotras", f"{name} Stotras",
              None, f"{name} stotra, {name} stotras, {name} stuti, {name} hymns, {name} ashtakam",
              f"Hymns of praise and stotras addressed to {name}.", "text",
              b.pick("stotra", "stotra-corpus", "scriptures"), "deities", "derived")
        b.add(f"{slug}-festivals", f"{name} Festivals",
              None, f"{name} festival, {name} festivals, {name} jayanti, {name} utsava",
              f"Festivals and observances dedicated to {name}.", "festival",
              b.pick("festivals"), "deities", "derived")
        b.add(f"{slug}-iconography", f"{name} Iconography",
              None, f"{name} iconography, {name} images, {name} murti, {name} forms, {name} attributes",
              f"Iconographic forms, attributes and imagery of {name}.", "concept",
              b.pick("iconography", "mythology"), "deities", "derived")

    # Texts: commentaries, translations, recensions, study
    for slug, name, _sa in TC.TEXT_DERIVATIONS:
        b.add(f"{slug}-commentaries", f"{name} Commentaries",
              None, f"{name} commentaries, {name} commentary, {name} bhashya, commentaries on {name}, {name} tika",
              f"Commentaries and bhashyas on {name}.", "text",
              b.pick("bhashya", "bhashya-corpus", "scriptures"), "texts", "derived")
        b.add(f"{slug}-translations", f"{name} Translations",
              None, f"{name} translations, {name} translation, {name} English translation, {name} editions",
              f"Translations and editions of {name}.", "text",
              b.pick("modern-study", "scriptures"), "texts", "derived")
        b.add(f"{slug}-recensions", f"{name} Recensions",
              None, f"{name} recensions, {name} recension, {name} shakha, {name} versions, {name} manuscripts",
              f"Recensions, versions and manuscript traditions of {name}.", "text",
              b.pick("scriptures"), "texts", "derived")
        b.add(f"{slug}-study", f"{name} Study",
              None, f"{name} study, {name} studies, study of {name}, {name} research",
              f"Scholarly study and research on {name}.", "concept",
              b.pick("modern-study"), "texts", "derived")

    # Places: pilgrimage, temples, legends
    for slug, name, _sa in TC.PLACE_DERIVATIONS:
        b.add(f"{slug}-pilgrimage", f"{name} Pilgrimage",
              None, f"{name} pilgrimage, {name} yatra, pilgrimage to {name}, {name} tirtha",
              f"Pilgrimage to {name} and its sacred sites.", "place",
              b.pick("pilgrimage"), "places", "derived")
        b.add(f"{slug}-temples", f"{name} Temples",
              None, f"{name} temples, {name} temple, temples at {name}, {name} shrines",
              f"Temples and shrines located at {name}.", "place",
              b.pick("temple"), "places", "derived")
        b.add(f"{slug}-legends", f"{name} Legends",
              None, f"{name} legends, {name} legend, {name} mythology, legends of {name}",
              f"Myths, legends and sacred lore associated with {name}.", "concept",
              b.pick("mythology"), "places", "derived")

    # Schools: texts, teachers, doctrines
    for slug, name, _sa in TC.SCHOOL_DERIVATIONS:
        base = b.pick(slug, SCHOOL_PARENT_MAP.get(slug))
        b.add(f"{slug}-texts", f"{name} Texts",
              None, f"{name} texts, {name} scriptures, {name} literature, {name} works",
              f"Texts and scriptures of {name}.", "text",
              b.pick(base, "scriptures"), "schools", "derived")
        b.add(f"{slug}-teachers", f"{name} Teachers",
              None, f"{name} teachers, {name} acharyas, {name} gurus, {name} saints",
              f"Teachers, acharyas and saints of {name}.", "person",
              b.pick(base, "philosophy"), "schools", "derived")
        b.add(f"{slug}-doctrines", f"{name} Doctrines",
              None, f"{name} doctrines, {name} doctrine, {name} philosophy, {name} teachings",
              f"Core doctrines and teachings of {name}.", "concept",
              b.pick(base, "philosophy"), "schools", "derived")

    # Sciences: texts, history, terminology
    for slug, name, _sa in TC.SCIENCE_DERIVATIONS:
        base = b.pick(slug, SCIENCE_PARENT_MAP.get(slug))
        b.add(f"{slug}-texts", f"{name} Texts",
              None, f"{name} texts, {name} treatises, {name} classics, {name} samhita",
              f"Classical texts and treatises of {name}.", "text",
              b.pick(base, "scriptures"), "sciences", "derived")
        b.add(f"{slug}-history", f"{name} History",
              None, f"{name} history, history of {name}, {name} tradition",
              f"History and development of {name}.", "concept",
              b.pick(base, "history"), "sciences", "derived")
        b.add(f"{slug}-terminology", f"{name} Terminology",
              None, f"{name} terminology, {name} glossary, {name} terms, {name} concepts",
              f"Technical terms and concepts of {name}.", "term",
              b.pick(base, "modern-study"), "sciences", "derived")

    # Festivals: rituals, legends
    for slug, name, _sa in TC.FESTIVAL_DERIVATIONS:
        base = b.pick(slug)
        b.add(f"{slug}-rituals", f"{name} Rituals",
              None, f"{name} rituals, {name} puja, {name} vidhi, {name} customs",
              f"Rituals and customs observed during {name}.", "ritual",
              b.pick(base, "ritual"), "festivals", "derived")
        b.add(f"{slug}-legends", f"{name} Legends",
              None, f"{name} legends, {name} legend, {name} story, {name} mythology",
              f"Legends and stories associated with {name}.", "concept",
              b.pick(base, "mythology"), "festivals", "derived")

    # Rituals: procedure, mantras
    for slug, name, _sa in TC.RITUAL_DERIVATIONS:
        base = b.pick(slug)
        b.add(f"{slug}-procedure", f"{name} Procedure",
              None, f"{name} procedure, {name} vidhi, {name} method, how to perform {name}",
              f"Procedure and rules for performing {name}.", "ritual",
              b.pick(base, "ritual"), "rituals", "derived")
        b.add(f"{slug}-mantras", f"{name} Mantras",
              None, f"{name} mantras, {name} mantra, {name} japa, {name} recitation",
              f"Mantras and recitations used in {name}.", "mantra",
              b.pick(base, "mantra"), "rituals", "derived")


def run() -> dict:
    t0 = time.time()
    canon, _cmeta = load_canon_topics()
    b = Builder(canon)
    _add_domains(b, TA.DOMAINS_A, "A")
    _add_domains(b, TB.DOMAINS_B, "B")
    _add_domains(b, TC.DOMAINS_C, "C")
    _add_extras(b)
    _add_base_texts(b)
    _add_base_places(b)
    _add_derived(b)

    # Resolve any dangling parents (should be rare; add() already nulls unknown parents)
    ids = {t["id"] for t in b.topics} | b.canon_ids
    for t in b.topics:
        if t["parent_topic_id"] and t["parent_topic_id"] not in ids:
            t["parent_topic_id"] = None
        t["part_of"] = [p for p in t["part_of"] if p in ids and p != t["id"]]

    doc = {
        "version": 1,
        "generated_at": now_iso(),
        "status": "provisional",
        "note": "Provisional subject taxonomy expanded from pipeline/topics/taxonomy_data_{a,b,c}.py; "
                "merged with canonical data/canon/topics.yaml by build_topics.py (canon wins).",
        "counts": {
            "topics": len(b.topics),
            "domains": sum(1 for t in b.topics if t["taxonomy_kind"] == "domain"),
            "curated": sum(1 for t in b.topics if t["taxonomy_kind"] == "curated"),
            "derived": sum(1 for t in b.topics if t["taxonomy_kind"] == "derived"),
            "text_base": sum(1 for t in b.topics if t["taxonomy_kind"] == "text-base"),
            "place_base": sum(1 for t in b.topics if t["taxonomy_kind"] == "place-base"),
            "base": sum(1 for t in b.topics if t["taxonomy_kind"] == "base"),
        },
        "topics": b.topics,
    }
    tmp = TAXONOMY_YAML.with_suffix(".yaml.tmp")
    import yaml
    tmp.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    tmp.replace(TAXONOMY_YAML)

    by_type = Counter(t["type"] for t in b.topics)
    by_domain = Counter(t["taxonomy_domain"] for t in b.topics)
    by_kind = Counter(t["taxonomy_kind"] for t in b.topics)
    stats = {
        "generated_at": now_iso(),
        "canon_topics": len(canon),
        "taxonomy_topics": len(b.topics),
        "by_type": dict(sorted(by_type.items(), key=lambda kv: -kv[1])),
        "by_kind": dict(by_kind),
        "by_domain": dict(sorted(by_domain.items(), key=lambda kv: -kv[1])),
        "with_parent": sum(1 for t in b.topics if t["parent_topic_id"]),
        "with_devanagari": sum(1 for t in b.topics if t.get("name_sa")),
        "aliases_total": sum(len(t["aliases"]) for t in b.topics),
        "aliases_devanagari": sum(1 for t in b.topics for a in t["aliases"] if any("\u0900" <= c <= "\u097f" for c in a)),
        "skipped": dict(b.stats),
        "skipped_samples": b.skipped[:60],
        "elapsed_sec": round(time.time() - t0, 2),
    }
    save_json_atomic(STATS_PATH, stats)
    log(f"subject_taxonomy.yaml: {len(b.topics)} taxonomy topics (+{len(canon)} canon), "
        f"{stats['aliases_total']} aliases ({stats['aliases_devanagari']} Devanagari), "
        f"skipped id={b.stats['skipped_id']} alias={b.stats['skipped_alias']} ({stats['elapsed_sec']}s)", "taxonomy")
    return stats


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()
    if args.status:
        print(json.dumps(load_json(STATS_PATH, default={}), ensure_ascii=False, indent=1))
        return 0
    run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
