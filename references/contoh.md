# Contoh: sebelum dan sesudah

Diambil dari `islamic-knowledge/writing-style/20261120_batas-gerakan-shalat-4-madzhab.md`, bagian 1-3.
Blok Arab, terjemahan, dan lokator tidak ditampilkan karena tidak berubah. Hasil utuhnya lolos
`cek_parafrase.py`: 14 unsur terkunci sama persis, tidak ada kalimat tersalin, prosa menyusut 15%.
Variasi panjang kalimatnya masih di bawah sumber (0,55-0,63), jadi ini contoh kerja, bukan contoh emas.

## 1. Metafora dibuang, dua macam gerakan langsung disebut. Contohnya semua dari naskah asal.

Sebelum:

> Sebelum angka dibicarakan, dua pembeda harus berdiri tegak. Pembeda pertama soal jenis gerakan: apakah gerakan itu termasuk perbuatan shalat atau bukan. Mengangkat tangan saat takbiratul ihram, melipat tangan, ruku', sujud, dan berdiri kembali adalah gerakan yang menjadi bagian dari shalat itu sendiri. Membuka pintu, mengancingkan baju, membunuh kalajengking, atau mengusir orang yang lewat adalah gerakan dari luar shalat.

Sesudah:

> Gerakan orang yang shalat ada dua macam. Pertama, gerakan yang memang termasuk shalat. Contohnya takbiratul ihram dengan mengangkat tangan, melipat tangan, ruku', sujud, dan bangkit berdiri lagi. Kedua, gerakan dari luar shalat, seperti mengusir orang yang lewat, membunuh kalajengking, membuka pintu, atau mengancingkan baju.

## 2. Komentar atas kalimat an-Nawawi diganti dengan hukumnya.

Sebelum:

> Kalimat itu memberi dua kepastian dan satu kekosongan. Kepastiannya: yang banyak membatalkan, yang sedikit tidak. Kekosongannya: apa batas antara sedikit dan banyak. Kekosongan itulah yang mengisi hampir seluruh pembahasan, karena di situlah empat madzhab berbeda.

Sesudah:

> Maka, jika gerakannya banyak, shalatnya batal. Jika sedikit, tidak batal. Lalu berapa yang disebut banyak? Di sinilah empat madzhab berbeda pendapat, dan hampir seluruh pembahasan kita berkisar pada pertanyaan ini.

## 3. Pertanyaan pembaca ditulis sebagai pertanyaan.

Sebelum:

> Perbedaan istilah ini punya akibat praktis. Orang yang bertanya apakah gerakan membatalkan memakai kata yang paling luas maknanya, sementara kitab yang menjawab memakai kata yang lebih sempit. Karena itu penting memastikan lebih dulu apakah yang dimaksud adalah gerakan anggota badan, perbuatan yang disengaja, atau perbuatan yang punya bentuk tersendiri. Tanpa pemisahan ini, jawaban dari satu madzhab akan dipakai untuk pertanyaan yang sebenarnya milik madzhab lain.

Sesudah:

> Apa pengaruhnya? Orang bertanya, apakah gerakan membatalkan shalat? Kata gerakan di sini maknanya luas sekali, sedangkan kitab yang menjawabnya memakai istilah yang lebih sempit. Maka tanyakan dulu maksudnya. Apakah gerakan anggota badan? Apakah yang disengaja saja? Atau yang punya bentuk tersendiri? Jika tidak, jawaban satu madzhab bisa dipakai untuk masalah yang dibahas madzhab lain.

## 4. Draf pertama berbunyi "tidak boleh berbicara". Naskah asal hanya mengatakan "bukan tempat bicara", jadi draf itu menggeser hukum dan ditolak walau lolos script.

Sebelum:

> Dalil kelima, penegasan bahwa shalat bukan tempat bicara.

Sesudah:

> Kelima, Nabi menegaskan bahwa shalat bukan tempat untuk berbicara,

## 5. Dua antitesis hilang, sebab-akibatnya tetap.

Sebelum:

> Lima dalil ini menghasilkan satu pola. Perbuatan yang lazim dinilai banyak ternyata terjadi dalam shalat Nabi, dan tidak ada satu pun riwayat yang menetapkan angka tiga sebagai batas. Karena itu, ketika empat madzhab menetapkan batas, mereka bergerak dari dalil ke kaedah, bukan dari dalil ke angka. Ketiadaan angka dalam dalil bukan kelemahan, melainkan sebab mengapa batasnya dirumuskan dengan ukuran yang bisa berbeda-beda.

Sesudah:

> Dari lima dalil ini, kita mengetahui bahwa Nabi pernah melakukan gerakan yang biasanya dianggap banyak ketika shalat. Tidak ada satu riwayat pun yang membatasinya dengan tiga gerakan. Maka para ulama empat madzhab merumuskan batasnya dengan kaedah. Karena dalilnya tidak menyebut angka, ukuran yang mereka pakai pun bisa berbeda-beda.

## 6. Pasangan koreksi user (nisan kubur, 24-12-2026)

User menyunting draf AI: 24 dari 36 kalimat dibiarkan, sisanya diubah atau dibuang. Yang ia lakukan:
membuang "Jawaban singkat untuk pertanyaan ini" dan "Jawaban yang jujur mengaku batas", mengganti
"Kitab menyebut" jadi "Para ulama menyebut", "Tegaskan" jadi "Kami tegaskan", dan membuang hitungan di
judul. Suntingannya petunjuk arah, bukan batas atas: versi itu pun masih gagal di empat metrik baru.

Draf AI:

> Tegaskan lebih dahulu bahwa berkunjung ke kubur bukan perkara terlarang. Para ulama menilai makruh cara yang disisipkan ke dalam kunjungan. Dua hal ini berdiri sendiri. Menyatukan keduanya membuat jawaban terasa menolak ziarah.

Hasil v1.2.0:

> Adapun ziarahnya sendiri tetap dituntunkan. Peziarah berdiri dengan adab, mengucapkan salam, lalu mendoakan penghuni kubur.

Naskah utuh: `islamic-knowledge/writing-style/20261224_hukum-mengusap-mencium-nisan-syafii.md`.
