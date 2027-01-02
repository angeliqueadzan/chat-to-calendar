# Perbandingan Before vs After: test `legacy`

- before: model `notebooks/hasil_training_v4/eval_before_test.json`, backend `replay`, 2027-01-02T08:35:05+00:00
- after: model `notebooks/hasil_training_v4/eval_after_test.json`, backend `replay`, 2027-01-02T08:35:05+00:00

## Metrik utama

| Metrik | Before strict | Before relaxed | After strict | After relaxed |
| --- | --- | --- | --- | --- |
| json_valid | 0.0% | 92.5% | 100.0% | 100.0% |
| field_accuracy | 0.0% | 49.7% | 97.5% | 97.5% |
| exact_match | 0.0% | 2.5% | 82.5% | 82.5% |
| is_event_accuracy | 0.0% | 60.0% | 100.0% | 100.0% |
| non_event_accuracy | 0.0% | 20.0% | 100.0% | 100.0% |
| nama_acara_accuracy | 0.0% | 15.0% | 80.0% | 80.0% |

## Jumlah salah per kolom (is_event=true)

| Kolom | Before strict | Before relaxed | After strict | After relaxed |
| --- | --- | --- | --- | --- |
| is_event | 20 | 0 | 0 | 0 |
| nama_acara | 20 | 17 | 4 | 4 |
| tanggal | 20 | 0 | 1 | 1 |
| waktu_mulai | 20 | 1 | 1 | 1 |
| waktu_selesai | 20 | 7 | 0 | 0 |
| lokasi | 20 | 12 | 2 | 2 |
| pic | 20 | 4 | 0 | 0 |
| catatan | 20 | 12 | 0 | 0 |

## Jumlah salah per kolom (is_event=false)

| Kolom | Before strict | Before relaxed | After strict | After relaxed |
| --- | --- | --- | --- | --- |
| is_event | 20 | 16 | 0 | 0 |
| nama_acara | 20 | 16 | 0 | 0 |
| tanggal | 20 | 10 | 0 | 0 |
| waktu_mulai | 20 | 12 | 0 | 0 |
| waktu_selesai | 20 | 12 | 0 | 0 |
| lokasi | 20 | 12 | 0 | 0 |
| pic | 20 | 12 | 0 | 0 |
| catatan | 20 | 18 | 0 | 0 |

## Exact match per panjang

| panjang | n | Before strict | Before relaxed | After strict | After relaxed |
| --- | --- | --- | --- | --- | --- |
| medium 50-99 | 12 | 0.0% | 8.3% | 75.0% | 75.0% |
| short<50 | 28 | 0.0% | 0.0% | 85.7% | 85.7% |

Breakdown kategori, kasus, dan skeleton tidak dibuat: test lama tidak memiliki metadata.
