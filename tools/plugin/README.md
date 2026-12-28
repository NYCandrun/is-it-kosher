# Building the Claude plugin

`claude-plugin/skills/is-it-kosher/data/` and `seals/` are generated. The plugin itself never needs these tools, the web app or a network.

```
python3 tools/plugin/harvest.py        # look-alike letters, names and real seals (needs node and Playwright)
python3 tools/plugin/build_data.py     # data and pictures
for t in test_rules test_lists test_alone compare_seals compare_drinks compare_foods; do python3 tests/plugin/$t.py; done
python3 tools/plugin/package.py        # the files to upload, in dist/
```

- `list-additions.json`: agencies that a source's own list shows and the web app's data had missed. It only adds. Each entry names the list, its address and what was seen on it.
- `real-seals.txt`: how each seal is printed, read off its picture.
- `build_data.py --without kosharot` or `--without community` leaves out that source.
