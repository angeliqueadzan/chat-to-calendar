# Draf "Keterbatasan" (akan digabung ke docs/LAPORAN.md)

1. **Test set baru bersifat adversarial/edge-case.** `test.jsonl` disusun dengan bantuan asisten AI yang sudah melihat data latih dan kesalahan model v4. Skornya bukan estimasi netral atas performa pada chat nyata.
2. **Test lama sebagai pembanding.** `test_legacy_40.jsonl` tidak berubah sejak hasil v1, sehingga tidak disusun ulang berdasarkan kesalahan v1–v4. Namun set ini dipakai berulang pada semua iterasi, proses penyusunannya tidak terdokumentasi, dan 3 label `nama_acara`-nya tidak literal. Skor kedua set harus dibaca bersama.
3. **Estimasi leakage bergantung pada definisi skeleton.** Setelah definisi diperketat, leakage validasi v4 berubah dari 35% menjadi 41%, dan skeleton event unik dari 319 menjadi 286 (dari 686). Skor validasi juga dipakai untuk memilih checkpoint.
4. **Skeleton tidak membedakan isi test set.** Semua 50 soal baru berskeleton baru karena aturan penolakan, dan test lama juga 0/40. Breakdown `known_in_train` vs `new` karena itu tidak informatif.
5. **Metadata tidak lengkap.** Data extractive 1000 baris dan test lama tidak memiliki kategori.
6. **Replikasi belum utuh.** Generator dataset extractive 1000 baris tidak ada di repositori.
7. **Dua rezim label.** Kanonik (360 baris) dan extractive (1000 baris) tidak bisa dinilai dengan label yang sama. Model v4 dan kedua test set memakai extractive.
8. **Ukuran sampel kecil.** Beberapa kelompok breakdown hanya berisi 2 sampai 6 soal.
9. **Delapan label merupakan ekstrapolasi konvensi** (No 2, 5, 15, 23, 28, 31, 32, 33), disetujui Anggota 4 pada 2 Januari 2027. Kegagalan model di sini adalah temuan, bukan kesalahan test. Tingkat bukti di data latih tidak sama: No 15 punya contoh untuk "Jumat besok" dan "setengah 2" secara terpisah, sedangkan No 5, 28, dan 32 memakai pola yang tidak ditemukan. Lihat breakdown `ekstrapolasi`.
