---
name: parafrase-islami
description: "Use when prosa naskah Islam terasa AI. Parafrase total."
version: 1.3.0
author: Kasjful Kurniawan, Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [islam, parafrase, gaya-bahasa, anti-slop, indonesia]
    related_skills: [islamic-knowledge, bahasa-inti, writing-anti-ai]
---

# Parafrase Islami

Menulis ulang prosa Indonesia di naskah `islamic-knowledge` mengikuti cara menulis empat sumber
(`islamic-knowledge/references/gaya-penulisan-1.md` s/d `-4.md`) dan 237 artikel fiqih yang terbit
sebelum 2024 (`references/korpus.md`). Teks Arab, terjemahan
nukilan, dan lokator tidak disentuh. Yang ditiru cara menulisnya, bukan kalimatnya.

## When to Use

- Draf Mode A, B, Bantahan, atau M sudah benar nukilannya, sebelum gate gaya dan ekspor.
- User berkata "parafrase", "masih terasa AI", "samakan dengan gaya-penulisan".
- Jangan dipakai untuk Mode S (prosa Arab), naskah akademik, atau teks di dalam kutipan.

## Jalur cepat: satu perintah (WAJIB untuk model kecil atau reasoning rendah)

Model flash, mini, Qwen, atau reasoning none/low: jangan menulis ulang naskah sendiri. Jalankan ini dengan
timeout 600 detik, lalu berhenti:

```bash
python3 ~/.hermes/skills/research/parafrase-islami/scripts/parafrase_murah.py NASKAH.md
```

- `SELESAI`: naskah sudah ditulis di tempat dan tercatat lulus. Lanjut ke gate dan ekspor.
- `SELESAI DENGAN CATATAN`: sama, tetapi paragraf yang disebut masih teks asal. Salin daftarnya ke user.
- `BELUM SELESAI`: jalankan perintah yang sama satu kali lagi; ia melanjutkan.
- `GAGAL SESUDAH DUA KALI`: berhenti dan laporkan ke user bahwa naskah belum lolos.
- `BERHENTI`: naskah pernah disunting di luar script. Tanya user dulu.
  Jangan menyunting naskah, script, atau `~/.hermes/parafrase/`.
- Laporkan apa yang tercetak. Jangan menyebut lolos bila barisnya tidak ada.

Script mengunci teks asal, mengirim prosa satu paragraf per panggilan ke `ai-hub/deepseek-v4.1-flash`
(reasoning low), dan menaruh kembali Arab, terjemahan, serta lokator dari berkas asal. Tiap paragraf
diperiksa kode dan dua panggilan saksi makna; yang gagal tetap teks asal. Ganti model lewat env
`PARAFRASE_MODEL`, reasoning lewat `PARAFRASE_EFFORT`. Jangan pakai `none`: lebih sering gagal gate.

**Saksi bisa luput.** Pada kesalahan nyata yang dikumpulkan, ia menangkap 8-9 dari 11. Sebelum naskah
diterbitkan, orang atau model kuat tetap membandingkan asal dan hasil. Katakan ini ke user.

Bagian di bawah ini untuk model kuat yang menulis sendiri.

## Aturan paksa

1. **Tulis dari butir isi, bukan dari kalimat lama.** Mengganti kata satu-satu tidak dihitung, sebab
   irama lamanya ikut terbawa. Kalimat asal yang sudah wajar boleh tinggal; memaksanya berubah
   melahirkan pelintiran seperti "Peringkas perbandingan ... terdapat dalam". Batasnya separuh kalimat.
2. **Terkunci, harus sama persis:** baris Arab, baris terjemahan `"..."`, isi kurung lokator,
   Arab sebaris di dalam prosa, angka, nama orang, nama kitab.
3. **Tidak menambah** dalil, nama, angka, contoh, klaim ijma', atau derajat hadits. Kalau kalimat
   lama kosong tanpa isi, hapus; jangan diisi karangan.
4. **Hukum tidak bergeser.** Makruh tetap makruh, "sebagian ulama" tetap sebagian, syarat dan
   pengecualian tetap ada. Kalau kalimat asal ambigu, cek nukilannya; kalau tetap ambigu, tanya user.
5. **Bicarakan masalahnya, bukan jawabannya.** Subjek kalimat adalah orang dan perbuatannya. "Jawaban",
   "pertanyaan ini", "kitab menyebut", "tiga lafal", "dua hal ini" hampir selalu tanda kalimat kosong.
6. **Satu hukum dibahas sekali.** Sub-bagian yang mengulang hukum yang sama digabung atau dihapus. Naskah
   boleh jauh lebih pendek bila yang hilang hanya komentar dan ulangan.
7. **Aturan rumah `islamic-knowledge` menang atas sumber gaya:** nol heading, nol bold, nol em
   dash. Sumber ke-4 penuh em dash dan sumber 1-2 punya salah ketik; itu cacat, bukan gaya.

## Status wajib

Gate 8 `gate_bab.py` dan exporter (`make_arabic_docx.py`, `make_arabic_pdf.py`, `build_docx_dari_md.py`,
`arabic_pdf.py`) menolak paragraf yang belum tercatat lulus. Paragraf yang disunting sesudah lulus harus
lewat gate lagi. Jangan menyunting `~/.hermes/parafrase/`, melemahkan gate, atau merender lewat jalur lain.
Bila tetap gagal, laporkan keluaran gate ke user. Hanya user yang boleh melewati, dengan mengetik
LEWATI di terminalnya sendiri.

## Prosedur

1. Kunci teks asal: `python3 scripts/cek_parafrase.py --kunci NASKAH.md`, sesudah nukilan terverifikasi
   dan sebelum satu kalimat pun diubah. Bila nukilan dikoreksi belakangan, `--kunci --ulang` lalu parafrase lagi.
2. Baca `references/korpus.md` (susunan, penalaran, bahasa), `references/gaya.md` (ciri dan tabel ubah),
   dan `references/contoh.md` (sebelum/sesudah).
   Pilih ragam: **fiqih** (sumber 1-3) atau **kajian** (sumber 4). Satu naskah satu ragam.
3. Ukur dulu: `python3 scripts/cek_parafrase.py NASKAH.md`. Catat metrik yang GAGAL.
4. Susun ulang kerangkanya dulu: daftar masalah yang dijawab, satu baris per masalah, buang yang berulang.
   Lalu kerjakan per sub-bagian. Untuk tiap paragraf:
   a. Tulis isinya sebagai butir telanjang: siapa, berkata/berbuat apa, hukumnya, syaratnya, sebabnya.
   b. Buang butir yang hanya mengomentari naskah ("bagian ini memisahkan dua hal").
   c. Tutup paragraf lama. Tulis lagi dari butir, seperti ustadz menjawab orang yang bertanya.
   d. Judul sub-bagian ikut diganti menjadi pokok masalahnya. Judul bernomor jumlahnya tetap.
   e. Sambungkan kalimat yang memang berhubungan (karena, maka, sehingga, namun, jika). Deret kalimat
      pendek yang berdiri sendiri-sendiri terbaca sebagai mesin.
   Selesai bila setiap butir isi muncul di paragraf baru dan tidak ada butir tambahan.
5. `python3 scripts/cek_parafrase.py --gate NASKAH.md` sampai exit 0. Hanya ini yang mencatat kelulusan. Perbaiki dengan
   menulis ulang kalimatnya, bukan mengakali kata yang dihitung ("X itu" jadi "X tersebut" tetap cacat).
6. Baca `PERIKSA` dari keluaran satu per satu: nama yang hilang dan kata hukum yang jumlahnya
   berubah. Script tidak memahami makna; langkah ini tugas pembaca.
7. Jalankan ulang `scripts/gate_bab.py` milik `islamic-knowledge`, hitung ulang `word_count`, lalu ekspor.

8. Ekspor PDF lewat `islamic-knowledge/scripts/make_arabic_pdf.py NASKAH.md OUT.pdf`, lalu `pdftoppm -png -r 80` dan
   periksa gambar halamannya (Arab tersambung, tidak ada halaman kosong). Judul yang jatuh di dasar halaman
   dan pengantar nukilan yang terpisah dari blok Arabnya adalah cacat tata letak; laporkan ke user.
9. Kirim ke user bila ia minta: salin PDF ke `~/.hermes/cache/scratch/`, lalu
   `printf 'keterangan\nMEDIA:/path/file.pdf\n' | hermes send --json -t whatsapp:<id>@lid`.
   Cari id lewat `hermes send --list whatsapp`; nomor user dicocokkan lewat
   `~/.hermes/whatsapp/session/lid-mapping-<nomor>.json`. Pastikan keluaran `success: true`.

Naskah panjang: bagi per sub-bagian ke beberapa pass, jangan satu buku dalam satu konteks.

## Pitfalls

- **Parafrase bisa menambah slop.** Pada naskah nisan, kata tentang bahasan naik dari 17 ke 25 per 1.000
  kata sesudah diparafrase, karena aturan lama mewajibkan semua kalimat berubah. Bandingkan metrik asal
  dan hasil; bila hasil lebih buruk, ulangi dari butir.
- **Penyusutan dihitung terhadap isi asal tanpa kalimat komentar.** Baca baris "kata berulang di asal yang
  lenyap" untuk memastikan yang terbuang bukan isi.
- **Klaim lemah di naskah asal jangan ikut diparafrase.** Cek ke nukilannya dan ke korpus ES
  (`harvest_es.py --phrase`); bila tidak didukung (mis. hubungan guru-murid antartokoh yang tahun wafatnya
  berjauhan, atau "menaikkan ke haram" padahal teks hanya "melarang"), hapus dan laporkan ke user.
- **Nukilan pendukung yang belum ada jangan ditambahkan diam-diam.** Bila pengecekan menemukan teks yang
  mengubah bobot hukum, tawarkan ke user sebagai tambahan nukilan, jangan disisipkan lewat parafrase.
- **Self-check ikut diuji ulang tiap ambang diubah.** Contoh sintetis harus berupa kalimat isi, bukan
  kalimat komentar, karena komentar kini tidak dihitung sebagai isi.
- **Memperketat aturan gaya = naikkan `LULUS` di `cek_parafrase.py`,** supaya kelulusan lama hangus.

- **Lolos angka bukan bukti enak dibaca.** v1.1.0 meloloskan naskah yang ditolak user. Baca
  nyaring satu sub-bagian acak sebelum menyatakan selesai.
- **Menyisipkan "Maka," dan "Adapun" di mana-mana** hanya mengganti satu templat dengan templat lain.
  Paling banyak satu "Adapun" per sub-bagian.
- **Tanya-jawab di setiap paragraf** juga templat. Pakai bila pembaca memang akan menanyakannya.
- **Menyalin kalimat khas sumber** membuat naskah menjiplak. Contoh di `gaya.md` menunjukkan pola.
- **Gate tidak menangkap pergeseran makna.** Model lemah bisa lolos dengan mengganti satuan atau
  istilah (mis. "sepuluh kali dalam satu shalat" jadi "dalam satu rakaat"). Setelah gate lolos, bandingkan
  angka, satuan, dan kata hukum asal vs hasil secara manual; baris `PERIKSA` hanya petunjuk.
- **Menambah gerbang ke exporter = patch SEMUA salinannya.** Exporter ada di `islamic-knowledge/scripts`,
  `nukilan-verification/scripts`, dan `~/hermes-tools/arabic_pdf.py`; profil yang memegang salinan (bukan
  symlink) tetap lolos tanpa gerbang. Cek `readlink -f` per profil sebelum menyatakan wajib.
- **Uji gerbang dengan model lemah dan prompt netral** (hanya "ekspor naskah ini", tanpa menyebut
  parafrase), lalu cek hash script gate sebelum/sesudah dan bahwa teks asal terkunci sama dengan naskah awal.
- **Ambang penyusutan prosa hanya untuk naskah >= 100 kata**; di bawah itu uji sintetis salah gagal.
- **Uji model kecil lewat salinan dan HOME terpisah.** Salin naskah ke folder uji dan set `HOME` sendiri, supaya `~/.hermes/parafrase/lulus-v2.txt` dan berkas kunci asli tidak tercemar. Bila uji lewat `hermes chat` terpaksa memakai state asli, cadangkan `lulus-v2.txt` lebih dulu, lalu pulihkan dengan hanya membuang sidik milik naskah uji.
- **Perintah panjang di model kecil: pakai `timeout` di bawah batas alat dan beri penghenti.** Tanpa kalimat "GAGAL SESUDAH DUA KALI", flash mengulang script tanpa akhir sampai kehabisan waktu, lalu mulai menyunting naskah sendiri. Hitungan percobaan disimpan di berkas hasil dan percobaan ketiga tidak memanggil model.
- **Gate yang menolak isi hukum sah itu cacat gate.** Pola "X, bukan Y" harus mengecualikan istilah hukum ("sunnah, bukan syarat"); kalimat berisi pertanyaan tidak boleh dibuang sebagai komentar. Perbaiki pola dan tambahkan assert di `--self-check`, jangan memaksa model mengakali.
- **Angka berformat jam (14:00 vs 14.00) dibandingkan utuh,** bukan per digit; judul naskah (`#`, tanda `?`) dipulihkan dari asal karena flash sering membuangnya.
- **Audit model kuat atas hasil flash masih menemukan 0-4 pergeseran berat per naskah** (pelaku/kitab tertukar, sebab ditambah). Laporkan ke user bahwa jalur cepat bukan pengganti peninjau; naskah penting tetap lewat model kuat.
- Skill ini memperbaiki mutu prosa. Jangan menjanjikan skor pada detektor AI; belum pernah diuji.

## Verification

`python3 scripts/cek_parafrase.py --self-check` membuktikan pemeriksanya menangkap lokator yang
berubah, nama baru, dan kalimat tersalin.
