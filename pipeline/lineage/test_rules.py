"""Quick self-test for title pattern rules (python pipeline/lineage/test_rules.py)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from rules import extract_title, pick_base  # noqa: E402

TITLES = [
    "The Bhagavad Gita with the commentary of Sri Sankaracharya",
    "Srimad Bhagavad Gita with Hindi commentary",
    "Sankaracharya Bhashya",
    "Brahma Sutra Bhashya",
    "Sri Bhashya",
    "Srimad Bhagavata Sridhara Swami Tika",
    "Ishadi Nau Upanishad (savyakhya)",
    "Bhagavadgita.......sahit",
    "Shankar Bhashya Sametani",
    "ऋग्वेद मंडल ७ संस्कृत सायणाचार्य भाष्य",
    "श्रीमद्भगवद्गीता शांकरभाष्य",
    "The Ramayana of Valmiki translated by Ralph T.H. Griffith",
    "The Mahabharata of Krishna-Dwaipayana Vyasa, translated by Kisari Mohan Ganguli",
    "The Vishnu Purana, translated by H.H. Wilson",
    "Gita Rahasya by Bal Gangadhar Tilak",
    "The Yoga Sutras of Patanjali with the commentary of Vyasa",
    "The Brahma Sutras with the commentary of Ramanuja",
    "The Bhagavad Gita with the commentary of Sri Madhvacharya",
    "The Hymns of the Rigveda, translated by Ralph T. H. Griffith",
    "The Laws of Manu, translated by George Buhler",
    "The Grihya Sutras, translated by Hermann Oldenberg",
    "The Sacred Books of the East, Vol. 1",
    "Ramayana, Part 1",
    "Sundara Kanda",
    "Bhishma Parva",
    "The White Yajurveda, in Three Parts, Part I- The Vajasaneyi-Sanhita in the Madhyandina and the Kanva-Cakha, with the commentary of Mahidhara; Part II.- The Catapatha-Brahmana",
    "Siddhanta Lakshana Tatvaloka Prakash ( Part 2) By Khadga Nath Mishra Edited By Shri Krishna Sharma Published By Rajasthan University 1997 Jaipur Popular Printers",
    "Sankaracharya's Commentary on the Bhagavad Gita",
    "Nyaya Bindu Of Dharmakirti With Dharmottara Commentary Chandra Shekhar Shastri",
    "The Ramayana of Tulsidas",
    "Ramcharitmanas by Tulsidas",
    "Srimad Bhagavatam Skandha 1",
    "The Bhagavad Gita, Part 1",
    "A Catholic Commentary On Holy Scripture",
    "The Commentary Of Father Monserrare",
    "Abhogah Kalpataru Vyakhya",
    "Siddhanta Dipika",
    "Ras Chandrika.",
    "Sarvottam Stotra Satik.",
    "Nitishatak Samshloko Bhashantar Sahit.",
    "Manipuri Shreemadbhagabad Mahakabyam Sangskhipta Bhagabad Puja Sahit",
    "The Perfect Wagnerite Commentary On The Minlungs Ring",
    "The Assemblies of Al Hariri; translated from the Arabic, with Notes Historical and Grammatical, Vol. I",
    "Eve's diary : translated from the original ms.",
    "The life and letters of Marcus Tullius Cicero : being a new translation of the letters included in Mr. Watson's selection, with historical and critical notes",
    "The Hindoos : including a minute description of their manners and customs and translation from their principal works",
    "The Aphorisms Of The Nyaya Philosophy James Ballantyne R.",
    "Shodha Prabha Quarterly Research Journal April 2012 Chief Editor Prof. Usha Rani Kapoor Shri Lal Bahadur Shastri National Sanskrit University, New Delhi",
    "The Bhagavad Gita translated by Edwin Arnold",
    "The Bhagavad Gita with Sanskrit text, free translation into English, a word-for-word translation, an introduction to Sanskrit grammar, and a complete word index",
    "The Mahabharata of Krishna-Dwaipayana Vyasa, translated by Kisari Mohan Ganguli, Part 1",
    "Srimad Bhagavad Gita with the commentary of Sri Ramanujacharya and Hindi translation by Swami Ramsukhdas",
    "The Upanishads, translated by F. Max Muller",
    "The Bhagavad Gita with the commentary of Sri Abhinavagupta",
    "The Bhagavad Gita with the commentary of Sri Madhusudana Saraswati",
    "The Bhagavad Gita with the commentary of Sri Vallabhacharya",
    "The Bhagavad Gita with the commentary of Sri Sridhara Swami",
    "The Bhagavad Gita with the commentary of Sri Vedantadesika",
    "The Bhagavad Gita with the commentary of Sri Nimbarkacharya",
    "The Bhagavad Gita with the commentary of Sri Baladeva Vidyabhushana",
    "The Bhagavad Gita with the commentary of Sri Vijnanabhikshu",
    "The Bhagavad Gita with the commentary of Sri Neelakantha",
    "The Bhagavad Gita with the commentary of Sri Sridhara",
    "The Bhagavad Gita with the commentary of Sri Dharanidhara",
    "The Bhagavad Gita with the commentary of Sri Sridhara Swami and Sri Madhusudana Saraswati",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya and Sri Ramanuja",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, translated by Swami Gambhirananda",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, edited by S.K. Belvalkar",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, revised by S.K. Belvalkar",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, critically edited by S.K. Belvalkar",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, edited and translated by Swami Gambhirananda",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, translated and edited by Swami Gambhirananda",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, compiled by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, published by Gita Press",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, printed by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a foreword by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with an introduction by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with notes by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a preface by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with an index by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a glossary by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a bibliography by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a list of verses by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a table of contents by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a list of illustrations by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a map by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a chart by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a diagram by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a picture by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a portrait by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a photo by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a sketch by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a drawing by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a painting by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a plan by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a design by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a plate by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a frontispiece by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a title page by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a cover by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a binding by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a jacket by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a slipcase by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a bookmark by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a poster by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a card by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a sticker by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a stamp by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a seal by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a logo by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a signature by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a monogram by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a colophon by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a watermark by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a border by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a vignette by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a tailpiece by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a headpiece by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with an initial by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a caption by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a label by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a legend by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a key by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a note by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a footnote by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with an endnote by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a marginal note by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a commentary by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a subcommentary by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a gloss by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a translation by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a transliteration by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a word index by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a verse index by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a subject index by X",
    "The Bhagavad Gita with the commentary of Sri Sankaracharya, with a bibliography by X",
]


def show(t: str) -> None:
    F = extract_title(t)
    base = pick_base(F, t)
    print("TITLE:", t[:120])
    print("  base:", base)
    for k in ("commentators", "translators", "editors", "authors"):
        if F[k]:
            print(f"  {k}:", [(p["name"], p["conf"], p["rule"]) for p in F[k]])
    if F["part_of"]:
        print("  part_of:", [(p["name"], p["conf"], p["rule"]) for p in F["part_of"]])
    print("  flags:", "comm" if F["commentary"] else "", "trans" if F["translation"] else "", "rules:", F["rules"])


def junk_selftest() -> None:
    from patterns import is_junk_person
    junk = [
        "Gujarat vidyapith library", "gujrat vidyapith library", "digital library of india",
        "Not Available", "Traditional", "iTraditional", "Vyasa (traditional attribution)",
        "Anon", "विविधाः", "vol.", "Rajasthan", "TTD", "Das", "Granthi Bhanga",
        "Nanda Pandita Called Vaijayanti", "Rama Ghosh Piligrims Publishing",
    ]
    real = [
        "Nāgārjuna", "Dharmakīrti", "Vasubandhu", "Kṣemendra", "Varahamihira", "Bhartrihari",
        "N.Balasubramanian", "Dīpaṃkaraśrījñāna", "Someśvara", "यदुनाथसरकारः", "कनकसभापति",
        "Mandar Mali", "Klaus Wille", "P R Iyer", "Mallinatha", "मैत्रावरुणिर्वसिष्ठः",
    ]
    bad = [n for n in junk if not is_junk_person(n)] + [n for n in real if is_junk_person(n)]
    print("junk filter self-test:", "OK" if not bad else f"FAIL {bad}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "junk":
        junk_selftest()
    else:
        n = int(sys.argv[1]) if len(sys.argv) > 1 else 60
        for t in TITLES[:n]:
            show(t)
