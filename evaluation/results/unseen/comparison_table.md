# Perbandingan Before vs After: test `unseen`

- before: model `jadwal-base`, backend `ollama`, 2027-01-02T22:10:06+07:00

## Metrik utama

| Metrik | Before strict | Before relaxed |
| --- | --- | --- |
| json_valid | 10.0% | 100.0% |
| field_accuracy | 9.2% | 62.5% |
| exact_match | 8.0% | 8.0% |
| is_event_accuracy | 8.0% | 78.0% |
| non_event_accuracy | 26.7% | 86.7% |
| nama_acara_accuracy | 0.0% | 8.6% |

## Jumlah salah per kolom (is_event=true)

| Kolom | Before strict | Before relaxed |
| --- | --- | --- |
| is_event | 35 | 9 |
| nama_acara | 35 | 32 |
| tanggal | 35 | 25 |
| waktu_mulai | 35 | 12 |
| waktu_selesai | 35 | 11 |
| lokasi | 35 | 15 |
| pic | 35 | 12 |
| catatan | 35 | 16 |

## Jumlah salah per kolom (is_event=false)

| Kolom | Before strict | Before relaxed |
| --- | --- | --- |
| is_event | 11 | 2 |
| nama_acara | 11 | 2 |
| tanggal | 10 | 1 |
| waktu_mulai | 10 | 3 |
| waktu_selesai | 10 | 1 |
| lokasi | 10 | 1 |
| pic | 10 | 0 |
| catatan | 11 | 8 |

## Exact match per panjang

| panjang | n | Before strict | Before relaxed |
| --- | --- | --- | --- |
| long>=100 | 19 | 0.0% | 0.0% |
| medium 50-99 | 26 | 11.5% | 11.5% |
| short<50 | 5 | 20.0% | 20.0% |

## Exact match per kasus

| kasus | n | Before strict | Before relaxed |
| --- | --- | --- | --- |
| ambig_ajakan | 2 | 0.0% | 0.0% |
| ambig_pertanyaan | 2 | 50.0% | 50.0% |
| broadcast | 10 | 0.0% | 0.0% |
| lain | 14 | 0.0% | 0.0% |
| obrolan_lampau | 4 | 0.0% | 0.0% |
| parsial | 6 | 0.0% | 0.0% |
| pembatalan | 3 | 0.0% | 0.0% |
| pertanyaan_umum | 4 | 75.0% | 75.0% |
| typo | 5 | 0.0% | 0.0% |

## Exact match per ekstrapolasi

| ekstrapolasi | n | Before strict | Before relaxed |
| --- | --- | --- | --- |
| tidak | 42 | 9.5% | 9.5% |
| ya | 8 | 0.0% | 0.0% |

## Exact match per skeleton

| skeleton | n | Before strict | Before relaxed |
| --- | --- | --- | --- |
| known_in_train | 0 | - | - |
| new | 50 | 8.0% | 8.0% |

## Exact match per kategori

| kategori | n | Before strict | Before relaxed |
| --- | --- | --- | --- |
| akademik | 6 | 0.0% | 0.0% |
| kantor | 6 | 0.0% | 0.0% |
| keluarga | 5 | 0.0% | 0.0% |
| komunitas | 6 | 0.0% | 0.0% |
| non_event | 15 | 26.7% | 26.7% |
| organisasi | 6 | 0.0% | 0.0% |
| sosial | 6 | 0.0% | 0.0% |
