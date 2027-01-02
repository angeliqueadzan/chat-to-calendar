# Ringkasan EDA Dataset

Dihasilkan oleh `evaluation/eda.py`. Jangan disunting manual.

## 1. Perbandingan kedua rezim

| Metrik | Kanonik | Extractive |
| --- | --- | --- |
| Total baris | 360 | 1000 |
| Event | 330 (91.7%) | 686 (68.6%) |
| Non-event | 30 (8.3%) | 314 (31.4%) |
| Panjang input min / median / maks | 21 / 100 / 297 | 18 / 52 / 297 |
| Panjang input rata-rata | 112.8 | 66.9 |
| nama_acara unik | 40 | 184 |
| nama_acara literal di pesan | 64/330 (19.4%) | 686/686 (100.0%) |
| Kerangka kalimat unik (event) | tidak dihitung* | 286/686 |

\* Pada data kanonik, alias di pesan berbeda dari label sehingga tidak bisa disamarkan.

## 2. Kategori dan gaya chat (hanya kanonik)

Dataset extractive tidak memiliki metadata, sehingga distribusi ini tidak dapat dihitung.

| kategori | Jumlah | Proporsi |
| --- | --- | --- |
| organisasi_kampus | 55 | 15.3% |
| kerja_kantor | 55 | 15.3% |
| kuliah_akademik | 55 | 15.3% |
| komunitas_seminar | 55 | 15.3% |
| nongkrong_sosial | 55 | 15.3% |
| keluarga_rt | 55 | 15.3% |
| non_event | 30 | 8.3% |

| gaya_chat | Jumlah | Proporsi |
| --- | --- | --- |
| santai_grup | 82 | 22.8% |
| singkat_typo | 70 | 19.4% |
| broadcast_resmi | 57 | 15.8% |
| waktu_lisan | 52 | 14.4% |
| parsial_minimal | 36 | 10.0% |
| pengumuman_dosen | 33 | 9.2% |
| bukan_event | 30 | 8.3% |

## 3. Field terisi

Format: terisi pada baris event (terisi pada semua baris). Sisanya null.

| Field | Kanonik | Extractive |
| --- | --- | --- |
| nama_acara | 100.0% (91.7%) | 100.0% (68.6%) |
| tanggal | 90.3% (82.8%) | 96.2% (66.0%) |
| waktu_mulai | 86.7% (79.4%) | 82.9% (56.9%) |
| waktu_selesai | 42.4% (38.9%) | 34.0% (23.3%) |
| lokasi | 78.2% (71.7%) | 86.2% (59.1%) |
| pic | 56.1% (51.4%) | 31.2% (21.4%) |
| catatan | 34.5% (31.7%) | 20.4% (14.0%) |

## 4. Label tanggal pada baris event

| Bentuk | Kanonik | Extractive |
| --- | --- | --- |
| absolut (YYYY-MM-DD) | 135 (40.9%) | 265 (38.6%) |
| tanggal tanpa tahun | 67 (20.3%) | 106 (15.5%) |
| relatif | 96 (29.1%) | 289 (42.1%) |
| null | 32 (9.7%) | 26 (3.8%) |

## 5. Cek kualitas (jumlah pelanggaran)

| Pemeriksaan | Kanonik | Extractive |
| --- | --- | --- |
| Input duplikat (case/spasi diabaikan) | 0 | 0 |
| Baris tanpa tepat 8 key | 0 | 0 |
| is_event bukan boolean | 0 | 0 |
| Waktu tidak sesuai HH:MM | 0 | 0 |
| is_event=false dengan field non-null | 0 | 0 |
| is_event=true tanpa nama_acara | 0 | 0 |
| waktu_selesai tanpa waktu_mulai | 0 | 0 |
| Tanggal ISO tidak valid | 0 | 0 |
| Label ISO tetapi tahun tidak ada di pesan | 0 | 0 |
| Variasi system prompt di luar 1 | - | 0 |

## 6. Interpretasi

- Semua pemeriksaan otomatis lolos pada kedua rezim. Ini membuktikan konsistensi format, bukan kebenaran isi label.
- Porsi non-event berbeda jauh: kanonik 8.3%, extractive 31.4%. Contoh negatif yang lebih banyak memberi model lebih banyak bahan untuk menolak non-event.
- Pada kanonik, `nama_acara` literal hanya 19.4%; model harus memetakan alias ke nama baku. Pada extractive 100.0%, sehingga tugasnya menyalin frasa dari pesan.
- Field yang paling jarang terisi pada event extractive: `catatan` (20.4%), `pic` (31.2%), `waktu_selesai` (34.0%). Akurasi per field untuk kolom ini mudah terangkat oleh tebakan null.
- Pemeriksaan split: 41 dari 100 baris validasi v4 (41.0%) memiliki kerangka kalimat yang juga ada di porsi latih. Skor validasi karena itu tidak boleh dianggap sebagai bukti generalisasi. Angka ini pendekatan kasar (lihat bagian 7).

## 7. Skeleton Analysis (extractive)

Kerangka = pesan lowercase dengan slot label, kata tanggal/waktu, digit, dan tanda baca disamarkan (definisi di `evaluation/skeleton.py`).

- Skeleton unik: 600 dari seluruh baris; 286 dari 686 baris event.
- Estimasi leakage split 90:10: 41/100 baris validasi (41.0%) memiliki skeleton yang juga ada di porsi latih.

| Frekuensi skeleton (event) | Jumlah skeleton | Baris event tercakup |
| --- | --- | --- |
| 1 baris | 236 | 236 |
| 2-3 baris | 24 | 48 |
| 4-9 baris | 12 | 79 |
| 10 baris atau lebih | 14 | 323 |

Lima skeleton event tersering:

| Skeleton | Baris |
| --- | --- |
| `<nama_acara> <tgl> <wkt> s d di <lokasi> <catatan>` | 50 |
| `<nama_acara> <tgl> <wkt> di <lokasi> cp <pic>` | 33 |
| `reminder <nama_acara> <tgl> sampai di <lokasi> hub <pic>` | 33 |
| `<nama_acara> <tgl> <wkt> di <lokasi> ya` | 29 |
| `guys <nama_acara> <tgl> <wkt> di <lokasi>` | 28 |

## 8. Implikasi untuk Evaluasi

Exact match model v4 pada data validasi (output tersimpan):

| Kelompok validasi | Exact match |
| --- | --- |
| skeleton ada di porsi latih | 40/41 (97.6%) |
| skeleton tidak ada di porsi latih | 54/59 (91.5%) |

- Skor validasi juga dipakai untuk memilih checkpoint dan berasal dari distribusi yang sama dengan data latih. Skor itu berisiko terlalu optimistis untuk pesan chat nyata.
- Skeleton hanya menangkap kemiripan bentuk yang hampir sama. Kemiripan gaya dan kosakata tidak terukur, sehingga skeleton baru belum berarti pesan yang benar-benar berbeda.
- Test set baru diperlukan karena test lama dipakai berulang pada iterasi v1-v4.
- Test lama: 0/40 skeleton muncul di data latih extractive.

## 9. Keterbatasan

- Data extractive tidak menyertakan metadata kategori dan gaya chat.
- Generator dataset extractive 1000 baris tidak ada di repositori.
- Klasifikasi tanggal relatif dan kerangka kalimat memakai aturan regex.

## 10. Grafik

![01_event_vs_nonevent](figures/01_event_vs_nonevent.png)
![02_kategori_gaya_chat](figures/02_kategori_gaya_chat.png)
![03_panjang_input](figures/03_panjang_input.png)
![04_field_terisi](figures/04_field_terisi.png)
![05_sebaran_tanggal](figures/05_sebaran_tanggal.png)
