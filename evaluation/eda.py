"""
EDA & cek kualitas dataset Calendar Event Parser (Anggota 4).

Rezim kanonik  : data/raw/calendar_events_raw.jsonl  (punya metadata)
Rezim extractive: data/processed/train.jsonl         (ChatML, tanpa metadata)

Jalankan dari root repo:  python evaluation/eda.py
Skrip hanya MEMBACA data; keluaran ditulis ke evaluation/.
"""
import json
import random
import re
import statistics as st
from collections import Counter
from datetime import date
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skeleton import skeleton  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EVAL = ROOT / "evaluation"
FIG = EVAL / "figures"

KEYS = ["is_event", "nama_acara", "tanggal", "waktu_mulai", "waktu_selesai", "lokasi", "pic", "catatan"]
FIELDS = KEYS[1:]
TIME_RE = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
ISO_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
RELATIVE_RE = re.compile(r"besok|lusa|hari ini|nanti|\bini\b|depan|^(senin|selasa|rabu|kamis|jumat|sabtu|minggu)$", re.I)
DATE_CLASSES = ["absolut (YYYY-MM-DD)", "tanggal tanpa tahun", "relatif", "null"]
COLORS = {"Kanonik": "#2a78d6", "Extractive": "#eb6834"}


def load(path):
    """Baca raw ({input, output, metadata}) atau ChatML ({messages})."""
    rows = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            if "messages" in r:
                m = r["messages"]
                rows.append({"input": m[1]["content"], "output": json.loads(m[2]["content"]),
                             "system": m[0]["content"], "metadata": None})
            else:
                rows.append({"input": r["input"], "output": r["output"],
                             "system": None, "metadata": r.get("metadata")})
    return rows


def norm(text):
    return " ".join(text.lower().split())


def date_class(value):
    if value is None:
        return DATE_CLASSES[3]
    if ISO_RE.fullmatch(value):
        return DATE_CLASSES[0]
    return DATE_CLASSES[2] if RELATIVE_RE.search(value) else DATE_CLASSES[1]


def valid_iso(value):
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def sk(row):
    return skeleton(row["input"], row["output"])


def analyse(rows):
    outs = [r["output"] for r in rows]
    events = [r for r in rows if r["output"].get("is_event") is True]
    ev_out = [r["output"] for r in events]
    lengths = [len(r["input"]) for r in rows]
    names = [(r["input"], r["output"]["nama_acara"]) for r in events if r["output"].get("nama_acara")]
    times = [o.get(k) for o in outs for k in ("waktu_mulai", "waktu_selesai")]
    iso = [o["tanggal"] for o in outs if o.get("tanggal") and ISO_RE.fullmatch(o["tanggal"])]
    res = {
        "n": len(rows),
        "event": len(events),
        "non_event": len(rows) - len(events),
        "lengths": lengths,
        "len_min": min(lengths), "len_max": max(lengths),
        "len_mean": st.mean(lengths), "len_median": st.median(lengths),
        "filled_event": {k: sum(o.get(k) is not None for o in ev_out) for k in FIELDS},
        "filled_all": {k: sum(o.get(k) is not None for o in outs) for k in FIELDS},
        "dates": Counter(date_class(o.get("tanggal")) for o in ev_out),
        "unique_names": len({n for _, n in names}),
        "literal_names": sum(norm(n) in norm(i) for i, n in names),
        "skeletons": len({sk(r) for r in events}),
        "quality": {
            "Input duplikat (case/spasi diabaikan)": len(rows) - len({norm(r["input"]) for r in rows}),
            "Baris tanpa tepat 8 key": sum(set(o) != set(KEYS) for o in outs),
            "is_event bukan boolean": sum(not isinstance(o.get("is_event"), bool) for o in outs),
            "Waktu tidak sesuai HH:MM": sum(t is not None and not TIME_RE.fullmatch(str(t)) for t in times),
            "is_event=false dengan field non-null": sum(
                o.get("is_event") is False and any(o.get(k) is not None for k in FIELDS) for o in outs),
            "is_event=true tanpa nama_acara": sum(not o.get("nama_acara") for o in ev_out),
            "waktu_selesai tanpa waktu_mulai": sum(
                o.get("waktu_selesai") is not None and o.get("waktu_mulai") is None for o in outs),
            "Tanggal ISO tidak valid": sum(not valid_iso(v) for v in iso),
            "Label ISO tetapi tahun tidak ada di pesan": sum(
                bool(r["output"].get("tanggal") and ISO_RE.fullmatch(r["output"]["tanggal"]))
                and r["output"]["tanggal"][:4] not in r["input"] for r in rows),
        },
    }
    systems = {r["system"] for r in rows if r["system"] is not None}
    if systems:
        res["quality"]["Variasi system prompt di luar 1"] = len(systems) - 1
    if rows[0]["metadata"]:
        res["kategori"] = Counter(r["metadata"]["kategori"] for r in rows)
        res["gaya_chat"] = Counter(r["metadata"]["gaya_chat"] for r in rows)
    return res


def split_analysis(rows, seed=42):
    """Ulangi split 90:10 notebook v4; tandai baris val yang kerangkanya ada di porsi latih."""
    rng = random.Random(seed)
    train, val = [], []
    for flag in (True, False):
        group = [r for r in rows if r["output"]["is_event"] == flag]
        rng.shuffle(group)
        k = max(1, round(len(group) * 0.1))
        val += group[:k]
        train += group[k:]
    seen = {sk(r) for r in train}
    leaked = {r["input"]: sk(r) in seen for r in val}

    res = {"n_val": len(val), "leaked": sum(leaked.values()), "scores": None}
    path = ROOT / "notebooks/hasil_training_v4/eval_after.json"
    if path.exists():
        results = json.loads(path.read_text(encoding="utf-8"))["results"]
        if {x["input"] for x in results} == set(leaked):  # pastikan split benar-benar sama
            res["scores"] = {}
            for flag in (True, False):
                group = [x for x in results if leaked[x["input"]] is flag]
                exact = 0
                for x in group:
                    try:
                        exact += json.loads(x["output"]) == x["gold"]
                    except json.JSONDecodeError:
                        pass
                res["scores"][flag] = (exact, len(group))

    every = Counter(sk(r) for r in rows)
    events = Counter(sk(r) for r in rows if r["output"]["is_event"])
    res.update(all_unique=len(every), event_counts=events, n_event=sum(events.values()))

    legacy = ROOT / "notebooks/hasil_training_v4/test.jsonl"
    if legacy.exists():
        known, old = set(every), load(legacy)
        res["legacy"] = (sum(sk(r) in known for r in old), len(old))
    return res


def skeleton_sections(a):
    ev = a["event_counts"]
    bins = [("1 baris", 1, 1), ("2-3 baris", 2, 3), ("4-9 baris", 4, 9), ("10 baris atau lebih", 10, 10 ** 9)]
    md = ["## 7. Skeleton Analysis (extractive)\n",
          "Kerangka = pesan lowercase dengan slot label, kata tanggal/waktu, digit, dan tanda baca disamarkan "
          "(definisi di `evaluation/skeleton.py`).\n",
          f"- Skeleton unik: {a['all_unique']} dari seluruh baris; {len(ev)} dari {a['n_event']} baris event.",
          f"- Estimasi leakage split 90:10: {a['leaked']}/{a['n_val']} baris validasi "
          f"({pct(a['leaked'], a['n_val'])}) memiliki skeleton yang juga ada di porsi latih.\n"]
    md.append(table(["Frekuensi skeleton (event)", "Jumlah skeleton", "Baris event tercakup"], [
        [label, sum(lo <= n <= hi for n in ev.values()), sum(n for n in ev.values() if lo <= n <= hi)]
        for label, lo, hi in bins]))
    md.append("Lima skeleton event tersering:\n")
    md.append(table(["Skeleton", "Baris"], [[f"`{s}`", n] for s, n in ev.most_common(5)]))

    md.append("## 8. Implikasi untuk Evaluasi\n")
    if a["scores"]:
        (x1, n1), (x0, n0) = a["scores"][True], a["scores"][False]
        md.append("Exact match model v4 pada data validasi (output tersimpan):\n")
        md.append(table(["Kelompok validasi", "Exact match"], [
            ["skeleton ada di porsi latih", f"{x1}/{n1} ({pct(x1, n1)})"],
            ["skeleton tidak ada di porsi latih", f"{x0}/{n0} ({pct(x0, n0)})"]]))
    md += ["- Skor validasi juga dipakai untuk memilih checkpoint dan berasal dari distribusi yang sama "
           "dengan data latih. Skor itu berisiko terlalu optimistis untuk pesan chat nyata.",
           "- Skeleton hanya menangkap kemiripan bentuk yang hampir sama. Kemiripan gaya dan kosakata "
           "tidak terukur, sehingga skeleton baru belum berarti pesan yang benar-benar berbeda.",
           "- Test set baru diperlukan karena test lama dipakai berulang pada iterasi v1-v4."]
    if a.get("legacy"):
        md.append(f"- Test lama: {a['legacy'][0]}/{a['legacy'][1]} skeleton muncul di data latih extractive.")
    return md


def pct(a, b):
    return f"{100 * a / b:.1f}%" if b else "-"


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / name, dpi=160)
    plt.close(fig)


def grouped_barh(ax, labels, data, title):
    """data: {rezim: [persentase]}"""
    h = 0.8 / len(data)
    for i, (regime, values) in enumerate(data.items()):
        ys = [y + (i - (len(data) - 1) / 2) * h for y in range(len(labels))]
        bars = ax.barh(ys, values, h * 0.9, label=regime, color=COLORS[regime])
        ax.bar_label(bars, fmt="%.1f%%", padding=3, fontsize=8)
    ax.set_yticks(range(len(labels)), labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 118)
    ax.set_title(title)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=2, frameon=False)


def make_figures(res):
    fig, ax = plt.subplots(figsize=(8, 3.4))
    grouped_barh(ax, ["event", "non-event"],
                 {k: [100 * v["event"] / v["n"], 100 * v["non_event"] / v["n"]] for k, v in res.items()},
                 "Proporsi event vs non-event (% baris)")
    save(fig, "01_event_vs_nonevent.png")

    meta = res["Kanonik"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    for ax, key in zip(axes, ("kategori", "gaya_chat")):
        items = meta[key].most_common()
        bars = ax.barh([k for k, _ in items], [v for _, v in items], color=COLORS["Kanonik"])
        ax.bar_label(bars, padding=3)
        ax.invert_yaxis()
        ax.set_title(f"Distribusi {key} (kanonik, n={meta['n']})")
        ax.spines[["top", "right"]].set_visible(False)
    save(fig, "02_kategori_gaya_chat.png")

    top = max(r["len_max"] for r in res.values())
    bins = range(0, top + 11, 10)
    fig, axes = plt.subplots(len(res), 1, figsize=(9, 2.8 * len(res)), sharex=True, squeeze=False)
    for ax, (regime, r) in zip(axes[:, 0], res.items()):
        ax.hist(r["lengths"], bins=bins, color=COLORS[regime], edgecolor="white")
        ax.axvline(r["len_median"], color="#333", linestyle="--", linewidth=1)
        ax.set_title(f"{regime}: panjang input (median {r['len_median']:.0f} karakter)")
        ax.set_ylabel("jumlah baris")
        ax.spines[["top", "right"]].set_visible(False)
    axes[-1, 0].set_xlabel("karakter")
    save(fig, "03_panjang_input.png")

    fig, ax = plt.subplots(figsize=(9, 5.6))
    grouped_barh(ax, FIELDS,
                 {k: [100 * v["filled_event"][f] / v["event"] for f in FIELDS] for k, v in res.items()},
                 "Field terisi pada baris event (sisanya null)")
    save(fig, "04_field_terisi.png")

    fig, ax = plt.subplots(figsize=(9, 4.2))
    grouped_barh(ax, DATE_CLASSES,
                 {k: [100 * v["dates"][c] / v["event"] for c in DATE_CLASSES] for k, v in res.items()},
                 "Bentuk label tanggal pada baris event")
    save(fig, "05_sebaran_tanggal.png")


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def make_summary(res, split):
    names = list(res)
    vals = list(res.values())
    k, e = res["Kanonik"], res.get("Extractive")
    md = ["# Ringkasan EDA Dataset\n", "Dihasilkan oleh `evaluation/eda.py`. Jangan disunting manual.\n"]

    md += ["## 1. Perbandingan kedua rezim\n", table(["Metrik"] + names, [
        ["Total baris"] + [v["n"] for v in vals],
        ["Event"] + [f"{v['event']} ({pct(v['event'], v['n'])})" for v in vals],
        ["Non-event"] + [f"{v['non_event']} ({pct(v['non_event'], v['n'])})" for v in vals],
        ["Panjang input min / median / maks"] + [f"{v['len_min']} / {v['len_median']:.0f} / {v['len_max']}" for v in vals],
        ["Panjang input rata-rata"] + [f"{v['len_mean']:.1f}" for v in vals],
        ["nama_acara unik"] + [v["unique_names"] for v in vals],
        ["nama_acara literal di pesan"] + [f"{v['literal_names']}/{v['event']} ({pct(v['literal_names'], v['event'])})" for v in vals],
        ["Kerangka kalimat unik (event)"] + [
            f"{v['skeletons']}/{v['event']}" if r == "Extractive" else "tidak dihitung*" for r, v in res.items()],
    ])]

    md += ["\\* Pada data kanonik, alias di pesan berbeda dari label sehingga tidak bisa disamarkan.\n"]

    md += ["## 2. Kategori dan gaya chat (hanya kanonik)\n",
           "Dataset extractive tidak memiliki metadata, sehingga distribusi ini tidak dapat dihitung.\n"]
    for key in ("kategori", "gaya_chat"):
        md.append(table([key, "Jumlah", "Proporsi"],
                        [[a, b, pct(b, k["n"])] for a, b in k[key].most_common()]))

    md += ["## 3. Field terisi\n", "Format: terisi pada baris event (terisi pada semua baris). Sisanya null.\n",
           table(["Field"] + names, [[f] + [
               f"{pct(v['filled_event'][f], v['event'])} ({pct(v['filled_all'][f], v['n'])})" for v in vals]
               for f in FIELDS])]

    md += ["## 4. Label tanggal pada baris event\n", table(["Bentuk"] + names, [
        [c] + [f"{v['dates'][c]} ({pct(v['dates'][c], v['event'])})" for v in vals] for c in DATE_CLASSES])]

    checks = list(dict.fromkeys(c for v in vals for c in v["quality"]))
    md += ["## 5. Cek kualitas (jumlah pelanggaran)\n",
           table(["Pemeriksaan"] + names, [[c] + [v["quality"].get(c, "-") for v in vals] for c in checks])]

    bad = sum(sum(v["quality"].values()) for v in vals)
    interp = [
        ("Semua pemeriksaan otomatis lolos pada kedua rezim. Ini membuktikan konsistensi format, "
         "bukan kebenaran isi label." if bad == 0 else f"Ada {bad} pelanggaran; lihat tabel 5."),
        f"Porsi non-event berbeda jauh: kanonik {pct(k['non_event'], k['n'])}"
        + (f", extractive {pct(e['non_event'], e['n'])}. Contoh negatif yang lebih banyak memberi model lebih banyak bahan untuk menolak non-event." if e else "."),
        f"Pada kanonik, `nama_acara` literal hanya {pct(k['literal_names'], k['event'])}; model harus memetakan alias ke nama baku."
        + (f" Pada extractive {pct(e['literal_names'], e['event'])}, sehingga tugasnya menyalin frasa dari pesan." if e else ""),
    ]
    if e:
        low = sorted(FIELDS, key=lambda f: e["filled_event"][f])[:3]
        interp.append("Field yang paling jarang terisi pada event extractive: "
                      + ", ".join(f"`{f}` ({pct(e['filled_event'][f], e['event'])})" for f in low)
                      + ". Akurasi per field untuk kolom ini mudah terangkat oleh tebakan null.")
        interp.append(f"Pemeriksaan split: {split['leaked']} dari {split['n_val']} baris validasi v4 ({pct(split['leaked'], split['n_val'])}) "
                      "memiliki kerangka kalimat yang juga ada di porsi latih. Skor validasi karena itu "
                      "tidak boleh dianggap sebagai bukti generalisasi. Angka ini pendekatan kasar (lihat bagian 7).")
    md += ["## 6. Interpretasi\n"] + [f"- {t}" for t in interp] + [""]
    if split:
        md += skeleton_sections(split)
    md += ["\n## 9. Keterbatasan\n",
           "- Data extractive tidak menyertakan metadata kategori dan gaya chat.",
           "- Generator dataset extractive 1000 baris tidak ada di repositori.",
           "- Klasifikasi tanggal relatif dan kerangka kalimat memakai aturan regex.",
           "\n## 10. Grafik\n"]
    md += [f"![{p.stem}](figures/{p.name})" for p in sorted(FIG.glob("*.png"))]
    (EVAL / "eda_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    res = {"Kanonik": analyse(load(ROOT / "data/raw/calendar_events_raw.jsonl"))}
    split = None
    ext_path = ROOT / "data/processed/train.jsonl"
    if ext_path.exists():
        rows = load(ext_path)
        candidate = analyse(rows)
        # format_to_chatml.py menimpa train.jsonl dengan data kanonik
        if candidate["literal_names"] == candidate["event"]:
            res["Extractive"] = candidate
            split = split_analysis(rows)
        else:
            print("[PERINGATAN] train.jsonl bukan rezim extractive; dilewati.")
    make_figures(res)
    make_summary(res, split)
    print((EVAL / "eda_summary.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
