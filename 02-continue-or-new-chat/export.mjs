import { existsSync, globSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { basename, join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [catalog, state, start, end] = process.argv.slice(2);
const from = Date.parse(start);
const until = Date.parse(end);
if (!catalog || !state || !(from < until)) throw Error("Expected CATALOG_DIR SESSION_STATE_DIR START END");
const imported = (file) => import(pathToFileURL(resolve(catalog, file)).href);
const { claude, codex } = await imported("files.ts");
const { geminiSummaries, geminiTurns, opencode } = await imported("databases.ts");
const home = homedir();
const lines = (path) => existsSync(path) ? readFileSync(path, "utf8").split("\n").flatMap((line) => {
  try { return [JSON.parse(line)]; } catch { return []; }
}) : [];
const roots = [...lines(join(state, "sessions-archive.jsonl")), ...JSON.parse(readFileSync(join(state, "sessions.json")))];
const metadata = new Map(roots.filter((r) => Date.parse(r.createdAt) < until).map((r) => [r.sessionId, r]));
const relevant = new Set([...metadata.values()].filter((r) => Date.parse(r.createdAt) >= from - 14 * 86400000)
  .flatMap((r) => [r.sessionId, ...(r.segments ?? []).map((s) => s.sessionId)]));
const native = new Map();
const add = (rows) => rows.filter((r) => r && !r.script && Date.parse(r.createdAt) < until && (
  relevant.has(r.id) || Date.parse(r.createdAt) >= from - 14 * 86400000
)).forEach((r) => native.set(r.id, r));
const timed = new Map();
const blocks = (value) => typeof value === "string" ? value : (Array.isArray(value) ? value : [])
  .filter((b) => b && ["text", "input_text", "output_text"].includes(b.type)).map((b) => b.text ?? "").join("\n");
const usable = (text) => text?.trim() && !/^(# [A-Z]+\.md instructions|<environment_context>|<permissions instructions>|<user_instructions>|<local-command|<command-name>|<system-reminder>|<task-notification>)/.test(text.trimStart());
function record(id, rows) {
  timed.set(id, rows.filter((r) => Number.isFinite(Date.parse(r.at)) && usable(r.text)));
}
for (const file of globSync("**/*.jsonl", { cwd: join(home, ".claude/projects"), exclude: ["**/subagents/**"] })) {
  const path = join(home, ".claude/projects", file);
  const entry = claude(path)[0];
  if (!entry) continue;
  add([entry]);
  if (native.has(entry.id)) record(entry.id, lines(path)
    .filter((r) => ["assistant", "user"].includes(r.type) && !r.isMeta && !r.isSidechain && !r.isCompactSummary)
    .map((r) => ({ role: r.type, text: blocks(r.message?.content), at: r.timestamp })));
}
for (const store of ["sessions", "archived_sessions"]) {
  const root = join(home, ".codex", store);
  for (const file of globSync("**/rollout-*.jsonl", { cwd: root })) {
    const path = join(root, file);
    const entry = codex(path)[0];
    if (!entry) continue;
    add([entry]);
    if (!native.has(entry.id)) continue;
    const source = lines(path);
    const messages = source.filter((r) => r.type === "response_item" && r.payload?.type === "message" &&
      ["user", "assistant"].includes(r.payload.role)).map((r) => ({
        role: r.payload.role, text: blocks(r.payload.content), at: r.timestamp,
      }));
    record(entry.id, messages.some((r) => r.role === "user" && usable(r.text)) ? messages : source
      .filter((r) => r.type === "event_msg" && ["user_message", "agent_message"].includes(r.payload?.type))
      .map((r) => ({ role: r.payload.type === "user_message" ? "user" : "assistant", text: r.payload.message, at: r.timestamp })));
  }
}
const open = join(process.env.XDG_DATA_HOME || join(home, ".local/share"), "opencode/opencode.db");
if (existsSync(open)) add(opencode(open, from - 14 * 86400000).rows.map((r) => r.value));
const gemini = join(home, ".gemini/antigravity-cli");
if (existsSync(join(gemini, "conversation_summaries.db"))) {
  for (const row of geminiSummaries(join(gemini, "conversation_summaries.db"))) {
    const path = join(gemini, "conversations", row.id + ".db");
    if (row.script || !existsSync(path) || (!relevant.has(row.id) && Date.parse(row.updatedAt) < from - 14 * 86400000)) continue;
    add([{ ...row, ...geminiTurns(path) }]);
  }
}

const sends = new Map();
for (const { sessionId, text, ts } of lines(join(state, "messages.jsonl"))) {
  if (!usable(text) || !(Date.parse(ts) < until)) continue;
  if (!sends.has(sessionId)) sends.set(sessionId, []);
  sends.get(sessionId).push({ role: "user", text, at: ts });
}
const aliases = new Map();
for (const [id, row] of metadata) {
  for (const s of row.segments ?? []) aliases.set(s.sessionId, id);
}
for (const id of new Set([...metadata.keys(), ...native.keys()])) {
  if (aliases.has(id) && aliases.get(id) !== id) continue;
  const m = metadata.get(id);
  const ids = [...new Set([...(m?.segments ?? []).map((s) => s.sessionId), id])];
  const entries = ids.map((key) => native.get(key)).filter(Boolean);
  const own = native.get(id) ?? entries[0];
  const cwd = m?.cwd || own?.cwd;
  if (!cwd || (m && !["claude", "codex", "opencode", "gemini"].includes(m.provider))) continue;
  const sent = ids.flatMap((key) => sends.get(key) ?? []);
  const turns = ids.flatMap((key) => timed.get(key) ?? []).filter((r) => Date.parse(r.at) < until);
  // Untimed catalog turns are safe for hindsight only when the source stopped before the snapshot.
  const transcript = ids.flatMap((key) => {
    const r = native.get(key);
    return timed.has(key) ? timed.get(key).filter((t) => Date.parse(t.at) < until)
      : r && Date.parse(r.updatedAt) < until ? r.messages : [];
  });
  const prompts = (sent.length ? sent : turns.filter((r) => r.role === "user")).sort((a, b) => Date.parse(a.at) - Date.parse(b.at));
  if (!prompts.length || Date.parse(prompts[0].at) < from - 14 * 86400000) continue;
  const createdAt = m?.createdAt || own?.createdAt || prompts[0].at;
  if (!(Date.parse(createdAt) < until)) continue;
  console.log(JSON.stringify({
    id, ids, provider: m?.provider || own?.store, cwd, createdAt, closedAt: m?.closedAt,
    updatedAt: m?.updatedAt || own?.updatedAt, lifecycle: !!m, prompts, transcript,
  }));
}
