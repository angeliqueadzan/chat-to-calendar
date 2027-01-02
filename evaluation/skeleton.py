"""Definisi kemiripan yang dipakai bersama oleh eda.py dan build_test_set.py."""
import re
from difflib import SequenceMatcher

SIM_THRESHOLD = 0.80
SLOTS = ("catatan", "lokasi", "pic", "nama_acara")  # urutan penyamaran
DATE_WORDS = (r"senin|selasa|rabu|kamis|jumat|sabtu|minggu|besok|bsk|lusa|hari ini|hr ini|"
              r"januari|februari|maret|april|mei|juni|juli|agustus|september|oktober|november|desember|"
              r"jan|feb|mar|apr|jun|jul|agu|sep|okt|nov|des")
TIME_WORDS = r"jam|pukul|setengah|pagi|siang|sore|malam|malem|mlm|wib"


def normalize(text):
    """lowercase, tanda baca dibuang, whitespace dirapikan (dipakai layer 1 dan 3)."""
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def skeleton(text, output=None):
    """Kerangka kalimat.

    1. lowercase
    2. nilai slot dari label (catatan, lokasi, pic, nama_acara) diganti <nama_slot>
    3. kata tanggal diganti <tgl>, kata penanda waktu diganti <wkt>
    4. digit dihapus, tanda baca dibuang, whitespace dirapikan
    5. placeholder sama yang berurutan digabung
    """
    s = " ".join(text.lower().split())
    for key in SLOTS:
        value = (output or {}).get(key)
        if value:
            value = " ".join(str(value).lower().split())
            s = re.sub(rf"(?<!\w){re.escape(value)}(?!\w)", f" <{key}> ", s)
    s = re.sub(rf"\b({DATE_WORDS})\b", " <tgl> ", s)
    s = re.sub(rf"\b({TIME_WORDS})\b", " <wkt> ", s)
    s = re.sub(r"\d+", " ", s)
    tokens = re.findall(r"<[a-z_]+>|[a-z]+", s)
    return " ".join(t for i, t in enumerate(tokens) if not (t.startswith("<") and i and tokens[i - 1] == t))


def nearest(text, corpus_norm):
    """(rasio tertinggi, pesan ter-mirip) terhadap daftar pesan yang sudah dinormalisasi."""
    a = normalize(text)
    best, match = 0.0, ""
    sm = SequenceMatcher(None, autojunk=False)
    sm.set_seq2(a)
    for b in corpus_norm:
        sm.set_seq1(b)
        if sm.real_quick_ratio() > best and sm.quick_ratio() > best:
            r = sm.ratio()
            if r > best:
                best, match = r, b
    return best, match
