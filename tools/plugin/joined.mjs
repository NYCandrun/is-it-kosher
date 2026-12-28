/* agencies.json on stdin -> the same with every agency that was entered twice joined into one, by the app's own joinDoubles. */
import fs from 'node:fs';
import vm from 'node:vm';

const nothing = () => new Proxy(function () {}, { set: () => true, apply: nothing, construct: nothing,
  get: (t, k) => k === Symbol.toPrimitive ? () => '' : k === Symbol.iterator ? function* () {} : k === 'then' ? undefined : k === 'length' ? 0 : nothing() });
const page = { console, URL, URLSearchParams, setTimeout: () => 0, clearTimeout() {}, setInterval: () => 0, clearInterval() {}, fetch: () => new Promise(() => {}),
  addEventListener() {}, matchMedia: nothing, document: nothing(), navigator: { userAgent: '' }, history: nothing(), localStorage: nothing(), sessionStorage: nothing(),
  location: { search: '', hash: '', pathname: '/', href: 'http://localhost/', origin: 'http://localhost' } };
page.window = page.self = page;
vm.createContext(page);
vm.runInContext(fs.readFileSync(new URL('../../site/app.js', import.meta.url), 'utf8'), page);
page.text = fs.readFileSync(0, 'utf8');
process.stdout.write(vm.runInContext('JSON.stringify(joinDoubles(JSON.parse(text)))', page));
