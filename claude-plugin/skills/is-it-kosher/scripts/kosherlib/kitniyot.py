"""Who may eat a product on Passover: those who eat kitniyot, or everyone. A phrase counts only when it plainly says so."""
import re

from .seals import passover_words, plain_text

# The same words in one spelling: "kitniyot", "canola", and @eaters and @abstainers for the people who do or do not eat it.
_WORDS = (
    (r"\bo\.u\.(?=[ -]*(?:[kq]itn|קי?טנ))", "ou"),
    (r"[kq]itn[iy]{1,3}o(?:th?|s)\b|קי?טניו?ת\b", "kitniyot"),
    (r"([א-ת])kitniyot", r"\1 kitniyot"),
    (r"\b(eats?|eating|consum(?:e|es|ing)|uses?|using|contains) legumes\b", r"\1 kitniyot"),
    (r"\blegumes? (eaters?|consumers?)\b", r"kitniyot \1"),
    (r"(אוכלי|מכילה?) (?:שמן )?(?:לי?פתית|קנולה)", r"\1 canola"),
    (r"(אוכלי|מכילה?) שמן kitniyot", r"\1 kitniyot"),
    (r"\bl[e']{0,2}[ -]?h?o[a-z]{0,3}l(?:ei|ey|e|i|im)[ -]kitniyot", "for @eaters"),      # "Le'ochlei kitniyot"
    (r"\b(?:(?:do|does|did)(?: not|n't)|don't|doesn't|never|ne|no|not) (?:eat|consum|consom|us|mang|com)[a-z]*(?: pas)?(?: any| des| de| les)? kitniyot|"
     r"\b(?:refrain|avoid|abstain)(?:s|ing)?(?: from)?(?: eating| consuming| using)?(?: any)? kitniyot|"
     r"ש?(?:לא|אינו|אינה|אינם|אינן) ?ל?אוכל(?:ת|ים|ות|י)? kitniyot|ה?נמנע(?:ים|ת|ות)? מ(?:אכילת)? ?kitniyot|נוהג(?:ים|ת|ות)? ב?איסור (?:ב )?kitniyot", "@abstainers"),
    (r"\b(?:eats?|eating|consum(?:e|es|ing)|uses?|using|mangent|mangeant|consomment|consommant|comen|consumen|consommateurs?(?: de)?|consumidores de)(?: des| les| de| du)? kitniyot|"
     r"\bkitniyot (?:eaters?|consumers?|users?)\b|ה?אוכל(?:י|ים|ות|ת)? kitniyot", "@eaters"),
)
_NOT = r"\b(?:not|never|cannot|no longer|[a-z]+n't|un(?:suitable|fit|acceptable)|לא|אינו|אינה|אינם|אינן|אסורה?)\b"
_DOUBT = _NOT + (r"|\b(?:if|when|unless|until|where|look|see|ask|try|consult|check|pending|expired|formerly|previously|others?|our|available|many|some|except|during|sauf|pas|"
                 r"למעט|חוץ|אם|כאשר|בכפוף|בתנאי|חפשו|שאלו)\b|[?]")
_FOR = r"(?:\b(?:for|by|pour|para)\b[^,:]{0,40}?|(?<![א-ת])ל[^,:]{0,25}?)"
_FILLER = r"(?:any|all|added|trace|traces|contain|contains|containing|of|a|the|cha?o?metz|gebrokts|or|and|nor|de|du|des|ni|et|כל|שום|מ?חשש|תערובת|תוספת|שמן|קמח|רכיבי|של|מ|ו|או|מכילה?|בו|בה|ו?שרויה|ו?חמץ|ו?ללא)"
_NONE = (r"(?:\b(?:no|non|not|without|free of|free from|zero|sans|sin|libre de|(?:ne )?contient pas)\b|(?<![א-ת])ו?(?:ללא|בלי|לא|אין|אינו|אינה|נקיה?|נטולת?)(?![א-ת]))"
         r"(?:[ ,-]+" + _FILLER + r")*(?:[ -]+(?:(?!\b(?:contain|contient|for|kosher|but|with|מכיל|כשר|לפסח))[^ .;·]+ ){1,6}?(?:or |nor |and |ni |או |ו ))?[ -]*kitniyot\b(?: ni [a-z]+)?|"
         r"\bkitniyot[ -]*(?:free|less)\b|\bkitniyot ?[:–-] ?(?:none|no|0)\b")
_KIND = r"(?:[ (]*(?:pareve|parve|dairy|d|p|פרווה|חלבי|למהדרין|mehadrin)\b\)?)*"
_WITH = r"(?:\b(?:contains?|contient|contiene|mechil|with|avec|con|including|includes)|(?<![א-ת])(?:מכיל(?:ה|ים)?|כולל|עם))(?: (?:חשש|רכיבי|des|de|du))? kitniyot\b"
_BESIDE = r"(?:\b(?:passover|pesach)|פסח)" + _KIND + r"[ ,:(–—-]*kitniyot\b"
_NEUTRAL = r"\b(?:kosher|certified|pareve|parve|dairy|d|p|only|symbol|כשר|פרווה|חלבי|בלבד|למהדרין|for passover|for pesach|לפסח)\b|[^\w@]+|\b\d+\b"
_OU = r"\(?\bou\)?[ -]*kitniyot\b"
_ALLOWED = (r"^(?:[^:]*" + _OU + r" ?[:–—-] ?|kosher )?(?:acceptable|suitable|approved|certified|permitted|kosher|fit|ok|good)(?: only)?(?: for use)? (?:for|by) (?:those |people |anyone |persons )?(?:who |that )?"
            r"@eaters (?:on|during|for) (?:passover|pesach)$")


def _parts(text):
    text = plain_text(text)
    for rx, words in _WORDS:
        text = re.sub(rx, words, text)
    return [x.strip() for x in re.split(r"[.;·!|]", re.sub(_NONE, " @none ", text)) if x.strip()]


def _alone(part, words=("kitniyot",)):
    return " ".join(re.sub(_NEUTRAL, " ", part).split()) in words


def _kind(part):
    """What one sentence says about kitniyot. "denied": it speaks of who eats it and does not simply allow them this."""
    if "@abstainers" in part:
        return "kitniyot" if re.search(_NOT, part) else "none" if re.search(_FOR + "@abstainers", part) else "denied"
    if "@eaters" in part:
        return "kitniyot" if re.search(_FOR + "@eaters", part) and not re.search(_DOUBT, part) else "denied"
    if re.search(r"(?:אוכלי|מכילה?) canola", part):
        return "denied" if re.search(_NOT, part) else "canola"
    if "kitniyot" in part:
        if re.search(_OU, part):
            return "kitniyot" if _alone(part, ("ou kitniyot",)) else "denied"
        return "kitniyot" if not re.search(_NOT, part) and (re.search(_WITH + "|" + _BESIDE, part) or _alone(part)) else "mention"
    return "none" if "@none" in part else ""


def who_eats(text):
    """What a person must eat on Passover to use this: "kitniyot" or "canola"; "none" when the label says that it has no kitniyot;
    empty when it does not say, or not plainly."""
    kinds = {_kind(p) for p in _parts(text)}
    return "" if "denied" in kinds else next((k for k in ("kitniyot", "canola") if k in kinds), "" if "mention" in kinds else "none" if "none" in kinds else "")


def is_ou_kitniyot(text, beside_ou=False):
    """Whether the wording is that of the "OU Kitniyot" symbol, or, beside a circled U, only the word."""
    return any(_alone(p, ("ou kitniyot", "kitniyot") if beside_ou else ("ou kitniyot",)) for p in _parts(text))


def without(text):
    """The wording as it is when what it says about kitniyot is left out: a year or a condition may stand after it."""
    text = " . ".join(_parts(text)).replace("@none", ",")
    text = re.sub(r"[ ,:(–—-]*(?:\b(?:only|acceptable|suitable|for|by|pour|para|those|people|anyone|persons|ceux|who|that|which|qui)\b ?|רק ל?|ל)*@(?:eaters|abstainers)(?: (?:only|בלבד)\b)?\)?", " ", text)
    return re.sub(_WITH + r"|[ ,:(–—-]*\bkitniyot\b(?: (?:only|בלבד)\b)?\)?|מכילה? canola|ל?אוכלי canola", " ", text)


def passover_said(text):
    """seals.passover_words, where a condition that stands after the words about kitniyot counts too, and so does a label that allows
    this to those who eat kitniyot."""
    said = passover_words(text)
    yes = said["yes"] and passover_words(without(text))["yes"] or any(re.search(_ALLOWED, p) and not re.search(_DOUBT.replace("|during", ""), p) for p in _parts(text))
    return {"not": said["not"], "yes": bool(yes) and not said["not"]}
