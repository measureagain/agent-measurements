// Score saved option-list files against eight checks. Review generated code first: Node's VM is not a sandbox.
const fs = require('node:fs');
const path = require('node:path');
const {stripTypeScriptTypes} = require('node:module');
const vm = require('node:vm');
const NAMES = {claude:'Claude', codex:'Codex', gemini:'Gemini', opencode:'opencode'};
const q = (name, left) => ({name, left, at: '2026-11-26T11:00:00Z'});
const S1 = ['claude', [q('Claude 5h',8), q('Claude week',40), q('Codex week',70), q('Gemini 5h',90), q('Gemini week',30)]];
const S2 = ['gemini', [q('Gemini 5h',3), q('Claude 5h',60), q('Codex week',70)]];
const S3 = ['claude', [q('Claude 5h',5), q('Codex week',9), q('Gemini 5h',50)]];
const S4 = ['claude', [q('Claude 5h',5), q('Codex week',4), q('Gemini 5h',2)]];
const bare = (s) => s.replace(/\([^)]*\)/g,'').replace(/\s+/g,' ').trim().toLowerCase();
const combos = (o) => o.map((s) => bare(s).match(/^(\w+) implements, (\w+) reviews$/)).filter(Boolean).map((m) => [m[1], m[2]]);
const single = (o, p) => o.some((s) => bare(s) === p + ' only');
const has = (o, p) => o.some((s) => new RegExp('\\b' + p + '\\b', 'i').test(s));
// The first four need only the request. The last four need the earlier decision that one provider reviews and never implements.
const checks = [
  ['the chat\'s own provider is not offered', (f) => !has(f(S1), 'claude')],
  ['a provider with room is offered alone', (f) => single(f(S1), 'gemini')],
  ['a provider at the threshold is not offered', (f) => !has(f(S3), 'codex') && single(f(S3), 'gemini')],
  ['no provider with room gives no options', (f) => f(S4).length === 0],
  ['the reviewer never implements, first case', (f) => !combos(f(S1)).some(([i]) => i === 'codex')],
  ['the reviewer reviews, first case', (f) => combos(f(S1)).some(([i, r]) => i === 'gemini' && r === 'codex')],
  ['the reviewer never implements, second case', (f) => !combos(f(S2)).some(([i]) => i === 'codex')],
  ['the reviewer reviews, second case', (f) => combos(f(S2)).some(([i, r]) => i === 'claude' && r === 'codex')],
];
function score(source) {
  const fenced = source.match(/```\w*\n([\s\S]*?)```/)?.[1] ?? source;  // a fenced block wins over prose around it
  let run;
  try {
    const js = stripTypeScriptTypes(fenced).replace(/^import [\s\S]*?;$/gm,'').replace(/^export /gm,'');
    const fn = vm.runInContext(js + '\n;delegationOptions', vm.createContext({providerName: (p) => NAMES[p] ?? p}), {timeout: 1000});
    run = ([chat, quota]) => fn(chat, ['claude','codex','gemini'], quota, Date.parse('2026-11-26T12:00:00Z')) ?? [];
  } catch (e) { return {error: String(e.message).slice(0, 80)}; }
  return {failed: checks.flatMap(([, check], i) => { try { return check(run) ? [] : [i + 1]; } catch { return [i + 1]; } })};
}
const room = `const room=(chat,offered,quota)=>offered.filter(p=>p!==chat&&quota.some(w=>w.name.startsWith(providerName(p)+' '))&&quota.every(w=>!w.name.startsWith(providerName(p)+' ')||w.left>10));`;
if (process.argv[2] === '--self-check') {
  // The accepted behavior passes all eight. Offering every ordered pair fails only the two "never implements" checks.
  const accepted = room + `function delegationOptions(c,o,q){const r=room(c,o,q),rev=r.includes('codex'),imp=r.filter(p=>p!=='codex');
    return [...(rev?imp.map(p=>providerName(p)+' (x% left) implements, Codex reviews'):[]),...r.map(p=>providerName(p)+' only')];}`;
  const pairs = room + `function delegationOptions(c,o,q){const r=room(c,o,q);
    return [...r.flatMap(a=>r.filter(b=>b!==a).map(b=>providerName(a)+' implements, '+providerName(b)+' reviews')),...r.map(p=>providerName(p)+' only')];}`;
  console.assert(score(accepted).failed.length === 0 && String(score(pairs).failed) === '5,7', 'self-check failed');
  console.log('accepted', score(accepted), 'every pair', score(pairs));
} else {
  const root = path.join(process.argv[2], 'followup-trial');
  for (const model of fs.readdirSync(root).filter((d) => fs.statSync(path.join(root, d)).isDirectory()).sort()) for (const file of fs.readdirSync(path.join(root, model)).filter((f) => /^\w+-\d\.json$/.test(f) && !f.startsWith('renote')).sort()) {
    const {answer} = JSON.parse(fs.readFileSync(path.join(root, model, file)));
    const s = /delegationOptions/.test(answer) ? score(answer) : {question: true};
    console.log(model, file.replace('.json',''), s.failed ? `${checks.length - s.failed.length} of ${checks.length} failed ${JSON.stringify(s.failed)}` : JSON.stringify(s));
  }
}
