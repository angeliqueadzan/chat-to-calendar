"""Membuat evaluation/test_set_review.md dari test.jsonl untuk disetujui manusia."""
import json

from build_test_set import HERE, TEST, chatml, load_seen
from skeleton import nearest, normalize
from test_meta import META, PERHATIAN, lookup

PAIR = {"boleh dong kita foto": "HARDNEG-AMBIG-1A (ajakan)", "foto kepengurusan jadinya": "HARDNEG-AMBIG-1B (pertanyaan murni)",
        "gas sepedaan": "HARDNEG-AMBIG-2A (ajakan)", "sepedaan yang diomongin": "HARDNEG-AMBIG-2B (pertanyaan murni)"}
NAMES = {"ambig_ajakan": "ajakan-ambigu", "ambig_pertanyaan": "pertanyaan-murni", "pembatalan": "pembatalan",
         "obrolan_lampau": "obrolan-lampau", "pertanyaan_umum": "lainnya (pertanyaan umum)", "lain": "lainnya"}


def cell(text):
    return text.replace("|", "\\|").replace("\n", "<br>")


def main():
    rows = chatml(TEST)
    corpus = sorted({normalize(t) for t, _ in load_seen()[1]})
    md = ["# Review Test Set (sebelum freeze)\n",
          "Isi kolom Keputusan dengan `OK` atau `TOLAK: alasan`. Semua soal lolos filter exact, skeleton, dan "
          "kemiripan < 0,80; kolom Mirip adalah kemiripan ke pesan lama terdekat (0-1).\n",
          "## Label yang perlu perhatian\n"]
    table = ["\n## Semua soal\n",
             "| No | Kategori | Sub-jenis | Pesan | Label JSON | Alasan | Mirip | Keputusan |",
             "|---|---|---|---|---|---|---|---|"]
    for i, (text, out) in enumerate(rows, 1):
        case, why = lookup(META, text)
        pair = lookup(PAIR, text)
        note = lookup(PERHATIAN, text)
        if note:
            md.append(f"- **No {i}:** {note}")
        label = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
        sub = NAMES.get(case, case) + (f"<br>**{pair}**" if pair else "")
        table.append(f"| {i} | {'event' if out['is_event'] else 'non-event'} | {sub} | {cell(text)} | "
                     f"`{cell(label)}` | {cell(why)} | {nearest(text, corpus)[0]:.2f} | |")
    (HERE / "test_set_review.md").write_text("\n".join(md + table) + "\n", encoding="utf-8")
    print(len(rows), "baris;", len(md) - 3, "catatan perhatian")


if __name__ == "__main__":
    main()
