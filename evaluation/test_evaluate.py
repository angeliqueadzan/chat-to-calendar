"""Uji evaluator: output yang melanggar HARUS ditolak. Jalankan: python evaluation/test_evaluate.py"""
import json

from evaluate import KEYS, grade, parse

EVENT = dict(zip(KEYS, [True, "Rapat", "Besok", "09:00", None, None, None, None]))
NON = dict(zip(KEYS, [False] + [None] * 7))


def dump(obj):
    return json.dumps(obj)


REJECT = {
    "code fence": f"```json\n{dump(EVENT)}\n```",
    "teks pembuka": "Berikut hasilnya: " + dump(EVENT),
    "key kurang": dump({k: v for k, v in EVENT.items() if k != "pic"}),
    "key lebih": dump({**EVENT, "extra": None}),
    "non-event terisi": dump({**NON, "lokasi": "GKU"}),
    "waktu 9:00": dump({**EVENT, "waktu_mulai": "9:00"}),
    "waktu 24:00": dump({**EVENT, "waktu_selesai": "24:00"}),
    "is_event string": dump({**EVENT, "is_event": "true"}),
}

for label, raw in REJECT.items():
    assert parse(raw, "strict")[0] is None, label
assert grade(EVENT, dump(EVENT), "strict")["exact"]
assert grade(EVENT, f"```json\n{dump(EVENT)}\n```", "relaxed")["exact"]
assert not grade(EVENT, dump({**EVENT, "is_event": 1}), "relaxed")["benar"]["is_event"]
print(f"OK: {len(REJECT)} jenis pelanggaran ditolak strict")
