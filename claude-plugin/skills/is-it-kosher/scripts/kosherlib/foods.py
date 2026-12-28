"""Plain foods that need no symbol, produce checking, E-numbers, Pas Yisroel, past answers, other marks.

The wording of the lists is fixed; keep it word for word.
"""
import re


def norm(s):
    s = re.sub(r"[-_]", " ", str(s or "").lower())
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", s).split())


def _name_key(name):
    return name.lower()


# ---------- plain foods ----------

def _stem(w):
    return re.sub(r"s$", "", re.sub(r"ies$", "y", w))


def _hit(word, text):
    return any(t == word or _stem(t) == _stem(word) or (len(word) >= 4 and t.startswith(word))
               for t in text.split(" "))


_PLAIN_SKIP = set("is it kosher need needs hechsher certification the a an for of does do can i require required".split())
_QUALIFIERS = set("plain raw unflavored unflavoured fresh pure dry dried".split())


def plain(items, q):
    """Items on the "usually needs no symbol" list. Nothing at all when any word is not on the list."""
    words = [w for w in norm(q).split(" ") if len(w) > 1 and w not in _PLAIN_SKIP]
    if not words:
        return []
    phrase = " ".join(words)
    words = [w for w in words if w not in _QUALIFIERS] or words
    texts = [(norm(re.sub(r"\(not [^)]*\)", " ", i["name"], flags=re.I)), norm(i.get("keywords")), norm(i["category"]),
              norm(i.get("conditions"))) for i in items]
    scored = []
    for item, (name, kw, cat, cond) in zip(items, texts):
        primary = matched = score = 0
        for w in words:
            if _hit(w, name):
                primary, matched, score = primary + 1, matched + 1, score + 3
            elif _hit(w, kw):
                primary, matched, score = primary + 1, matched + 1, score + 2
            elif _hit(w, cat) or _hit(w, cond):
                matched, score = matched + 1, score + 1
        if phrase in name:
            score += 10
        elif all(_hit(w, name) for w in phrase.split(" ")):
            score += 5
        if matched:
            scored.append((matched, score, primary, item))
    if not all(any(_hit(w, t) for t4 in texts for t in t4) for w in words):
        return []
    if len(words) > 1 and any(x[0] == len(words) for x in scored):
        scored = [x for x in scored if x[0] == len(words)]
    if any(x[2] for x in scored):
        scored = [x for x in scored if x[2]]
    scored.sort(key=lambda x: (-x[0], -x[1], _name_key(x[3]["name"])))
    return [x[3] for x in scored]


def is_about(item, q):
    """Is this item the food that was asked about, and not one that only mentions it in its conditions?"""
    own = norm(item["name"]) + " " + norm(item.get("keywords")) + " " + norm(item["category"])
    return any(_hit(w, own) for w in norm(q).split(" ") if len(w) > 1 and w not in _PLAIN_SKIP | _QUALIFIERS) or bool(
        set(norm(q).split(" ")) & _QUALIFIERS)


def same_food(item, q):
    """Is this item's name, without what it says in brackets, exactly what was asked?"""
    bare = lambda s: [_stem(w) for w in norm(re.sub(r"\([^)]*\)", " ", s)).split(" ") if w not in _PLAIN_SKIP | _QUALIFIERS]
    return bare(item["name"]) == bare(q)


# ---------- produce ----------

def _singular(w):
    if re.search(r"ies$", w) and len(w) > 3:
        return w[:-3] + "y"
    if re.search(r"(s|x|z|ch|sh)es$", w):
        return w[:-2]
    if re.search(r"s$", w) and not re.search(r"ss$", w) and len(w) > 2:
        return w[:-1]
    return w


def _words(s):
    return [_singular(w) for w in norm(s).split(" ") if w]


_PRODUCE_SKIP = set("the a an fresh how to check for bugs insects kosher is do i need".split())


def produce(items, q):
    qw = [w for w in _words(q) if w not in _PRODUCE_SKIP]
    if not qw:
        return []
    qn = " ".join(qw)
    if qn == "berry":
        return sorted((i for i in items if any(w.endswith("berry") for w in _words(i["name"]))),
                      key=lambda i: _name_key(i["name"]))
    scored = []
    for it in items:
        best = best_hit = 0
        for name in [it["name"]] + it["aka"]:
            nw = _words(name)
            nn = " ".join(nw)
            hit = sum(w in nw for w in qw)
            best_hit = max(best_hit, hit)
            if nn == qn:
                best = max(best, 100)
            elif nn.startswith(qn) or qn.startswith(nn):
                best = max(best, 70)
            elif hit:
                best = max(best, 30 + 10 * hit - abs(len(nw) - len(qw)))
        if best > 0:
            scored.append((best, best_hit, it))
    if len(qw) > 1 and any(x[1] == len(qw) for x in scored):
        scored = [x for x in scored if x[1] == len(qw)]
    if any(x[0] >= 100 for x in scored):
        scored = [x for x in scored if x[1] > 0]
    scored.sort(key=lambda x: (-x[0], _name_key(x[2]["name"])))
    return [x[2] for x in scored]


def produce_card(data, it):
    """Everything there is to say about one item, in order."""
    m = data["methods"].get(it["method"]) if it["method"] else None
    keys = list(dict.fromkeys(it["sources"] + [k for k in (m or {}).get("sourceKeys", []) if k in data["sources"]]))
    out = {"name": it["name"], "level": data["catLabel"].get(it["cat"], it["cat"])}
    if it["aka"]:
        out["also"] = ", ".join(it["aka"])
    out["note"] = "Fresh produce outside Israel generally needs no hechsher — insect checking below still applies."
    if it["why"]:
        out["why"] = it["why"]
    if m:
        out["how"] = m["label"]
    out["steps"] = it["extra"] + (m["steps"] if m else [])
    if it["cat"] == "must":
        out["if_found"] = ("If insects are found: repeat the washing/checking; if they keep appearing, do not use the "
                           "batch. Whole insects are not nullified in a mixture (OU).")
    if it["variants"]:
        out["frozen_canned_prewashed"] = it["variants"]
    if it["diffs"]:
        out["agencies_differ"] = it["diffs"]
    out["israel"] = data["israelNote"]
    out["sources"] = [{k: data["sources"][s][k] for k in ("label", "date", "scope", "url")} for s in keys]
    return out


# ---------- E-numbers ----------

_CODE = re.compile(r"\b(?:INS[\s-]?|E[\s-]?)(\d{3,4})([A-F])?\b", re.A)
_BARE = re.compile(r"\b(\d{3,4})([A-F])?\b", re.A)


def e_code(q):
    t = re.sub(r"^INS[\s-]*", "", str(q or "").upper().strip())
    t = re.sub(r"[\s.,;:()]", "", re.sub(r"^E[\s-]+(?=\d)", "E", t))
    m = re.fullmatch(r"E?(\d{3,4})([A-F])?", t, re.A)
    return "E" + m[1] + (m[2] or "").lower() if m else ""


def _codes_in(raw):
    hits = [m[0] for m in _CODE.finditer(raw.upper())]
    if not hits and re.fullmatch(r"[\dA-Fa-f\s,;/+&()-]+", raw, re.A) and re.search(r"\d{3,4}", raw):
        hits = [m[0] for m in _BARE.finditer(raw.upper())]
    return hits


def e_numbers(items, q):
    raw = str(q or "").strip()
    if not raw:
        return []
    hits = _codes_in(raw)
    if hits:
        rest = raw.upper()
        for h in hits:
            rest = rest.replace(h, " ", 1)
        words = bool(re.search(r"[A-Z]{3,}", re.sub(r"\bINS\b", " ", rest)))
        if len(hits) > 1 or words:
            found = [i for h in hits for i in e_numbers(items, h)] + (e_numbers(items, rest.lower()) if words else [])
            return list({i["code"]: i for i in found}.values())
    code = e_code(raw)
    if code:
        return [i for i in items if i["code"].startswith(code) and re.fullmatch(r"[a-f]?", i["code"][len(code):])]
    frag = re.sub(r"[\s-]", "", re.sub(r"^INS[\s-]*", "", raw.upper()))
    if re.fullmatch(r"E?\d{1,2}", frag, re.A):
        return [i for i in items if i["code"].startswith("E" + re.sub("^E", "", frag))]
    words = [w for w in re.split(r"[^a-z0-9]+", raw.lower()) if len(w) > 2 and w not in ("the", "and", "for", "kosher")]
    if not words:
        return []
    return [i for i in items if all(any(t.startswith(w) for t in re.split(
        r"[^a-z0-9]+", (i["code"] + " " + i["name"] + " " + (i.get("aliases") or "")).lower()) if t) for w in words)]


def e_missing(items, q):
    """Codes that were asked about but are not in the guide. That is not a ruling either way."""
    return [c for c in dict.fromkeys(e_code(h) for h in _codes_in(str(q or "").strip()))
            if c and not e_numbers(items, c)]


# ---------- Kof-K Pas Yisroel ----------

def _company(v):
    v = re.sub(r"[’']", "", str(v or "").lower()).replace("&", " and ")
    return " " + re.sub(r"[^a-z0-9]+", " ", v).strip() + " "


def pas_yisroel(companies, product, maker="", label=""):
    """What the Kof-K list says about this product. Only for a package that carries the Kof-K seal."""
    hay, prod = _company(" ".join(x for x in (product, maker, label) if x)), _company(product)
    hit = next((c for c in companies if any(_company(a) in hay for a in [c["company"]] + (c.get("aliases") or []))), None)
    if not hit:
        return ""
    src, name, rule = "Kof-K Pas Yisroel list (kof-k.org/pas-yisroel-list, retrieved Dec 20, 2026)", hit["company"], hit["rule"]

    def has(words):
        return any(_company(w) in prod for w in words or [])

    if rule == "lot-code":
        return (f'Pas Yisroel: only when "{hit["lotCode"]}" appears in the lot code — {name}, per the {src}; check the lot '
                "code on this package")
    if rule == "select-items":
        return f"Pas Yisroel: select items only — {name}; contact the Kof-K office to confirm this item ({src})"
    if rule == "bread-rolls-only":
        if has(hit.get("notCertified")):
            return (f"Pas Yisroel: not covered — {name} pastry/sweet goods are NOT certified Kosher by the Kof-K per the "
                    f"{src}; check this package carefully")
        if has(hit.get("notPas")):
            return f"NOT pas Yisroel — {name} bagels are certified Kosher but are not Pas Yisroel per the {src}"
        if re.search(r"\b(bread|rolls?|buns?|loaf|loaves|challah)\b", prod):
            return f"Pas Yisroel ({src}: {name} — bread and rolls only)"
        return (f"Pas Yisroel: not stated — {name} is listed for bread and rolls only ({src}); check if this product is in "
                "that scope")
    if rule == "all-except" and has(hit.get("except")):
        return f"NOT pas Yisroel — {name} exception on the {src}: {hit['note']}"
    if rule in ("all", "all-except"):
        return f"Pas Yisroel ({src}: {name} — {hit['note']})"
    return ""


# ---------- past answers and marks that are not kosher symbols ----------

def lookup(rows, q, fields, limit=8):
    """Rows holding every word of the question, those with it in the first field first."""
    words = [w for w in norm(q).split(" ") if w and w not in _PLAIN_SKIP]
    if not words:
        return []
    out = []
    for r in rows:
        first, all_text = norm(r.get(fields[0])), norm(" ".join(str(r.get(f) or "") for f in fields))
        if all(_hit(w, all_text) for w in words):
            out.append((-(first == " ".join(words)), -sum(_hit(w, first) for w in words), len(first), r))
    out.sort(key=lambda x: x[:3])
    return [r for *_, r in out[:limit]]
