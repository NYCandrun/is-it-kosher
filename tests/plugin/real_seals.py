"""The seals of recommended agencies as they are really printed, through the whole seal engine.

    python3 tests/plugin/real_seals.py [--app]      --app also asks the web app about each one

Each line: agency id, letters, shape, English wording, Hebrew wording, marks (a star's points are part of the shape).
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import compare_seals as C  # noqa: E402
from kosherlib import seals  # noqa: E402

SEALS = """
orthodox-union | U | circle
ok-kosher-certification | K | circle
star-k-kosher-certification | K | star5
star-k-kosher-certification | K | star5 | | ועד הכשרות בלטימאר
kof-k-kosher-supervision | K | other | | | hebrew-letter-shape
kof-k-kosher-supervision | K | none | | | hebrew-letter-shape
crc-chicago-rabbinical-council | CRC | triangle | KOSHER
crc-chicago-rabbinical-council | CRC | triangle
crc-chicago-rabbinical-council | CRC | triangle | KOSHER PAREVE
kashruth-council-of-canada-cor | COR | oval | | כשר
kashruth-council-of-canada-cor | COR | oval | 112 | כשר
kashruth-council-of-canada-cor | COR | oval | DAIRY LAITIER | כשר
vaad-hair-of-montreal | MK | circle
vaad-hair-of-montreal | MK | circle | YOUR KASHRUTH GUARANTEE VOTRE GARANTIE DE KASHRUTH
vaad-hair-of-montreal | MK | circle | | מונטריאל מהדרין | ribbon
klbd-london-beis-din | KLBD | none
klbd-london-beis-din | KLBD | other
klbd-london-beis-din | KLBD | circle | | בהכשר בית דין צדק דקהילה קדושה לונדון והמדינה
manchester-beis-din | MK | circle | MANCHESTER BETH DIN | בית דין צדק מנשסתר
kedassia-union-of-orthodox-hebrew-congs-uohc | | circle | KEDASSIA Under the supervision of the Rabbinate of the Union of Orthodox Hebrew Congregations London | כשר כדתיא
kedassia-union-of-orthodox-hebrew-congs-uohc | | circle | | כשר למהדרין כדתיא
vaad-hakashrus-of-denver | K | scroll
kehilla-kosher-heart-k-igud-hakashrus-of-los-angeles | K | heart
rabbinical-council-of-california | RCC | none
rabbinical-council-of-california | KRCC | none
kosher-supervision-of-america | KSA | box
kosher-supervision-of-america | KSA | box | KOSHER
kosher-supervision-of-america | KSA | box | | כשר למהדרין
truly-kosher-certification-tk-kosher | TK | square | KOSHER
vaad-of-northern-california-sunrise-kosher | K | other | VAAD OF NORTHERN CALIFORNIA
earth-kosher-certification-agency | K | globe
earth-kosher-certification-agency | K | circle | www.earthkosher.com | | globe
vaad-hakashrus-of-greater-waterbury | VK | circle | VAAD HAKASHRUS OF GREATER WATERBURY | ועד הכשרות דוואטערבערי
diamond-k-industrial-division-of-the-orb | K | diamond
orthodox-rabbinical-board-orb | ORB | diamond
orthodox-rabbinical-board-orb | ORB | diamond | | | ribbon
sunshine-state-kosher | | other | SUNSHINE STATE KOSHER
gesher-k | K | star6 | Gesher
kosher-miami-dade-vaad | KM | none
kosher-miami-dade-vaad | KM | double-circle
miami-kosher-non-cholov-yisroel-division | KDM | oval | NON CHOLOV YISROEL
orthodox-vaad-of-orlando | OVO | circle | Orthodox Vaad of Orlando
vaad-hakashrus-of-atlanta | AKC | circle | | | leaf
vaad-hakashrus-of-atlanta | AKC | other
texas-k | K | map
blue-ribbon-kosher | K | rosette | | | ribbon
midwest-kosher | MK | square | MIDWEST KOSHER
vaad-hakashrus-of-kansas-city | KCK | square | Vaad HaKashruth KANSAS CITY
louisiana-kashrut-committee-chabad | LKC | map
vaad-hakashrus-of-eastern-canada-and-maine | EK | circle
star-d-kosher-supervision | D | other | DAIRY | | star
star-s | S | star5
rabbinical-council-of-greater-washington | K | other | CAPITOL KASHRUTH Rabbinical Council of Greater Washington
vaad-harabonim-of-new-england | KVH | none
vaad-harabonim-of-new-england | KVH | box | KVH KOSHER
massachusetts-kosher-commission | K | circle | MASSACHUSETTS KOSHER COMMISSION | | map
council-of-orthodox-rabbis-of-greater-detroit | KR | none | COUNCIL OF ORTHODOX RABBIS OF GREATER DETROIT
minnesota-kosher-mnk | K | map | MINNESOTA KOSHER
united-mehadrin-kosher | MK | other
vaad-hoeir-of-st-louis | OVK | oval
vaad-hoeir-of-st-louis | V | circle | | כשר
vaad-hakashrus-of-montana | K | diamond | Vaad HaKashrus of Montana
kashrus-council-of-lakewood-nj | KCL | oval | KEHILLOS CHAREIDIM LAKEWOOD & CENTRAL JERSEY
kashrus-council-of-lakewood-nj | LK | circle | LAKEWOOD KASHRUS ORGANIZATION
jersey-shore-orthodox-rabbinate-jsor | JSOR | box | JERSEY SHORE ORTHODOX RABBINATE
vaad-hakashruth-of-raritan-valley | RV | circle | VAAD HARABBONIM OF RARITAN VALLEY
rabbi-aaron-mendelson | | other | RABBI AARON MENDELSON | תחת השגחת הרב אהרן מנדלסון
chelkas-hakashrus-of-zichron-yaakov | | oval | Lakewood NJ | כשר למהדרין חלקת הכשרות זכרון יעקב
vaad-harabonim-of-metro-west | | circle | VAAD HARABONIM METROWEST NJ
vaad-harabanim-rab-council-of-bergen-cnty-rcbc | RCBC | oval | | כשר ועד הרבנים
vaad-hakashrus-of-the-capital-district | VCD | star6
vaad-hakashrus-mishmeres-l-mishmeres | | other | | בהשגחת ועד הכשרות וביד״ץ משמרת למשמרת
rabbi-nussen-naftali-horowitz | | circle | | נעשה בהשגחת הרב נתן נפתלי הורוויץ אור יחזקאל
tarnopol-kashrus | | other | KOSHER TARNOPOL
tarnopol-kashrus | TK | other | TARNOPOL KASHRUS
tarnopol-kashrus | | other | | ועד הכשרות טארנאפאל
beth-din-minchas-chinuch | BDMC | circle | BETH DIN MINCHAS CHINUCH TARTIKOV KASHRUS DIVISION KOSHER
beth-din-minchas-chinuch | | other | | בהשגחת בית דין מנחת חינוך טארטיקוב
vaad-hakashrus-crown-heights-inc | CHK | none | | | crown
beth-din-hameyuchud-l-inyonei-kashrus | CRC | oval | OF THE UNITED STATES AND CANADA
beth-din-hameyuchud-l-inyonei-kashrus | CRC | circle | KASHRUS
beth-din-hameyuchud-l-inyonei-kashrus | | rosette | | בהשגחת ביד המיוחד לעניני כשרות דהתאחדות הרבנים
rabbi-yechiel-babad-tartikover-rav | | rosette | TARTIKOV Rabbi Yechiel Babad | בהשגחת הרה״ג יחיאל באבד טארטיקוב
rabbi-shlomo-zvi-stern-debrecener-rav | D | box | | בהשגחת הרב שלמה צבי שטערן דעברעצין
nirbater-rav-rabbi-aaron-teitelbaum | | circle | | נעשה תחת השגחת הרה״ג אהרן טייטלבוים אבדק״ק נירבאטור
rabbi-nuchem-efraim-teitelbaum-volover-rav | VK | circle | VOLOVE KASHRUS
rabbi-nuchem-efraim-teitelbaum-volover-rav | | circle | | נחום אפרים טייטלבוים אבדק״ק וואלאווע
vaad-hakashrus-belz-usa | | diamond | BELZ KOSHER SUPERVISION RABBI ASHER ECKSTEIN | ועד הכשרות מחזיקי הדת אשר עקשטיין
vaad-harabanim-of-flatbush | VHF | oval | | ועד הרבנים דפלטבוש כשר למהדרין
vaad-harabanim-of-flatbush | | circle | | ועד הרבנים דפלטבוש מחלקת כשרות
vaad-hakashrus-of-five-towns-and-far-rockaway | | none | VAAD HAKASHRUS Five Towns Far Rockaway
vaad-harabonim-of-queens | VHQ | box
vaad-hakashrus-of-buffalo | BVK | none
vaad-hakashrus-of-buffalo | BK | box
rabbi-menachem-meir-weissmandel | | circle | | מנחם מאיר ווייסמאנדל נייטרא מאנסי
rabbi-chaim-meir-wagshal | | box | UNDER THE STRICT SUPERVISION OF RABBI C. M. WAGSHAL MONSEY, NY | הרב חיים מאיר וואגשאהל
new-square-beth-din-of-kashrus | NSK | oval | New Square Kashrus
new-square-beth-din-of-kashrus | NSKC | diamond | | בהשגחת בד״ץ סקווירא לעניני כשרות
khal-adath-jeshurun-breuer-s | KAJ | box
rochester-kehillah-kosher-rkk | VKR | oval
rochester-kehillah-kosher-rkk | RKK | circle | Rochester Kehillah Kosher
cincinnati-vaad-hoier-cincinnati-central-kosher | CK | circle | CINCINNATI KOSHER
cleveland-kosher | | square | CLEVELAND KOSHER | | crown
ches-kosher | K | other | | | hebrew-letter-shape
oregon-kosher | K | map
oregon-kosher | K | circle | Oregon Kosher Certified | | map
lancaster-county-kosher | KPA | other | KosherPA.com
keystone-k-philadelphia | K | other
keystone-k-philadelphia | K | circle | ORTHODOX KOSHER SUPERVISION
rhode-island-kosher | RI | circle | | כשר
vaad-hakashrus-of-charleston | KCC | circle | Kosher Commission of Charleston South Carolina | ועד הכשרות דטשארלסטאן
dallas-kosher-vaad-hakashrus-of-dallas | DK | none
dallas-kosher-vaad-hakashrus-of-dallas | K | other | D
houston-kashruth-association | HKA | scroll
mehadrin-kashrus-of-texas-mkt | MK | map | mehadrin kashrus texas
vaad-hakashrus-of-tidewater | HVT | circle | VAAD HAKASHRUS OF TIDEWATER
vaad-hakashrus-of-tidewater | HVT | circle
vaad-harabanim-of-greater-seattle | K | other | VKS
kosher-supervisors-of-wisconsin | K | circle | KOSHER SUPERVISORS OF WISCONSIN | | map
kosher-supervisors-of-wisconsin | KSW | circle | KOSHER SUPERVISORS OF WISCONSIN
orthodox-rabbinical-council-of-british-columbia | BCK | box
orthodox-rabbinical-council-of-british-columbia | KV | none | KOSHER CHECK
orthodox-rabbinical-council-of-british-columbia | | box | KOSHER CHECK
orthodox-rabbinical-council-of-british-columbia | K | circle | KOSHER PAREVE
ottawa-vaad-hakashrut | VH | circle
ottawa-vaad-hakashrut | | circle | UNDER THE SUPERVISION OF THE OTTAWA VAAD HAKASHRUTH KOSHER
ajdut-israel-kosher-asociacion-religiosa-educative | AK | circle
yeshiva-and-kolel-jafetz-jaim | | other | VAAD HAKASHRUT MEHADRIN YESHIVAT JAFETZ JAIM ARGENTINA | יהדות התורה
chabad-of-aruba | | circle | KOSHER ARUBA www.JewishAruba.com
kosher-authority-of-australia-and-nz | KA | diamond | | כשר
kosher-australia-pty-inc-melbourne-kosher | K | map
chabad-of-the-bahamas-kosher-bahamas | BK | box | CHABAD BAHAMAS KOSHER
gateshead-kashrus-authority | GKA | oval | GATESHEAD KASHRUS AUTHORITY
kf-kosher-kehillas-mehadrin-beis-din-of-kehillas-federation | KF | hexagon
bir-badatz-iggud-rabbonim | BIR | hexagon
bir-badatz-iggud-rabbonim | | shield | | מיסודו של הרב אשר יעקב וועסטהיים זצ״ל בנשיאות הרב שלום לנדאו
kosher-supervision-c-i-o-p | | oval | RAV M. ROTTENBERG Produit AGREE Par la C.I.O.P. PARIS | כשר
rabbinate-kehal-yereim-paris | | circle | Rabbinat Orthodox Kehal Yereim Paris | קהל יראים פאריס
rabbi-chaim-yitzchok-eizik-landau | | oval | | בהשגחת משה יהודא ליב לנדא רב אב״ד דבני ברק
rabbi-chaim-yitzchok-eizik-landau | | oval | | בהשגחת חיים יצחק אייזיק לנדא
badatz-she-eris-yisroel | | other | | בהשגחת בד״ץ שארית ישראל
beth-din-zedek-of-eda-hacharedith-of-jerusalem | | other | | בהשגחת הבד״ץ העדה החרדית ירושלים
badatz-mehadrin | | circle | | בהשגחת בד״ץ מהדרין הרב אברהם רובין
badatz-agudas-ashkenazim-ikc-italy-kosher-cert | IKC | oval | ITALY KOSHER CERTIFICATION
jay-kosher-chabad-of-guadalajara | K | circle | JAY-KOSHER CERTIFICATION
hashgacha-charedis-of-mexico-koshermex | | other | KOSHERMEX
kosher-east | KE | circle
caribbean-kosher | K | circle | caribbean kosher | | palm
singapore-kashruth-services-asia-kosher | SK | circle
johannesburg-beis-din-union-of-orthodox-syn-sa | BD | diamond | UOS SA
vaad-hakashrus-of-ukraine-uk | UK | hexagon | UKRAINIAN KOSHER
emirates-agency-for-kosher-certificate-eakc | | other | Emirates Agency For Kosher Certificate (EAKC)
kosher-vietnam | KV | circle
badatz-amsterdam | | circle | Beth Din Tzedek Amsterdam | בית דין צדק דק״ק אמשטרדם
badatz-beit-yosef | | other | | בהשגחת בד״צ בית יוסף הגאון רבי עובדיה יוסף שליט״א
badatz-yoreh-deah | | oval | | בהשגחת בד״צ יורה דעה הרב שלמה מחפוד
badatz-chatam-sofer-bnei-brak | | circle | | בהשגחת הבד״ץ חתם סופר בני ברק כשר למהדרין
kashrut-lemehadrin-efrati | | other | | כשרות למהדרין בראשות הגר״י אפרתי שליט״א
badatz-agudat-israel | | other | | בהשגחת הבד״צ אגודת ישראל
"""


def parse():
    for line in SEALS.strip().splitlines():
        key, letters, shape, name, hebrew, marks = ([p.strip() for p in line.split("|")] + [""] * 6)[:6]
        star = int(shape[4:]) if shape.startswith("star") else 0
        yield key, C.read(letters, "star" if star else shape, star, [marks] if marks else [], name, hebrew)


def result(key, r):
    """How this real seal comes out when the two readings agree and the pictures are judged correctly."""
    own = C.CAT.agencies[key]["pictures"]
    seal = {"box": [40, 40, 60, 60], "first": r, "second": dict(r)}
    photo = {"width": 2000, "height": 2000, "quality": "good"}
    for _ in range(3):
        j = seals.judge(C.CAT, seal, photo, "crackers")
        if j["state"] == "look":
            seal["same"] = [c for c in j["pictures"] if c in own]
            seal["different"] = [c for c in j["pictures"] if c not in own]
        else:
            break
    if j["state"] == "found":
        return ("ok " if j["id"] == key else "WRONG ") + j["status"]
    if j["state"] == "choose":
        shown = seals.options(C.CAT, j["ids"], j.get("same", ()))
        return "asks, shown" if set(shown) & set(own) else "asks, NOT shown"
    return j["state"]


def main():
    rows = list(parse())
    missing = sorted({k for k, _ in rows} - set(C.CAT.agencies))
    if missing:
        sys.exit("no such agency: %s" % missing)
    app = [None] * len(rows)
    if "--app" in sys.argv:
        ids = {ref: key for ref, key, _ in C.appdata.rows()}
        with tempfile.TemporaryDirectory() as t:
            Path(t, "in").write_text("\n".join(json.dumps(C.app_form(r), ensure_ascii=False) for _, r in rows), "utf-8")
            subprocess.run(["node", str(C.ROOT / "tools/plugin/app_oracle.mjs"), "ask", t + "/in", t + "/out", "--jobs", "3"], check=True,
                           stdout=subprocess.DEVNULL)
            app = [json.loads(x) for x in Path(t, "out").read_text("utf-8").splitlines()]
        app = ["%s %s" % (a.get("type"), "+".join(ids.get((c or {}).get("ref"), "?") for c in a["cands"][:3])) if a.get("cands") else a.get("type")
               for a in app]
    tally = {}
    for (key, r), a in zip(rows, app):
        out = result(key, r)
        tally[out] = tally.get(out, 0) + 1
        if not out.startswith("ok ") or "-v" in sys.argv:
            print("%-16s %-44s %s%s" % (out, key[:44], " ".join(str(r[k]) for k in ("letters", "shape", "name", "hebrew") if r[k]), "\n%18s app: %s" % ("", a) if a else ""))
    print(len(rows), "real seals:", ", ".join("%d %s" % (n, k) for k, n in sorted(tally.items(), key=lambda x: -x[1])))
    return any(k.startswith("WRONG") for k in tally)


if __name__ == "__main__":
    sys.exit(main())
