"""Who may eat a product on Passover: those who eat kitniyot, or everyone. A phrase counts only when it plainly says so."""
import re

from .dates import HEBREW_YEAR
from .seals import passover_words, plain_text

_CHAMETZ = r"(?:cha?o?metz|'?hamet[sz]|хамец\w*|חמץ)"
_BEFORE = r"(?<![א-ת])"
# The same words in one spelling: "kitniyot", "canola", and @eaters and @abstainers for the people who do or do not eat it.
_EAT = r"(?:eats?|eating|consum(?:e|es|ing)|uses?|using|mangent|mangeant|consomment|consommant|comen?|consumen|mangian?o?|consommateurs?(?: de)?|consumidores de|ест|едят|употребля\w+)"
_LEGUMES = r"(?:(?:rice|corn|legumes|beans|canola|rapeseed|egg matza[ho]?|arroz|riz) (?:and|or|et|ou|y|e|и) )?"
_WORDS = (
    (r"\bo\.u\.(?=[ -]*(?:[kq]itn|קי?טנ))", "ou"),
    (r"\bw/o\b", "without"),
    (r"\b(тех|those|ceux|quienes), (?=кто|who|qui|que)", r"\1 "),
    (r"[kq]it[ie]?n[iye]{1,3}(?:o(?:th?|ys|s)|ys)\b|קי?טניו?ת\b|\bкитни[а-я]*", "kitniyot"),
    (r"[\"“”„״«»'׳]+ ?kitniyot ?[\"“”״«»'׳]+", "kitniyot"),
    (r"([א-ת])kitniyot", r"\1 kitniyot"),
    (r"\blegumes? ?\( ?kitniyot ?\)|\bkitniyot ?\( ?legumes? ?\)", "kitniyot"),
    (r"\b(eats?|eating|consum(?:e|es|ing)|uses?|using|contain|contains) legumes\b", r"\1 kitniyot"),
    (r"\blegumes? (eaters?|consumers?)\b", r"kitniyot \1"),
    (r"אוכלי (?:(?!לא\b|ללא\b)[^\s.,;·¦@]+ ){1,3}ו ?kitniyot", "אוכלי kitniyot"),
    (r"(אוכלי|מכילה?) (?:שמן )?(?:לי?פתית|קנולה)", r"\1 canola"),
    (r"\b(?:(contains?|eats?|consumes?|uses?)|conti(?:en|e)n[et]) (?:(?:de )?l'|du |de |d')?(?:huile de |aceite de )?(?:canola|rapeseed|colza)(?: oil)?\b", r"contains canola"),
    (r"(אוכלי|מכילה?) שמן kitniyot", r"\1 kitniyot"),
    (r"אוכלי אורז(?: ?ו? kitniyot| ו ?kitniyot)?", "אוכלי kitniyot"),
    (r"\bl[e']{0,2}[ -]?h?o[a-z]{0,3}l(?:ei|ey|e|i|im)[ -]kitniyot", "for @eaters"),      # "Le'ochlei kitniyot"
    (r"\bnon[ -]kitniyot[ -](?:eaters?|consumers?|users?)\b|"
     r"\b(?:(?:do|does|did)(?: not|n't)|don't|doesn't|never|ne|no|not|не) (?:eat|consum|consom|us|mang|com|ест|едят|употребля)\w*(?: pas)?(?: any| des| de| les)? kitniyot|"
     r"\b(?:refrain|avoid|abstain)(?:s|ing)?(?: from)?(?: eating| consuming| using)?(?: any)? kitniyot|"
     r"ש?(?:לא|אינו|אינה|אינם|אינן) ?ל?אוכל(?:ת|ים|ות|י)? kitniyot|ה?נמנע(?:ים|ת|ות)? מ(?:אכילת)? ?kitniyot|נוהג(?:ים|ת|ות)? ב?איסור (?:ב )?kitniyot", "@abstainers"),
    (r"\b" + _EAT + r"(?: des| les| de| du)? " + _LEGUMES + r"kitniyot|\bkitniyot[ -](?:eaters?|consumers?|users?)\b|"
     r"ה?נוהג(?:ים|ת|ות)? (?:לאכול|באכילת) kitniyot|ה?אוכ(?:ל(?:י|ים|ות|ת)?|['׳]) kitniyot", "@eaters"),
    (r"\bkitniyot ?: ?(?:yes|כן|да)\b", "contains kitniyot"),
)
# "no kitniyot": a "no", then nothing but words such as "any" or "trace of", or a list of other things that ends with "or kitniyot".
_NO = (r"(?:\b(?:no|without|free (?:of|from)|zero|sans|pas de|sin|sem|senza|libre de|без|neither|contains? (?:no|neither|zero)|(?:do(?:es)? not|do(?:es)?n't|not) (?:contain|include)(?:ing)?|"
       r"(?:not|never) made with|(?:ne )?contient(?: pas|(?= ni\b)))\b|"
       + _BEFORE + r"ו?(?:ללא|לאא|בלי|לא(?= חמץ)|אין(?: (?:בו|בה|בהם|בזה|במוצר))?|(?:לא|אינו|אינה|אינם|איננו|איננה) (?:מכיל(?:ה|ים)?|כולל(?:ת|ים)?)|נקי(?:ה|ים)?|נטול(?:ת|י|ות)?)(?![א-ת]))")
_ANY = r"(?:any|all|added|traces?|of|a|the|ingredients?|chashash|hashash|des|de|du|ni|ни|כל|שום|מ?ה?חשש|תערובת|תוספת|של|מ?רכיבי|מ|ל|לא)"
_THING = (r"(?:" + _CHAMETZ + r"|geb?rokts|geb?rochts|chrouya|matza[ho]?|wheat|gluten|legumes?|corn|soya?|soybeans?|rice|beans?|peas?|lentils?|mustard|sesame|seeds?|peanuts?|(?:tree )?nuts?|grains?|oils?|starch|"
          r"dairy|milk|eggs?|sugar|preservatives|colou?rs?|colou?rings?|flavou?rs?|flavou?rings?|additives|gmo|msg|artificial|natural|חשש|תערובת|שרויה|גלוטן|סויה|תירס|אורז|חיטה|קמח|חלב|ביצים|אגוזים|סוכר|"
          r"חומרים|חומר|משמרים|משמר|צבעי|מאכל)(?: (?:syrup|starch|oil|lecithin|flour))?")
_AND = r"(?:(?:and|or|nor|et|ni|y|e|и|или|ни)\b(?: (?:no|any|other|without|contains? no))*|" + _BEFORE + r"(?:או|ו)(?: ?(?:ללא|בלי|לא|אינו מכיל|חשש))*) ?"
_THEN = r"(?: ?[,/&] ?| )(?:" + _AND + r")?"
_THINGS = r"(?:" + _ANY + r"[ -]){0,4}" + _THING + r"\b(?:" + _THEN + r"(?:" + _ANY + r" )?" + _THING + r"\b){0,9}"
_MORE = r"(?:(?: ?, ?" + _THING + r"\b){0,5}(?: ?,)? " + _AND + r"(?:" + _THING + r"\b|kitniyot(?: (?:derivatives|products))?|נגזרות kitniyot))?"
_NONE = ("(?:" + _NO + r"(?:[ -]" + _ANY + r"){0,5}[ -]?kitniyot\b|" + _NO + r"[ -]" + _THINGS + r"(?: ?,)?(?: |(?<=,)|/)(?:" + _AND + r"|(?<=/))kitniyot\b|"
         + _NO + r"[ -]" + _THINGS + r" ?, ?kitniyot(?= " + _AND + _THING + r")|" + _NO + " ?: ?(?:" + _THING + r" ?, ?){0,9}kitniyot\b|\bnon[ -]kitniyot\b|\bkitniyot[ -]?(?:free|less)\b(?! (?:of|from|range))|"
         r"\bkitniyot ?[:–-] ?(?:none|no|0|לא|нет) ?(?=$|[.;,·¦!)]))" + _MORE)
_NO_OTHER = _NO + r"[ :-]+" + _THINGS
_EXCEPT = r"(?:except|exception|other than|besides|apart from|aside from|save|excluding|unless|if|when|where|only|though|although|however|למעט|מלבד|חוץ|פרט|אלא|להוציא|אם|רק|בלבד|כש(?!ר)[א-ת]+|בכפוף|בתנאי|sauf|hormis|exception|salvo|excepto|menos|hors|кроме|исключением|если|только)\b"
_NOT = r"\b(?:not|never|cannot|no longer|[a-z]+n't|un(?:suitable|fit|acceptable)|не|לא|אינו|אינה|אינם|אינן|אסורה?)\b"
_DOUBT = _NOT + (r"|\b(?:if|when|unless|until|where|look|see|ask|try|consult|check|pending|expired|formerly|previously|others?|our|available|many|some|except|during|sauf|pas|"
                 r"למעט|חוץ|אם|כאשר|בכפוף|בתנאי|חפשו|שאלו|להשיג)\b|[?]")
_ANOTHER = _DOUBT + r"|\b(?:may|might|only|also|versions?|variet(?:y|ies)|editions?|flavou?rs?|recipes?|lines?|equipment|facility|soon|ב?גרס[הת]|ב?גירס[הת]|קיימ?ת?|זמינה?|גם|רק|טעם|בטעם|קו|בקו|בקרוב|מתכון|aussi|egalement|tambien|также)\b"
_FOR = r"(?:\b(?:for|by|pour|para|per|a ceux|для)\b[^,:]{0,40}?(?:, ?(?:including|even|also|and)\b[^,:]{0,15}?)?|(?<![א-ת])ל[^,:]{0,25}?)"
_KIND = r"(?:[ (]*(?:pareve|parve|dairy|d|p|פרווה|חלבי|למהדרין|mehadrin|לשנת|\d{4}|" + HEBREW_YEAR.replace("(תש", "(?:תש") + r")(?![\wא-ת])\)?)*"
_WITH = (r"(?:\b(?:contains?|containing|contiene|contient|contem|содержит|mechil|with|avec|con|including|includes)|(?<![א-ת])(?:[הש]?מכיל(?:ה|ים)?|כולל|עם)) ?:? ?(?:(?:" + _ANY + r"|" + _THING
         + r"|שמן|קמח|canola|לי?פתית|קנולה|and|ו)[ ,]+){0,6}\(?kitniyot\b")
_MAYBE = r"\b(?:may|might|could|עלול(?:ה|ים)?|עשוי(?:ה|ים)?)\b"
_BESIDE = r"(?:\b(?:passover|pesach)|פסח)" + _KIND + r"[ ,:(–—-]*kitniyot\b"
_NEUTRAL = r"\b(?:kosher|certified|pareve|parve|dairy|d|p|only|symbol|כשר|פרווה|חלבי|בלבד|למהדרין|for passover|for pesach|לפסח)\b|[^\w@]+|\b\d+\b"
_OU = r"\(?\bou\)?[ -]*kitniyot\b"
_ALLOWED = (r"^(?:[^:]*" + _OU + r" ?[:–—-] ?|kosher )?(?:acceptable|suitable|approved|certified|permitted|kosher|fit|ok|good)(?: only)?(?: for use)? (?:for|by) (?:those |people |anyone |persons )?(?:who |that )?"
            r"@eaters (?:on|during|for) (?:passover|pesach)$|^כשרה? (?:רק )?ל ?@eaters ב ?פסח$")
# Words that may stand beside "no kitniyot" when it is said of this product. With any other word it may be about something else.
_PLAIN = (r"(?<![\wא-ת'])(?:kosher|for|passover|pesach|certified|approved|pareve|parve|dairy|meat|mehadrin|glatt|d|p|u|ou|ok|k|and|all|the|year|round|this|product|item|it|is|has|made|specially|special|production|ingredients|"
          r"completely|totally|100%?|by|suitable|use|season|ce|le|la|les|produit|ne|est|et|toute|l'annee|este|producto|es|y|на|для|и|kasher|cacher|casher|kascher|lamehadrin|halavi|"
          r"כשר(?:ה|ים|ות)?|ל?פסח|ו?ל?כל(?: ימות)?(?: ה?שנה)?|ימות|השנה|פרווה|פרוה|חלבי|בשרי|ל?מהדרין|מן|המהדרין|ה?מוצר|זה|ה?רכיבים|ה?מרכיבים|נבדקו|נבדק|במיוחד|י?יצור|מיוחד|מיוחדת|בהשגחה|צמודה|לא|שרויה|"
          r"ל?אוכלי שרויה|יבול|חו[\"״']{1,2}ל|תוצרת|ישראל|ללא|חשש|ו?(?:טבל|ערלה|שביעית|שמיטה|חדש)|ברכתו|שהכל|מהודר|לשנת|לחג|ו|ה|" + HEBREW_YEAR + r"|\d{4})(?![\wא-ת'])")
_BY_WHOM = r"(?:\b(?:under (?:the )?(?:\w+ )?supervision of|supervised by|certified by|sous (?:la |le )?(?:surveillance|controle)|bajo (?:la )?supervision)\b|" + _BEFORE + r"(?:[בו]*(?:השגחת|פיקוח|אישור)|מאושר|ב?כשרות|רבנות|הרבנות|ה?רב|בד[\"״”'׳]*[ץצ])(?![א-ת])).*"
_PASSOVER_CLAIM = r"^.*(?:kosher for (?:passover|pesach)|כשר(?:ה|ים|ות)? לפסח)\b"
# Kinds of kitniyot: one that is named after "no kitniyot" in the same sentence, or beside canola, leaves it open.
_ONE_KIND = r"\bו?(?:canola|rapeseed|colza|corn|maize|soya?|soybeans?|rice|beans?|peas?|lentils?|legumes?|mustard|soja|mais|לי?פתית|קנולה|סויה|תירס|אורז|שעועית|אפונה|עדשים|חרדל|рапс\w*|канол\w*|со[иея]\w*)\b"
# "Kosher for Passover. Only with a P": what the wording depends on may stand in a sentence of its own.
_ONLY = (r"(?:\b(?:only|solely|valid)(?: \w+)? (?:with|when|if|by|in|under|where|after)\b|\b(?:subject to|conditional|provided|contingent|(?:not valid|invalid|void)(?: \w+)? (?:without|unless))\b|"
         r"\b(?:uniquement|seulement) avec\b|\bsol(?:o|amente) con\b|\bтолько с\b|"
         + _BEFORE + r"(?:(?:רק|אך ורק) (?:עם\b|ב|כש|כאשר|אם\b|לאחר)|בכפוף|בתנאי|בצירוף|מותנה|(?:אין|לא|אינו|אינה) (?:לו |לה )?(?:ב?תוקף|תקפה?|תקף) (?:ללא|בלי)))")
_PROOF = (r"[^.;·]{0,40}?(?:\b(?:p\b|sticker|(?<!safety )seal(?! (?:is |was )?(?:intact|unbroken|not))|symbol|stamp|label|mark|hologram|certifi|hechsher|approval|signature|vignette|sello|накле[йи]к|печат)|"
          r"מדבק|חותמ|חותם|תווית|הולוגרמ|הכשר|תעוד|אישור|סימון|חתימ)")
_CLAIMED = r"(?:\bpassover|\bpesach|פסח)\b"
_CONDITION = (r"(?:^[ (*]*|" + _CLAIMED + r".*?)" + _ONLY + _PROOF + "|"
              + _CLAIMED + r" (?:(?:in|on) (?:specially |the )?marked \w+|with (?:a |the )?\w+ (?:cap|lid)\b|ב(?:סימון|פקק|אריזה|אריזות)[^.;·]{0,25} בלבד|"
              r"(?:for (?:the )?|ל)(?:infants?|babies|ill|sick|elderly|תינוקות|חולים|חולה|זקנים)|certification (?:is )?(?:applied|requested|pending))|"
              r"\b(?:pending|formerly|previously|applied for)(?: \w+){0,2} kosher for (?:passover|pesach)|"
              + _BEFORE + r"(?:קיימ?ת?|קיים|ב?ג(?:י)?רס[הת]|ב?טעם|(?<!טניות )בלבד)(?: [א-ת]+){0,2} כשרה? לפסח")
# How it is said in other words or languages, in words that seals.passover_words knows.
_SAID_OTHERWISE = (
    (r"\b(?:(no|n[aã]o|non|не|nunca)\b([^.;,·|\n]{0,45}?) )?(?:k[ao]sher|casher|kascher|cacher)((?: \w+){0,2}) (?:para|per|pra) (?=p[ei]s[sa])",
     lambda m: "not kosher for " if m[1] and re.fullmatch(r"(?:\s+(?:es|est[aá]|[eèé]|un|una|certificad[oa]|certificat[oa]|apt[oa]|product\w*|this|este|como))*", m[2], re.I) else ", " if m[1] else "kosher%s for " % m[3]),
    (r"(?:\b(не)\b([^.;,·|\n]{0,45}?) )?\bкошер\w*(?: \w+)? (?:на|для) (?:песах|пейсах)\w*",
     lambda m: "kosher for pesach" if not m[1] else "not kosher for pesach" if re.fullmatch(r"(?:\s+(?:является|сертифицирован\w*|как|продукт))*", m[2], re.I) else ", "),
    (r"(?<![א-ת])כשרה? ?-? ?לפסח ?[:–—-] ?לא(?= ?(?:$|[.,;·|/\n]))", "לא כשר לפסח"),
    (r"(?<![א-ת])כשר(?:ה|ים|ות)?(?:[ -]+(?:פרווה|פרוה|פארווע|חלבי|בשרי|ל?מהדרין|מן המהדרין|גם|מיוחד|ו))*[ -]+לפסח", "כשר לפסח"),
    (r"(?<![א-ת])רק לימות השנה", "לימות השנה בלבד"),
    (r"\bkfp\b", "kosher for passover"),
)
_ALSO_YES = r"^(?:kosher )?(?:pareve |parve |dairy )?(?:may be used |can be used )?for (?:passover|pesach) (?:and|&) (?:all )?year[ -]round(?: use)?$"
_GAP = r"\[[^\[\]\n]{0,30}(?:\.\.|…)[^\[\]\n]{0,30}\]|\.{2,}|…"


def _known(text):
    """The label in words that the rules know: "[ל]א" as "לא", and " ~ " where the reader could not read what is printed."""
    text = re.sub(r"(?<=\w)\[([^\W\d_][^\[\]\d.…]{0,30})\]|\[([^\W\d_]{1,12})\](?=\w)", lambda m: m[1] or m[2], str(text))
    text = re.sub(_GAP, " ~ ", text)
    for rx, words in _SAID_OTHERWISE:
        text = re.sub(rx, words, text, flags=re.I)
    return text


def _parts(text):
    """The sentences of a label. A line of its own, or a slash with spaces, ends a statement ("¦"), unless the words run on."""
    text = plain_text(re.sub(r"\s*\n\s*|\s+[/|]\s+", " ¦ ", _known(text)))
    text = re.sub(r"(\b(?:no|non|not|without|free|from|of|any|contains?|with|eats?|consumes?|who|those|for|and|or|nor|sans|sin|pas|de|ללא|בלי|לא|אינו|מכילה?|כולל|חשש|לאוכלי|אוכלי|רק|או)) ¦ ", r"\1 ", text)
    text = re.sub(r" ¦ (?=(?:and|or|nor|ni|או) )", " ", text)
    for rx, words in _WORDS:
        text = re.sub(rx, words, text)
    text = re.sub(r"~ (?:[^\s~]{1,2} )?kitniyot\b", " . @mention . ", text).replace("~", " . ")
    text = re.sub(_NO_OTHER, " @no ", re.sub(r"\bnon[ -][^\W\d_]+", " ", re.sub(_NONE, " @none ", text)))
    return [" ".join(x.split()) for x in re.split(r"[.;·!]", text) if x.strip()]


def _alone(part, words=("kitniyot",)):
    return " ".join(re.sub(_NEUTRAL, " ", part).split()) in words


def _of_this(clause):
    """Whether "no kitniyot" is said here of the product itself: nothing else in its clause can make it about something else."""
    before, after = clause.split("@none", 1)
    claimed = re.sub(_PASSOVER_CLAIM, " ", before)
    if claimed != before and re.search(_ANOTHER, before) or re.search("[?=]", clause):
        return False
    for said in (claimed, after.replace("@none", " ")):
        whom = re.search(_BY_WHOM, said)
        if whom and re.search(_ANOTHER, whom[0]) or re.search(r"[^\W\d_]", re.sub(_PLAIN, " ", re.sub(_BY_WHOM + "|@no(?:ne)?", " ", said))):
            return False
    return True


def _kinds(part):
    """What one sentence says about kitniyot. "denied": it speaks of who eats it and does not simply allow them this."""
    out, clauses = set(), re.split(r" ?[,¦] ?| [–—-]+ |[–—]", part)
    for i, clause in enumerate(clauses):
        rest = " , ".join(clauses[i + 1:])
        if "@none" in clause:
            out.add("none" if _of_this(clause) and not re.search(_EXCEPT + "|" + _ONE_KIND, rest) else "mention")
            clause = clause.replace("@none", " ")
        if "@mention" in clause:
            out.add("mention")
        if "@abstainers" in clause:
            told = " , ".join(clauses[max(0, i - 1):i + 1])
            out.add("kitniyot" if re.search(_NOT, clause) else "none" if re.search(_FOR + "@abstainers", told) and not re.search(_DOUBT, part) else "denied")
        elif "@eaters" in clause:
            later = re.sub(r"\b(?:not|לא|אינו)\b(?! (?:valid|kosher|for (?:passover|pesach)|לפסח|כשר))[^,]*", " ", rest)
            out.add("kitniyot" if re.search(_FOR + "@eaters", clause) and not re.search(_DOUBT, clause + " , " + re.sub(r"\bsee\b", " ", later)) else "denied")
        elif re.search(r"(?:אוכלי|מכילה?|contains?|eats?|consumes?|uses?) canola", clause):
            others = re.sub("canola", " ", clause)
            out.add("denied" if re.search(_NOT, clause) else "mention" if re.search(_MAYBE + "|" + _ONE_KIND, others) else "kitniyot" if "kitniyot" in others else "canola")
        elif "kitniyot" in clause:
            if re.search(_OU, clause):
                out.add("kitniyot" if _alone(clause, ("ou kitniyot",)) and not re.search(_DOUBT, rest) else "denied")
                continue
            listed = re.search(r"@no ?[,&] ?kitniyot\b", part)                   # "no corn, kitniyot"
            out.add("kitniyot" if not re.search(_NOT + "|" + _MAYBE, clause) and not listed and (re.search(_WITH + "|" + _BESIDE, clause) or _alone(clause)) else "mention")
    if "kitniyot" in part and "mention" in out and re.search(_WITH, part) and not re.search(_NOT + "|" + _MAYBE + "|@", part):
        out = out - {"mention"} | {"kitniyot"}          # "contains: soy, kitniyot"
    return out


def who_eats(text):
    """What a person must eat on Passover to use this: "kitniyot" or "canola"; "none" when the label says that it has no kitniyot;
    empty when it does not say, or not plainly."""
    parts = _parts(text)
    kinds = set().union(*map(_kinds, parts))
    if "none" in kinds and any(re.match(_EXCEPT, p) for p in parts):
        kinds.add("mention")
    return "" if "denied" in kinds else next((k for k in ("kitniyot", "canola") if k in kinds), "" if "mention" in kinds else "none" if "none" in kinds else "")


def mentioned(text):
    """Whether it speaks of kitniyot at all, also where the word is partly cut off."""
    return any(map(_kinds, _parts(text))) or bool(re.search(r"(?:…|\.\.|\])[ \]]*(?:ט?ניות|t?ni[yj]?o[ts])\b|\bקטני?[ \[]*(?:…|\.\.)|\bkitn[iyo]*[ \[]*(?:…|\.\.)", text, re.I))


def is_ou_kitniyot(text, beside_ou=False):
    """Whether the wording is that of the "OU Kitniyot" symbol, or, beside a circled U, only the word."""
    return any(_alone(p, ("ou kitniyot", "kitniyot") if beside_ou else ("ou kitniyot",)) for p in _parts(text))


def without(text):
    """The wording as it is when what it says about kitniyot is left out: a year or a condition may stand after it."""
    text = re.sub("@none|@mention|@no|¦", ",", " . ".join(_parts(text)))
    only = r"(?: (?:only(?! (?:with|when|if|by|in|under|where|after)\b)|בלבד)\b)?"
    text = re.sub(r"[ ,:(–—-]*(?:\b(?:only|acceptable|suitable|for|by|pour|para|those|people|anyone|persons|ceux|who|that|which|qui)\b ?|רק ל?|ל)*@(?:eaters|abstainers)" + only + r"\)?", " ", text)
    return re.sub(_WITH + r"|[ ,:(–—-]*\bkitniyot\b" + only + r"\)?|מכילה? canola|ל?אוכלי canola", " ", text)


def passover_said(text):
    """seals.passover_words, where a condition that stands after the words about kitniyot or in the next sentence counts too, and so
    do more ways to say it."""
    text = re.sub(r"~\s*(?=כוללת? פסח|incl\w*\.? (?:passover|pesach))", " לא ", _known(text)).replace("~", " . ")         # the "not" may be what is cut off
    said, parts, clear = passover_words(text), _parts(text), _DOUBT.replace("|during", "")
    lines = re.split("[.;·|\n]", plain_text(re.sub("\n| / ", " . ", text)))
    yes = said["yes"] and passover_words(without(text))["yes"] or any(
        re.search(_ALLOWED, p) and not re.search(clear, p) for p in parts) or any(re.search(_ALSO_YES, x.strip()) for x in lines)
    return {"not": said["not"], "yes": bool(yes) and not said["not"] and not any(re.search(_CONDITION, x.strip()) for x in lines)}
