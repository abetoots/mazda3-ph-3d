// Checks the workshop data against itself and against the 3D model. Takes a second and needs no browser.
import fs from 'fs';
import zlib from 'zlib';
import { SYSTEMS, WHO, PARTS, SYMPTOMS, LIGHTS, HOWTO, SERVICE, SPECS, FUSES, KNOWN, SOURCES } from '../js/data.js';
import { CODES, COMMON } from '../js/codes.js';

// car.txt is a .glb, gzipped, as base64 text. Its first chunk is JSON that names every node.
const glb = zlib.gunzipSync(Buffer.from(fs.readFileSync(new URL('../car.txt', import.meta.url), 'latin1'), 'base64'));
const { nodes } = JSON.parse(glb.subarray(20, 20 + glb.readUInt32LE(12)));
const model = nodes.find((n) => n.name === 'mech').children.map((i) => nodes[i].name);

const problems = [];
const need = (ok, text) => ok || !problems.push(text);
// a row with a missing or extra field is reported and left out, because its other fields are in the wrong places
const rows = (table, min, max = min) => {
  if (!need(Array.isArray(table), `${JSON.stringify(table)} stands where a list in square brackets belongs`)) return [];
  return table.filter((row) =>
    need(
      row.length >= min && row.length <= max,
      `${JSON.stringify(row).slice(0, 80)}... has ${row.length} fields instead of ${min === max ? min : `${min} or ${max}`}`,
    ),
  );
};
const parts = (where, ids) => ids.forEach((id) => need(!id || PARTS[id], `${where}: there is no part "${id}"`));
const who = (where, w) => need(WHO[w], `${where}: who must be o, g or d, not ${JSON.stringify(w)}`);
const urgency = (where, u) =>
  need([0, 1, 2, 3, 4].includes(u), `${where}: urgency must be a number from 0 to 4, not ${JSON.stringify(u)}`);

const card = {}; // model node -> the part that shows it
for (const [id, p] of Object.entries(PARTS)) {
  if (!rows([p], 8, 9).length) continue;
  need(SYSTEMS[p[1]], `${id}: there is no system "${p[1]}"`);
  who(id, p[7]);
  for (const want of p[2].split(' ')) {
    const found = model.filter((n) => (want.endsWith('*') ? n.startsWith(want.slice(0, -1)) : n === want));
    need(found.length, `${id}: the 3D model has no node "${want}"`);
    for (const n of found) {
      need(!card[n], `the node "${n}" is in two parts, ${card[n]} and ${id}`);
      card[n] = id;
    }
  }
}
for (const n of model) need(card[n], `the node "${n}" of the 3D model belongs to no part`);

for (const [title, , u, , suspects] of rows(SYMPTOMS, 5, 6)) {
  urgency(title, u);
  for (const [part] of rows(suspects, 2)) parts(title, [part]);
}
for (const [name, , , u, , , list] of rows(LIGHTS, 7)) {
  urgency(name, u);
  parts(name, list);
}
const codes = new Set(CODES.flatMap((group) => Object.keys(group.c)));
const cards = new Set([...SYMPTOMS, ...LIGHTS].map(([title]) => title).concat([...codes]));
for (const [title, w, , steps, , helps] of rows(HOWTO, 6)) {
  who(title, w);
  for (const [, part] of rows(steps, 1, 2)) parts(title, [part]);
  for (const other of helps) need(cards.has(other), `${title}: there is no symptom, warning light or code "${other}"`);
}
for (const [every, kind, work, part] of rows(SERVICE, 3, 4)) {
  need(every > 0 && ['r', 'i'].includes(kind), `${work}: starts with a visit number, then r or i`);
  parts(work, [part]);
}
for (const [, list] of rows(SPECS, 2)) rows(list, 2);
for (const [box, part, list] of rows(FUSES, 3)) {
  parts(box, [part]);
  rows(list, 3);
}
for (const [title, , , list] of rows(KNOWN, 4)) parts(title, list);
rows(SOURCES, 2);

const groupOf = {};
for (const group of CODES) {
  const first = Object.keys(group.c)[0];
  urgency(first, group.u);
  need(group.a, `${first}: the group doesn't say what to check first (a)`);
  parts(first, group.p);
  for (const code in group.c) {
    need(/^[PCBU][0-9A-F]{4}$/.test(code), `"${code}" is not a fault code`);
    need(!groupOf[code], `${code} is in two groups`);
    groupOf[code] = group;
  }
}

for (const code of COMMON) need(codes.has(code), `COMMON offers ${code}, which is not in the list`);
for (const [id, p] of Object.entries(PARTS))
  for (const [code] of p.join(' ').matchAll(/\b[PCBU][0-9A-F]{4}\b/g))
    need(
      groupOf[code]?.p.includes(id),
      `${id}: the text names ${code}, but the card of that code does not name this part`,
    );

// of two entries with one name JavaScript keeps the last and says nothing, so this reads the files as text
for (const [file, entry] of [
  ['codes.js', /\b([PCBU][0-9A-F]{4})['"]?:\s*['"`]/g],
  ['data.js', /^  ['"]?(\w+)['"]?: \[/gm],
]) {
  const names = [...fs.readFileSync(new URL('../js/' + file, import.meta.url), 'utf8').matchAll(entry)].map(
    (m) => m[1],
  );
  names.forEach((name, i) => need(names.indexOf(name) === i, `${name} stands in js/${file} twice`));
}

if (problems.length) {
  console.error(problems.join('\n'));
  process.exit(1);
}
console.log(
  `${Object.keys(PARTS).length} parts, ${model.length} model nodes and ${codes.size} fault codes fit together`,
);
