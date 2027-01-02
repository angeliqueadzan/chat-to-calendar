# Calendar Event Parser: Fine-Tuning LLM Lokal Qwen 2.5 1.5B untuk Ekstraksi Jadwal dari Chat Grup Berbahasa Indonesia

**Laporan Tutorial, Kelompok 2**

Repositori Git: <https://github.com/angeliqueadzan/chat-to-calendar>

| Anggota | Nama | NIM | Peran |
|---|---|---|---|
| 1 | Angelique Adzan | 103012300109 | Data Engineer |
| 2 | Annisa Azzahratul Ilmi | 103012300434 | ML/Fine-Tuning Engineer |
| 3 | Imelda | 103012330535 | Deployment & UI |
| 4 | Michelina Patricia Simangunsong | 103012300223 | Data Quality, QA & Tech Writer |

---

## 1. Ringkasan Eksekutif

Proyek ini melatih model bahasa kecil, Qwen 2.5 1.5B Instruct, agar mengubah pesan chat grup berbahasa Indonesia menjadi objek JSON jadwal dengan delapan *field*, sekaligus menolak pesan yang bukan acara. Pelatihan memakai QLoRA dan Unsloth pada GPU T4 di Google Colab. Model final (v4) dilatih pada dataset *extractive* berisi 1.000 baris.

Evaluasi memakai dua mode penilaian. **Strict** menolak setiap output yang melanggar kontrak (misalnya dibungkus *code fence*). **Relaxed** membuang *code fence* sebelum *parsing*, seperti evaluator pada notebook pelatihan.

**Hasil utama pada test legacy (40 soal, *replay* output Colab):**

| Metrik | Before strict | Before relaxed | After strict | After relaxed |
|---|---|---|---|---|
| json_valid | 0,0% | 92,5% | 100,0% | 100,0% |
| field_accuracy | 0,0% | 49,7% | 97,5% | 97,5% |
| exact_match | 0,0% | 2,5% | 82,5% | 82,5% |
| is_event_accuracy | 0,0% | 60,0% | 100,0% | 100,0% |
| non_event_accuracy | 0,0% | 20,0% | 100,0% | 100,0% |
| nama_acara_accuracy | 0,0% | 15,0% | 80,0% | 80,0% |

**Status test unseen (50 soal):**

- **Before** sudah dijalankan lewat Ollama. Mode strict: json_valid 10,0% dan exact_match 8,0%. Mode relaxed: json_valid 100,0%, field_accuracy 62,5%, dan exact_match 8,0%.
- **After** berstatus **pending — blocked by GGUF corruption**.

Dengan demikian, laporan ini **belum dapat menyimpulkan kemampuan generalisasi model v4 pada data unseen**.

**Keterbatasan kunci:**

1. Evaluasi After pada test unseen belum ada karena file GGUF korup.
2. Skor validasi cenderung optimistis: 41,0% baris validasi memiliki kerangka kalimat yang juga ada di data latih.
3. Test unseen bersifat *adversarial* dan ditulis dengan pengetahuan tentang kesalahan v4.
4. Generator dataset 1.000 baris tidak tersedia di repositori, sehingga replikasi hanya parsial.

---

## 2. Pendahuluan dan Tujuan

### 2.1 Latar Belakang

Pengumuman kegiatan di grup chat sering ditulis tidak terstruktur: memakai singkatan, salah ketik, waktu lisan ("jam 4 sore", "setengah 8 malam"), dan tanggal relatif ("besok", "Jumat ini"). Agar dapat dimasukkan ke kalender, pesan tersebut perlu diubah menjadi data terstruktur. Tidak semua pesan merupakan acara: pembatalan, pertanyaan, dan cerita lampau harus ditolak.

### 2.2 Rumusan Tugas

Tugas ini merupakan kasus *text-to-JSON* pada domain khusus:

- **Masukan:** satu pesan chat grup berbahasa Indonesia.
- **Keluaran:** satu objek JSON dengan delapan *field*, tanpa teks tambahan.

### 2.3 Tujuan

1. Melatih Qwen 2.5 1.5B Instruct dengan QLoRA agar menghasilkan JSON yang taat skema.
2. Men-*deploy* model secara lokal dengan Ollama dan membandingkannya dengan model dasar melalui antarmuka Gradio.
3. Mengukur perbedaan Before dan After dengan evaluator otomatis yang ketat dan dapat diaudit.

---

## 3. Arsitektur Sistem

```text
 scripts/generate_dataset.py          (generator 1000 baris extractive:
        |  360 baris kanonik             tidak ada di repositori)
        v                                          |
 scripts/format_to_chatml.py                       |
        |  ChatML kanonik                          v
        +------------------------------>  data/processed/train.jsonl
                                          (1000 baris, extractive)
                                                   |
                                                   v
                        notebooks/finetuning_qwen_jadwal.ipynb
                        (QLoRA v4, Unsloth, Colab T4)
                              |                      |
                              v                      v
                         lora_adapter/         GGUF (q4_k_m)
                                                     |
                   qwen2.5:1.5b                      |
                        |                            |
                 Modelfile.base                  Modelfile
                        v                            v
             Ollama: jadwal-base          Ollama: jadwal-ft
                        |                            |
                        +-------------+--------------+
                                      |
                       +--------------+---------------+
                       v                              v
             deployment/app.py              evaluation/evaluate.py
             (Gradio side-by-side)          (strict + relaxed)
```

| Komponen | Fungsi |
|---|---|
| `scripts/generate_dataset.py` | Membuat data mentah kanonik (330 event) beserta non-event |
| `scripts/format_to_chatml.py` | Memvalidasi skema dan mengubah data ke format ChatML |
| `notebooks/finetuning_qwen_jadwal.ipynb` | Pelatihan QLoRA, evaluasi di Colab, ekspor GGUF |
| `deployment/Modelfile.base` | Definisi model Ollama sebelum *fine-tuning* |
| `deployment/Modelfile` | Definisi model Ollama sesudah *fine-tuning* |
| `deployment/app.py` | Antarmuka Gradio pembanding Before dan After |
| `evaluation/evaluate.py` | Benchmark otomatis strict dan relaxed |

---

## 4. Data Engineering

### 4.1 Skema Keluaran

```json
{"is_event": boolean, "nama_acara": string|null, "tanggal": string|null,
 "waktu_mulai": string|null, "waktu_selesai": string|null,
 "lokasi": string|null, "pic": string|null, "catatan": string|null}
```

### 4.2 Aturan Normalisasi

| Aspek | Aturan | Contoh |
|---|---|---|
| Waktu | Format 24 jam `HH:MM` | "jam 4 sore" → `16:00` |
| Tanggal dengan tahun | `YYYY-MM-DD` | "13 Januari 2027" → `2027-01-13` |
| Tanggal tanpa tahun | Teks relatif yang bersih | "Besok", "Jumat ini" |
| Tidak disebutkan | `null` | |
| Bukan acara | `is_event=false`, semua *field* lain `null` | |
| Format output | JSON murni, tanpa *markdown fence* atau teks pembuka | |

*System prompt* baku dipakai identik pada data latih, test set, Modelfile, dan evaluator.

### 4.3 Dua Rezim Dataset

Proyek ini memiliki dua dataset dengan konvensi label berbeda.

| Aspek | Rezim kanonik | Rezim extractive |
|---|---|---|
| File | `data/raw/calendar_events_raw.jsonl`, `data/processed/train_v1.jsonl` | `data/processed/train.jsonl` |
| Jumlah baris | 360 | 1.000 |
| `nama_acara` | Nama baku | Frasa literal dari pesan |
| Contoh | "Kuis Algoritma dan Struktur Data" | "Kuis algoritma" |
| Tugas model | Memetakan alias ke nama baku | Menyalin frasa dari pesan |

**Model v4 dilatih pada rezim extractive.** Karena itu, kedua test set memakai konvensi extractive, dan hasil evaluasi di laporan ini hanya berlaku untuk rezim tersebut.

Konvensi huruf pada data extractive: `lokasi` (591/591), `pic` (214/214), dan `catatan` (140/140) sama persis dengan tulisan di pesan. `nama_acara` diawali huruf kapital, dan singkatan dipertahankan.

### 4.4 Statistik Dataset

| Metrik | Kanonik | Extractive |
|---|---|---|
| Total baris | 360 | 1.000 |
| Event | 330 (91,7%) | 686 (68,6%) |
| Non-event | 30 (8,3%) | 314 (31,4%) |
| Panjang input min / median / maks | 21 / 100 / 297 | 18 / 52 / 297 |
| Panjang input rata-rata | 112,8 | 66,9 |
| `nama_acara` unik | 40 | 184 |
| `nama_acara` literal di pesan | 64/330 (19,4%) | 686/686 (100,0%) |

![Proporsi event dan non-event](../evaluation/figures/01_event_vs_nonevent.png)

Distribusi kategori dan gaya chat hanya tersedia pada data kanonik karena data extractive tidak memiliki metadata. Enam kategori event masing-masing berisi 55 baris (15,3%), ditambah 30 baris non-event (8,3%).

| Gaya chat | Jumlah | Proporsi |
|---|---|---|
| santai_grup | 82 | 22,8% |
| singkat_typo | 70 | 19,4% |
| broadcast_resmi | 57 | 15,8% |
| waktu_lisan | 52 | 14,4% |
| parsial_minimal | 36 | 10,0% |
| pengumuman_dosen | 33 | 9,2% |
| bukan_event | 30 | 8,3% |

![Distribusi kategori dan gaya chat](../evaluation/figures/02_kategori_gaya_chat.png)

![Histogram panjang input](../evaluation/figures/03_panjang_input.png)

**Proporsi *field* terisi pada baris event:**

| Field | Kanonik | Extractive |
|---|---|---|
| nama_acara | 100,0% | 100,0% |
| tanggal | 90,3% | 96,2% |
| waktu_mulai | 86,7% | 82,9% |
| waktu_selesai | 42,4% | 34,0% |
| lokasi | 78,2% | 86,2% |
| pic | 56,1% | 31,2% |
| catatan | 34,5% | 20,4% |

![Field terisi](../evaluation/figures/04_field_terisi.png)

*Field* yang jarang terisi (`catatan`, `pic`, `waktu_selesai`) membuat akurasi per *field* mudah terangkat oleh tebakan `null`.

**Bentuk label tanggal pada baris event:**

| Bentuk | Kanonik | Extractive |
|---|---|---|
| Absolut (`YYYY-MM-DD`) | 135 (40,9%) | 265 (38,6%) |
| Tanggal tanpa tahun | 67 (20,3%) | 106 (15,5%) |
| Relatif | 96 (29,1%) | 289 (42,1%) |
| `null` | 32 (9,7%) | 26 (3,8%) |

![Sebaran tanggal](../evaluation/figures/05_sebaran_tanggal.png)

### 4.5 Kualitas Data

Pemeriksaan otomatis menemukan **0 pelanggaran** pada kedua rezim untuk: duplikasi input, kelengkapan 8 *key*, tipe `is_event`, format `HH:MM`, aturan non-event, event tanpa nama, `waktu_selesai` tanpa `waktu_mulai`, validitas tanggal ISO, dan kesesuaian tahun. Pada data extractive, *system prompt* juga seragam. Hasil ini membuktikan konsistensi format, bukan kebenaran isi setiap label.

### 4.6 Analisis Skeleton

*Skeleton* adalah kerangka kalimat: pesan diubah ke huruf kecil, nilai *slot* label, kata tanggal, dan penanda waktu disamarkan, lalu digit dan tanda baca dibuang (`evaluation/skeleton.py`).

- Data extractive memiliki 600 skeleton unik dari seluruh baris.
- Pada 686 baris event hanya ada 286 skeleton unik.
- 14 skeleton yang masing-masing muncul 10 kali atau lebih mencakup 323 baris event.

| Frekuensi skeleton (event) | Jumlah skeleton | Baris event tercakup |
|---|---|---|
| 1 baris | 236 | 236 |
| 2–3 baris | 24 | 48 |
| 4–9 baris | 12 | 79 |
| ≥10 baris | 14 | 323 |

Skeleton event tersering adalah `<nama_acara> <tgl> <wkt> s d di <lokasi> <catatan>` (50 baris).

**Implikasi *leakage*.** Pada *split* 90:10 versi v4, 41 dari 100 baris validasi (41,0%) memiliki skeleton yang juga ada di porsi latih.

| Kelompok validasi (After) | Exact match |
|---|---|
| Skeleton ada di porsi latih | 40/41 (97,6%) |
| Skeleton tidak ada di porsi latih | 54/59 (91,5%) |

Selisih ini searah dengan dugaan adanya *leakage*, tetapi sampelnya kecil. Skeleton juga hanya menangkap kemiripan bentuk yang hampir sama, bukan kemiripan gaya atau kosakata.

---

## 5. Proses Fine-Tuning

### 5.1 Konfigurasi QLoRA v4

| Parameter | Nilai |
|---|---|
| Model dasar | `unsloth/Qwen2.5-1.5B-Instruct-bnb-4bit` |
| Kuantisasi pelatihan | 4-bit |
| LoRA `r` / `alpha` / dropout | 16 / 16 / 0 |
| Modul target | `q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj` |
| *Learning rate* / *scheduler* | 2e-4 / linear |
| *Warmup* | 10 step |
| *Optimizer* / *weight decay* | `adamw_8bit` / 0,01 |
| Epoch / total step | 5 / 520 |
| *Batch* efektif | 3 × 1 = 3 (baris *packed*) |
| Panjang sekuens maksimum | 1.024 |
| *Seed* | 42 |
| Fungsi *loss* | `train_on_responses_only` |
| Data | 900 latih / 100 validasi, *stratified* per `is_event` |

Kode notebook menetapkan *batch* 4 dengan akumulasi gradien 2. Fitur *packing* Unsloth memadatkan 900 dokumen menjadi 311 baris dan menyesuaikannya menjadi 3 × 1 (sekitar 8,7 dokumen per step, 104 step per epoch).

### 5.2 Hasil Pelatihan

| Epoch | Step | Eval loss |
|---|---|---|
| 1 | 104 | 0,00856 |
| 2 | 208 | 0,00589 |
| 3 | 312 | 0,00619 |
| **4** | **416** | **0,00483 (terbaik)** |
| 5 | 520 | 0,00501 |

- Waktu latih (`train_runtime`): 674,6 detik pada GPU T4.
- Rata-rata *train loss* seluruh pelatihan: sekitar 0,0109.
- Dengan `load_best_model_at_end`, bobot dari step 416 yang dipakai.

![Kurva loss v4](../notebooks/hasil_training_v4/loss_curve.png)

*Train loss* turun tajam pada sekitar 100 step pertama. Pada akhir pelatihan nilainya jauh di bawah *eval loss*, yang dapat menandakan sedikit *overfitting*. Data validasi berasal dari distribusi yang sama dengan data latih dan dipakai untuk memilih *checkpoint*.

---

## 6. Deployment

### 6.1 Model di Ollama

| Model | Sumber | Keterangan |
|---|---|---|
| `jadwal-base` | `qwen2.5:1.5b` (Q4_K_M, 986 MB) melalui `Modelfile.base` | Sebelum *fine-tuning* |
| `jadwal-ft` | File GGUF hasil *fine-tuning* melalui `Modelfile` | Sesudah *fine-tuning* (file untuk benchmark korup, lihat 8.4) |

| Pengaturan | `Modelfile.base` | `Modelfile` |
|---|---|---|
| *Template* | Bawaan `qwen2.5:1.5b` | ChatML eksplisit |
| *Stop token* | Bawaan | `<\|im_start\|>`, `<\|im_end\|>` |
| `temperature` | 0 | 0 |
| `num_ctx` | 2048 | 2048 |
| `num_predict` | 256 | 256 |
| `SYSTEM` | *Prompt* baku | *Prompt* baku |

### 6.2 Antarmuka Gradio

`deployment/app.py` mengirim satu pesan ke `jadwal-base` dan `jadwal-ft`, lalu menampilkan kedua output berdampingan. Output yang bisa di-*parse* dirapikan, sedangkan yang tidak ditampilkan apa adanya.

Tangkapan layar berikut adalah demonstrasi kualitatif, **bukan bagian dari benchmark**. Pada setiap gambar, panel kiri adalah model dasar dan panel kanan model *fine-tuned*. Versi pelatihan ulang dan file GGUF yang dipakai tidak tercatat pada tangkapan layar, sehingga status evaluasi After pada Bagian 8.4 tidak berubah.

#### 6.2.1 Model Fine-Tuned Versi 1

![Versi 1: seminar AI](screenshots/v1_seminar_ai.jpeg)

*Gambar: pada versi 1, "seminar AI" berubah menjadi "Webinar Pengenalan Artificial Intelligence", tidak sesuai isi pesan. Kolom lainnya benar.*

![Versi 1: rapat divisi](screenshots/v1_rapat_divisi.png)

*Gambar: pada versi 1, "rapat divisi" berubah menjadi "Rapat Persiapan Program Kerja Divisi".*

**Dugaan penyebab:** label `nama_acara` pada data latih sering berbeda dari teks pesan. Dugaan ini sejalan dengan data kanonik, tempat hanya 19,4% `nama_acara` yang literal. Data tersebut juga memuat nama berpola serupa, misalnya "Webinar Pengenalan Local LLM". Hubungan sebab-akibatnya belum diuji secara terpisah.

#### 6.2.2 Sesudah Training Ulang

![Training ulang: rapat divisi](screenshots/ulang_rapat_divisi.jpeg)

*Gambar: nama acara "Rapat divisi" sesuai isi pesan. Model dasar membungkus JSON dengan markdown, padahal dilarang.*

![Training ulang: seminar AI](screenshots/ulang_seminar_ai.jpeg)

*Gambar: nama acara "Seminar AI" sesuai pesan, dan `waktu_selesai` bernilai `null` karena tidak disebutkan. Model dasar mengarang jam selesai "11:00".*

![Training ulang: futsal angkatan](screenshots/ulang_futsal.jpeg)

*Gambar: rentang waktu 16:00–18:00 terbaca benar dengan nama "Futsal angkatan". Model dasar menulis "Futsal Angkatan 8"; angka 8 berasal dari tanggal.*

![Training ulang: pesan bukan jadwal](screenshots/ulang_non_event.jpeg)

*Gambar: untuk pesan bukan jadwal, model fine-tuned menjawab `is_event: false`. Model dasar membalas dengan kalimat obrolan, bukan JSON.*

---

## 7. Metodologi Evaluasi

### 7.1 Mode Penilaian

| Mode | Aturan |
|---|---|
| **Strict** | Ditolak jika ada *code fence* atau teks tambahan, *key* tidak tepat 8, tipe salah, `is_event=false` dengan *field* non-null, atau waktu tidak sesuai `HH:MM` |
| **Relaxed** | *Code fence* dibuang, lalu cukup bisa di-*parse* menjadi objek JSON |

Pada mode strict, output yang ditolak dianggap salah pada seluruh *field*. Karena itu, skor strict mencerminkan **kepatuhan terhadap kontrak sekaligus isi**, sedangkan skor relaxed lebih mencerminkan **isi**.

### 7.2 Definisi Metrik

Misalkan *N* jumlah soal, *N_e* jumlah soal event, dan *N_n* jumlah soal non-event.

| Metrik | Rumus |
|---|---|
| json_valid | jumlah output valid menurut mode / *N* |
| field_accuracy | jumlah *field* benar / (8 × *N*) |
| exact_match | jumlah output dengan 8 *field* benar tanpa *key* tambahan / *N* |
| is_event_accuracy | jumlah `is_event` benar / *N* |
| non_event_accuracy | jumlah `is_event` benar pada soal non-event / *N_n* |
| nama_acara_accuracy | jumlah `nama_acara` benar pada soal event / *N_e* |
| salah_per_kolom | jumlah soal yang salah pada tiap *field* |

Perbandingan nilai bersifat persis, termasuk huruf besar dan kecil.

### 7.3 Test Set

| Set | File | Jumlah | Komposisi |
|---|---|---|---|
| Legacy | `test_legacy_40.jsonl` | 40 | 20 event, 20 non-event |
| Unseen | `test.jsonl` | 50 | 35 event, 15 non-event |

Keduanya dibekukan pada **2027-01-02T08:41:29+00:00** oleh Michelina Patricia Simangunsong:

```text
9392c8c3f5df4cb09d283f49747261f3531c614a41e5030073f31ed0919b8dd2  test.jsonl
7c04243cd945f357b659834761f137a5d6fdb33e0997658f5500c435552af0b4  test_legacy_40.jsonl
```

*Hash* dihitung setelah akhir baris dinormalkan ke LF. Seluruh 50 soal unseen disetujui Anggota 4 sebelum pembekuan.

### 7.4 Penyaringan Kemiripan

Setiap kandidat soal unseen disaring dengan tiga lapis:

1. **Exact:** sama setelah huruf dikecilkan dan tanda baca dibuang.
2. **Skeleton:** kerangka kalimatnya sama.
3. **Similar:** rasio `SequenceMatcher` ≥ 0,80.

Pembandingnya adalah semua file latih, data mentah, test legacy, dan contoh pada notebook serta aplikasi.

| Hasil penyaringan | Nilai |
|---|---|
| Kandidat diperiksa | 60 |
| Ditolak exact / skeleton / similar | 0 / 1 / 0 |
| Skeleton unik pada 50 soal | 50 |
| Kemiripan ke pesan terdekat (median / maks) | 0,47 / 0,55 |
| Event berskeleton baru | 35 |
| Event ≥100 karakter | 16 |
| Event dengan *typo* | 5 |
| Event tanpa `lokasi` dan `pic` | 5 |

Semua 50 soal berskeleton baru **karena aturan penolakan**, sehingga angka ini bukan ukuran independen. Sebagai pembanding, test legacy memiliki 0/40 skeleton yang muncul di data latih, dengan median kemiripan 0,59 terhadap `train.jsonl`.

### 7.5 Rancangan Soal Unseen

Soal unseen sengaja menguji kasus sulit. Delapan pasang soal memakai topik yang sama tetapi menuntut keputusan berbeda, sehingga model tidak cukup mengandalkan kata kunci.

| Topik | Event (No) | Non-event (No) | Jenis non-event |
|---|---|---|---|
| Foto kepengurusan (HARDNEG-AMBIG-1) | 12 | 35 | Pertanyaan murni |
| Sepedaan (HARDNEG-AMBIG-2) | 24 | 36 | Pertanyaan murni |
| Bug bash | 14 | 38 | Pembatalan |
| Retro sprint | 15 | 42 | Obrolan lampau |
| Lokakarya | 19 | 40 | Obrolan lampau |
| Reuni | 25 | 41 | Obrolan lampau |
| Karaoke | 26 | 39 | Pembatalan |
| Fogging | 30 | 37 | Pembatalan |

Pada ajakan dengan jam belum pasti (No 12 dan 24), labelnya event dengan `waktu_mulai=null`, mengikuti konvensi data latih.

Delapan label (No 2, 5, 15, 23, 28, 31, 32, 33) merupakan **ekstrapolasi konvensi**. Tingkat buktinya di data latih tidak sama: No 15 memiliki contoh "Jumat besok" dan "setengah 2" secara terpisah, sedangkan No 5, 28, dan 32 memakai pola yang tidak ditemukan. Kegagalan model pada soal ini diperlakukan sebagai temuan.

### 7.6 Mekanisme Penolakan

Evaluator memverifikasi *hash* dan memeriksa kualitas test set (8 *key*, aturan non-event, format waktu, duplikasi, *system prompt*, dan jumlah baris) sebelum berjalan. Pengujian dengan output sintetis menunjukkan:

| Kasus uji | Hasil |
|---|---|
| *Code fence* | Ditolak strict |
| *Key* hilang | Ditolak strict |
| Non-event dengan *field* non-null | Ditolak strict |
| Waktu salah format | Ditolak strict |
| Label diubah setelah *freeze* | Evaluator menolak jalan |
| Model tidak ada di Ollama | Evaluator menolak jalan |

Jalur cadangan HuggingFace baru diuji dengan generator tiruan, belum dengan model sungguhan.

### 7.7 Catatan Bias Penyusun

Test unseen disusun dengan bantuan asisten AI yang sudah melihat data latih dan kesalahan model v4. Skornya merupakan hasil uji *adversarial/edge-case*, bukan estimasi netral atas performa pada chat nyata.

---

## 8. Hasil Benchmark

> **Perhatian.** Angka legacy dan unseen **tidak boleh dibandingkan langsung**.[^fair]

[^fair]: Output legacy dibuat di Colab (model dasar bnb-4bit dan adapter LoRA), lalu dinilai ulang (*replay*). Output unseen dibuat lewat Ollama (GGUF Q4_K_M). Kedua set dinilai dengan evaluator yang sama, tetapi *backend*, kuantisasi, dan soalnya berbeda.

### 8.1 Test Legacy 40 (Replay Colab)

| Metrik | Before strict | Before relaxed | After strict | After relaxed |
|---|---|---|---|---|
| json_valid | 0,0% | 92,5% | 100,0% | 100,0% |
| field_accuracy | 0,0% | 49,7% | 97,5% | 97,5% |
| exact_match | 0,0% | 2,5% | 82,5% | 82,5% |
| is_event_accuracy | 0,0% | 60,0% | 100,0% | 100,0% |
| non_event_accuracy | 0,0% | 20,0% | 100,0% | 100,0% |
| nama_acara_accuracy | 0,0% | 15,0% | 80,0% | 80,0% |

Skor relaxed sama persis dengan skor tersimpan pada notebook. Input, label, dan urutan 40 soalnya identik dengan test beku.

**Jumlah salah per kolom, soal event (n=20):**

| Kolom | Before strict | Before relaxed | After strict | After relaxed |
|---|---|---|---|---|
| is_event | 20 | 0 | 0 | 0 |
| nama_acara | 20 | 17 | 4 | 4 |
| tanggal | 20 | 0 | 1 | 1 |
| waktu_mulai | 20 | 1 | 1 | 1 |
| waktu_selesai | 20 | 7 | 0 | 0 |
| lokasi | 20 | 12 | 2 | 2 |
| pic | 20 | 4 | 0 | 0 |
| catatan | 20 | 12 | 0 | 0 |

**Jumlah salah per kolom, soal non-event (n=20):**

| Kolom | Before strict | Before relaxed | After strict | After relaxed |
|---|---|---|---|---|
| is_event | 20 | 16 | 0 | 0 |
| nama_acara | 20 | 16 | 0 | 0 |
| tanggal | 20 | 10 | 0 | 0 |
| waktu_mulai | 20 | 12 | 0 | 0 |
| waktu_selesai | 20 | 12 | 0 | 0 |
| lokasi | 20 | 12 | 0 | 0 |
| pic | 20 | 12 | 0 | 0 |
| catatan | 20 | 18 | 0 | 0 |

**Exact match per panjang pesan:**

| Panjang | n | Before strict | Before relaxed | After strict | After relaxed |
|---|---|---|---|---|---|
| < 50 karakter | 28 | 0,0% | 0,0% | 85,7% | 85,7% |
| 50–99 karakter | 12 | 0,0% | 8,3% | 75,0% | 75,0% |

Test legacy tidak memiliki soal ≥100 karakter maupun metadata kategori.

### 8.2 Validasi 100 (Colab)

| Metrik | Before strict | Before relaxed | After strict | After relaxed |
|---|---|---|---|---|
| json_valid | 0,0% | 99,0% | 99,0% | 100,0% |
| field_accuracy | 0,0% | 45,8% | 98,1% | 99,0% |
| exact_match | 0,0% | 2,0% | 94,0% | 94,0% |
| is_event_accuracy | 0,0% | 69,0% | 98,0% | 99,0% |
| non_event_accuracy | 0,0% | 0,0% | 96,8% | 96,8% |
| nama_acara_accuracy | 0,0% | 17,4% | 97,1% | 98,6% |

Sumber: output mentah 100 soal pada `notebooks/hasil_training_v4/eval_before.json` dan `eval_after.json`, dinilai ulang dengan `python evaluation/verify_val.py` ([rincian](verifikasi_val100.md)). Skor relaxed sama dengan skor yang tersimpan di notebook. Skor strict **tidak** disimpan notebook, melainkan hasil hitung ulang tersebut:

- **Before:** 100 output ditolak strict, yaitu 99 karena *code fence* dan 1 karena bukan objek JSON.
- **After:** 1 output ditolak strict karena *key* `catatan` hilang (baris 27). Output ini lolos relaxed dengan 7 dari 8 *field* benar.

Skor ini **optimistis** karena *leakage* skeleton 41,0% dan karena data validasi dipakai untuk memilih *checkpoint*. Skor ini tidak dipakai sebagai bukti generalisasi.

### 8.3 Test Unseen 50: Before (Ollama, `jadwal-base`)

Dijalankan pada 2027-01-02T22:10:06+07:00.

| Metrik | Before strict | Before relaxed | After |
|---|---|---|---|
| json_valid | 10,0% | 100,0% | pending — blocked by GGUF corruption |
| field_accuracy | 9,2% | 62,5% | pending — blocked by GGUF corruption |
| exact_match | 8,0% | 8,0% | pending — blocked by GGUF corruption |
| is_event_accuracy | 8,0% | 78,0% | pending — blocked by GGUF corruption |
| non_event_accuracy | 26,7% | 86,7% | pending — blocked by GGUF corruption |
| nama_acara_accuracy | 0,0% | 8,6% | pending — blocked by GGUF corruption |

**Jumlah salah per kolom:**

| Kolom | Event, strict (n=35) | Event, relaxed (n=35) | Non-event, strict (n=15) | Non-event, relaxed (n=15) | After |
|---|---|---|---|---|---|
| is_event | 35 | 9 | 11 | 2 | pending |
| nama_acara | 35 | 32 | 11 | 2 | pending |
| tanggal | 35 | 25 | 10 | 1 | pending |
| waktu_mulai | 35 | 12 | 10 | 3 | pending |
| waktu_selesai | 35 | 11 | 10 | 1 | pending |
| lokasi | 35 | 15 | 10 | 1 | pending |
| pic | 35 | 12 | 10 | 0 | pending |
| catatan | 35 | 16 | 11 | 8 | pending |

**Exact match per panjang pesan:**

| Panjang | n | Before strict | Before relaxed | After |
|---|---|---|---|---|
| < 50 karakter | 5 | 20,0% | 20,0% | pending |
| 50–99 karakter | 26 | 11,5% | 11,5% | pending |
| ≥ 100 karakter | 19 | 0,0% | 0,0% | pending |

**Exact match per kasus:**

| Kasus | n | Before strict | Before relaxed | After |
|---|---|---|---|---|
| ambig_ajakan | 2 | 0,0% | 0,0% | pending |
| ambig_pertanyaan | 2 | 50,0% | 50,0% | pending |
| broadcast | 10 | 0,0% | 0,0% | pending |
| typo | 5 | 0,0% | 0,0% | pending |
| parsial | 6 | 0,0% | 0,0% | pending |
| pembatalan | 3 | 0,0% | 0,0% | pending |
| obrolan_lampau | 4 | 0,0% | 0,0% | pending |
| pertanyaan_umum | 4 | 75,0% | 75,0% | pending |
| lain | 14 | 0,0% | 0,0% | pending |

**Exact match per kategori:**

| Kategori | n | Before strict | Before relaxed | After |
|---|---|---|---|---|
| akademik | 6 | 0,0% | 0,0% | pending |
| organisasi | 6 | 0,0% | 0,0% | pending |
| kantor | 6 | 0,0% | 0,0% | pending |
| komunitas | 6 | 0,0% | 0,0% | pending |
| sosial | 6 | 0,0% | 0,0% | pending |
| keluarga | 5 | 0,0% | 0,0% | pending |
| non_event | 15 | 26,7% | 26,7% | pending |

**Exact match per ekstrapolasi dan skeleton:**

| Kelompok | n | Before strict | Before relaxed | After |
|---|---|---|---|---|
| Bukan ekstrapolasi | 42 | 9,5% | 9,5% | pending |
| Ekstrapolasi | 8 | 0,0% | 0,0% | pending |
| Skeleton `new` | 50 | 8,0% | 8,0% | pending |
| Skeleton `known_in_train` | 0 | - | - | - |

### 8.4 Test Unseen 50: After

**Status: pending — blocked by GGUF corruption.**

| Aspek | Keterangan |
|---|---|
| File | `qwen-jadwal-v4.gguf` (diterima dari Anggota 2) |
| Ukuran | 1,7 GB (file Q4_K_M diperkirakan sekitar 940 MB) |
| SHA-256 | `b1ca3d5837eb5869d8146b52b4a05a831b46ad895fb70ac39fe02c6269176196` |
| Galat Ollama | `string 91256307135 exceeds maximum 16777216` |
| Galat pustaka `gguf` | `IndexError: index 0 is out of bounds` |

Kedua galat terjadi saat file dibaca. Penyebab kerusakan (ekspor, unggah, atau unduh) **belum dipastikan**.

**Langkah mitigasi:**

1. Meminta unggah ulang beserta SHA-256 dari file sumber, lalu mencocokkannya setelah diunduh.
2. Jika file sumber juga rusak, mengekspor ulang dari `lora_adapter/` dengan kuantisasi `q4_k_m`.
3. Memeriksa empat *byte* pertama file (`GGUF`) dan ukurannya. Pemeriksaan ini hanya penyaring awal, bukan jaminan file utuh.
4. Membuat `jadwal-ft`, lalu menjalankan evaluasi After tanpa mengubah test set.

---

## 9. Analisis Error

### 9.1 Kesalahan Model v4 pada Test Legacy (After)

Terdapat 8 kesalahan *field* pada 7 soal: `nama_acara` 4, `lokasi` 2, `waktu_mulai` 1, dan `tanggal` 1.

| No | Pesan | Kolom | Gold | Output |
|---|---|---|---|---|
| 23 | JANJIAN MAEN TEMEN SMA YAHH TGL 13 Januari 2027 DI PASKAL JAM 2 SIANG | nama_acara | "Main teman SMA" | "Mamen temen SMA" |
| 23 | (sama) | lokasi | "Paskal" | "PASKAL" |
| 25 | bimbingan sama Pak Budi jam 13.00 di ruang dosen | nama_acara | "Bimbingan" | "Bimbingan sama Pak Budi" |
| 27 | bukber kelas 20 Februari 2027 jam 5 sore di Kopi Toko Djawa | waktu_mulai | "17:00" | "16:30" |
| 31 | meeting sama client jam 11.00 via Google Meet, PIC Teh Rani | nama_acara | "Meeting client" | "Meeting sama client" |
| 35 | oprec panitia ditutup 30 Januari 2027 | nama_acara | "Penutupan oprec panitia" | "Oprec panitia ditutup" |
| 37 | kelas pengganti jam 15.30 di ruang KU3.04.05 | lokasi | "KU3.04.05" | "ruang KU3.04.05" |
| 39 | evaluasi bulanan jam 8 malam di Discord | tanggal | `null` | "Hari ini" |

**Interpretasi:**

| Jenis | Soal | Penjelasan |
|---|---|---|
| Kesalahan model yang jelas | 23 (`nama_acara`), 27, 39 | Kata berubah menjadi "Mamen", jam salah, dan tanggal dikarang |
| Label gold tidak mengikuti konvensi extractive | 23 (`lokasi`), 31, 35 | Output menyalin tulisan di pesan, sedangkan gold mengubahnya |
| Batas frasa yang dapat diperdebatkan | 25, 37 | Perbedaan pada panjang frasa yang disalin |

Label test legacy tidak diubah agar perbandingan dengan iterasi sebelumnya tetap konsisten.

### 9.2 Kesalahan Model Dasar pada Test Unseen (Before)

Temuan berikut berasal dari angka agregat. Analisis per sampel output unseen: (data tidak tersedia) pada saat laporan ditulis.

- **Kepatuhan format rendah.** Hanya 5 dari 50 output lolos strict, sedangkan semuanya lolos relaxed. Penolakan berasal dari *code fence* atau pelanggaran skema. Rincian jumlah per jenis: (data tidak tersedia).
- **`nama_acara` paling sulit.** Pada mode relaxed, 32 dari 35 soal event salah (nama_acara_accuracy 8,6%).
- **Event terlewat.** 9 dari 35 soal event salah pada `is_event`.
- **`tanggal` sering salah.** 25 dari 35 soal event salah.
- **`catatan` pada non-event.** `is_event` hanya salah pada 2 dari 15 soal non-event, tetapi `catatan` salah pada 8 soal. Ini melanggar aturan bahwa seluruh *field* non-event harus `null`.
- **Pesan panjang.** Tidak ada exact match pada 19 soal ≥100 karakter.
- **Exact match hanya pada non-event.** Empat output yang benar seluruhnya berasal dari soal pertanyaan (3 `pertanyaan_umum`, 1 `ambig_pertanyaan`).

**Mengapa `nama_acara` rendah?** Model dasar tidak pernah dilatih pada konvensi extractive, dan *system prompt* tidak menjelaskan seberapa panjang frasa yang harus disalin atau bagaimana kapitalisasinya. Karena penilaian bersifat persis, jawaban yang maknanya mirip pun dihitung salah. Ini merupakan dugaan penjelasan. Contoh pada test legacy (*backend* berbeda) mendukungnya: model dasar menjawab "Meeting" untuk gold "Meeting client".

### 9.3 Soal Ekstrapolasi

Model dasar tidak memperoleh exact match pada 8 soal ekstrapolasi (0,0%), dibanding 9,5% pada 42 soal lain. Kedua angka terlalu kecil untuk disimpulkan berbeda. Nilai diagnostik kelompok ini baru muncul setelah hasil After tersedia.

---

## 10. Keterbatasan

1. **Evaluasi After pada test unseen belum ada (blocker eksternal).** File GGUF yang diterima korup. Ini bukan kegagalan proses evaluasi; evaluator, test set, dan *baseline* Before sudah siap.
2. **Test unseen bersifat *adversarial/edge-case*.** Soalnya disusun dengan bantuan asisten AI yang mengetahui data latih dan kesalahan v4, sehingga bukan estimasi netral.
3. **Test legacy hanya pembanding.** Set ini tidak berubah sejak hasil v1, tetapi dipakai berulang pada semua iterasi, proses penyusunannya tidak terdokumentasi, dan 3 label `nama_acara`-nya tidak literal.
4. ***Backend* berbeda.** Hasil legacy berasal dari Colab, sedangkan hasil unseen dari Ollama Q4_K_M. Keduanya tidak dapat dibandingkan langsung.
5. **Kesenjangan strict dan relaxed.** Pada legacy Before, json_valid 0,0% (strict) dibanding 92,5% (relaxed) karena output model dasar di Colab tidak lolos kontrak, umumnya akibat *code fence*. Evaluator yang membuang *fence* menggelembungkan skor kepatuhan format.
6. **Skor validasi optimistis.** *Leakage* skeleton 41,0%. Angka ini bergantung pada definisi: setelah definisi diperketat, angkanya berubah dari 35% menjadi 41%, dan skeleton event unik dari 319 menjadi 286.
7. **Skeleton tidak membedakan isi test set.** Semua soal unseen berskeleton baru akibat aturan penolakan, dan test legacy juga 0/40.
8. **Dua rezim label.** Hasil hanya berlaku untuk rezim extractive.
9. **Replikasi parsial.** Generator dataset extractive 1.000 baris tidak ada di repositori.
10. **Metadata tidak lengkap.** Data extractive dan test legacy tidak memiliki kategori.
11. **Delapan label ekstrapolasi** (No 2, 5, 15, 23, 28, 31, 32, 33) merupakan kombinasi atau perluasan konvensi dengan tingkat bukti yang berbeda-beda.
12. **Ukuran sampel kecil.** Beberapa kelompok hanya berisi 2 sampai 6 soal.

---

## 11. Tutorial Replikasi

Semua perintah dijalankan dari *root* repositori kecuali disebutkan lain.

### 11.1 Persiapan Lingkungan

- Python 3.10 atau lebih baru (Anaconda pada macOS/Linux, atau Python dengan `pip`).
- [Ollama](https://ollama.com) terpasang dan berjalan.
- Akun Google untuk Colab (GPU T4).

```bash
git clone https://github.com/angeliqueadzan/chat-to-calendar.git
cd chat-to-calendar
pip install -r deployment/requirements.txt   # gradio, ollama
pip install matplotlib                       # untuk EDA
```

Evaluator mode Ollama hanya memakai pustaka standar Python.

### 11.2 Dataset

Pakai `data/processed/train.jsonl` yang sudah ada (1.000 baris extractive). Generatornya tidak tersedia di repositori.

> **Peringatan.** Jangan menjalankan `scripts/format_to_chatml.py` pada salinan utama: skrip ini menimpa `train.jsonl` dengan 360 baris kanonik. `scripts/generate_dataset.py` juga menulis ulang file data mentah.

Untuk membuat ulang data kanonik 360 baris, kerjakan di salinan repositori:

```bash
cp -r . ../salinan-kanonik && cd ../salinan-kanonik
python scripts/generate_dataset.py
python scripts/format_to_chatml.py
```

### 11.3 EDA dan Test Set

```bash
python evaluation/eda.py
python evaluation/evaluate.py --test unseen --check-only
python evaluation/evaluate.py --test legacy --check-only
```

Test set sudah dibekukan, jadi `build_test_set.py` dan `freeze_test_set.py` akan menolak menimpanya.

### 11.4 Fine-Tuning di Colab

1. Buka `notebooks/finetuning_qwen_jadwal.ipynb` di Colab.
2. Pilih *Runtime > Change runtime type > T4 GPU*.
3. Unggah `train.jsonl` (1.000 baris) ketika diminta, dan pastikan `DRY_RUN = False`.
4. Jalankan sel dari atas ke bawah. Konfigurasi mengikuti Bagian 5.1.
5. Periksa `training_log.json`: *checkpoint* terbaik pada run v4 adalah step 416.
6. Unduh hasilnya, termasuk `lora_adapter/` dan GGUF.

> Notebook memakai test 40 soal lama dengan nama `test.jsonl`. Jangan menyalin file itu kembali ke `data/processed/`.

Hasil pelatihan ulang dapat sedikit berbeda karena versi pustaka dan perangkat keras.

### 11.5 Ekspor GGUF dan Ollama

Notebook mengekspor GGUF dengan:

```python
model.save_pretrained_gguf("qwen_jadwal", tokenizer, quantization_method="q4_k_m")
```

Periksa file sebelum dipakai:

```bash
ls -lh deployment/qwen-jadwal.gguf
head -c 4 deployment/qwen-jadwal.gguf      # harus: GGUF
shasum -a 256 deployment/qwen-jadwal.gguf  # cocokkan dengan hash pengirim
```

Lalu buat kedua model:

```bash
cd deployment
ollama pull qwen2.5:1.5b
ollama create jadwal-base -f Modelfile.base
ollama create jadwal-ft -f Modelfile        # butuh ./qwen-jadwal.gguf
python app.py                               # antarmuka Gradio
cd ..
```

### 11.6 Menjalankan Evaluasi

```bash
python evaluation/evaluate.py --test unseen --stage before --model jadwal-base
python evaluation/evaluate.py --test unseen --stage after  --model jadwal-ft
python evaluation/evaluate.py --test legacy --stage before --model jadwal-base
python evaluation/evaluate.py --test legacy --stage after  --model jadwal-ft
```

Hasil tersimpan di `evaluation/results/<test>/`. Evaluator tidak menimpa hasil yang sudah ada; gunakan `--run-name` untuk percobaan baru.

Menilai ulang output notebook tanpa model:

```bash
python evaluation/evaluate.py --test legacy --stage before --backend replay \
  --replay notebooks/hasil_training_v4/eval_before_test.json --run-name legacy_replay_v4
python evaluation/evaluate.py --test legacy --stage after --backend replay \
  --replay notebooks/hasil_training_v4/eval_after_test.json --run-name legacy_replay_v4
```

### 11.7 Penanganan Galat

| Gejala | Penanganan |
|---|---|
| `string 91256307135 exceeds maximum 16777216` saat `ollama create` | File GGUF tidak terbaca. Unduh atau ekspor ulang, lalu cocokkan SHA-256 |
| `IndexError: index 0 is out of bounds` dari pustaka `gguf` | Sama seperti di atas |
| Pemasangan `llama-cpp-python` gagal karena lisensi Xcode (macOS) | Jalankan `sudo xcodebuild -license accept` |
| `python3` dan `python` memakai lingkungan berbeda (macOS) | Gunakan `python` dari Anaconda dan periksa dengan `which python` |
| `DITOLAK: hash ... tidak cocok` | Test set berubah. Pulihkan versi yang dibekukan |

---

## 12. Lampiran

### 12.1 Contoh Output Before dan After (Test Legacy, Colab)

**Contoh 1: non-event** — `wkwk tugasnya susah bgt`

Before:

```text
Tentu saja! Saya akan membantu Anda. Berapa banyak informasi tentang acara tersebut? Misalkan ada nama acara, lokasi, waktu mulai dan selesai, dan siapa yang bertindak sebagai pemimpin acara.
```

After:

```json
{"is_event":false,"nama_acara":null,"tanggal":null,"waktu_mulai":null,"waktu_selesai":null,"lokasi":null,"pic":null,"catatan":null}
```

**Contoh 2: After masih keliru** — `bukber kelas 20 Februari 2027 jam 5 sore di Kopi Toko Djawa`

Before (dibungkus *code fence* pada output asli):

```json
{"is_event": true, "nama_acara": "Buku-Baca Kepada Kelas", "tanggal": "2027-02-20",
 "waktu_mulai": "17:00", "waktu_selesai": "18:00", "lokasi": "Kopi Toko Djawa",
 "pic": null, "catatan": null}
```

After:

```json
{"is_event":true,"nama_acara":"Bukber kelas","tanggal":"2027-02-20","waktu_mulai":"16:30","waktu_selesai":null,"lokasi":"Kopi Toko Djawa","pic":null,"catatan":null}
```

*Fine-tuning* memperbaiki nama acara dan `waktu_selesai`, tetapi `waktu_mulai` yang semula benar menjadi salah.

**Contoh 3: skema** — `meeting sama client jam 11.00 via Google Meet, PIC Teh Rani`

Before (dibungkus *code fence*; *key* `catatan` hilang):

```json
{"is_event": true, "nama_acara": "Meeting", "tanggal": null, "waktu_mulai": "11:00",
 "waktu_selesai": null, "lokasi": "Google Meet", "pic": "Teh Rani"}
```

After:

```json
{"is_event":true,"nama_acara":"Meeting sama client","tanggal":null,"waktu_mulai":"11:00","waktu_selesai":null,"lokasi":"Google Meet","pic":"Teh Rani","catatan":null}
```

### 12.2 Daftar File Utama Repositori

| Lokasi | Isi |
|---|---|
| `data/raw/calendar_events_raw.jsonl` | Data mentah kanonik (360) |
| `data/processed/train.jsonl` | Data latih extractive (1.000) |
| `data/processed/train_v1.jsonl` – `train_v3.jsonl` | Data iterasi sebelumnya |
| `data/processed/test.jsonl` | Test unseen beku (50) |
| `data/processed/test_legacy_40.jsonl` | Test legacy beku (40) |
| `scripts/` | Generator dan *formatter* |
| `notebooks/` | Notebook dan hasil pelatihan v1–v4 |
| `deployment/` | Modelfile dan aplikasi Gradio |
| `evaluation/eda.py`, `eda_summary.md`, `figures/` | EDA |
| `evaluation/skeleton.py`, `build_test_set.py`, `test_candidates.py` | Penyusunan test set |
| `evaluation/test_set_review.md`, `test_hashes.txt` | Persetujuan dan pembekuan |
| `evaluation/evaluate.py`, `test_evaluate.py`, `test_reject.py` | Evaluator dan ujinya |
| `evaluation/results/` | Hasil benchmark |
| `evaluation/verify_v4.py`, `verify_val.py` | Verifikasi hasil notebook v4 |
| `docs/` | Dokumentasi data, laporan, verifikasi v4 |
| `docs/screenshots/` | Tangkapan layar antarmuka Gradio |

`docs/DATA_DOCUMENTATION.md` menjelaskan dataset kanonik dan belum mencakup dataset extractive.

### 12.3 Referensi

- [Verifikasi hasil v4](verifikasi_v4.md)
- [Ringkasan EDA](../evaluation/eda_summary.md)
- [Kurva loss v4](../notebooks/hasil_training_v4/loss_curve.png)
- Gambar EDA: [01](../evaluation/figures/01_event_vs_nonevent.png), [02](../evaluation/figures/02_kategori_gaya_chat.png), [03](../evaluation/figures/03_panjang_input.png), [04](../evaluation/figures/04_field_terisi.png), [05](../evaluation/figures/05_sebaran_tanggal.png)
