"""Who may eat a product on Passover: those who eat kitniyot, or everyone. A phrase counts only when it plainly says so."""
import re

from .seals import passover_words, plain_text

_CHAMETZ = r"(?:cha?o?metz|hamet[sz]|חמץ)"
_BEFORE = r"(?<![א-ת])"
# The same words in one spelling: "kitniyot", "canola", and @eaters and @abstainers for the people who do or do not eat it.
_EAT = r"(?:eats?|eating|consum(?:e|es|ing)|uses?|using|mangent|mangeant|consomment|consommant|comen?|consumen|mangian?o?|consommateurs?(?: de)?|consumidores de)"
_LEGUMES = r"(?:(?:rice|corn|legumes|beans|arroz|riz) (?:and|or|et|y|e) )?"
_WORDS = (
    (r"\bo\.u\.(?=[ -]*(?:[kq]itn|קי?טנ))", "ou"),
    (r"[kq]itn[iye]{1,3}(?:o(?:th?|ys|s)|ys)\b|קי?טניו?ת\b|\bкитни[а-я]*", "kitniyot"),
    (r"[\"“”„״«»'׳]+ ?kitniyot ?[\"“”״«»'׳]+", "kitniyot"),
    (r"([א-ת])kitniyot", r"\1 kitniyot"),
    (r"\blegumes? ?\( ?kitniyot ?\)|\bkitniyot ?\( ?legumes? ?\)", "kitniyot"),
    (r"\b(eats?|eating|consum(?:e|es|ing)|uses?|using|contain|contains) legumes\b", r"\1 kitniyot"),
    (r"\blegumes? (eaters?|consumers?)\b", r"kitniyot \1"),
    (r"(אוכלי|מכילה?) (?:שמן )?(?:לי?פתית|קנולה)", r"\1 canola"),
    (r"\b(contains?|eats?|consumes?|uses?) (?:canola|rapeseed)(?: oil)?\b", r"\1 canola"),
    (r"(אוכלי|מכילה?) שמן kitniyot", r"\1 kitniyot"),
    (r"אוכלי אורז(?: ?ו? kitniyot| ו ?kitniyot)?", "אוכלי kitniyot"),
    (r"\bl[e']{0,2}[ -]?h?o[a-z]{0,3}l(?:ei|ey|e|i|im)[ -]kitniyot", "for @eaters"),      # "Le'ochlei kitniyot"
    (r"\bnon[ -]kitniyot[ -](?:eaters?|consumers?|users?)\b|"
     r"\b(?:(?:do|does|did)(?: not|n't)|don't|doesn't|never|ne|no|not) (?:eat|consum|consom|us|mang|com)[a-z]*(?: pas)?(?: any| des| de| les)? kitniyot|"
     r"\b(?:refrain|avoid|abstain)(?:s|ing)?(?: from)?(?: eating| consuming| using)?(?: any)? kitniyot|"
     r"ש?(?:לא|אינו|אינה|אינם|אינן) ?ל?אוכל(?:ת|ים|ות|י)? kitniyot|ה?נמנע(?:ים|ת|ות)? מ(?:אכילת)? ?kitniyot|נוהג(?:ים|ת|ות)? ב?איסור (?:ב )?kitniyot", "@abstainers"),
    (r"\b" + _EAT + r"(?: des| les| de| du)? " + _LEGUMES + r"kitniyot|\bkitniyot[ -](?:eaters?|consumers?|users?)\b|"
     r"ה?נוהג(?:ים|ת|ות)? (?:לאכול|באכילת) kitniyot|ה?אוכ(?:ל(?:י|ים|ות|ת)?|['׳]) kitniyot", "@eaters"),
)
# "no kitniyot": a "no", then nothing but words such as "any" or "trace of", or a list of other things that ends with "or kitniyot".
_NO = (r"(?:\b(?:no|without|free (?:of|from)|zero|sans|sin|sem|senza|libre de|без|neither|contains? (?:no|neither|zero)|(?:do(?:es)? not|do(?:es)?n't|not) (?:contain|include)(?:ing)?|(?:ne )?contient pas)\b|"
       + _BEFORE + r"ו?(?:ללא|בלי|אין(?: (?:בו|בה|בהם|בזה|במוצר))?|(?:לא|אינו|אינה|אינם|איננו|איננה) (?:מכיל(?:ה|ים)?|כולל(?:ת|ים)?)|נקי(?:ה|ים)?|נטול(?:ת|י|ות)?)(?![א-ת]))")
_ANY = r"(?:any|all|added|other|traces?|of|a|the|ingredients?|des|de|du|כל|שום|מ?ה?חשש|תערובת|תוספת|של|שמן|קמח|מ?רכיבי|מ)"
_THING = (r"(?:" + _CHAMETZ + r"|geb?rokts|geb?rochts|chrouya|matza[ho]?|wheat|gluten|legumes?|corn|soya?|soybeans?|rice|beans?|peas?|lentils?|mustard|sesame|seeds?|peanuts?|nuts?|grains?|oils?|starch|"
          r"dairy|milk|eggs?|sugar|preservatives|colou?rs?|colou?rings?|flavou?rs?|flavou?rings?|additives|gmo|msg|artificial|natural|חשש|תערובת|שרויה|גלוטן|סויה|תירס|אורז|חיטה|קמח|חלב|ביצים|אגוזים|סוכר|"
          r"חומרים|חומר|משמרים|משמר|צבעי|מאכל)")
_THEN = r"(?: ?[,/&] ?| )(?:(?:and|or|nor|et|ni|y|e) (?:no |any )?|(?:ו|או) ?(?:ללא |בלי )?)?"
_OR = r"(?: ?,)? ?(?:/|&|\b(?:and|or|nor|et|ni|y|e)\b(?: (?:no|any|other|without))*|" + _BEFORE + r"(?:או|ו)(?: ?(?:ללא|בלי|חשש))*)"
_THINGS = r"(?:" + _ANY + r"[ -]){0,4}" + _THING + r"\b(?:" + _THEN + r"(?:" + _ANY + r" )?" + _THING + r"\b){0,9}"
_NONE = (_NO + r"(?:[ -]" + _ANY + r"){0,5}[ -]?kitniyot\b(?!,? ?(?:contain|מכיל))|" + _NO + r"[ -]" + _THINGS + _OR + r" ?kitniyot\b|"
         + _NO + r"[ -]" + _THINGS + r" ?, ?kitniyot(?=" + _OR + r" ?" + _THING + r")|\bnon[ -]kitniyot\b|\bkitniyot[ -]*(?:free|less)\b|\bkitniyot ?[:–-] ?(?:none|no|0) ?(?=$|[.;·!|)])")
_NO_OTHER = _NO + r"[ -]" + _THINGS + r"|\bnon[ -][^\W\d_]+"
_EXCEPT = r"(?:except|other than|besides|apart from|aside from|save|excluding|but|unless|למעט|מלבד|חוץ|פרט|אלא|להוציא|sauf|salvo|excepto|hors)\b"
_NOT = r"\b(?:not|never|cannot|no longer|[a-z]+n't|un(?:suitable|fit|acceptable)|לא|אינו|אינה|אינם|אינן|אסורה?)\b"
_DOUBT = _NOT + (r"|\b(?:if|when|unless|until|where|look|see|ask|try|consult|check|pending|expired|formerly|previously|others?|our|available|many|some|except|during|sauf|pas|"
                 r"למעט|חוץ|אם|כאשר|בכפוף|בתנאי|חפשו|שאלו|להשיג)\b|[?]")
_ANOTHER = _DOUBT.replace("|during", "") + r"|\b(?:may|might|versions?|variet(?:y|ies)|editions?|flavou?rs|גרסה|גירסה|קיימת?|זמינה?)\b"
_FOR = r"(?:\b(?:for|by|pour|para|per)\b[^,:]{0,40}?(?:, ?(?:including|even|also|and)\b[^,:]{0,15}?)?|(?<![א-ת])ל[^,:]{0,25}?)"
_KIND = r"(?:[ (]*(?:pareve|parve|dairy|d|p|פרווה|חלבי|למהדרין|mehadrin)\b\)?)*"
_WITH = (r"(?:\b(?:contains?|containing|contiene|contient|contem|содержит|mechil|with|avec|con|including|includes)|(?<![א-ת])(?:[הש]?מכיל(?:ה|ים)?|כולל|עם)) ?:? ?(?:(?:" + _ANY + r"|" + _THING
         + r"|and|ו)[ ,]+){0,6}\(?kitniyot\b")
_MAYBE = r"\b(?:may|might|could|עלול(?:ה|ים)?|עשוי(?:ה|ים)?)\b"
_BESIDE = r"(?:\b(?:passover|pesach)|פסח)" + _KIND + r"[ ,:(–—-]*kitniyot\b"
_NEUTRAL = r"\b(?:kosher|certified|pareve|parve|dairy|d|p|only|symbol|כשר|פרווה|חלבי|בלבד|למהדרין|for passover|for pesach|לפסח)\b|[^\w@]+|\b\d+\b"
_OU = r"\(?\bou\)?[ -]*kitniyot\b"
_ALLOWED = (r"^(?:[^:]*" + _OU + r" ?[:–—-] ?|kosher )?(?:acceptable|suitable|approved|certified|permitted|kosher|fit|ok|good)(?: only)?(?: for use)? (?:for|by) (?:those |people |anyone |persons )?(?:who |that )?"
            r"@eaters (?:on|during|for) (?:passover|pesach)$")
# "Kosher for Passover. Only with a P": what the wording depends on may stand in a sentence of its own.
_ONLY = (r"(?:\b(?:only|solely|valid)(?: \w+)? (?:with|when|if|by|in|under|where|after)\b|\b(?:subject to|conditional|provided|contingent)\b|"
         + _BEFORE + r"(?:(?:רק|אך ורק) (?:עם\b|ב|כש|כאשר|אם\b|לאחר)|בכפוף|בתנאי|בצירוף|מותנה))")
_PROOF = r"[^.;·]{0,40}?(?:\b(?:p\b|sticker|seal|symbol|stamp|label|mark|hologram|certifi|hechsher|approval|signature)|מדבק|חותמ|חותם|תווית|הולוגרמ|הכשר|תעוד|אישור|סימון|חתימ)"
_CONDITION = r"(?:^[ (*]*|(?:\bpassover|\bpesach|פסח)\b.*?)" + _ONLY + _PROOF
_ABROAD = (
    (r"\b(k[ao]sher|casher|kascher|cacher)((?: \w+){0,2}) (?:para|per|pra) (?=p[ei]s[sa])", r"\1\2 for "),
    (r"\bкошер\w*(?: \w+)? (?:на|для) (?:песах|пейсах)\w*", "kosher for pesach"),
)


def _parts(text):
    text = plain_text(text)
    for rx, words in _WORDS:
        text = re.sub(rx, words, text)
    text = re.sub(r"@none(?=[ ,.;·()–—-]*" + _EXCEPT + ")", "@mention", re.sub(_NONE, " @none ", text))
    return [" ".join(x.split()) for x in re.split(r"[.;·!|]", re.sub(_NO_OTHER, " ", text)) if x.strip()]


def _alone(part, words=("kitniyot",)):
    return " ".join(re.sub(_NEUTRAL, " ", part).split()) in words


def _kinds(part):
    """What one sentence says about kitniyot. "denied": it speaks of who eats it and does not simply allow them this."""
    if "@none" in part:
        before, after = part.split("@none", 1)
        plain = not re.search(_ANOTHER, before.rsplit(",", 1)[-1]) and not re.match(r"[ -]*(?:versions?|variet|editions?|options?|גרסה|גירסה)", after)
        rest = " , ".join((before, after)).replace("@none", ",")
        return {"none" if plain else "mention"} | (_kinds(rest) if re.search("kitniyot|canola|@", rest) else set())
    if "@mention" in part:
        return {"mention"}
    if "@abstainers" in part:
        return {"kitniyot" if re.search(_NOT, part) else "none" if re.search(_FOR + "@abstainers", part) and not re.search(_DOUBT, part) else "denied"}
    if "@eaters" in part:
        return {"kitniyot" if re.search(_FOR + "@eaters", part) and not re.search(_DOUBT, part) else "denied"}
    if "canola" in part:
        return {"denied" if re.search(_NOT, part) else "mention" if re.search(_MAYBE, part) else "canola"} if re.search(r"(?:אוכלי|מכילה?|contains?|eats?|consumes?|uses?) canola", part) else set()
    if "kitniyot" in part:
        if re.search(_OU, part):
            return {"kitniyot" if _alone(part, ("ou kitniyot",)) else "denied"}
        return {"kitniyot" if not re.search(_NOT + "|" + _MAYBE, part) and (re.search(_WITH + "|" + _BESIDE, part) or _alone(part)) else "mention"}
    return set()


def who_eats(text):
    """What a person must eat on Passover to use this: "kitniyot" or "canola"; "none" when the label says that it has no kitniyot;
    empty when it does not say, or not plainly."""
    kinds = set().union(*map(_kinds, _parts(text)))
    return "" if "denied" in kinds else next((k for k in ("kitniyot", "canola") if k in kinds), "" if "mention" in kinds else "none" if "none" in kinds else "")


def mentioned(text):
    return any(map(_kinds, _parts(text)))


def is_ou_kitniyot(text, beside_ou=False):
    """Whether the wording is that of the "OU Kitniyot" symbol, or, beside a circled U, only the word."""
    return any(_alone(p, ("ou kitniyot", "kitniyot") if beside_ou else ("ou kitniyot",)) for p in _parts(text))


def without(text):
    """The wording as it is when what it says about kitniyot is left out: a year or a condition may stand after it."""
    text = " . ".join(_parts(text)).replace("@none", ",").replace("@mention", ",")
    only = r"(?: (?:only(?! (?:with|when|if|by|in|under|where|after)\b)|בלבד)\b)?"
    text = re.sub(r"[ ,:(–—-]*(?:\b(?:only|acceptable|suitable|for|by|pour|para|those|people|anyone|persons|ceux|who|that|which|qui)\b ?|רק ל?|ל)*@(?:eaters|abstainers)" + only + r"\)?", " ", text)
    return re.sub(_WITH + r"|[ ,:(–—-]*\bkitniyot\b" + only + r"\)?|מכילה? canola|ל?אוכלי canola", " ", text)


def passover_said(text):
    """seals.passover_words, where a condition that stands after the words about kitniyot or in the next sentence counts too, and so
    does a label that allows this to those who eat kitniyot."""
    for rx, words in _ABROAD:
        text = re.sub(r"(?<!\bnot )(?<!\bn[aã]o )(?<!\bне )(?<!é )" + rx, words, text, flags=re.I)
    said, parts = passover_words(text), _parts(text)
    yes = said["yes"] and passover_words(without(text))["yes"] or any(re.search(_ALLOWED, p) and not re.search(_DOUBT.replace("|during", ""), p) for p in parts)
    return {"not": said["not"], "yes": bool(yes) and not said["not"] and not any(re.search(_CONDITION, p) for p in re.split("[.;·|]", plain_text(text)))}
