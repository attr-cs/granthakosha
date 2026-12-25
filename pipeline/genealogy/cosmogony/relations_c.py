"""Cosmogony relations, part C: Asuras, Daityas, Danavas, Rakshasas, Nagas, birds, Yakshas, Gandharvas, Apsaras, Pitris and sages."""
from common import R

RELATIONS_C = []


def add(*rows):
    RELATIONS_C.extend(rows)


# ---------------------------------------------------------------- Daityas: Hiranyakashipu's family
add(
    R("hiranyakashipu", "kayadhu", "spouse_of", "sb:6.18.12-13", "high"),
    R("jambha", "kayadhu", "father_of", "sb:6.18.12-13", "high"),
    R("hiranyakashipu", "samhlada", "father_of", "sb:6.18.12-13", "high"),
    R("hiranyakashipu", "anuhlada", "father_of", "sb:6.18.12-13", "high"),
    R("hiranyakashipu", "hlada", "father_of", "sb:6.18.12-13", "high"),
    R("hiranyakashipu", "prahlada", "father_of", "sb:6.18.12-13", "high"),
    R("hiranyakashipu", "simhika", "father_of", "sb:6.18.12-13", "high"),
    R("kayadhu", "samhlada", "mother_of", "sb:6.18.12-13", "high"),
    R("kayadhu", "anuhlada", "mother_of", "sb:6.18.12-13", "high"),
    R("kayadhu", "hlada", "mother_of", "sb:6.18.12-13", "high"),
    R("kayadhu", "prahlada", "mother_of", "sb:6.18.12-13", "high"),
    R("kayadhu", "simhika", "mother_of", "sb:6.18.12-13", "high"),
    R("samhlada", "kriti", "spouse_of", "sb:6.18.14", "high"),
    R("samhlada", "panchajana-daitya", "father_of", "sb:6.18.14", "high"),
    R("kriti", "panchajana-daitya", "mother_of", "sb:6.18.14", "high"),
    R("hlada", "dhamani", "spouse_of", "sb:6.18.15", "high"),
    R("hlada", "vatapi", "father_of", "sb:6.18.15", "high"),
    R("hlada", "ilvala", "father_of", "sb:6.18.15", "high"),
    R("dhamani", "vatapi", "mother_of", "sb:6.18.15", "high"),
    R("dhamani", "ilvala", "mother_of", "sb:6.18.15", "high"),
    R("vatapi", "ilvala", "sibling_of", "sb:6.18.15", "high"),
    R("anuhlada", "surya-anuhlada", "spouse_of", "sb:6.18.16", "high"),
    R("anuhlada", "bashkala", "father_of", "sb:6.18.16", "high"),
    R("anuhlada", "mahisha-anuhlada", "father_of", "sb:6.18.16", "high"),
    R("surya-anuhlada", "bashkala", "mother_of", "sb:6.18.16", "high"),
    R("surya-anuhlada", "mahisha-anuhlada", "mother_of", "sb:6.18.16", "high"),
    R("bashkala", "mahisha-anuhlada", "sibling_of", "sb:6.18.16", "high"),
    R("prahlada", "virochana", "father_of", "sb:6.18.16", "high"),
    R("virochana", "bali", "father_of", "sb:6.18.16", "high"),
    R("bali", "ashana", "spouse_of", "sb:6.18.17", "high"),
    R("bali", "bana", "father_of", "sb:6.18.17", "high"),
    R("ashana", "bana", "mother_of", "sb:6.18.17", "high"),
    R("ugrasena", "kamsa", "father_of", "sb:9.24.24", "high"),
    R("kamsa", "devaki", "sibling_of", "sb:10.1.30|Kaṁsa, the son of King Ugrasena, in order to please his sister Devakī", "high"),
    R("aghasura", "putana", "sibling_of", "sb:10.12.14|Aghāsura was the younger brother of Pūtanā and Bakāsura", "high"),
    R("aghasura", "baka", "sibling_of", "sb:10.12.14|Aghāsura was the younger brother of Pūtanā and Bakāsura", "high"),
    R("putana", "baka", "sibling_of", "sb:10.12.14|Aghāsura was the younger brother of Pūtanā and Bakāsura", "medium"),
)
SIBLINGS_DAITYA = ["samhlada", "anuhlada", "hlada", "prahlada", "simhika"]
for i in range(len(SIBLINGS_DAITYA)):
    for j in range(i + 1, len(SIBLINGS_DAITYA)):
        add(R(SIBLINGS_DAITYA[i], SIBLINGS_DAITYA[j], "sibling_of", "sb:6.18.12-13|four consecutive sons ... and their sister", "high"))

# ---------------------------------------------------------------- Danavas and Rakshasas
add(
    R("hiranyaksha", "upadanavi", "spouse_of", "sb:6.6.33-36", "high"),
    R("kratu", "hayashira", "spouse_of", "sb:6.6.33-36", "high"),
    R("rahu", "ketus", "sibling_of", "sb:6.6.37", "high"),
    R("jambha", "sunda", "father_of", "ram:1.25.8|her father Suketu gave her to Jambha's son Sunda as wife", "high"),
    R("suketu", "tataka", "father_of", "ram:1.25.6", "high"),
    R("sunda", "tataka", "spouse_of", "ram:1.25.8", "high"),
    R("sunda", "maricha", "father_of", "ram:1.25.9", "high"),
    R("tataka", "maricha", "mother_of", "ram:1.25.9", "high"),
    R("vishravas", "kaikasi", "spouse_of", "sb:4.1.37", "high"),
    R("vishravas", "ravana", "father_of", "sb:4.1.37", "high"),
    R("vishravas", "kumbhakarna", "father_of", "sb:4.1.37", "high"),
    R("vishravas", "vibhishana", "father_of", "sb:4.1.37", "high"),
    R("kaikasi", "ravana", "mother_of", "sb:4.1.37", "high"),
    R("kaikasi", "kumbhakarna", "mother_of", "sb:4.1.37", "high"),
    R("kaikasi", "vibhishana", "mother_of", "sb:4.1.37", "high"),
    R("vishravas", "shurpanakha", "father_of", "ram:3.17|Shurpanakha, the sister of Ravana", "medium"),
    R("kaikasi", "shurpanakha", "mother_of", "ram:3.17|Shurpanakha, the sister of Ravana", "medium"),
    R("ravana", "kumbhakarna", "sibling_of", "sb:4.1.37", "high"),
    R("ravana", "vibhishana", "sibling_of", "sb:4.1.37", "high"),
    R("ravana", "shurpanakha", "sibling_of", "ram:3.17", "high"),
    R("kumbhakarna", "vibhishana", "sibling_of", "sb:4.1.37", "high"),
    R("kumbhakarna", "shurpanakha", "sibling_of", "ram:3.17", "high"),
    R("vibhishana", "shurpanakha", "sibling_of", "ram:3.17", "high"),
    R("khara", "shurpanakha", "sibling_of", "ram:3.19.13|her brother Khara", "high"),
    R("khara", "pulastya", "descended_from", "ram:3.22.11|clans-demons of the great souled Paulastya", "medium"),
    R("dushana", "pulastya", "descended_from", "ram:3.22.11|clans-demons of the great souled Paulastya", "medium"),
    R("ravana", "trishira", "father_of", "ram:6.69.22|Trishira, the son of Ravana", "high"),
    R("ravana", "atikaya", "father_of", "ram:6.69.25|Atikaya, the son of Ravana", "high"),
    R("ravana", "devanataka", "father_of", "ram:6.70.26|Devantaka, the son of Ravana", "high"),
    R("ravana", "narantaka", "father_of", "ram:6.69.10|Ravana's sons Devantaka, Narantaka and Atikaya", "high"),
    R("kumbhakarna", "kumbha", "father_of", "ram:6.75.47|Kumbha and Nikumbha, the sons of Kumbhakarna", "high"),
    R("kumbhakarna", "nikumbha", "father_of", "ram:6.75.47|Kumbha and Nikumbha, the sons of Kumbhakarna", "high"),
    R("kumbha", "nikumbha", "sibling_of", "ram:6.75.47", "high"),
    R("khara", "makaraksha", "father_of", "ram:6.78.2|Makaraksha, the son of Khara", "high"),
    R("mahodara", "ravana", "sibling_of", "ram:6.69.16|Ravana sent Mahodara and Mahaparshva, his brothers, to battle", "medium"),
    R("mahaparshva", "ravana", "sibling_of", "ram:6.69.16|Ravana sent Mahodara and Mahaparshva, his brothers, to battle", "medium"),
    R("hidimba", "hidimbi", "sibling_of", "wiki:Hidimbi|Hidimbi is the sister of Hidimba", "high"),
)

# ---------------------------------------------------------------- Mahishasura and the Devi Mahatmya asuras
add(
    R("rambha-asura", "karambha", "sibling_of", "vamana:18.42|rambhaś caiva karambhaś ca dvāv āstāṃ sumābalau", "high"),
    R("rambha-asura", "mahishi", "spouse_of", "vamana:18.55-60", "medium"),
    R("rambha-asura", "mahishasura", "father_of", "vamana:18.55-60", "medium"),
    R("mahishi", "mahishasura", "mother_of", "vamana:18.55-60", "medium"),
    R("shumbha", "nishumbha", "sibling_of", "markandeya:85.1|purā śumbhaniśumbhābhyām asurābhyām", "high"),
)

# ---------------------------------------------------------------- Nagas, birds, Yakshas, Gandharvas, Apsaras
add(
    R("kadru", "shesha", "mother_of", "ram:3.14.32|Kadru gave birth to a thousand-headed serpent who is the bearer of this earth", "high"),
    R("kasyapa", "shesha", "father_of", "vp:1.21|The progeny of Kadru were a thousand powerful many-headed serpents ... the chief amongst whom were Shesha, Vasuki, Takshaka", "medium"),
    R("shesha", "vasuki", "sibling_of", "vp:1.21|The progeny of Kadru ... Shesha, Vasuki, Takshaka", "medium"),
    R("aruna", "shyeni", "spouse_of", "ram:3.14.33|I took birth from that Aruna ... know me as Jatayu, the son of Shyenii", "high"),
    R("aruna", "jatayu", "father_of", "ram:3.14.33", "high"),
    R("aruna", "sampati", "father_of", "ram:3.14.33|my elder brother Sampati too", "high"),
    R("shyeni", "jatayu", "mother_of", "ram:3.14.33|know me as Jatayu, the son of Shyenii", "high"),
    R("shyeni", "sampati", "mother_of", "ram:3.14.33|know me as Jatayu, the son of Shyenii", "high"),
    R("jatayu", "sampati", "sibling_of", "ram:3.14.33|my elder brother Sampati too", "high"),
    R("garuda", "aruna", "sibling_of", "ram:3.14.32|Vinata gave birth to two sons namely Garuda and Aruna", "high"),
    R("urvashi", "pururava", "spouse_of", "sb:9.14.21", "high"),
    R("nabhi", "merudevi", "spouse_of", "sb:1.3.13", "high"),
)
for n in ["vasuki", "takshaka", "shankha", "shveta", "mahapadma", "kambala", "ashvatara", "elapatra", "karkotaka", "dhananjaya-naga"]:
    add(R("kadru", n, "mother_of", "vp:1.21|The progeny of Kadru were a thousand powerful many-headed serpents ... Shesha, Vasuki, Takshaka, Sankha, Sweta, Mahapadma, Kambala, Aswatara, Elapatra, Naga, Karkkota, Dhananjaya", "high"))
    add(R("kasyapa", n, "father_of", "vp:1.21|The progeny of Kadru were a thousand powerful many-headed serpents", "medium"))
