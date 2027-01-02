# Verifikasi skor validasi v4 (100 soal)

Dihasilkan oleh `python evaluation/verify_val.py` dari output mentah notebook.

## before

- Sumber: `notebooks/hasil_training_v4/eval_before.json` (SHA-256 `63184c2d363ebc93d5799693b569175e5a89375cf9636b481b79ada8fbe2bec1`)
- Jumlah sampel: 100; mengandung code fence: 99
- Ditolak strict: 100; alasan: {'code fence': 99, 'bukan objek JSON': 1}

| Metrik | Tersimpan (notebook) | Relaxed | Strict |
| --- | --- | --- | --- |
| json_valid | 99.0% | 99.0% | 0.0% |
| field_accuracy | 45.8% | 45.8% | 0.0% |
| exact_match | 2.0% | 2.0% | 0.0% |
| is_event_accuracy | 69.0% | 69.0% | 0.0% |
| non_event_accuracy | 0.0% | 0.0% | 0.0% |
| nama_acara_accuracy | 17.4% | 17.4% | 0.0% |

## after

- Sumber: `notebooks/hasil_training_v4/eval_after.json` (SHA-256 `0952264208a4c520ed03bef30e5126729e19796a16ab2d63a3abe45afab3b29b`)
- Jumlah sampel: 100; mengandung code fence: 0
- Ditolak strict: 1; alasan: {'key tidak tepat 8': 1}

| Metrik | Tersimpan (notebook) | Relaxed | Strict |
| --- | --- | --- | --- |
| json_valid | 100.0% | 100.0% | 99.0% |
| field_accuracy | 99.0% | 99.0% | 98.1% |
| exact_match | 94.0% | 94.0% | 94.0% |
| is_event_accuracy | 99.0% | 99.0% | 98.0% |
| non_event_accuracy | 96.8% | 96.8% | 96.8% |
| nama_acara_accuracy | 98.6% | 98.6% | 97.1% |

Baris 27 ditolak strict (key tidak tepat 8); benar pada relaxed: 7/8 field.

- input: `temen2 ada rapat panitia ospek 16.30 wib - 18.00 wib tempat TULT 0612 pic Bu Ratna`
- output mentah: `{"is_event":true,"nama_acara":"Rapat panitia ospek","tanggal":null,"waktu_mulai":"16:30","waktu_selesai":"18:00","lokasi":"TULT 0612","pic":"Bu Ratna"}`
