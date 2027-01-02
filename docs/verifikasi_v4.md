# Verifikasi hasil notebook v4 terhadap test_legacy_40

- SHA-256 test_legacy_40 (beku): `7c04243cd945f357b659834761f137a5d6fdb33e0997658f5500c435552af0b4`
- SHA-256 notebooks/hasil_training_v4/test.jsonl: `7c04243cd945f357b659834761f137a5d6fdb33e0997658f5500c435552af0b4`

## before

- Jumlah sampel: 40; input, label, dan urutan sama dengan test beku: **True**
- Skor tersimpan sama dengan hitung ulang (relaxed): **True** 
- salah_per_kolom tersimpan sama dengan hitung ulang: **True**

| Metrik | Tersimpan (notebook) | Hitung ulang relaxed | Hitung ulang strict |
| --- | --- | --- | --- |
| json_valid | 92.5% | 92.5% | 0.0% |
| field_accuracy | 49.7% | 49.7% | 0.0% |
| exact_match | 2.5% | 2.5% | 0.0% |
| is_event_accuracy | 60.0% | 60.0% | 0.0% |
| non_event_accuracy | 20.0% | 20.0% | 0.0% |
| nama_acara_accuracy | 15.0% | 15.0% | 0.0% |

| Kolom | Salah |
| --- | --- |
| is_event | 16 |
| nama_acara | 33 |
| tanggal | 10 |
| waktu_mulai | 13 |
| waktu_selesai | 19 |
| lokasi | 24 |
| pic | 16 |
| catatan | 30 |

## after

- Jumlah sampel: 40; input, label, dan urutan sama dengan test beku: **True**
- Skor tersimpan sama dengan hitung ulang (relaxed): **True** 
- salah_per_kolom tersimpan sama dengan hitung ulang: **True**

| Metrik | Tersimpan (notebook) | Hitung ulang relaxed | Hitung ulang strict |
| --- | --- | --- | --- |
| json_valid | 100.0% | 100.0% | 100.0% |
| field_accuracy | 97.5% | 97.5% | 97.5% |
| exact_match | 82.5% | 82.5% | 82.5% |
| is_event_accuracy | 100.0% | 100.0% | 100.0% |
| non_event_accuracy | 100.0% | 100.0% | 100.0% |
| nama_acara_accuracy | 80.0% | 80.0% | 80.0% |

| Kolom | Salah |
| --- | --- |
| is_event | 0 |
| nama_acara | 4 |
| tanggal | 1 |
| waktu_mulai | 1 |
| waktu_selesai | 0 |
| lokasi | 2 |
| pic | 0 |
| catatan | 0 |

### Semua mismatch (after)

| No | Pesan | Kolom | Gold | Output | Gold literal? | Output literal? |
| --- | --- | --- | --- | --- | --- | --- |
| 23 | JANJIAN MAEN TEMEN SMA YAHH TGL 13 Januari 2027 DI PASKAL JAM 2 SIANG | nama_acara | "Main teman SMA" | "Mamen temen SMA" | tidak | tidak |
| 23 | JANJIAN MAEN TEMEN SMA YAHH TGL 13 Januari 2027 DI PASKAL JAM 2 SIANG | lokasi | "Paskal" | "PASKAL" | beda kapital | ya |
| 25 | bimbingan sama Pak Budi jam 13.00 di ruang dosen | nama_acara | "Bimbingan" | "Bimbingan sama Pak Budi" | beda kapital | beda kapital |
| 27 | bukber kelas 20 Februari 2027 jam 5 sore di Kopi Toko Djawa | waktu_mulai | "17:00" | "16:30" | - | - |
| 31 | meeting sama client jam 11.00 via Google Meet, PIC Teh Rani | nama_acara | "Meeting client" | "Meeting sama client" | tidak | beda kapital |
| 35 | oprec panitia ditutup 30 Januari 2027 | nama_acara | "Penutupan oprec panitia" | "Oprec panitia ditutup" | tidak | beda kapital |
| 37 | kelas pengganti jam 15.30 di ruang KU3.04.05 | lokasi | "KU3.04.05" | "ruang KU3.04.05" | ya | ya |
| 39 | evaluasi bulanan jam 8 malam di Discord | tanggal | null | "Hari ini" | - | - |
