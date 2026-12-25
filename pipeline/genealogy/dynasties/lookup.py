"""Verse lookup CLI for verifying genealogy relations against local texts.

Usage:
  python lookup.py rama <regex> [--kanda baala] [--sarga 70] [--field en|sa|both] [--n 20]
  python lookup.py mbh <regex> [--parva 1] [--chapter 63] [--n 20]
  python lookup.py bhp <regex> [--skandha 9] [--chapter 10] [--field en|sa|both] [--n 20]
  python lookup.py purana <vishnu|vamana|brahmanda|agni|garuda|kurma|markandeya|narada> <regex> [--chapter N] [--n 20]
  python lookup.py hv <regex> [--chapter N] [--n 20]
  python lookup.py matsya <regex> [--chapter N] [--n 20]
  python lookup.py sacred <key> <regex> [--n 5]
  python lookup.py chapter <rama|mbh|bhp|vishnu|hv|matsya> <args...>
"""
from __future__ import annotations

import argparse
import sys

import sources as S


def _clip(s: str, n: int) -> str:
    s = " ".join((s or "").split())
    return s if len(s) <= n else s[: n - 1] + "…"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("args", nargs="*")
    ap.add_argument("--kanda")
    ap.add_argument("--sarga", type=int)
    ap.add_argument("--parva", type=int)
    ap.add_argument("--chapter", type=int)
    ap.add_argument("--skandha", type=int)
    ap.add_argument("--field", default="both")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--width", type=int, default=260)
    a = ap.parse_args()

    if a.cmd == "rama":
        for r in S.search_ramayana(a.args[0], kanda=a.kanda, sarga=a.sarga, field=a.field, limit=a.n):
            print(f"{S.rama_ref(r)} | {_clip(r['en'], a.width)}")
            if a.field != "en":
                print(f"    SA: {_clip(r['sa'], a.width)}")
    elif a.cmd == "mbh":
        for r in S.search_mbh(a.args[0], parva=a.parva, chapter=a.chapter, limit=a.n):
            print(f"{S.mbh_ref(r)} | {_clip(r['text'], a.width)}")
    elif a.cmd == "bhp":
        for r in S.search_bhagavata(a.args[0], skandha=a.skandha, chapter=a.chapter, field=a.field, limit=a.n):
            print(f"Bhagavata {r['ref']} | {_clip(r['en'], a.width)}")
            if a.field != "en":
                print(f"    SA: {_clip(r['sa'], a.width)}")
    elif a.cmd == "purana":
        for r in S.search_purana(a.args[0], a.args[1], chapter=a.chapter, limit=a.n):
            print(f"{S.purana_ref(a.args[0], r)} | {_clip(r['text'], a.width)}")
    elif a.cmd == "hv":
        for r in S.search_harivamsha(a.args[0], chapter=a.chapter, limit=a.n):
            print(f"Harivamsha {r['chapter']} | {_clip(r['text'], a.width)}")
    elif a.cmd == "matsya":
        for r in S.search_matsya(a.args[0], chapter=a.chapter, limit=a.n):
            print(f"Matsya {r['chapter']} | {_clip(r['text'], a.width)}")
    elif a.cmd == "sacred":
        for s in S.search_sacred(a.args[0], a.args[1], limit=a.n):
            print(_clip(s, a.width * 2))
            print("---")
    elif a.cmd == "chapter":
        src = a.args[0]
        if src == "rama":
            kanda, sarga = a.args[1], int(a.args[2])
            for r in S.ramayana():
                if r["kanda"] == kanda and r["sarga"] == sarga:
                    print(f"{S.rama_ref(r)} | {_clip(r['en'], a.width)}")
        elif src == "mbh":
            for r in S.mbh_chapter(int(a.args[1]), int(a.args[2])):
                print(f"{S.mbh_ref(r)} | {_clip(r['text'], a.width)}")
        elif src == "bhp":
            for r in S.bhp_chapter(int(a.args[1]), int(a.args[2])):
                print(f"Bhagavata {r['ref']} | {_clip(r['en'], a.width)}")
        elif src == "vishnu":
            for r in S.purana("vishnu"):
                if r["book"] == int(a.args[1]) and r["chapter"] == int(a.args[2]):
                    print(f"{S.purana_ref('vishnu', r)} | {_clip(r['text'], a.width)}")
        elif src == "hv":
            for r in S.harivamsha():
                if r["chapter"] == int(a.args[1]):
                    print(f"Harivamsha {r['chapter']} | {_clip(r['text'], a.width)}")
        elif src == "matsya":
            for r in S.matsya():
                if r["chapter"] == int(a.args[1]):
                    print(f"Matsya {r['chapter']} | {_clip(r['text'], a.width)}")
    else:
        print("unknown cmd", a.cmd, file=sys.stderr)


if __name__ == "__main__":
    main()
