"""
Benchmark Before vs After (strict + relaxed).

Contoh:
  python evaluation/evaluate.py --test unseen --check-only
  python evaluation/evaluate.py --test unseen --stage before --model jadwal-base
  python evaluation/evaluate.py --test unseen --stage after  --model jadwal-ft
  python evaluation/evaluate.py --test legacy --stage after --backend replay \
      --replay notebooks/hasil_training_v4/eval_after_test.json

--backend auto (Ollama utama, HuggingFace cadangan):
  --model berupa folder                          -> HuggingFace
  Ollama aktif dan punya --model                 -> Ollama
  Ollama tidak bisa dipakai dan ada --hf-model   -> HuggingFace (--hf-model)
--hf-model: folder model/adapter LoRA atau ID Hugging Face (bukan file .gguf).
Hasil: evaluation/results/<test>/  (pakai --run-name untuk memisahkan percobaan).
"""
import argparse
import json
import re
import sys
import urllib.request
from collections import Counter
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "scripts")]

from format_to_chatml import SYSTEM_PROMPT  # noqa: E402
from freeze_test_set import HASHES, sha256  # noqa: E402
from skeleton import normalize, skeleton  # noqa: E402
from test_meta import META, PERHATIAN, lookup  # noqa: E402

KEYS = ["is_event", "nama_acara", "tanggal", "waktu_mulai", "waktu_selesai", "lokasi", "pic", "catatan"]
TIME_RE = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
TESTS = {"unseen": ("test.jsonl", 50), "legacy": ("test_legacy_40.jsonl", 40)}
MODES = ("strict", "relaxed")
METRICS = ["json_valid", "field_accuracy", "exact_match", "is_event_accuracy",
           "non_event_accuracy", "nama_acara_accuracy"]


# ---------- validasi ----------
def violations(obj):
    """Daftar pelanggaran skema pada satu objek JSON (dipakai untuk gold dan output)."""
    if not isinstance(obj, dict):
        return ["bukan objek JSON"]
    if set(obj) != set(KEYS):
        return ["key tidak tepat 8"]
    bad = []
    if not isinstance(obj["is_event"], bool):
        bad.append("is_event bukan boolean")
    if any(obj[k] is not None and not isinstance(obj[k], str) for k in KEYS[1:]):
        bad.append("field bukan string/null")
    if obj["is_event"] is False and any(obj[k] is not None for k in KEYS[1:]):
        bad.append("non-event dengan field non-null")
    for k in ("waktu_mulai", "waktu_selesai"):
        if isinstance(obj[k], str) and not TIME_RE.fullmatch(obj[k]):
            bad.append(f"{k} bukan HH:MM")
    return bad


def parse(raw, mode):
    """-> (dict atau None, alasan ditolak)."""
    text = raw.strip()
    if mode == "relaxed":
        text = text.replace("```json", "").replace("```", "").strip()
    elif "```" in text:
        return None, ["code fence"]
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        return None, ["tidak bisa di-parse"]
    if mode == "relaxed":
        return (obj, []) if isinstance(obj, dict) else (None, ["bukan objek JSON"])
    bad = violations(obj)
    return (None, bad) if bad else (obj, [])


# ---------- test set ----------
def load_test(name, need_hash=True):
    filename, expected = TESTS[name]
    path = ROOT / "data/processed" / filename
    if need_hash:
        if not HASHES.exists():
            sys.exit("DITOLAK: test_hashes.txt belum ada. Review lalu jalankan freeze_test_set.py.")
        frozen = dict(line.split()[::-1] for line in HASHES.read_text(encoding="utf-8").splitlines()
                      if line and not line.startswith("#"))
        if frozen.get(filename) != sha256(path):
            sys.exit(f"DITOLAK: hash {filename} tidak cocok dengan versi yang dibekukan.")
    rows, problems, seen = [], [], set()
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        msgs = json.loads(line)["messages"]
        if [m["role"] for m in msgs] != ["system", "user", "assistant"]:
            problems.append(f"baris {i}: urutan role salah")
            continue
        system, user, answer = (m["content"] for m in msgs)
        if system != SYSTEM_PROMPT:
            problems.append(f"baris {i}: system prompt berbeda dari baku")
        gold, bad = parse(answer, "strict")
        problems += [f"baris {i}: {b}" for b in bad]
        if user.strip().lower() in seen:
            problems.append(f"baris {i}: input duplikat")
        seen.add(user.strip().lower())
        rows.append({"no": i, "input": user, "gold": gold})
    if len(rows) != expected:
        problems.append(f"jumlah baris {len(rows)}, seharusnya {expected}")
    if problems:
        sys.exit("DITOLAK oleh quality gate:\n  " + "\n  ".join(problems))
    return rows, sha256(path)


def add_buckets(rows, name):
    train = []
    if name == "unseen":
        with (ROOT / "data/processed/train.jsonl").open(encoding="utf-8") as f:
            train = [json.loads(l)["messages"] for l in f]
    known = {skeleton(m[1]["content"], json.loads(m[2]["content"])) for m in train}
    for r in rows:
        n = len(r["input"])
        r["buckets"] = {"panjang": "short<50" if n < 50 else "medium 50-99" if n < 100 else "long>=100"}
        if name == "unseen":
            meta = lookup(META, r["input"])
            if not meta:
                sys.exit(f"DITOLAK: tidak ada anotasi untuk baris {r['no']}")
            r["buckets"]["kasus"] = meta[0]
            r["buckets"]["ekstrapolasi"] = "ya" if lookup(PERHATIAN, r["input"]) else "tidak"
            r["buckets"]["skeleton"] = "known_in_train" if skeleton(r["input"], r["gold"]) in known else "new"
    if name == "unseen":
        from test_candidates import CADANGAN, UTAMA
        categories = {c["input"]: c["kategori"] for c in UTAMA + CADANGAN}
        for r in rows:
            r["buckets"]["kategori"] = categories[r["input"]]


# ---------- backend ----------
def ollama_digest(model, url):
    """Digest model di Ollama (untuk audit), atau None jika server/model tidak tersedia."""
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/api/tags", timeout=5) as resp:
            models = json.load(resp)["models"]
    except (OSError, ValueError, KeyError):
        return None
    wanted = {model, f"{model}:latest"}
    return next((m.get("digest", "") for m in models if m.get("name") in wanted), None)


def pick_backend(args):
    """-> (backend, nama/path model, digest Ollama)."""
    if args.backend == "replay" or (args.backend == "auto" and args.replay):
        if not args.replay:
            sys.exit("--replay wajib untuk backend replay")
        return "replay", args.replay, None
    if args.backend == "hf":
        if not (args.hf_model or args.model):
            sys.exit("backend hf butuh --hf-model atau --model")
        return "hf", args.hf_model or args.model, None
    if args.backend == "auto" and args.model and Path(args.model).is_dir():
        return "hf", args.model, None
    digest = ollama_digest(args.model, args.ollama_url) if args.model else None
    if digest is not None:
        return "ollama", args.model, digest
    if args.backend == "auto" and args.hf_model:
        print(f"Ollama/model '{args.model}' tidak tersedia; memakai HuggingFace: {args.hf_model}")
        return "hf", args.hf_model, None
    sys.exit(f"DITOLAK: model '{args.model}' tidak ditemukan di Ollama ({args.ollama_url}). "
             "Jalankan Ollama dan `ollama create`, atau beri --hf-model.")


def ollama_generator(model, url):
    def generate(text):
        body = {"model": model, "stream": False,
                "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": text}],
                "options": {"temperature": 0, "seed": 42, "num_ctx": 2048, "num_predict": 256}}
        req = urllib.request.Request(url.rstrip("/") + "/api/chat", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=600) as resp:
                return json.load(resp)["message"]["content"]
        except OSError as err:
            sys.exit(f"Gagal memanggil Ollama model '{model}' di {url}: {err}")
    return generate


def hf_generator(model_path):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    if (Path(model_path) / "adapter_config.json").exists():
        from peft import AutoPeftModelForCausalLM as Loader
    else:
        Loader = AutoModelForCausalLM
    tokenizer = AutoTokenizer.from_pretrained(model_path)
    model = Loader.from_pretrained(model_path, device_map="auto", torch_dtype="auto").eval()

    def generate(text):
        msgs = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": text}]
        enc = tokenizer.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt",
                                            return_dict=True).to(model.device)
        with torch.no_grad():
            out = model.generate(**enc, max_new_tokens=256, do_sample=False, pad_token_id=tokenizer.eos_token_id)
        return tokenizer.decode(out[0][enc["input_ids"].shape[1]:], skip_special_tokens=True)
    return generate


def replay_generator(path, rows):
    stored = {x["input"]: x for x in json.loads(Path(path).read_text(encoding="utf-8"))["results"]}
    for r in rows:
        if r["input"] not in stored or stored[r["input"]]["gold"] != r["gold"]:
            sys.exit(f"DITOLAK: file replay tidak cocok dengan test set (baris {r['no']}).")
    return lambda text: stored[text]["output"]


# ---------- penilaian ----------
def grade(gold, raw, mode):
    pred, reasons = parse(raw, mode)
    obj = pred or {}
    # type() dicek agar 1 tidak dianggap sama dengan true
    correct = {k: k in obj and type(obj[k]) is type(gold[k]) and obj[k] == gold[k] for k in KEYS}
    return {"valid": pred is not None, "alasan_ditolak": reasons, "benar": correct,
            "exact": all(correct.values()) and len(obj) == len(KEYS)}


def score(results, mode):
    ratio = lambda values: sum(values) / len(values) if values else None
    graded = [(r["gold"], r[mode]) for r in results]
    return {"n": len(results),
            "json_valid": ratio([g["valid"] for _, g in graded]),
            "field_accuracy": ratio([ok for _, g in graded for ok in g["benar"].values()]),
            "exact_match": ratio([g["exact"] for _, g in graded]),
            "is_event_accuracy": ratio([g["benar"]["is_event"] for _, g in graded]),
            "non_event_accuracy": ratio([g["benar"]["is_event"] for gold, g in graded if not gold["is_event"]]),
            "nama_acara_accuracy": ratio([g["benar"]["nama_acara"] for gold, g in graded if gold["is_event"]])}


def summarise(results):
    out = {}
    for mode in MODES:
        errors = {}
        for label, flag in (("event", True), ("non_event", False)):
            count = Counter(k for r in results if r["gold"]["is_event"] is flag
                            for k, ok in r[mode]["benar"].items() if not ok)
            errors[label] = {k: count[k] for k in KEYS}
        buckets = {}
        for dim in results[0]["buckets"]:
            values = sorted({r["buckets"][dim] for r in results})
            if dim == "skeleton":
                values = ["known_in_train", "new"]
            buckets[dim] = {v: score([r for r in results if r["buckets"][dim] == v], mode) for v in values}
        out[mode] = {"score": score(results, mode),
                     "salah_per_kolom": {k: errors["event"][k] + errors["non_event"][k] for k in KEYS},
                     "salah_per_kolom_by_is_event": errors, "breakdown": buckets}
    return out


def fmt(value):
    return "-" if value is None else f"{100 * value:.1f}%"


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
    return "\n".join(lines + ["| " + " | ".join(map(str, r)) + " |" for r in rows]) + "\n"


def write_reports(out_dir, name):
    runs = {s: json.loads(p.read_text(encoding="utf-8")) for s in ("before", "after")
            if (p := out_dir / f"eval_{s}.json").exists()}
    if len({r["meta"]["test_sha256"] for r in runs.values()}) > 1:
        sys.exit("DITOLAK: before dan after memakai versi test set yang berbeda.")
    cols = [(s, m) for s in runs for m in MODES]
    head = [f"{s.title()} {m}" for s, m in cols]
    md = [f"# Perbandingan Before vs After: test `{name}`\n"]
    md += [f"- {s}: model `{r['meta']['model']}`, backend `{r['meta']['backend']}`, {r['meta']['waktu']}"
           for s, r in runs.items()]
    if len({r["meta"]["backend"] for r in runs.values()}) > 1:
        md.append("- PERINGATAN: backend before dan after berbeda.")
    md += ["\n## Metrik utama\n", table(["Metrik"] + head, [
        [k] + [fmt(runs[s][m]["score"][k]) for s, m in cols] for k in METRICS])]
    for label, title in (("event", "is_event=true"), ("non_event", "is_event=false")):
        md += [f"## Jumlah salah per kolom ({title})\n", table(["Kolom"] + head, [
            [k] + [runs[s][m]["salah_per_kolom_by_is_event"][label][k] for s, m in cols] for k in KEYS])]
    first = next(iter(runs.values()))
    for dim, values in first["strict"]["breakdown"].items():
        md += [f"## Exact match per {dim}\n", table([dim, "n"] + head, [
            [v, values[v]["n"]] + [fmt(runs[s][m]["breakdown"][dim][v]["exact_match"]) for s, m in cols]
            for v in values])]
    if name == "legacy":
        md.append("Breakdown kategori, kasus, dan skeleton tidak dibuat: test lama tidak memiliki metadata.\n")
    (out_dir / "comparison_table.md").write_text("\n".join(md), encoding="utf-8")

    errors = {s: [{"no": x["no"], "input": x["input"], "buckets": x["buckets"], "gold": x["gold"],
                   "output_mentah": x["output"], "ditolak_strict": x["strict"]["alasan_ditolak"],
                   **{f"kolom_salah_{m}": [k for k, ok in x[m]["benar"].items() if not ok] for m in MODES}}
                  for x in r["results"] if not (x["strict"]["exact"] and x["relaxed"]["exact"])]
              for s, r in runs.items()}
    (out_dir / "per_sample_errors.json").write_text(json.dumps(errors, indent=2, ensure_ascii=False), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--test", choices=TESTS, required=True)
    ap.add_argument("--check-only", action="store_true", help="hanya quality gate, tanpa hash dan model")
    ap.add_argument("--stage", choices=("before", "after"))
    ap.add_argument("--backend", choices=("auto", "hf", "ollama", "replay"), default="auto")
    ap.add_argument("--model")
    ap.add_argument("--replay")
    ap.add_argument("--hf-model")
    ap.add_argument("--ollama-url", default="http://localhost:11434")
    ap.add_argument("--run-name")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()

    if args.check_only:
        rows, digest = load_test(args.test, need_hash=False)
        print(f"Quality gate lolos: {len(rows)} baris, sha256 {digest}")
        return
    if not args.stage:
        ap.error("--stage wajib")
    rows, digest = load_test(args.test)
    add_buckets(rows, args.test)
    out_dir = HERE / "results" / (args.run_name or args.test)
    target = out_dir / f"eval_{args.stage}.json"
    if target.exists() and not args.overwrite:
        sys.exit(f"DITOLAK: {target} sudah ada (pakai --run-name atau --overwrite).")
    backend, model, digest_model = pick_backend(args)
    generate = (replay_generator(model, rows) if backend == "replay"
                else hf_generator(model) if backend == "hf"
                else ollama_generator(model, args.ollama_url))
    results = []
    for r in rows:
        raw = generate(r["input"])
        results.append({**r, "output": raw, **{m: grade(r["gold"], raw, m) for m in MODES}})
        print(f"\r{len(results)}/{len(rows)}", end="", flush=True)
    meta = {"test": args.test, "test_sha256": digest, "stage": args.stage, "backend": backend,
            "model": model, "model_digest": digest_model,
            "waktu": datetime.now().astimezone().isoformat(timespec="seconds")}
    out_dir.mkdir(parents=True, exist_ok=True)
    data = {"meta": meta, **summarise(results), "results": results}
    target.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    write_reports(out_dir, args.test)
    print(f"\n{target}")
    for m in MODES:
        print(m, {k: fmt(data[m]["score"][k]) for k in METRICS})


if __name__ == "__main__":
    main()
