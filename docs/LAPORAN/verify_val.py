"""
Menghitung ulang skor validasi (100 soal) v4 dari output mentah notebook.

    python evaluation/verify_val.py
"""
import json
from collections import Counter
from pathlib import Path

from evaluate import KEYS, METRICS, MODES, fmt, grade, parse, score, table
from freeze_test_set import sha256

HERE = Path(__file__).resolve().parent
V4 = HERE.parent / "notebooks/hasil_training_v4"


def main():
    md = ["# Verifikasi skor validasi v4 (100 soal)\n",
          "Dihasilkan oleh `python evaluation/verify_val.py` dari output mentah notebook.\n"]
    for stage in ("before", "after"):
        path = V4 / f"eval_{stage}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        res = data["results"]
        graded = [{"gold": x["gold"], **{m: grade(x["gold"], x["output"], m) for m in MODES}} for x in res]
        scores = {m: score(graded, m) for m in MODES}
        reasons = Counter("; ".join(g["strict"]["alasan_ditolak"]) for g in graded if not g["strict"]["valid"])
        md += [f"## {stage}\n",
               f"- Sumber: `notebooks/hasil_training_v4/{path.name}` (SHA-256 `{sha256(path)}`)",
               f"- Jumlah sampel: {len(res)}; mengandung code fence: {sum('```' in x['output'] for x in res)}",
               f"- Ditolak strict: {sum(reasons.values())}; alasan: {dict(reasons)}\n",
               table(["Metrik", "Tersimpan (notebook)", "Relaxed", "Strict"], [
                   [k, fmt(data["score"].get(k)), fmt(scores["relaxed"][k]), fmt(scores["strict"][k])]
                   for k in METRICS])]
        if stage == "after":
            for i, x in enumerate(res, 1):
                pred, why = parse(x["output"], "strict")
                if pred is None:
                    g = graded[i - 1]
                    md += [f"Baris {i} ditolak strict ({'; '.join(why)}); benar pada relaxed: "
                           f"{sum(g['relaxed']['benar'].values())}/{len(KEYS)} field.\n",
                           f"- input: `{x['input']}`", f"- output mentah: `{x['output']}`\n"]
    (HERE.parent / "docs/verifikasi_val100.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
