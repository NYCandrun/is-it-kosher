/* Each seal goes to its own agency.   node tests/test-seal-agency.mjs */
import fs from 'node:fs';
import vm from 'node:vm';
import { processScanOut } from '../site/netlify/functions/verdict.mjs';

let p = 0, f = 0;
const ok = (c, m) => c ? p++ : (f++, console.log('FAIL', m));
const site = new URL('../site/', import.meta.url);
const { agencies, notOnCrcList } = JSON.parse(fs.readFileSync(new URL('data/agencies.json', site), 'utf8'));

/* The app's own code, with a page that does nothing. */
const nothing = () => new Proxy(function () {}, { set: () => true, apply: nothing, construct: nothing,
  get: (t, k) => k === Symbol.toPrimitive ? () => '' : k === Symbol.iterator ? function* () {} : k === 'then' ? undefined : k === 'length' ? 0 : nothing() });
const store = { getItem: () => null, setItem() {}, removeItem() {} };
const page = { console, URL, URLSearchParams, setTimeout: () => 0, clearTimeout() {}, setInterval: () => 0, clearInterval() {},
  fetch: () => new Promise(() => {}), addEventListener() {}, matchMedia: nothing, document: nothing(), navigator: { userAgent: '' }, history: nothing(),
  location: { search: '', hash: '', pathname: '/', href: 'http://localhost/', origin: 'http://localhost' }, localStorage: store, sessionStorage: store };
page.window = page.self = page;
vm.createContext(page);
vm.runInContext(fs.readFileSync(new URL('app.js', site), 'utf8'), page);
page.rows = { agencies, notOnCrcList };
vm.runInContext('AGENCIES = rows.agencies; NOT_ON_LIST = rows.notOnCrcList;', page);

const nameOf = r => r.name || r.symbol;
const row = (name, alias) => [...agencies, ...notOnCrcList].find(r => nameOf(r) === name && (!alias || r.aliases.includes(alias))) || ok(false, 'no such agency: ' + name) || {};
function ask(seal) {
  const [d] = processScanOut({ symbols: [seal], sealCount: 1, labelText: '' }, { mode: 'read' }).symbols;
  page.seal = d;
  const r = vm.runInContext('classifySymbol(seal)', page);
  return { type: r.type, names: (r.cands || []).map(c => c.name || c.symbol) };
}
const seal = (letters, shape, printedText = '', hebrewText = '', marks = '', starPoints = 0) => ({ letters, shape, printedText, hebrewText, marks, starPoints });
const O = 'circle-single-ring';
function is(s, name) { const r = ask(s); ok(r.type !== 'picker' && r.names[0] === name, `${JSON.stringify(s)} is ${name}, not ${r.type} ${r.names}`); }
function asks(s, ...names) { const r = ask(s); ok(r.type === 'picker' && names.every(n => r.names.includes(n)), `${JSON.stringify(s)} asks between ${names}, not ${r.type} ${r.names}`); }

// the seal's words decide, not its letter
is(seal('K', O, 'CARIBBEAN KOSHER'), 'Caribbean Kosher');
is(seal('', O, '', 'הרבנות ירושלים מהדרין'), 'Rabanut Yerushalayim Mehadrin');
is(seal('', O, '', 'הרבנות ירושלים'), 'Rabbanut Jerusalem');

// the big seals are what they were
is(seal('U', O), 'Orthodox Union');
is(seal('K', O), 'OK Kosher Certification');
is(seal('K', 'star', '', '', '', 5), 'Star-K Kosher Certification');
is(seal('K', 'triangle'), 'Triangle K');

is(seal('K', 'other', '', '', 'stylized Hebrew letter outline'), 'KOF-K Kosher Supervision');
is(seal('K', 'other', '', '', 'inside a Hebrew letter kaf'), 'KOF-K Kosher Supervision');
asks(seal('K', 'other', '', '', 'under a solid Hebrew letter ches with two legs'), 'Ches Kosher');

// a name that fits two agencies is never settled by the app
asks(seal('KDM', 'oval', 'KOSHER DAIRY MIAMI'), 'Miami Kosher (non-cholov Yisroel division)', 'Kosher Miami Dade Vaad');
asks(seal('', O, 'RABBI SOLOVEICHIK'), 'KS — Soloveichik Rabbinic Supervision', 'Organization of Orthodox Kashruth Supervision');

// no agency's real seal is given to another one
const same = r => r.sameSealAs || nameOf(r);
for (const r of [...agencies, ...notOnCrcList]) for (const s of r.printedSeals || []) {
  const got = ask(seal(s.letters || '', s.shape, s.printed, s.hebrew, (s.marks || []).join(', '), s.starPoints || 0));
  /* Two are told apart by more than these words: a K with no outline is Plain K, and Ches Kosher's letter is a ches. */
  const known = s.letters === 'K' && s.shape === 'other' && (got.names[0] === 'Plain K' || nameOf(r) === 'Ches Kosher');
  ok(got.type === 'unknown' || got.names.some(n => same(row(n)) === same(r)) || known,
    `${nameOf(r)}: ${JSON.stringify(s)} went to ${got.names}`);
}

/* Lists that show only letters: who the letters belong to.
   COR's symbol card: AK in a circle is Ajdut (Atlanta's seal is a peach with AKC); a big C with a small K is Kehilla
   (Calgary's is a cowboy hat); the tall narrow Diamond K is Massachusetts (the ORB's is wide).
   Chief Rabbinate import list, 2017: EK is the Rabbinical Centre of Europe (ekosher.eu), not Edmonton; MK is under
   Canada (mk.ca), which is Montreal, not Monterrey. */
const cor = r => (r.sourceApprovals || []).some(a => a.source === 'COR'), rabbinate = r => r.chiefRabbinateImport === true;
for (const [list, on, off] of [
  [cor, [['Ajdut Israel Kosher Asociacion Religiosa Educative'], ['Kehilla Kosher Heart K Igud Hakashrus of Los Angeles'], ['Diamond K']],
    [['Vaad Hakashrus of Atlanta'], ['CK'], ['Diamond-K Industrial Division of the ORB']]],
  [rabbinate, [['EK', 'European Kashruth'], ['Vaad Hair of Montreal']], [['EK', 'Edmonton Kollel'], ['MK']]]]) {
  on.forEach(n => ok(list(row(...n)), n + ' is on the list'));
  off.forEach(n => ok(!list(row(...n)), n + ' is not on the list'));
}
console.log(`test-seal-agency: ${p} pass ${f} fail`);
process.exit(f ? 1 : 0);
