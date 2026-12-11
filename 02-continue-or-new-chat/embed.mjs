import { createInterface } from "node:readline";
import { pathToFileURL } from "node:url";
import { performance } from "node:perf_hooks";

const [modulePath, cache] = process.argv.slice(2);
const model = "Xenova/paraphrase-multilingual-MiniLM-L12-v2";
const imported = await import(pathToFileURL(modulePath).href);
const { env, pipeline } = imported.default ?? imported;
env.cacheDir = cache;
env.allowRemoteModels = false;
const started = performance.now();
const extract = await pipeline("feature-extraction", model, { dtype: "fp32", device: "cpu", session_options: { intraOpNumThreads: 2 } });
console.log(JSON.stringify({ model, loadSeconds: (performance.now() - started) / 1000 }));
for await (const line of createInterface({ input: process.stdin })) {
  const start = performance.now();
  const output = await extract(JSON.parse(line), { pooling: "mean", normalize: true });
  console.log(JSON.stringify({ model, seconds: (performance.now() - start) / 1000, vectors: output.tolist() }));
}
