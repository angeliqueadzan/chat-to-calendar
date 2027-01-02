"""Kandidat soal test (ditulis manual). Urutan: UTAMA lalu CADANGAN.

Konvensi label (diverifikasi pada train.jsonl):
- lokasi, pic, catatan: sama persis dengan tulisan di pesan (termasuk kapital)
- nama_acara: frasa literal, huruf pertama kapital
- ajakan dengan jam belum pasti: event, waktu_mulai null
- batal/diundur, obrolan lampau, pertanyaan murni: non-event
"""
FIELDS = ("nama_acara", "tanggal", "waktu_mulai", "waktu_selesai", "lokasi", "pic", "catatan")


def E(cat, text, nama, tgl=None, mulai=None, selesai=None, lokasi=None, pic=None, catatan=None, tags=()):
    out = dict(zip(("is_event",) + FIELDS, (True, nama, tgl, mulai, selesai, lokasi, pic, catatan)))
    return {"kategori": cat, "input": text, "output": out, "tags": set(tags)}


def N(text, jenis, tags=()):
    out = {"is_event": False, **dict.fromkeys(FIELDS)}
    return {"kategori": "non_event", "input": text, "output": out, "tags": {jenis, *tags}}


UTAMA = [
    # kuliah_akademik
    E("akademik", "Diberitahukan kepada mahasiswa kelas IF-46-05, kuliah tamu keamanan siber akan digelar 8 Maret 2027 pukul 09.00-11.30 di Gedung Panehan. Narahubung Bu Sari. Mohon kenakan kemeja berkerah.",
      "Kuliah tamu keamanan siber", "2027-03-08", "09:00", "11:30", "Gedung Panehan", "Bu Sari", "Mohon kenakan kemeja berkerah"),
    E("akademik", "gaess kuis jarkom jd bsk jm setengah 9 pagi yaa, ruangnya ttp KU1.02.07, siapin kalkulator",
      "Kuis jarkom", "Besok", "08:30", lokasi="KU1.02.07", catatan="siapin kalkulator", tags=("typo",)),
    E("akademik", "sidang proposal gelombang dua jatuh pada 22 April 2027", "Sidang proposal gelombang dua", "2027-04-22"),
    E("akademik", "Buat yang ambil matkul statistika: tutorial tambahan diadakan Kamis ini mulai 15.45 sampai 17.15, tempatnya selasar perpustakaan, hubungi Kak Wulan.",
      "Tutorial tambahan", "Kamis ini", "15:45", "17:15", "selasar perpustakaan", "Kak Wulan"),
    E("akademik", "pengumpulan laporan magang paling lambat 30 April 2027 pukul 16.00, serahkan ke Pak Yusuf di loket akademik",
      "Pengumpulan laporan magang", "2027-04-30", "16:00", lokasi="loket akademik", pic="Pak Yusuf"),
    E("akademik", "praktikum fisdas mnggu dpn dii lab optik yaaw, mulainya jm 1 siang", "Praktikum fisdas", "Minggu depan", "13:00",
      lokasi="lab optik", tags=("typo",)),
    # organisasi_kampus
    E("organisasi", "[UNDANGAN] Seluruh pengurus diharapkan hadir pada sidang pleno tengah periode, Sabtu, 13 Februari, pukul 08.00 sampai 12.00, bertempat di Aula Fakultas Ekonomi. Wajib memakai jas almamater.",
      "Sidang pleno tengah periode", "Sabtu, 13 Februari", "08:00", "12:00", "Aula Fakultas Ekonomi", catatan="Wajib memakai jas almamater"),
    E("organisasi", "anak divisi humas, nanti malam ini kumpul bahas sponsorship jam 8 ya, di basecamp UKM, yg telat traktir gorengan",
      "Kumpul bahas sponsorship", "Hari ini", "20:00", lokasi="basecamp UKM", catatan="yg telat traktir gorengan"),
    E("organisasi", "LDKS angkatan baru fix 17-04-2027 di Bumi Perkemahan Ranca Upas, koordinator lapangan: Bang Fikri, bawa jaket tebal dan obat pribadi",
      "LDKS angkatan baru", "2027-04-17", lokasi="Bumi Perkemahan Ranca Upas", pic="Bang Fikri", catatan="bawa jaket tebal dan obat pribadi"),
    E("organisasi", "remindr!! upgrading pengurus lusa jm 10 pagi, dresscod batik", "Upgrading pengurus", "Lusa", "10:00",
      catatan="dresscod batik", tags=("typo",)),
    E("organisasi", "Halo panitia dies natalis, technical rehearsal kita jadwalkan hari Rabu pukul 18.30-21.00 di panggung utama lapangan tengah. Kabari Teh Laras kalau berhalangan.",
      "Technical rehearsal", "Rabu", "18:30", "21:00", "panggung utama lapangan tengah", "Teh Laras"),
    E("organisasi", "boleh dong kita foto kepengurusan Jumat ini di tangga rektorat, enaknya jam 3 apa jam 4 nih?",
      "Foto kepengurusan", "Jumat ini", lokasi="tangga rektorat", tags=("hn_ajakan", "pair1")),
    # kerja_kantor
    E("kantor", "Rekan-rekan, sosialisasi kebijakan cuti terbaru dilaksanakan 3 Februari 2027 jam 10.00 secara daring lewat Zoho Meeting. Pertanyaan bisa diajukan ke Mbak Ratih dari HR.",
      "Sosialisasi kebijakan cuti terbaru", "2027-02-03", "10:00", lokasi="Zoho Meeting", pic="Mbak Ratih"),
    E("kantor", "tim QA, bug bash rilis 3.2 besok 14.00-16.30 di ruang Merapi, bawa device testing masing2",
      "Bug bash rilis 3.2", "Besok", "14:00", "16:30", "ruang Merapi", catatan="bawa device testing masing2"),
    E("kantor", "retro sprint diadain Jumat besok abis jumatan jam setengah 2 di pantry lt 2", "Retro sprint", "Jumat ini", "13:30",
      lokasi="pantry lt 2"),
    E("kantor", "Mengingatkan kembali bahwa pelatihan K3 untuk seluruh staf gudang berlangsung pada 24 Maret 2027, pukul 07.30 s.d. 12.00 WIB di Hanggar Logistik. PIC: Pak Wawan. Gunakan sepatu safety.",
      "Pelatihan K3", "2027-03-24", "07:30", "12:00", "Hanggar Logistik", "Pak Wawan", "Gunakan sepatu safety"),
    E("kantor", "jgn lupaa stok opname akhir bulan, tgl 29 mulaii jm 8 pagi", "Stok opname akhir bulan", "Tanggal 29", "08:00",
      tags=("typo",)),
    E("kantor", "interview kandidat backend dijadwalkan Selasa jam 11.15 via Jitsi", "Interview kandidat backend", "Selasa", "11:15",
      lokasi="Jitsi"),
    # komunitas_seminar
    E("komunitas", "OPEN REGISTRATION! Lokakarya menulis ilmiah bersama komunitas Pena Muda, 6 Maret 2027, 13.00-16.00, di Perpustakaan Kota Bandung. Peserta terbatas 40 orang. CP: Kak Bimo",
      "Lokakarya menulis ilmiah", "2027-03-06", "13:00", "16:00", "Perpustakaan Kota Bandung", "Kak Bimo", "Peserta terbatas 40 orang"),
    E("komunitas", "ngoding bareng komunitas Rust pekan ini: Sabtu jam 10 pagi, Kedai Dua Lantai Dipatiukur, colokan rebutan jd dateng awal",
      "Ngoding bareng komunitas Rust", "Sabtu", "10:00", lokasi="Kedai Dua Lantai Dipatiukur", catatan="colokan rebutan jd dateng awal"),
    E("komunitas", "bedah buku Filosofi Teras, 12 Mei 2027", "Bedah buku Filosofi Teras", "2027-05-12"),
    E("komunitas", "Teman-teman pegiat fotografi, hunting foto kota tua kita agendakan Minggu depan, kumpul pukul 06.15 di halte Alun-Alun. Hubungi Mas Gilang bila ingin menumpang.",
      "Hunting foto kota tua", "Minggu depan", "06:15", lokasi="halte Alun-Alun", pic="Mas Gilang"),
    E("komunitas", "workshop keamanan data 19/03/2027 jm 3 sore onlen di Webex yaak", "Workshop keamanan data", "2027-03-19", "15:00",
      lokasi="Webex", tags=("typo",)),
    E("komunitas", "diskusi film dokumenter bareng Sineas Kampus, Kamis depan jam 7 malam di bioskop mini Gedung Serbaguna", "Diskusi film dokumenter",
      "Kamis depan", "19:00", lokasi="bioskop mini Gedung Serbaguna"),
    # nongkrong_sosial
    E("sosial", "gas sepedaan Minggu di Tegallega yuk, mau start jam 6 atau jam 7 terserah suara terbanyak",
      "Sepedaan", "Minggu", lokasi="Tegallega", tags=("hn_ajakan", "pair2")),
    E("sosial", "reuni SMP kita jadinya 10 April 2027 jam 11 siang di Saung Bambu Lembang ya, iuran 75rb bayar di lokasi",
      "Reuni SMP", "2027-04-10", "11:00", lokasi="Saung Bambu Lembang", catatan="iuran 75rb bayar di lokasi"),
    E("sosial", "mlm ini karaokean di NAV Dago jam 9, gue udah booking", "Karaokean", "Hari ini", "21:00", lokasi="NAV Dago"),
    E("sosial", "ultah Sasa kita rayain diem2 Sabtu depan jam 7 malem di rooftop kosan Melati, JANGAN BOCOR",
      "Ultah Sasa", "Sabtu depan", "19:00", lokasi="rooftop kosan Melati", catatan="JANGAN BOCOR"),
    E("sosial", "mancing santuy tgl 16 subuh, ngumpul jm 5 di pom bensin Cileunyi", "Mancing santuy", "Tanggal 16", "05:00",
      lokasi="pom bensin Cileunyi"),
    E("sosial", "BESOK JOGING SORE JM 4 DI TAMAN LANSIA, BAWA MINUM SENDIRI", "Joging sore", "Besok", "16:00",
      lokasi="TAMAN LANSIA", catatan="BAWA MINUM SENDIRI"),
    # keluarga_rt
    E("keluarga", "Assalamu'alaikum bapak/ibu warga RW 09, fogging nyamuk DBD akan dilakukan petugas puskesmas pada Senin, 8 Februari mulai pukul 07.00. Mohon tutup makanan dan amankan hewan peliharaan.",
      "Fogging nyamuk DBD", "Senin, 8 Februari", "07:00", catatan="Mohon tutup makanan dan amankan hewan peliharaan"),
    E("keluarga", "Bu-ibu, senam lansia dimulai lagi Rabu pagi jam setengah 7 di halaman posko, yg mau ikut kabari Bu Yanti",
      "Senam lansia", "Rabu", "06:30", lokasi="halaman posko", pic="Bu Yanti"),
    E("keluarga", "tujuh bulanan Mbak Rina insyaallah 27 Maret 2027 bada ashar jam 4 di kediaman Ibu Marni", "Tujuh bulanan Mbak Rina",
      "2027-03-27", "16:00", lokasi="kediaman Ibu Marni"),
    E("keluarga", "ronda gabungan mlm ini jm 11, titik kumpul gardu portal timur", "Ronda gabungan", "Hari ini", "23:00",
      lokasi="gardu portal timur"),
    E("keluarga", "halal bihalal trah Wiryo tgl 2", "Halal bihalal trah Wiryo", "Tanggal 2"),
    # non-event: pasangan pertanyaan murni
    N("foto kepengurusan jadinya kapan? kalian maunya jam 3 apa jam 4 sih sebenernya", "hn_tanya", ("pair1",)),
    N("sepedaan yang diomongin itu jadi ga sih? dari tadi ga ada yg jawab", "hn_tanya", ("pair2",)),
    # pembatalan / penundaan
    N("Mohon maaf bapak ibu, fogging hari Senin ditiadakan dulu karena petugas puskesmas berhalangan. Jadwal pengganti menyusul.", "batal"),
    N("ges bug bash besok gajadi ya, server staging lg down", "batal"),
    N("karaoke mlm ini skip dulu deh, dompet gue menipis", "batal"),
    # obrolan lampau
    N("sumpah lokakarya sabtu kemarin daging semua materinya, pematerinya asik, sayang gue baru dateng jam 2 jadi ketinggalan sesi awal", "lampau"),
    N("reunian tgl 10 taun lalu pecah bgt sih, masih kebayang", "lampau"),
    N("tadi pas retro gue ketiduran 15 menit, ada yg nyadar ga", "lampau"),
    # jam / tanggal tanpa kegiatan
    N("eh skrg jam berapa ya, jam hp gue ngaco nunjukin jam 3", "tanya_jam"),
    N("loket akademik tuh bukanya jam 8 apa jam 9 sih?", "tanya_jam"),
    # obrolan biasa
    N("ada yang punya nomor Pak Wawan? mau nanya soal sepatu safety", "obrolan"),
    N("parkiran Gedung Panehan penuh mulu tiap pagi, capek muter2", "obrolan"),
    N("otw beli cilok, ada yg mau nitip?", "obrolan"),
    N("Terima kasih banyak untuk semua yang sudah membantu membereskan aula kemarin, maaf merepotkan sampai larut malam ya teman-teman.", "lampau"),
    N("hujan lg, jemuran gue gimana nasibnya", "obrolan"),
]

CADANGAN = [
    E("akademik", "pemaparan topik capstone digelar 14 April 2027 jam 13.45 di ruang teater, moderatornya Pak Anwar", "Pemaparan topik capstone",
      "2027-04-14", "13:45", lokasi="ruang teater", pic="Pak Anwar"),
    E("akademik", "ujian susulan kalkulus hr inii jm 4 soree di R.305", "Ujian susulan kalkulus", "Hari ini", "16:00", lokasi="R.305", tags=("typo",)),
    E("organisasi", "pelantikan anggota muda insyaallah 20 Maret 2027 di pelataran masjid kampus", "Pelantikan anggota muda",
      "2027-03-20", lokasi="pelataran masjid kampus"),
    E("kantor", "gathering divisi finance ditetapkan 15 Mei 2027, berangkat pukul 06.45 dari lobi kantor, koordinasi dengan Mas Yoga. Bawa baju ganti.",
      "Gathering divisi finance", "2027-05-15", "06:45", lokasi="lobi kantor", pic="Mas Yoga", catatan="Bawa baju ganti"),
    E("komunitas", "pameran karya ilustrator lokal dibuka Jumat ini pukul 17.30 di Galeri Braga, gratis tanpa daftar", "Pameran karya ilustrator lokal",
      "Jumat ini", "17:30", lokasi="Galeri Braga", catatan="gratis tanpa daftar"),
    E("sosial", "yg mau ikut camping ceria, brgkat 9 April 2027 jm 2 siang dr rumah Dito", "Camping ceria", "2027-04-09", "14:00",
      lokasi="rumah Dito", tags=("typo",)),
    E("keluarga", "pemilihan ketua RT baru digelar Minggu jam 9 pagi di teras pos kamling, mohon bawa fotokopi KK",
      "Pemilihan ketua RT baru", "Minggu", "09:00", lokasi="teras pos kamling", catatan="mohon bawa fotokopi KK"),
    N("pelantikan ditunda sampai ada kabar dari dekanat", "batal"),
    N("galeri braga yang kemaren itu bagus ga sih menurut kalian", "lampau"),
    N("charger gue ketinggalan di ruang teater kayaknya", "obrolan"),
]
