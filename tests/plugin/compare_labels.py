"""Label wordings, Passover and pareve: the plugin and the app, each against the answer written by hand."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
from test_rules import headline, seal, seals, settle  # noqa: E402

ROWS = json.loads((HERE / "label-wordings.json").read_text("utf-8"))
FIELDS = ("passover", "pareve_conflict")


def answer(row, passover):
    read = dict(letters="U", shape="circle", beside=row["beside"])
    circled_u = seal(dict(read, beside=row.get("second", row["beside"])), **read)
    return settle(circled_u, product="Cookies", product_type="cookies", label=row["label"], passover=passover)


def ours(row):
    line = answer(row, True).get("answer", {}).get("passover") or ""
    passover = ("no" if "label says NOT" in line else "yes" if "wording read on the label" in line
                else "unknown" if "not confirmed" in line else "no line: " + line)
    out = answer(row, False)
    say = json.dumps(out.get("answer", {}).get("say", ""), ensure_ascii=False).lower()
    return {"passover": passover, "pareve_conflict": headline(out).startswith("⚠️ Check needed") and "pareve" in say}


def apps():
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp, "q"), Path(tmp, "a")
        a.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in ROWS), "utf-8")
        subprocess.run(["node", str(HERE / "labels_app.mjs"), str(a), str(b)], check=True, timeout=40)
        return [json.loads(x) for x in b.read_text("utf-8").splitlines()]


RULES = ("NO_EVIDENCE NOT_PAREVE PAREVE DAIRY_SAID MEAT_SAID LISTED DAIRY NO_KITNIYOT NOT_PASSOVER YEAR_ONLY NO_CHAMETZ ONLY_WHEN "
         "YES_PASSOVER").split()


def same_rules():
    """The plugin's rules are written out in the app and in its server function, word for word."""
    for file in ("site/app.js", "site/netlify/functions/verdict.mjs"):
        text = (HERE.parents[1] / file).read_text("utf-8")
        for name in RULES:
            rule = getattr(seals, name)
            for part in [rule] if isinstance(rule, str) else rule:
                if json.dumps(part, ensure_ascii=False) not in text:
                    raise SystemExit("%s has another %s: %s" % (file, name, part))


def main():
    same_rules()
    wrong = {}
    for side, got in (("plugin", [ours(r) for r in ROWS]), ("app", apps())):
        bad = [(r, g) for r, g in zip(ROWS, got, strict=True) if any(r[f] != g[f] for f in FIELDS)]
        wrong[side] = len(bad)
        for r, g in bad:
            for f in FIELDS:
                if r[f] != g[f]:
                    print("%-6s %s beside=%r %s: expected %s, got %s" % (
                        side, json.dumps(r["label"], ensure_ascii=False), r["beside"], f, r[f], g[f]))
    print("%d wordings: plugin %d wrong, app %d wrong" % (len(ROWS), wrong["plugin"], wrong["app"]))
    raise SystemExit(any(wrong.values()))


if __name__ == "__main__":
    main()
