"""From what was read on a package to an answer. Claude reads; every decision is made here."""
import re

from .catalog import HEBREW, MARKS, SHAPES, fold, norm

# Product-status wording is not part of a seal.
STATUS_WORDS = [re.compile(p, re.I) for p in (
    r"not\s+(?:kosher\s+)?for\s+(?:passover|pesach)", r"kosher\s+for\s+(?:passover|pesach)", r"kosher\s+l'?pesach",
    r"\bfor\s+(?:passover|pesach)\b", r"\b(?:passover|pesach)\b", r"\bnot\s+mevushal\b", r"\bmevushal\b",
    r"\b(?:cholov|chalav|chalev)\s+(?:yisroel|yisrael)\b", r"\b(?:pas|pat)[\s-]+(?:yisroel|yisrael)\b",
    r"\bbishul\s+(?:yisroel|yisrael)\b", r"\b(?:pareve|parve|parev)\b", r"\bdairy(?:\s+equipment)?\b",
    r"\bglatt(?:\s+kosher)?\b", r"\bmeat\b", r"\bchometz\b", r"\bkitniyot\b", r"\byoshon\b",
    r"לא\s+כולל\s+פסח", r"אינו\s+(?:כשר\s+)?לפסח", r"לא\s+כשר\s+לפסח", r"לא\s+לפסח", r"כשר\s+לפסח", "לפסח",
    r"לא\s+מבושל", "מבושל", r"חלב\s+ישראל", r"פת\s+ישראל", r"בישול\s+ישראל", "חלבי", "בשרי", "פרווה", "חמץ",
    r"מכיל\s+קטניות", r"לאוכלי\s+קטניות", "קטניות", "פארווע|פארעווע", "מילכיג", "פליישיג",
    r"כשר\s+למהדרין", "למהדרין", r"כולל\s+פסח", r"לכל\s+ימות\s+השנה")]


def split_status(text):
    """(the seal's own wording, product-status wording found in it)"""
    text, found = re.sub("[\u0591-\u05c7]", "", str(text or "")), []
    for rx in STATUS_WORDS:
        text = rx.sub(lambda m: found.append(m[0].strip()) or " ", text)
    words = text.split()
    if len(words) > 1:
        keep = [w for w in words if not re.fullmatch("P|D|DE|DP|D-P|M", w, re.I)]
        if keep:
            found += [w.upper() for w in words if w not in keep]
            words = keep
    return " ".join(words).strip(" -–—,;:|/"), found


def clean(raw, cat=None):
    """One reading of one seal in a fixed shape. Anything unexpected becomes "not sure", never a guess."""
    raw = raw if isinstance(raw, dict) else {}
    text = lambda k, n: re.sub("[\x00-\x1f\u202a-\u202e\u2066-\u2069]", " ", str(raw.get(k) or ""))[:n]
    name, s1 = split_status(text("name", 300))
    hebrew, s2 = split_status(text("hebrew", 300))
    shape = str(raw.get("shape") or "other").lower()
    marks = raw.get("marks") or []
    marks = [marks] if isinstance(marks, str) else marks if isinstance(marks, list) else ["other"]
    star = raw.get("star_points", 0)
    letters = re.sub("[^A-Z]", "", text("letters", 40).upper())
    if not name and hebrew and not HEBREW.search(hebrew):
        name, hebrew = hebrew, ""               # put in the wrong field
    if not letters and re.fullmatch("[A-Za-z]{1,3}", name):
        letters, name = name.upper(), ""        # letters, not a name
    if len(letters) > 6:                        # a whole name, not a code
        name, letters = (name + " " + text("letters", 40)).strip(), ""
    return {"letters": letters, "shape": shape if shape in SHAPES else "other",
            "marks": list(dict.fromkeys(k for m in map(str, marks) if m for k in ([m] if m in MARKS or cat and m in cat.drawings else
                                        cat and cat.marks_in(m) or ["other"]))),
            "star_points": star if star in (0, 5, 6) else 0 if star is None else -1,
            "name": name, "hebrew": hebrew, "beside": text("beside", 80).strip(),
            "status": " · ".join(dict.fromkeys([x for x in [text("status_words", 200).strip(), *s1, *s2] if x])),
            "registered": bool(raw.get("registered"))}


def identify(cat, r):
    """Which agencies this one reading can be, and whether it is sure of one. "fits" holds those whose real seal is printed so."""
    real = cat.printed(r)
    fits = [] if r["registered"] else [k for kind in ("named", "bare", "partly") for k in real[kind]]
    return dict(who_it_is(cat, r, real), fits=list(dict.fromkeys(fits)))


def who_it_is(cat, r, real):
    """By the names on record, then by how the real seals are printed. "beside": real seals it could be mistaken for."""
    out = by_name(cat, r)
    union = lambda *lists: list(dict.fromkeys(k for ids in lists for k in ids))
    if r["registered"]:
        return dict(out, sure=False, beside=[])
    named = [k for i, k in enumerate(real["named"]) if not cat.twins(k) & set(real["named"][:i])]
    telling = {t for t in cat.telling(norm(r["name"] + " " + r["hebrew"])) if not t.isdigit()}
    rivals = [k for k in (cat.family(r["letters"]) if r["letters"] else cat.words_of)
              if named and k != named[0] and k not in cat.twins(named[0]) and telling <= cat.words_of[k]]
    exact = lambda k: len(telling & (cat.words_of[k] | {w for s in cat.seals if s["id"] == k for w in s["telling"]}))
    rivals += [k for k in out["ids"] if named and k != named[0] and exact(k) >= exact(named[0]) and k not in cat.twins(named[0])]
    if len(named) == 1 and not rivals and not (out["sure"] and out["ids"] != named):    # the wording of one real seal
        beside = [k for k in union(out["ids"], real["bare"], real["partly"]) if k != named[0] and k not in cat.twins(named[0])]
        return {"sure": True, "ids": named, "beside": beside, "spelled": out.get("spelled") and out["ids"] == named}
    if not out["sure"] and not named and len(real["bare"]) == 1 and real.get("sure") == real["bare"]:
        return {"sure": True, "ids": real["bare"], "beside": [k for k in union(real["partly"], out["ids"]) if k != real["bare"][0]]}
    if out["sure"] and named in ([], out["ids"]):
        return dict(out, beside=[k for k in union(real["bare"], real["partly"]) if k not in out["ids"]], bare=[
            k for k in real["bare"] if k not in out["ids"]])
    return dict(out, sure=False, beside=[], ids=union(named, real["bare"], out["ids"], real["partly"] if len(out["ids"]) < 8 else []))


def by_name(cat, r):
    """The same from the recorded names and look-alike letters alone."""
    wording = (r["name"] + " " + r["hebrew"]).strip()
    named = cat.named(wording)
    sure, lettered = cat.lettered(r["letters"], r["shape"], r["star_points"], r["marks"]) if r["letters"] else (False, [])
    extra = re.sub(r"\bכשר\b", "", r["hebrew"]).strip()     # "kosher" names nobody
    if r["registered"] or (extra and r["letters"] in ("K", "OK", "KP", "OKP", "U", "OU")):
        sure = False                            # ® is not a seal; these seals have no Hebrew in them
    out = {"sure": False, "ids": []}
    union = lambda *lists: list(dict.fromkeys(k for ids in lists for k in ids))
    if len(named) == 1:
        key, (others, doubtful) = next(iter(named.items()))
        doubts = union(cat.strangers(key, wording), others, [key] if doubtful or cat.foreign(key, wording) else [])
        if r["letters"]:
            # The name must belong to the letters in this outline, or to letters the agency writes itself.
            own = any(re.sub("[^A-Z]", "", n.upper()) == r["letters"] for n in cat.agencies[key]["names"])
            if key in lettered:
                doubts = doubts if sure and not cat.strangers(key, wording) else union(lettered, doubts)
                doubts = [] if sure and lettered == [key] and not cat.strangers(key, wording) else doubts
            elif r["letters"] in cat.lookalikes or not own:
                doubts = union(lettered, doubts, [key])
        else:
            outline = cat.outlined(r["shape"], r["star_points"], r["marks"])
            if outline is not None and key not in outline:
                doubts = union(doubts, [key])
        out.update(sure=not doubts, ids=union([key], doubts), spelled=" " in norm(wording) and len(norm(wording)) >= 10)
    elif named:
        both = [b for b in named if b in lettered]
        out.update(ids=union(both, named))
    elif lettered:
        # Letters alone, but the seal also names someone we do not know: not sure.
        telling = [t for t in cat.telling(norm(wording)) if not t.isdigit() and t not in ("laitier", "lacteo")]
        stray = [t for t in telling if len(t) >= 3 and t != fold(r["letters"].lower())
                 and not all(t in cat.words_of[b] for b in lettered)]
        odd = r["shape"] in ("triangle", "star") and wording and len(r["letters"]) > 1
        out.update(sure=sure and not stray and not odd and cat.drawn(lettered[0], r), ids=lettered)
    else:
        out.update(ids=cat.resembling(wording))
    return out


def hebrew_seal(r):
    he, la = len(HEBREW.findall(r["hebrew"] + r["name"])), len(re.findall("[A-Za-z]", r["name"] + r["letters"]))
    return (he >= 4 and he >= la and r["letters"] not in ("U", "OU", "OK")) or (he >= 2 and not r["letters"] and not la)


def same_wording(a, b):
    a, b = ({fold(t) for t in norm(r["hebrew"] or r["name"]).split()} for r in (a, b))
    return bool(a) and (a == b or len([t for t in a & b if len(t) >= 3]) >= 2)


def compare_reads(cat, first, second):
    """One agency only when both readings are sure of the same one."""
    a, b = identify(cat, first), identify(cat, second)
    ids = [x for x in a["ids"] if x in b["ids"]] + [x for x in a["ids"] + b["ids"] if x not in a["ids"] or x not in b["ids"]]
    out = {"sure": False, "ids": list(dict.fromkeys(ids))}
    if a["sure"] and b["sure"] and a["ids"] == b["ids"]:
        hebrew = hebrew_seal(first) or hebrew_seal(second)
        out["sure"] = not hebrew or same_wording(first, second)
        out["spelled"] = bool(a.get("spelled") and b.get("spelled")) and not hebrew
    out["fits"] = [k for k in a["fits"] if k in b["fits"]]
    for k in ("beside", "bare"):
        out[k] = [x for x in dict.fromkeys([*a.get(k, []), *b.get(k, [])]) if x not in out["ids"]]
    return out


def covers(agency, product_text, seal_text):
    """Does the recommendation cover this product?"""
    basis = agency["basis"]
    if any(not b.startswith("kosharot") for b in basis):
        return True
    limits, text = agency.get("limits", []), product_text + " " + seal_text
    if "leafy-greens" in limits and re.search(
            "leafy|lettuce|spinach|kale|arugula|herb mix|salad greens|ירק עלים|חסה|תרד|כוסברה|פטרוזיליה|שמיר", text, re.I):
        return False
    if "date-spreads" in limits and re.search("date spread|date paste|silan|ממרח תמרים|סילאן", text, re.I):
        return False
    if "kosharot-blanket" in basis:
        return True
    return "kosharot-mehadrin" in basis and bool(
        re.search("mehadrin", agency["name"], re.I) or re.search("מהדרין|mehadrin", text, re.I))


def conflicts(label, seals, passover):
    """Wording on the package that contradicts itself."""
    text = " · ".join([label] + [x for r in seals for x in (r["beside"], r["status"], r["name"], r["hebrew"]) if x])
    beside = {r["beside"].strip().upper() for r in seals}
    has = lambda rx: bool(re.search(rx, text, re.I))
    dairy = has(r"\b(dairy|chalav|cholov)\b|חלבי") or bool(beside & {"D", "D-P", "DP"})
    meat = has(r"\b(meat|glatt|fleishig)\b|בשרי") or bool(beside & {"MEAT", "GLATT", "M"})
    pareve = has(r"\b(pareve|parve|parev)\b|פרווה")
    out, notes = [], []
    if has(r"לא\s*כשר(?!\s*לפסח)|\bnot kosher\b(?! for)|\bnon[- ]kosher\b"):
        out.append("the package says it is not kosher")
    if dairy and meat:
        out.append("the package is marked both dairy and meat")
    if pareve and (dairy or meat):
        out.append("the package is marked pareve and also %s" % ("dairy" if dairy else "meat"))
    if has(r"\bmevushal\b|מבושל") and has(r"\b(non[- ]?mevushal|not mevushal)\b|לא\s*מבושל"):
        out.append("the package says both mevushal and not mevushal")
    if passover_words(text)["not"]:
        (out if passover else notes).append("the package says it is not for Passover")
    if has(r"\b(?:cholov|chalav|chalev)[\s-]+stam\b"):
        notes.append("the package says cholov stam")
    return out, notes


def kitniyot(text, passover=False):
    """Whether the label says that this is for people who eat kitniyot."""
    # The OU prints "OU Kitniyot: Acceptable for those who consume kitniyot on Passover". It matters only then.
    if passover and re.search(r"\bO\.?U\.?[\s-]*kitniyo[ts]\b|(?<!not )\b(?:consume|eat|use)\s+kitniyo[ts]\b", text, re.I):
        return True
    if re.search(r"ללא\s+קטניות|בלי\s+קטניות|אין\s+(?:בו\s+|בה\s+)?קטניות|ללא\s+חשש\s+קטניות", text) \
            and not re.search(r"לאוכלי\s+קטניות|מכיל(?:ה)?\s+קטניות", text):
        return False
    return bool(re.search(r"לאוכלי\s+קטני(?:ו)?ת|מכיל(?:ה)?\s+קטניות", text)
                or re.search(r"\bfor kitniyot eaters\b|\bkitniyot eaters only\b|\bcontains kitniyot\b", text, re.I))


_NOT_EN = re.compile(r"\b(not|no|non|never|isn'?t|aren'?t|wasn'?t|weren'?t|doesn'?t|don'?t|cannot|can'?t)(?:[\s-]+(?:longer|"
                     r"certified|approved|endorsed|suitable|intended|meant|valid|acceptable|kosher|for|as|use|only))*[\s-]+"
                     r"(?:passover|pesach)\b", re.I)
_NOT_HE = re.compile(r"(?:לא\s+כולל\s+פסח)|(?:לא|אינו|אינה|אינם|ולא|ללא|אין|בלי)\s*(?:מאושר\s*)?(?:ככשר\s+|כשר\s+)?לפסח")


def passover_words(text):
    """Whether the wording says for Passover, or not. A negated phrase never counts as a yes."""
    text = re.sub("[\u0591-\u05c7]", "", text)
    no = bool(_NOT_EN.search(text) or _NOT_HE.search(text) or re.search(
        r"\bfor year[- ]round use only\b|\byear[- ]round only\b|לימות השנה בלבד", text, re.I))
    rest = _NOT_HE.sub(" ", _NOT_EN.sub(" ", text))
    yes = bool(re.search(r"kosher for passover|\bfor passover use\b|\bpassover use\b|כשר\s+לפסח|כולל\s+פסח|"
                         r"(?:kasher|kosher)\s+(?:le|li|l['’])\s*-?\s*pesach", rest, re.I))
    return {"not": no, "yes": yes}


_NOTE_SKIP = set("""the and with without kosher certified organic natural flavor flavors flavoured flavored product food frozen
    fresh traditional style brand new all for from in of a an by s""".split())


def _note_words(text):
    words = re.sub("[^a-z0-9\u0590-\u05ff ]", " ", str(text or "").lower()).split()
    return {w[:-1] if len(w) > 3 and re.fullmatch("[a-z]+s", w) else w for w in words if len(w) >= 3 and w not in _NOTE_SKIP}


def product_note(notes, product, label):
    """A past "not recommended" answer about exactly this product."""
    want, hay = _note_words(product), _note_words(product + " " + label)
    best, most = None, 0
    for n in notes if len(want) >= 2 else []:
        have = _note_words(n["product"])
        if n["verdict"] != "not-recommended" or len(have) < 2:
            continue
        both, seen = len(want & have), len(have & hay) / len(have)
        if ((both >= 3 and both / len(want) >= .75 and seen >= .5) or (both >= 2 and both == len(want) and seen >= .75)) \
                and both > most:
            best, most = n, both
    return best


def options(cat, ids, same=()):
    """Pictures for the person to choose from, at most eight, the ones that looked the same first."""
    out = []
    for key in ids:
        codes = cat.agencies[key]["pictures"]
        if codes:
            out.append(next((c for c in codes if c in same), codes[0]))
    out.sort(key=lambda c: c not in same)
    return out[:8]


def probably(cat, found, same, different):
    """The two to four agencies whose real seal is printed as this one was read: it is probably one of them."""
    ids = [k for k in found["ids"] if k in found["fits"]]
    ids = ids if len(ids) > 1 else found["ids"]
    if same:                                    # some pictures looked the same: the others are out
        ids = [k for k in ids if not any(c in different for c in cat.agencies[k]["pictures"]) or any(cat.by_picture[c] == k for c in same)]
    return ids if 1 < len(ids) < 5 else []


def look_beside(cat, key, first, real=()):
    """Pictures to hold against the photo: the match, and the seals it is most easily mistaken for (real ones first)."""
    own = cat.agencies[key]["pictures"][:3]
    near = [b for b in dict.fromkeys([*real, *(cat.family(first["letters"]) if first["letters"] else [])]) if b != key]
    if not near:
        near = [b for b in cat.resembling(" ".join(cat.agencies[key]["names"][:3]), 6) if b != key]
    twins = cat.twins(key)
    others = [c for b in near if b not in twins for c in cat.agencies[b]["pictures"][:3 if b in real else 1]][:8]
    return own, others


def known_codes(cat, given):
    return [c for c in given if isinstance(c, str) and c in cat.by_picture] if isinstance(given, list) else []


def by_the_pictures(cat, found, same, different):
    """(the agency, pictures still to look at) when the letters fit several: the one whose picture alone is the same."""
    if not found["fits"]:
        return None, []
    ids = [k for k in found["fits"] if k in found["ids"]] + [k for k in found["ids"] if k not in found["fits"]]
    shown = [c for k in ids[:8] for c in cat.agencies[k]["pictures"][:3 if k in found["fits"] else 1]][:12]
    if not all(c in same + different for c in shown):
        return None, shown
    hits = list(dict.fromkeys(cat.by_picture[c] for c in same))
    one = hits and hits[0] in found["fits"] and all(k in cat.twins(hits[0]) for k in hits[1:]) and not set(same) & set(different)
    return (hits[0] if one else None), []


def judge(cat, seal, photo, product_text):
    """One seal: what it is and what may be said about it."""
    first = clean(seal.get("first"), cat)
    if not seal.get("second"):
        return {"state": "read-again"}
    second = clean(seal["second"], cat)
    seen = " ".join([first["name"], first["hebrew"], first["status"], second["name"], second["hebrew"], second["status"]])
    found = compare_reads(cat, first, second)
    if not found["ids"]:
        read = first["letters"] or first["name"] or first["hebrew"]
        return {"state": "unknown", "read": " ".join(x for x in (first["letters"], first["name"], first["hebrew"]) if x)
                if read else ""}
    same, different = (known_codes(cat, seal.get(k)) for k in ("same", "different"))
    key = found["ids"][0]

    def is_it(k):
        status = cat.agencies[k]["status"]
        if status in ("recommended", "limited"):
            status = "recommended" if covers(cat.agencies[k], product_text, seen) else "limited"
        return {"state": "found", "id": k, "status": status}

    if not found["sure"]:
        key, look = by_the_pictures(cat, found, same, different)
        if look:
            return {"state": "narrow", "pictures": look}
        return is_it(key) if key else {"state": "choose", "ids": found["ids"], "same": same, "probably": probably(cat, found, same, different)}
    out, agency = is_it(key), cat.agencies[key]
    status = out["status"]
    also = list(dict.fromkeys(cat.by_picture[c] for c in same if cat.by_picture[c] != key))
    rivals = found["bare"] + [b for b in found["beside"] if len(first["letters"]) > 1 and b in found["fits"]
                              and cat.agencies[b]["status"] == "recommended"]
    # The photo is held against others too. When theirs alone is the same, and the letters fit it, it is theirs.
    theirs = also[0] if also and also[0] in found["fits"] and all(k in cat.twins(also[0]) for k in also[1:]) \
        and agency["pictures"] and all(c in different for c in agency["pictures"][:3]) and not set(same) & set(different) else None
    rivals = [cat.agencies[b]["pictures"][0] for b in rivals if cat.agencies[b]["pictures"]][:5]
    if status != "recommended" and rivals:
        # Real seals look like this one too: "not recommended" only after holding their pictures against it.
        shown = rivals
        if not all(c in same + different for c in shown):
            return {"state": "look", "id": key, "pictures": agency["pictures"][:3] + shown}
        if theirs:
            return is_it(theirs)
        if any(c not in different for c in shown):
            return {"state": "choose", "ids": list(dict.fromkeys(also + [key])), "same": same}
    if status != "recommended" and key != "plain-k" and any(c in different for c in agency["pictures"]) \
            and not any(c in same for c in agency["pictures"]):
        return {"state": "choose", "ids": found["ids"], "same": same}
    if status != "recommended":
        return out
    # A name in print is not the seal: where there is a picture, only a seal that matches it can be recommended.
    own, others = look_beside(cat, key, first, found["bare"] + found["beside"][:3])
    if not own:                                 # nothing to compare with: both readings must hold its full name
        clear = found.get("spelled") and str(photo.get("quality")) in ("good", "fair")
        return out if clear else {"state": "no-picture", "id": key}
    if not all(c in same + different for c in others) or not any(c in same for c in own) and not all(c in different for c in own):
        return {"state": "look", "id": key, "pictures": own + others}
    if set(same) & set(own) and all(k in cat.twins(key) for k in also) and not set(same) & set(different):
        return out
    if theirs:
        return is_it(theirs)
    ids = [*also, key, *found["beside"], *(cat.by_picture[c] for c in others)]
    return {"state": "choose", "ids": list(dict.fromkeys(ids)), "same": same}
