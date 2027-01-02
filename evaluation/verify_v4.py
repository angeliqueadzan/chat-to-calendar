"""
Mencocokkan hasil notebook v4 dengan test_legacy_40 yang dibekukan, menghitung ulang
skor, dan menulis daftar mismatch untuk analisis error.

    python evaluation/verify_v4.py
"""
import json
import re
from pathlib import Path

from evaluate import KEYS, METRICS, MODES, grade, load_test, score, table, fmt
from freeze_test_set import sha256

HERE = Path(__file__).resolve().parent
V4 = HERE.parent / "notebooks/hasil_training_v4"


def main():
    rows, digest = load_test("legacy")  # memverifikasi hash
    md = ["# Verifikasi hasil notebook v4 terhadap test_legacy_40\n",
          f"- SHA-256 test_legacy_40 (beku): `{digest}`",
          f"- SHA-256 notebooks/hasil_training_v4/test.jsonl: `{sha256(V4 / 'test.jsonl')}`\n"]
    for stage in ("before", "after"):
        data = json.loads((V4 / f"eval_{stage}_test.json").read_text(encoding="utf-8"))
        res = data["results"]
        same = [(r["input"], r["gold"]) for r in rows] == [(x["input"], x["gold"]) for x in res]
        graded = [{"gold": x["gold"], "input": x["input"], "output": x["output"],
                   **{m: grade(x["gold"], x["output"], m) for m in MODES}} for x in res]
        relaxed = score(graded, "relaxed")
        diff = {k: (v, relaxed[k]) for k, v in data["score"].items() if abs(v - relaxed[k]) > 1e-9}
        wrong = {k: sum(not g["relaxed"]["benar"][k] for g in graded) for k in KEYS}
        columns_same = {k: v for k, v in wrong.items() if v} == data["salah_per_kolom"]
        md += [f"## {stage}\n",
               f"- Jumlah sampel: {len(res)}; input, label, dan urutan sama dengan test beku: **{same}**",
               f"- Skor tersimpan sama dengan hitung ulang (relaxed): **{not diff}** {diff or ''}",
               f"- salah_per_kolom tersimpan sama dengan hitung ulang: **{columns_same}**\n",
               table(["Metrik", "Tersimpan (notebook)", "Hitung ulang relaxed", "Hitung ulang strict"], [
                   [k, fmt(data["score"].get(k)), fmt(relaxed[k]), fmt(score(graded, "strict")[k])]
                   for k in METRICS]),
               table(["Kolom", "Salah"], [[k, wrong[k]] for k in KEYS])]
        if stage == "after":
            md.append("### Semua mismatch (after)\n")
            out = []
            for i, g in enumerate(graded, 1):
                bad = [k for k, ok in g["relaxed"]["benar"].items() if not ok]
                if not bad:
                    continue
                pred = json.loads(g["output"])
                for k in bad:
                    literal = lambda v: "-" if v is None or k not in ("nama_acara", "lokasi", "pic", "catatan") else "ya" if v in g["input"] else \
                        "beda kapital" if v.lower() in g["input"].lower() else "tidak"
                    out.append([i, g["input"], k, json.dumps(g["gold"][k], ensure_ascii=False),
                                json.dumps(pred.get(k), ensure_ascii=False),
                                literal(g["gold"][k]), literal(pred.get(k))])
            md.append(table(["No", "Pesan", "Kolom", "Gold", "Output", "Gold literal?", "Output literal?"], out))
    (HERE / "results/legacy_replay_v4").mkdir(parents=True, exist_ok=True)
    (HERE / "results/legacy_replay_v4/verifikasi_v4.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))

    log = json.loads((V4 / "training_log.json").read_text(encoding="utf-8"))
    ev = [(x["epoch"], x["step"], x["eval_loss"]) for x in log if "eval_loss" in x]
    best = min(ev, key=lambda x: x[2])
    train = [(x["step"], x["loss"]) for x in log if "loss" in x]
    print("EVAL", ev, "\nBEST", best, "\nTRAIN awal/akhir", train[0], train[-1])


if __name__ == "__main__":
    main()
