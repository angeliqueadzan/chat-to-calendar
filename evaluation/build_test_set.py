"""
Membangun data/processed/test.jsonl (50 soal unseen) secara reproducible.

Jalankan dari root repo:  python evaluation/build_test_set.py
Test lama dicadangkan sekali ke data/processed/test_legacy_40.jsonl.

Penolakan kandidat (berurutan):
  layer 1  exact    : sama setelah lowercase & buang tanda baca
  layer 2  skeleton : kerangka sama (lihat skeleton.py)
  layer 3  similar  : SequenceMatcher >= 0.80
Pembanding: semua file train, data mentah, test lama, contoh di notebook/app,
dan kandidat yang sudah diterima.
"""
import hashlib
import json
import shutil
import statistics as st
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "scripts")]

from format_to_chatml import SYSTEM_PROMPT, validate_output_schema  # noqa: E402
from skeleton import SIM_THRESHOLD, nearest, normalize, skeleton  # noqa: E402
from test_candidates import CADANGAN, UTAMA  # noqa: E402

DATA = ROOT / "data/processed"
TEST, LEGACY = DATA / "test.jsonl", DATA / "test_legacy_40.jsonl"
LEGACY_MD5 = "8d1499c812"
LOG = HERE / "test_set_rejection_log.txt"
QUOTA = {True: 35, False: 15}
EXTRA_SEEN = [  # contoh yang sudah dipakai di notebook (uji_sulit) dan app.py
    "rapat besok batal ya guys", "kapan kita rapat lagi?", "kemarin seminarnya seru bgt",
    "gue jam 3 tadi ketiduran", "main tgl 13 ntar di Paskal jam brp y? 11? 2?",
    "guys rapat divisi tgl 4 Januari 2027 jam 19.00 di Zoom ya",
    "seminar AI tgl 15 Januari 2027 jam 9 pagi di Aula, CP Kak Dina",
    "futsal angkatan 8 Januari 2027 jam 16.00-18.00 di GOR", "wkwk tugasnya susah bgt",
]


def chatml(path):
    with path.open(encoding="utf-8") as f:
        msgs = [json.loads(l)["messages"] for l in f if l.strip()]
    return [(m[1]["content"], json.loads(m[2]["content"])) for m in msgs]


def backup_legacy():
    if not LEGACY.exists():
        digest = hashlib.md5(TEST.read_bytes()).hexdigest()
        if not digest.startswith(LEGACY_MD5):
            sys.exit("BERHENTI: test.jsonl bukan test lama yang dikenal; tidak ada yang ditimpa.")
        shutil.copyfile(TEST, LEGACY)
    if not hashlib.md5(LEGACY.read_bytes()).hexdigest().startswith(LEGACY_MD5):
        sys.exit("BERHENTI: isi test_legacy_40.jsonl berubah.")


def load_seen():
    train = chatml(DATA / "train.jsonl")
    others = []
    for name in ("train_v1", "train_v2", "train_v3", "sample_dummy_10"):
        others += chatml(DATA / f"{name}.jsonl")
    with (ROOT / "data/raw/calendar_events_raw.jsonl").open(encoding="utf-8") as f:
        others += [(r["input"], r["output"]) for r in map(json.loads, f)]
    others += chatml(LEGACY) + [(t, {}) for t in EXTRA_SEEN]
    return train, train + others


def check_gold(c):
    """Label harus taat skema dan konvensi extractive."""
    text, out = c["input"], c["output"]
    validate_output_schema(out, text[:40])
    for key in ("lokasi", "pic", "catatan"):
        assert out[key] is None or out[key] in text, (key, text)
    if out["is_event"]:
        name = out["nama_acara"]
        assert name[0].isupper() and name.lower() in text.lower(), ("nama", text)
        if out["tanggal"] and out["tanggal"][:2] == "20":
            assert out["tanggal"][:4] in text, ("tahun", text)


def judge(c, exact, skel, corpus):
    ratio, match = nearest(c["input"], corpus)
    if normalize(c["input"]) in exact:
        return "exact", ratio, match
    key = skeleton(c["input"], c["output"])
    if key in skel:  # tampilkan pesan dengan kerangka yang sama, bukan yang termirip
        return "skeleton", ratio, skel[key]
    if ratio >= SIM_THRESHOLD:
        return "similar", ratio, match
    return "lolos", ratio, match


def self_test(train, exact, skel, corpus):
    """Kontrol positif: filter HARUS menangkap salinan dan variasi ringan dari train."""
    text, out = next((t, o) for t, o in train if t.startswith("mentoring 9 Januari 2027"))
    cases = {
        "salinan huruf besar": (text.upper(), out, "exact"),
        "angka/tanggal diganti": ("mentoring 3 Mei 2027 jam 09.00-10.00 di TULT 0105, CP Kevin", out, "skeleton"),
        "slot diganti": ("yoga 9 Januari 2027 jam 13.00-15.00 di GKU 1, CP Sinta",
                         {**out, "nama_acara": "Yoga", "lokasi": "GKU 1", "pic": "Sinta"}, "skeleton"),
        "disisipi satu kata": (text.replace(", CP", " ya, CP"), out, "similar"),
    }
    lines = []
    for label, (t, o, want) in cases.items():
        got = judge({"input": t, "output": o}, exact, skel, corpus)[0]
        assert got == want, (label, got, want)
        lines.append(f"  {label}: tertangkap ({got})")
    return lines


def main():
    if (HERE / "test_hashes.txt").exists():
        sys.exit("BERHENTI: test set sudah dibekukan.")
    backup_legacy()
    train, seen = load_seen()
    exact = {normalize(t) for t, _ in seen}
    skel = {skeleton(t, o): normalize(t) for t, o in seen}
    corpus = sorted(exact)
    controls = self_test(train, exact, skel, corpus)

    pool = [dict(c, asal="utama") for c in UTAMA] + [dict(c, asal="cadangan") for c in CADANGAN]
    new_exact, new_skel = set(), set()
    for c in pool:
        check_gold(c)
        c["verdict"], c["sim"], c["match"] = judge(c, exact, skel, corpus)
        if c["verdict"] == "lolos" and c["asal"] == "utama":
            if normalize(c["input"]) in new_exact or skeleton(c["input"], c["output"]) in new_skel \
                    or (new_exact and nearest(c["input"], new_exact)[0] >= SIM_THRESHOLD):
                c["verdict"] = "duplikat_internal"
        if c["verdict"] == "lolos" and c["asal"] == "utama":
            new_exact.add(normalize(c["input"]))
            new_skel.add(skeleton(c["input"], c["output"]))

    chosen = [c for c in pool if c["asal"] == "utama" and c["verdict"] == "lolos"]
    rejected = [c for c in pool if c["asal"] == "utama" and c["verdict"] != "lolos"]
    for gone in rejected:  # ganti dengan cadangan berlabel sama, utamakan kategori sama
        reserve = [c for c in pool if c["asal"] == "cadangan" and c["verdict"] == "lolos" and c not in chosen
                   and c["output"]["is_event"] == gone["output"]["is_event"]
                   and skeleton(c["input"], c["output"]) not in new_skel]
        reserve.sort(key=lambda c: c["kategori"] != gone["kategori"])
        assert reserve, "cadangan habis, tambahkan kandidat"
        chosen.append(reserve[0])
        new_skel.add(skeleton(reserve[0]["input"], reserve[0]["output"]))
    chosen.sort(key=pool.index)

    events = [c for c in chosen if c["output"]["is_event"]]
    train_skel = {skeleton(t, o) for t, o in train}
    vocab = {w for t, _ in train for w in normalize(t).split()}
    coverage = {
        "event dengan skeleton tidak ada di train (min 15)": sum(skeleton(c["input"], c["output"]) not in train_skel for c in events),
        "event panjang >=100 karakter (min 10)": sum(len(c["input"]) >= 100 for c in events),
        "event typo dengan token di luar kosakata train (min 5)": sum(
            "typo" in c["tags"] and bool(set(normalize(c["input"]).split()) - vocab) for c in events),
        "event lokasi=null dan pic=null (min 3)": sum(
            c["output"]["lokasi"] is None and c["output"]["pic"] is None for c in events),
    }
    assert Counter(c["output"]["is_event"] for c in chosen) == Counter(QUOTA)
    assert all(v >= m for v, m in zip(coverage.values(), (15, 10, 5, 3))), coverage
    for pair in ("pair1", "pair2"):
        labels = {c["output"]["is_event"]: c["output"] for c in chosen if pair in c["tags"]}
        assert set(labels) == {True, False} and labels[True]["waktu_mulai"] is None, pair

    with TEST.open("w", encoding="utf-8") as f:
        for c in chosen:
            answer = json.dumps(c["output"], ensure_ascii=False, separators=(",", ":"))
            messages = [{"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": c["input"]},
                        {"role": "assistant", "content": answer}]
            f.write(json.dumps({"messages": messages}, ensure_ascii=False) + "\n")

    skels = Counter(skeleton(c["input"], c["output"]) for c in chosen)
    verdicts = Counter(c["verdict"] for c in pool)
    sims = [c["sim"] for c in chosen]
    legacy = chatml(LEGACY)
    report = [
        "LAPORAN PEMBANGUNAN TEST SET", "",
        f"Baris: {len(chosen)} | event: {len(events)} | non-event: {len(chosen) - len(events)}",
        f"Skeleton unik: {len(skels)} | baris dengan skeleton duplikat: {sum(n for n in skels.values() if n > 1)}",
        f"Skeleton tidak pernah muncul di train.jsonl: {sum(s not in train_skel for s in skels)}/{len(skels)}"
        " (terjamin oleh layer 2, jadi bukan ukuran independen)",
        f"Kemiripan ke pesan terdekat (0-1): median {st.median(sims):.2f}, maks {max(sims):.2f}",
        f"Pembanding, test lama: skeleton ada di train.jsonl {sum(skeleton(t, o) in train_skel for t, o in legacy)}/{len(legacy)};"
        f" median kemiripan ke train.jsonl "
        f"{st.median(nearest(t, [normalize(a) for a, _ in train])[0] for t, _ in legacy):.2f}", "",
        "Cakupan:", *[f"  {k}: {v}" for k, v in coverage.items()],
        "Kategori event: " + ", ".join(f"{k} {v}" for k, v in Counter(c["kategori"] for c in events).items()), "",
        f"Kandidat diperiksa: {len(pool)}",
        f"  ditolak exact: {verdicts['exact']} | skeleton: {verdicts['skeleton']} | too similar: {verdicts['similar']}"
        f" | duplikat internal: {verdicts['duplikat_internal']}",
        f"  lolos tetapi cadangan tidak terpakai: {sum(c['verdict'] == 'lolos' and c not in chosen for c in pool)}", "",
        "Kontrol positif (bukan bagian dari hitungan kandidat):", *controls, "",
        "Rincian per kandidat (status | asal | kemiripan | pesan || pesan terdekat atau kembaran skeleton):",
    ]
    for c in pool:
        status = "DIPAKAI" if c in chosen else "TIDAK_TERPAKAI" if c["verdict"] == "lolos" else "DITOLAK_" + c["verdict"]
        report.append(f"{status} | {c['asal']} | {c['sim']:.2f} | {c['input']} || {c['match']}")
    LOG.write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report[:report.index(next(l for l in report if l.startswith('Rincian')))]))
    for c in pool:
        if c["verdict"] != "lolos":
            print("DITOLAK", c["verdict"], "|", c["input"], "||", c["match"])


if __name__ == "__main__":
    main()
