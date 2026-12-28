# Is It Kosher? — v249 (review export, Dec 27, 2026)

Live: https://is-it-kosher.netlify.app — footer "Is It Kosher? app v249".
This export is the exact live v249 `site/` tree (742 files), packaged for a
reviewer to read and help improve. It has **not** been published to GitHub yet;
see `SHARING-NOTES.md` for the private-vs-public decision.

## What it does
- Photo scan of a food package / hechsher: identifies the certification seal,
  separates modifiers (pareve/dairy/meat, P/D/M, Passover, Hebrew wording),
  and returns Recommended / Check needed / Not recommended with the cropped
  uploaded symbol beside the database symbol. Uncertain reads go to a
  symbols-only picker (no agency names before the tap).
- Agency/symbol directory (~1,325 agency rows: 132 cRc-listed + ~1,193 others),
  alcohol & Slurpee lists, no-hechsher-needed guidance, produce checking,
  E-numbers, establishments/local-kosher search, barcode lookup (flagged off).
- Goal: a reliable free public service, low running cost. Sole-user monitored
  beta at present — accuracy is not yet proven for general release.

## Architecture (no build step)
Static PWA in `site/` + Netlify Functions in `site/netlify/functions/`:
- `site/index.html`, `app.js` (~1 MB), `styles.css`, `sw.js`, `manifest.webmanifest`
- Feature modules: `match.js` (seal resolution), `bulk.js`, `history.js`,
  `share.js`, `alcohol.js`, `no-hechsher.js`, `produce.js`, `local.js`,
  `establishments.js` (~3 MB data), `e-numbers.js`, barcode modules
- `site/data/*.json` — agencies, answers, recommended lists, alcohol/Slurpee,
  seal hashes, non-hechsher symbols, Kof-K Pas Yisroel companies
- `site/symbols/` seal images (incl. `cleaned/`, `variants/`), `produce-img/`
- Functions: `scan.mjs` (Gemini vision read, transcription-only),
  `verdict.mjs` (server decision ceiling), `training.mjs` (consent-gated
  training store), `seal-catalog.mjs` (auto-catalog), `barcode.mjs`

Safety rules a reviewer should know: the model only transcribes; code decides.
Circled K = OK Kosher (only plain K is generic). Unknown seal = Check, never
green. Agreement/crop gates guard greens. Fixes must be general, never fitted
to one photo. Held-out test photos stay frozen.

## Run locally
Static preview (scan function will not work without Netlify + keys):
`cd site && python3 -m http.server 8000`
Full local: `netlify dev` from `site/` with env vars from `.env.example`
set in your own Netlify/AI Studio accounts. Never commit real keys.

## Tests
`node tests/test-v249.mjs` from the repo root (21 checks, v249-specific).
Full unit suite (7,783 checks) and the 953-photo regression harness are not
in this export — they depend on private photo batches; ask the owner.

## Data & licensing — read before redistributing
Code is the owner's to share. Bundled **data and images are third-party
sourced** (cRc, Kosharot, TorahIndex, KosherWherever and other directories,
agency seal images, Wikimedia produce photos with attribution in
`site/produce-img/attribution.json`). Some sources declined or have not
granted redistribution permission. Treat this repo as **private** unless the
owner clears data licensing — see `SHARING-NOTES.md`. No license file is
included on purpose; rights are reserved until the owner chooses one.
