#!/usr/bin/env python3
"""Run synthetic probes, blinded model calls and scoring. Outputs go to the private directory."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
from tempfile import TemporaryDirectory
import time

from experiment import append, file_hint, private_directory, rows, save, stamp

HERE = Path(__file__).resolve().parent
# The judge model in each family is distinct from all the detector models.
JUDGES = ("claude-opus-4-6", "gpt-6-astra", "gemini-pro-orchestrator-argon")
DETECTORS = (
    "claude-haiku-4-5-20251001", "claude-sonnet-5-5", "claude-opus-5-5",
    "gpt-6.1-terra", "gpt-6.2-sol", "gpt-6.2-astra",
    "gemini-4-hydrogen-low", "gemini-4-carbon-medium", "gemini-4-neon-high",
)
CHECKER = "gpt-6-sol"
CAP = 150_000


def read_json(path):
    return json.loads(path.read_text())


def prompts():
    return {part.split("\n", 1)[0]: part.split("\n", 1)[1].strip()
            for part in (HERE / "prompt.md").read_text().split("# ")[1:]}


def git_commits(cwd, times):
    if not times:
        return []
    result = subprocess.run(["git", "-C", cwd, "log", "--all", "--relative", "--no-renames", "--since-as-filter",
                             f"@{int(min(times)-1800)}", "--until", f"@{int(max(times)+1800)}",
                             "--format=%x1e%ct %s", "--name-only", "--"], capture_output=True, text=True)
    commits = []
    for section in result.stdout.split("\x1e")[1:]:
        header, *files = section.strip().splitlines()
        date, _, subject = header.partition(" ")
        if date.isdigit():
            commits.append((int(date), subject, set(files)))
    return commits


def judge_cases(private, pairs, context, sessions):
    commits = {}
    grouped_times = {}
    for p in pairs:
        cwd = sessions[p["x"]]["cwd"]
        times = grouped_times.setdefault(cwd, [])
        times.extend(t for f in p["shared"] for t in (f["near"] or []))
    for cwd, times in grouped_times.items():
        commits[cwd] = git_commits(cwd, times)
    for p in pairs:
        x, y = (sessions[p[k]] for k in ("x", "y"))
        evidence = [f for f in p["shared"] if f["near"]]
        history = [{"at": at, "subject": subject} for at, subject, files in commits[x["cwd"]]
                   if any(f["file"] in files and min(abs(at - t) for t in f["near"]) <= 1800 for f in evidence)]
        yield {"pair": p["key"], "new_started": context[p["x"]]["started"], "X": x["transcript"], "Y": y["transcript"],
               "same_file_edits": evidence, "commit_subjects": history}


def command(model, profile):
    if model.startswith("claude-"):
        candidates = sorted(Path.home().glob(".vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude"),
                            key=lambda p: p.stat().st_mtime)
        exe = shutil.which("claude") or (str(candidates[-1]) if candidates else "claude")
        return [exe, "-p", "--model", model, "--no-session-persistence", "--output-format", "json", "--tools", "",
                "--settings", '{"disableAllHooks":true}', "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}'], {}
    if model.startswith("gpt-"):
        return ["codex", "exec", "--ephemeral", "--json", "--skip-git-repo-check", "-s", "read-only",
                "--ignore-user-config", "--disable", "shell_tool", "--disable", "unified_exec",
                "--disable", "multi_agent", "--disable", "plugins", "-c", 'web_search="disabled"',
                "-c", "model_reasoning_effort=low", "-m", model, "-"], {}
    home = Path.home()
    exe = Path(shutil.which("agy") or "agy").resolve(strict=True)
    return [
        "bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", str(home),
        "--dir", str(home / ".config"), "--ro-bind", str(home / ".config/antigravity"), str(home / ".config/antigravity"),
        "--bind", str(profile), str(home / ".gemini"), "--ro-bind", str(exe), str(exe),
        "--tmpfs", "/tmp", "--dir", "/tmp/experiment", "--chdir", "/tmp/experiment", "--die-with-parent",
        str(exe), "--mode", "plan", "--disable-slash-commands", "--model", model,
        "--input-format", "stream-json", "--output-format", "stream-json",
    ], {}


def decode(model, output):
    if model.startswith("gpt-"):
        events = [json.loads(line) for line in output.splitlines() if line.startswith("{")]
        if any(e.get("item", {}).get("type") not in (None, "agent_message", "reasoning", "plan")
               for e in events):
            raise ValueError("A tool event occurred in the Codex run.")
        answer = next((e["item"]["text"] for e in reversed(events)
                       if e.get("type") == "item.completed" and e["item"]["type"] == "agent_message"), "")
        usage = next((e["usage"] for e in reversed(events) if e.get("type") == "turn.completed"), None)
        return answer, usage, None
    if model.startswith("gemini-"):
        payload = next(e["result"] for line in reversed(output.splitlines()) if line.startswith("{")
                       and (e := json.loads(line)).get("event") == "result")
        if payload.get("status") != "SUCCESS":
            raise ValueError("Antigravity did not report success.")
        return payload.get("response", ""), payload.get("usage"), None
    payload = json.loads(output)
    return (payload.get("result", payload.get("response", "")), payload.get("usage", payload.get("stats")),
            payload.get("total_cost_usd"))


def parse_answer(text):
    trimmed = re.sub(r"^\s*```(?:json)?\s*", "", text.strip())
    result, _ = json.JSONDecoder().raw_decode(trimmed)
    if not isinstance(result, list) or any(not isinstance(record, dict) for record in result):
        raise ValueError("Expected a JSON array of objects.")
    return result


def validate_answer(stage, records, data):
    if stage == "probe":
        return records == [{"probe": True}]
    if stage == "judge":
        expected = {case["pair"] for case in data}
        return len(records) == len(expected) and {r.get("pair") for r in records} == expected and all(
            set(r) >= {"pair", "A", "B", "evidence"} and all(type(r[label]) is bool or r[label] is None for label in ("A", "B"))
            and isinstance(r["evidence"], list) for r in records
        )
    if stage == "detect":
        case = data[0]
        return len(records) == 1 and set(records[0]) == {"case", "continue_in"} and records[0]["case"] == case["case"] and (
            records[0]["continue_in"] is None or records[0]["continue_in"] in [r["id"] for r in case["older"]]
        )
    return len(records) == len(data) and all(r.get("index") == i and type(r.get("valid")) is bool
                                              for i, r in enumerate(records))


def usage_check(private):
    # The read-only quota snapshot shares the usage check's 30-minute refresh interval.
    quota = [*private.glob("usage-saver/usage-*.json"), *private.glob("quota-check-*/usage-saver/usage-*.json"),
             *(Path.home() / ".local/state/usage-saver").glob("usage-*.json")]
    if not quota:
        raise OSError("Claude quota snapshot missing.")
    saved = read_json(max(quota, key=lambda path: path.stat().st_mtime))
    windows = saved.get("usage") or {}
    if time.time() >= saved.get("next_at", 0) or any(
        saved.get("fetched_at", 0) < stamp(q.get("resets_at")) <= time.time()
        for q in windows.values()
    ):
        raise OSError("Claude quota snapshot is stale.")
    utilization = {k: v["utilization"] for k, v in windows.items()}
    append(private / "quota.jsonl", {"checked": time.time(), "used_percent": utilization})
    if not {"five_hour", "seven_day"} <= utilization.keys():
        raise OSError("Claude quota snapshot lacks one of the two required windows.")
    if max(utilization.values()) >= 90:
        raise OSError("Pause Claude calls and follow the usage-saver workflow.")


def call(private, stage, model, instruction, data, key):
    before = time.monotonic()
    usage = cost = result = None
    problem = None
    stdout = stderr = ""
    attempted = False
    try:
        if model.startswith("claude-"):
            usage_check(private)
        cwd = private / "runner"
        cwd.mkdir(exist_ok=True)
        lookup = []
        wire_data = data
        if stage == "verify":
            wire_data = []
            for case in data:
                for vote in case["votes"]:
                    for label in ("A", "B"):
                        if label not in vote:
                            continue
                        lookup.append({"pair": case["pair"], "judge": vote["judge"], "label": label})
                        wire_data.append({"index": len(lookup) - 1,
                                          "quotes": [{k: e[k] for k in ("chat", "quote", "span")}
                                                     for e in vote["evidence"] if e["label"] == label]})
        wire = instruction + "\n\n" + json.dumps(wire_data, ensure_ascii=False)
        if model.startswith("gemini-"):
            wire = json.dumps({"event": "user", "message": {"content": wire}}) + "\n"
        with TemporaryDirectory(dir=private) as profile:
            cmd, env = command(model, profile)
            attempted = True
            process = subprocess.run(cmd, input=wire, cwd=cwd, env={**os.environ, **env},
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=240)
        stdout, stderr = process.stdout, process.stderr
        response, usage, cost = decode(model, stdout)
        if process.returncode:
            raise ValueError(f"Runner exit {process.returncode}")
        result = parse_answer(response)
        if not validate_answer(stage, result, wire_data):
            result = None
            raise ValueError("Response did not match the cases and stage schema.")
        if stage == "verify":
            result = [{**record, "valid": reply["valid"]} for record, reply in zip(lookup, result, strict=True)]
    except (OSError, ValueError, KeyError, TypeError, StopIteration, subprocess.TimeoutExpired) as error:
        problem = type(error).__name__
        save(private / f"{key}.error.json", {"stdout": stdout, "stderr": stderr, "error": str(error)})
    seconds = time.monotonic() - before
    append(private / "calls.jsonl", {
        "stage": stage, "model": model, "seconds": seconds, "tokens": usage,
        "reported_usd": cost, "batch": key, "cases": len(data), "attempted": attempted, "error": problem,
    })
    if result is not None:
        save(private / f"{key}.json", result)
    return result


def batches(cases, cap=CAP, count=12):
    batch, length = [], 0
    for row in cases:
        size = len(json.dumps(row, ensure_ascii=False))
        if batch and (length + size > cap or len(batch) >= count):
            yield batch
            batch, length = [], 0
        batch.append(row)
        length += size
    if batch:
        yield batch


def quotes_exist(vote, case, label):
    evidence = vote.get("evidence")
    if not isinstance(evidence, list):
        return False
    seen = set()
    for e in evidence:
        if not isinstance(e, dict):
            return False
        if e.get("label") != label:
            continue
        chat, quote = e.get("chat"), e.get("quote")
        if chat not in ("X", "Y") or not isinstance(quote, str) or not quote.strip():
            return False
        if not any(quote in turn["text"] for turn in case[chat]):
            return False
        seen.add(chat)
    return seen == {"X", "Y"}


def load_results(private, stage, models, id_key):
    return {model: {row[id_key]: row for path in sorted(private.glob(f"{stage}_{model}_*.json"))
                    if not path.name.endswith(".error.json")
                    for row in read_json(path) if isinstance(row.get(id_key), str)} for model in models}


def verify_cases(private, cases):
    votes = load_results(private, "judge", JUDGES, "pair")
    for c in cases:
        definite = []
        for model in JUDGES:
            vote = votes[model].get(c["pair"], {})
            labels = [label for label in ("A", "B") if type(vote.get(label)) is bool]
            if not labels:
                continue
            evidence = []
            for e in vote.get("evidence", []):
                if not isinstance(e, dict) or e.get("label") not in labels:
                    continue
                chat, quote = e.get("chat"), e.get("quote")
                if chat not in ("X", "Y") or not isinstance(quote, str) or not quote.strip():
                    continue
                span = ""
                for turn in c[chat]:
                    if (offset := turn["text"].find(quote)) >= 0:
                        span = turn["text"][max(0, offset - 60):offset + len(quote) + 60]
                        break
                evidence.append({"chat": chat, "label": e["label"], "quote": quote, "span": span})
            definite.append({"judge": model, **{label: vote[label] for label in labels}, "evidence": evidence})
        if definite:
            yield {"pair": c["pair"], "votes": definite}


def score(private, cases, pairs, context):
    votes = load_results(private, "judge", JUDGES, "pair")
    checks = {(r["pair"], r["judge"], r["label"]) for path in private.glob(f"checked-quotes_{CHECKER}_*.json")
              if not path.name.endswith(".error.json") for r in read_json(path)
              if r.get("valid") is True and all(isinstance(r.get(k), str) for k in ("pair", "judge", "label"))}
    labels = {}
    agreement = {label: {kind: {"all_three": 0, "unanimous": 0, "comparisons": 0, "agreements": 0}
                         for kind in ("raw", "verified")} for label in ("A", "B")}

    def tally(count, values):
        n = len(values)
        count["comparisons"] += n * (n - 1) // 2
        count["agreements"] += sum(values[i] == values[j] for i in range(n) for j in range(i))
        count["all_three"] += n == 3
        count["unanimous"] += n == 3 and len(set(values)) == 1

    for c in cases:
        key = c["pair"]
        labels[key] = {}
        for label, counts in agreement.items():
            raw = {m: vote for m in JUDGES if type((vote := votes[m].get(key, {})).get(label)) is bool}
            values = [vote[label] for m, vote in raw.items()
                      if (key, m, label) in checks and quotes_exist(vote, c, label)]
            tally(counts["raw"], [vote[label] for vote in raw.values()])
            tally(counts["verified"], values)
            labels[key][label] = True if values.count(True) >= 2 else False if values.count(False) >= 2 else None
    save(private / "labels.json", labels)
    eligible = read_json(private / "eligible.json")
    by_x = {}
    for p in eligible:
        by_x.setdefault(p["x"], []).append(p)
    measured = load_results(private, "blind-detect", DETECTORS, "case")
    methods = ("embedding", "embedding and files", *DETECTORS)
    results = {}
    sampled = {pair["x"] for pair in pairs}
    logs = list(rows(private / "calls.jsonl"))
    positives = {k for k, l in labels.items() if True in l.values()}
    negatives = {k for k, l in labels.items() if all(v is False for v in l.values())}
    for method in methods:
        hints = {}
        times = []
        for x, c in context.items():
            if x not in sampled:
                continue
            start = time.perf_counter()
            if method in DETECTORS:
                row = measured[method].get(x)
                if not row or "continue_in" not in row:
                    continue
                y = row["continue_in"]
                if y is not None and y not in {p["id"] for p in c["older"]}:
                    continue
            else:
                matching = set()
                if method == "embedding and files":
                    known_files = file_hint(c["first_prompt"], {f for y in c["older"] for f in y["files"]})
                    matching = {y["id"] for y in c["older"] if known_files.intersection(y["files"])}
                ranked = [(p["cosine"] + 0.08 * (p["y"] in matching), p["y"]) for p in by_x.get(x, [])]
                best = max(ranked, default=(0, None))
                y = best[1] if best[0] >= 0.42 else None
                times.append(time.perf_counter() - start)
            hints[x] = f"{x}:{y}" if y is not None else None
        suggested = {key for key in hints.values() if key is not None}
        completed = [r for r in logs if r.get("stage") == "detect" and r.get("model") == method and not r.get("error")
                     and r.get("batch", "").startswith("blind-detect_")]
        cost = [r["reported_usd"] for r in completed if r.get("reported_usd") is not None]
        tokens = [total_tokens(r.get("tokens")) for r in completed]
        benchmarkable = {key for key in positives if key.split(":", 1)[0] in hints}
        results[method] = {"decisions": len(hints), "hints": len(suggested), "verified positive pairs available": len(benchmarkable),
                           "overlaps caught": len(suggested & positives), "false hints": len(suggested & negatives),
                           "unclassified hints": len(suggested - positives - negatives),
                           "A caught": sum(labels[k]["A"] is True for k in suggested & positives),
                           "B caught": sum(labels[k]["B"] is True for k in suggested & positives),
                           "sample-positive weight caught": sum(p["weight"] for p in pairs if p["key"] in suggested & positives),
                           "sample-positive weight available": sum(p["weight"] for p in pairs if p["key"] in benchmarkable),
                           "seconds_per_decision": sum(r["seconds"] for r in completed) / len(hints) if completed and hints else
                           statistics.mean(times) if times else None,
                           "tokens_per_decision": sum(tokens) / len(hints) if tokens and all(t is not None for t in tokens)
                           and hints else None,
                           "reported_usd_per_decision": (sum(cost) / len(hints) if costs_complete(cost, completed, hints)
                                                         else 0 if method not in DETECTORS else None)}
    save(private / "scores.json", {
        "agreement": agreement, "detectors": results,
        "verified_positive_on_both": sum(all(v is True for v in row.values()) for row in labels.values()),
        "both_outcomes_known": sum(all(v is not None for v in row.values()) for row in labels.values()),
        "verified_judge_votes": len(checks),
        "consensus": {l: {str(v): sum(outcomes[l] is v for outcomes in labels.values()) for v in (True, False, None)}
                      for l in ("A", "B")},
    })


def total_tokens(usage):
    if not isinstance(usage, dict):
        return None
    if isinstance(usage.get("total_tokens"), int):
        return usage["total_tokens"]
    if isinstance(usage.get("input_tokens"), int) and isinstance(usage.get("output_tokens"), int):
        return sum(usage.get(k, 0) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return None


def costs_complete(cost, completed, hints):
    return bool(cost and len(cost) == len(completed) and hints)


def self_check():
    assert not set(JUDGES) & set(DETECTORS)
    assert CHECKER not in DETECTORS
    assert parse_answer('[{"probe":true}]') == [{"probe": True}]
    assert set(prompts()) == {"Judge", "Detector", "Checker", "Probe"}
    sample = {"X": [{"text": "first"}], "Y": [{"text": "second"}]}
    vote = {"evidence": [{"label": "A", "chat": "X", "quote": "first"},
                         {"label": "A", "chat": "Y", "quote": "second"}]}
    assert quotes_exist(vote, sample, "A")
    assert not quotes_exist(vote, sample, "B")
    print("Model driver self-check passed")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("private", type=Path)
    p.add_argument("stage", choices=["probe", "judge", "verify", "detect", "score"])
    p.add_argument("--model")
    p.add_argument("--max-batches", type=int)
    p.add_argument("--start-index", type=int, default=0)
    p.add_argument("--stop-index", type=int)
    p.add_argument("--family", choices=["claude", "gpt", "gemini"])
    p.add_argument("--priority-near", action="store_true", help="Run judge batches with 30-minute edit evidence first.")
    opts = p.parse_args()
    private, stage = private_directory(opts.private), opts.stage
    if stage == "probe":
        if not opts.model:
            p.error("probe needs --model")
        jobs = (opts.model,)
        inputs = [[{"synthetic": True}]]
    else:
        context = read_json(private / "context.json")
        if stage == "judge":
            usage_check(private)
        if stage == "detect":
            sampled = dict.fromkeys(pair["x"] for pair in read_json(private / "pairs.json"))
            # Calls hold one decision to keep every other chat at the same historical cutoff.
            inputs = ([{"case": x, "first_prompt": context[x]["first_prompt"], "older": context[x]["older"]}]
                      for x in sampled if context[x]["older"])
            jobs = DETECTORS
        else:
            pairs = read_json(private / "pairs.json")
            sessions = {r["id"]: r for r in rows(private / "sessions.jsonl")}
            cases = list(judge_cases(private, pairs, context, sessions))
            if stage == "score":
                score(private, cases, pairs, context)
                return
            jobs = JUDGES if stage == "judge" else (CHECKER,)
            inputs = batches(cases) if stage == "judge" else batches(verify_cases(private, cases), cap=30_000, count=8)
    if opts.model and opts.model not in jobs:
        p.error("That model does not belong to the requested stage.")
    model_ids = (opts.model,) if opts.model else tuple(m for m in jobs if not opts.family or m.startswith(opts.family + "-"))
    instruction = prompts()[{"probe": "Probe", "judge": "Judge", "verify": "Checker", "detect": "Detector"}[stage]]
    # Freeze identical batches across providers and on resumption.
    prefix = {"detect": "blind-detect", "verify": "checked-quotes"}.get(stage, stage)
    plan_file = private / f"{prefix}-batches.json"
    if stage not in ("probe", "verify") and plan_file.exists():
        inputs = read_json(plan_file)
    else:
        inputs = list(inputs)
        if stage != "probe":
            if stage == "verify" and plan_file.exists():
                existing = read_json(plan_file)
                seen = {(case["pair"], vote["judge"]) for batch in existing for case in batch for vote in case["votes"]}
                additions = []
                for batch in inputs:
                    new = [{**c, "votes": [v for v in c["votes"] if (c["pair"], v["judge"]) not in seen]} for c in batch]
                    additions.extend(batches(c for c in new if c["votes"]))
                inputs = existing + additions
            save(plan_file, inputs)

    indexed = list(enumerate(inputs))[opts.start_index:opts.stop_index]
    if stage == "judge" and opts.priority_near:
        indexed.sort(key=lambda entry: not any(c["same_file_edits"] for c in entry[1]))

    def run_model(model):
        attempted = succeeded = oversized = consecutive_errors = 0
        for i, batch in indexed:
            key = f"{prefix}_{model}_{i:04d}"
            if (private / f"{key}.json").exists():
                continue
            limit = CAP if stage == "detect" else 300_000
            if len(json.dumps(batch, ensure_ascii=False)) > limit:
                oversized += 1
                continue
            if opts.max_batches is not None and attempted >= opts.max_batches:
                break
            attempted += 1
            if call(private, stage, model, instruction, batch, key) is None:
                consecutive_errors += 1
                if model.startswith("claude-"):
                    try:
                        usage_check(private)
                    except OSError:
                        break
                if consecutive_errors == 3:
                    break
                continue
            consecutive_errors = 0
            succeeded += 1
        return model, attempted, succeeded, oversized

    # Default to one model at a time so a subscription account sees one outstanding call.
    for model in model_ids:
        model, attempted, succeeded, oversized = run_model(model)
        print(f"{model}: {succeeded}/{attempted} new batches returned JSON, {oversized} oversized", flush=True)


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["--self-check"]:
        self_check()
    else:
        main()
