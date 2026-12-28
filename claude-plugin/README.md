# Is It Kosher for Claude

Send Claude a photo of a package and ask if the symbol is reliable. Claude reads the symbol; the bundled lists give the answer, in the app's own words.

It also answers questions about kosher alcohol, Slurpee flavors, foods that usually need no symbol, checking vegetables for insects, E-numbers and the KOF-K Pas Yisroel list.

## Install

**Claude Code**

```
/plugin marketplace add NYCandrun/is-it-kosher@claude-plugin
/plugin install is-it-kosher@is-it-kosher
```

**claude.ai and the Claude apps:** upload the `.skill` file under Settings → Capabilities → Skills. Code execution must be on.

## Use

Attach a photo and ask, for example: "Is this kosher symbol good?", "Whose hechsher is this?", "Which Slurpee flavors are kosher?", "Do I need to check strawberries?"

- One package in each photo, close enough to read the symbol. A second photo of just the symbol helps.
- When two symbols look alike, Claude shows you pictures and asks which one is yours.
- "Check needed" means that the lists do not settle it.
- Some lists carry an end date. After it, their answers become "Check needed" until the list is updated. Ask "How old are the lists?" to see the dates.

For a final ruling, ask your rabbi.

## For maintainers

`data/` and `seals/` are generated from the web app in `site/`. Change them there, then run:

```
python3 tools/plugin/harvest.py        # look-alike letters and names, asked of the app itself
python3 tools/plugin/build_data.py     # data and pictures
python3 tests/plugin/test_rules.py
python3 tests/plugin/compare_seals.py  # also compare_drinks.py, compare_foods.py
python3 tools/plugin/package.py        # the files to upload, in dist/
```

`build_data.py --without kosharot` or `--without community` leaves out that source.
