#!/usr/bin/env python3
"""Parafrase naskah memakai model murah yang suka mengarang. Stdlib saja.

    parafrase_murah.py NASKAH.md            kunci, parafrase per paragraf, tulis di tempat, lalu gate
    parafrase_murah.py --dari-asal NASKAH.md   ulangi dari teks asal yang terkunci
    parafrase_murah.py --self-check

Model hanya menerima paragraf prosa bernomor. Baris Arab, terjemahan, dan lokator tidak pernah ia tulis;
kode yang menaruhnya kembali. Tiap paragraf dibandingkan dengan asalnya; yang tetap gagal sesudah
beberapa percobaan DIKEMBALIKAN ke teks asal dan dilaporkan. Menjalankan ulang berarti melanjutkan
paragraf yang belum beres.

Env: PARAFRASE_MODEL, PARAFRASE_EFFORT (none|low), PARAFRASE_URL, LITELLM_API_KEY (atau ~/.config/jev/key).
Exit 0 = gate lolos; paragraf yang tetap teks asal disebut di laporan. Exit 1 = belum lolos.
ponytail: pemeriksa makna = kode (hukum, sangkalan, nama, angka, kata asing) + model yang sama sebagai saksi. Keduanya bisa luput:
pada paragraf uji, saksi meluputkan 1 dari 11 kesalahan nyata.
"""
import contextlib
import io
import json
import os
import random
import re
import sys
import threading
import time
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cek_parafrase as C  # noqa: E402

URL = os.environ.get("PARAFRASE_URL", "http://127.0.0.1:20128/v1/chat/completions")
MODEL = os.environ.get("PARAFRASE_MODEL", "ai-hub/deepseek-v4.1-flash")
EFFORT = os.environ.get("PARAFRASE_EFFORT", "low")
COBA = 4
ANGGARAN = int(os.environ.get("PARAFRASE_DETIK", "420"))  # di bawah batas 600 detik terminal
MULAI = time.time()
JALUR = threading.Semaphore(12)

SISTEM = """Kamu menyunting naskah fiqih berbahasa Indonesia. Tulis ulang tiap paragraf bernomor supaya terbaca seperti tulisan ustadz yang menjawab orang bertanya.

ATURAN
1. Isi harus sama. Jangan menambah nama, angka, dalil, contoh, alasan, atau hukum. Jangan membuang nama, hukum, syarat, atau pengecualian.
2. Kata hukum tetap: makruh tetap makruh, haram tetap haram, "sebagian" tetap "sebagian". Istilah Arab latin tetap persis, jangan diterjemahkan atau diganti.
3. Subjek kalimat adalah orang atau perbuatannya, bukan "jawaban", "pertanyaan", "pembahasan", "kitab", "lafal", "nukilan", "kalimat".
4. Buang kalimat yang hanya mengomentari tulisan. Jangan menghitung isi ("tiga perbuatan", "dua hal").
5. Sambungkan kalimat yang berhubungan dengan karena, maka, sehingga, namun, jika, sedangkan. Kalimat pendek boleh bercampur kalimat panjang.
6. Jangan memakai "X itu" berulang, "bukan X melainkan Y", "Yang ... adalah", titik dua di tengah kalimat, atau tanda pisah panjang.
7. Kalimat yang sudah wajar biarkan.
8. Paragraf bertanda (JUDUL) dijawab dengan judul pendek tanpa titik.
9. Paragraf bertanda (PENGANTAR) mengantar kutipan sesudahnya. Kalimat terakhirnya tetap menyebut siapa yang berkata dan nama kitabnya, diakhiri koma.

FORMAT
Jawab setiap nomor, urut, satu paragraf per nomor, diawali [nomor]. Jika seluruh paragraf hanya komentar tanpa isi, tulis [nomor] HAPUS. Tidak ada teks lain.

CONTOH
Asal:
[1] (JUDUL) Empat lafal dan tiga perbuatan
[2] Kitab menyebut kubur lalu menyambungkannya dengan tabut. Karena itu menyentuh tabut ikut kena hukum serupa. Jawaban yang jujur mengaku batas.
[3] (PENGANTAR) Kalimat itu memberi dua kepastian. Gerakan yang banyak membatalkan shalat, yang sedikit tidak. Imam an-Nawawi merumuskan pemisahan itu dengan tegas dalam al-Majmu':
[4] Bagian berikut menutup ketiganya satu per satu.
Jawaban:
[1] Perbuatan yang dimaksud
[2] Hukum ini berlaku pula untuk tabut yang ada di atas kubur, sehingga menyentuhnya sama hukumnya.
[3] Jika gerakannya banyak, shalatnya batal. Jika sedikit, tidak batal. Imam an-Nawawi menjelaskan dalam al-Majmu',
[4] HAPUS"""

# akar kata hukum: muncul atau lenyapnya salah satu dianggap mengubah hukum
HUKUM = {
    "haram": r"haram", "makruh": r"makruh", "wajib": r"wajib", "sunnah": r"sunnah|sunah|mustahab|dianjurkan",
    "mubah": r"mubah", "halal": r"halal", "boleh": r"boleh", "larang": r"larang", "batal": r"batal",
    "sah": r"\b(?:tidak )?sah(?:nya)?\b", "bid'ah": r"bid'?ah", "syirik": r"syirik", "kafir": r"kafir|kufur",
    "sepakat": r"sepakat|ijma'?", "sebagian": r"\bsebagian\b", "mayoritas": r"mayoritas|jumhur|kebanyakan",
    "kecuali": r"kecuali", "dha'if": r"dha'?if|lemah", "shahih": r"shahih|sahih",
}
BILANGAN = r"\b(?:dua|tiga|empat|lima|enam|tujuh|delapan|sembilan|sepuluh|sebelas|\w+ belas|\w+ puluh|seratus|seribu)\b"
IMBUHAN = re.compile(r"^(?:memper|menye|meng|meny|mem|men|peng|peny|pem|pen|ber|ter|per|di|ke|se|me|pe)")
AKHIRAN = re.compile(r"(?:kannya|annya|inya|kan|nya|lah|an|i)$")
UMUM = set("""adalah adapun agar akan akhirnya antara apabila apakah artinya bagaimana bahkan bahwa baik begitu
berarti berkata berikut berlaku bersabda beliau bila bisa contohnya cukup dahulu dalam dapat dari demikian dengan
dijelaskan disebut disebutkan hal hanya hendaknya hukum hukumnya ialah ini itu jadi jangan jika juga justru kalau
kami karena karenanya kata kemudian kepada kita lain lagi lalu maka maksudnya masih melakukan memang mengapa
mengatakan menjelaskan menyebut menyebutkan menurut mereka merupakan misalnya namun oleh orang pada padahal para
pernah perbuatan pula pun saja salah sama sampai sangat sebab sebagai sebagaimana sebelum sedangkan sehingga seorang
seperti seseorang sesudah setelah sudah supaya tanpa telah tentang terhadap termasuk ternyata tersebut tetap tetapi
tidak ulama untuk walaupun yaitu yakni yang""".split())


def akar(w):
    w = w.lower().replace("\u2019", "'")
    a = AKHIRAN.sub("", IMBUHAN.sub("", w))
    return a if len(a) >= 3 else w


def isi_kata(t):
    return {akar(w) for w in C.KATA.findall(t) if len(w) > 3 and w.lower() not in UMUM}


def mirip(a, kumpulan):
    """Awalan sama 4 huruf cukup: imbuhan Indonesia meluluhkan huruf pertama, jadi buang juga satu huruf."""
    return a in kumpulan or any(a[:4] == k[:4] or a[1:5] == k[1:5] or a[:4] == k[1:5] or a[1:5] == k[:4]
                                for k in kumpulan if len(k) > 3 and len(a) > 3)


def nama_dok(bs):
    """Nama yang dikenal di naskah; dipakai untuk nama di awal kalimat dan di judul."""
    return {w for w in C.nama([p for p in C.prosa(bs) if re.search(r"[.?!:,]$", p)]) if len(w) > 2}


def polaritas(t):
    """{(hukum, disangkal?)}: menangkap 'tidak haram' yang berubah jadi 'haram'."""
    out = set()
    for h, p in HUKUM.items():
        if h in ("kecuali", "sebagian", "mayoritas"):  # bukan vonis; arahnya diperiksa saksi
            continue
        for m in re.finditer(p, t, re.I):
            depan = re.split(r"[.,;:?!]", t[:m.start()])[-1].split()[-4:]
            sangkal = any(w.lower() in ("tidak", "bukan", "bukanlah", "belum", "tanpa", "jangan", "tak") for w in depan)
            out.add((h, sangkal or m.group(0).lower().startswith("tidak")))
    return out


SARAN = {
    "antitesis": "tulis dua kalimat, mis. 'Hukumnya sunnah. Ia tidak menjadi syarat sah.'",
    "pembuka 'Yang ... adalah'": "mulai dari pelakunya, mis. 'Para ulama melarang ...'",
    "titik dua pengumuman": "ganti titik dua dengan 'yaitu' atau pecah kalimatnya",
    "ketiganya/semuanya": "sebut bendanya",
    "penunjuk 'X itu'": "sebut bendanya atau buang 'itu'",
    "metafora ruang": "pakai kata biasa",
    "em dash": "ganti dengan koma atau titik",
}


def gaya(asal, hasil, jenis=""):
    """Kesalahan gaya: diminta diperbaiki, tetapi tidak membatalkan paragraf yang maknanya benar."""
    if jenis == "JUDUL" or hasil.strip().upper().rstrip(".") == "HAPUS":
        return []
    e = [f"kalimat ini membicarakan tulisan, bukan masalahnya: \"{k[:90]}\"" for k in C.kalimat([hasil]) if C.komentar(k)]
    for g, (p, _b) in C.GAYA.items():
        m = re.search(p, hasil, re.M)
        if m and g not in ("naskah/kitab jadi subjek", "kata tentang bahasan", "menghitung isi", "menyebut naskah sendiri",
                           "penunjuk 'X itu' + 'X tersebut'"):
            e.append(f"hindari pola {g}: \"{m.group(0)[:60]}\"; {SARAN.get(g, '')}")
    lama = C.ngram(asal)
    salin = [k for k in C.kalimat([hasil]) if C.ngram(k) & lama]
    if len(salin) > len(C.kalimat([hasil])) / 2:
        e.append(f"terlalu mirip asal, susun ulang kalimat ini dengan urutan lain: \"{salin[0][:90]}\"")
    return e


def periksa(asal, hasil, konteks, jenis="", kenal_nama=frozenset()):
    """Kesalahan MAKNA hasil terhadap asal. Kosong berarti boleh dipakai."""
    e, inti = [], " ".join(k for k in C.kalimat([asal]) if not C.komentar(k))
    if hasil.strip().upper().rstrip(".") == "HAPUS":
        isi = C.nama([asal]) or {w for w in C.KATA.findall(asal) if w in kenal_nama} or re.findall(r"\d+", asal) or [h for h, p in HUKUM.items() if re.search(p, inti, re.I)]
        if jenis or isi or len(inti.split()) > 12:
            return ["paragraf ini punya isi, jangan dihapus"]
        return []
    if not C.LATIN.search(hasil):
        return ["kosong"]
    if Counter(C.ARAB_RUN.findall(asal)) != Counter(C.ARAB_RUN.findall(hasil)):
        e.append("teks Arab di dalam paragraf harus sama persis: " + " | ".join(C.ARAB_RUN.findall(asal)))
    ka, kh = ([x for x in C.KURUNG.findall(t) if re.search(r"\d", x)] for t in (asal, hasil))
    if Counter(ka) != Counter(kh):
        e.append("isi kurung harus sama persis: " + " ".join(ka or ["tidak boleh ada"]))
    da, dh = (Counter(re.findall(r"\d+(?:[.:/]\d+)*", t)) for t in (asal, hasil))  # 14:00 bukan 14.00
    if da.keys() != dh.keys():
        e.append(f"angka berubah: {sorted(da.keys() ^ dh.keys())}")
    ba, bh = ({x.lower() for x in re.findall(BILANGAN, t, re.I)} for t in (asal, hasil))
    if bh - ba:
        e.append(f"bilangan ini tidak ada di asal: {sorted(bh - ba)}")
    lat = lambda t: {w.lower().replace("\u2019", "'") for w in C.KATA.findall(t)}
    sebut = lambda t: {w for w in C.KATA.findall(t) if w in kenal_nama}
    baru = {w for w in C.nama([hasil]) | sebut(hasil) if w.lower().replace("\u2019", "'") not in lat(asal)}
    if jenis == "JUDUL":  # judul asal sering Berhuruf Kapital Semua
        baru = {w for w in baru if w in kenal_nama}
    if baru:
        e.append(f"nama ini tidak ada di paragraf asal: {sorted(baru)}")
    wajib_ada = sebut(asal) if jenis == "JUDUL" else C.nama([inti]) | sebut(inti)
    hilang = {w for w in wajib_ada if w.lower().replace("\u2019", "'") not in lat(hasil)}
    if hilang:
        e.append(f"nama ini hilang: {sorted(hilang)}")
    for h, p in HUKUM.items():
        di_asal, di_inti, di_hasil = (bool(re.search(p, t, re.I)) for t in (asal, inti, hasil))
        if di_hasil and not di_asal:
            e.append(f"kata '{h}' tidak ada di asal")
        elif di_inti and not di_hasil:
            e.append(f"kata '{h}' hilang")
    for h, sangkal in polaritas(hasil) - polaritas(asal):
        if any(x == h for x, _s in polaritas(asal)):
            e.append(f"'{h}' di asal {'tidak ' if sangkal else ''}disangkal, di jawaban {'' if sangkal else 'tidak '}disangkal")
    neg = lambda t: len(re.findall(r"\b(?:tidak|bukan|belum|tanpa|jangan|tak)\b", t, re.I))
    if bool(neg(inti)) and not neg(hasil):
        e.append("pengingkaran (tidak/bukan/tanpa) hilang")
    if neg(hasil) and not neg(asal):
        e.append("pengingkaran (tidak/bukan/tanpa) ditambahkan")
    sumber = isi_kata(asal + " " + konteks)
    for k in C.kalimat([hasil]):
        ks = isi_kata(k)
        asing = {w for w in ks if not mirip(w, sumber)}
        if len(asing) >= 3 and len(asing) > 0.4 * len(ks):
            e.append(f"isi baru yang tidak ada di asal: \"{k[:90]}\"")
    if not jenis.startswith("JUDUL"):
        n = len(hasil.split())
        if n > 1.3 * len(asal.split()) + 5:
            e.append("terlalu panjang dibanding asal")
        if n < max(0.45 * len(inti.split()), 0.4 * len(asal.split()) if len(asal.split()) > 30 else 0):
            e.append("terlalu pendek, ada isi yang hilang")
    elif len(hasil.split()) > 12 or hasil.rstrip().endswith("."):
        e.append("judul harus pendek dan tanpa titik")
    return e


SAKSI = """Kamu pemeriksa naskah fiqih yang teliti. Tiap nomor berisi ASAL dan BARU. BARU adalah tulisan ulang dari ASAL.

Periksa BARU kalimat demi kalimat. Untuk tiap kalimat, cari padanannya di ASAL, lalu tanyakan:
1. PELAKU: apakah orang yang berkata, menilai, atau berbuat masih sama? Kalimat pasif di ASAL tidak boleh diberi pelaku baru.
2. CAKUPAN: apakah yang dikenai hukum masih sama? "mengusap dan mencium" tidak boleh menjadi "mencium" saja. "boleh sebelum hari ketujuh" tidak boleh menjadi "boleh" saja.
3. HUBUNGAN: apakah karena, sehingga, padahal, sedangkan, kecuali menghubungkan hal yang sama seperti di ASAL? Sebab baru dan pertentangan baru itu salah.
4. HUKUM: apakah hukum, syarat, pengecualian, dan sangkalannya sama?
5. SUMBER: apakah kitab atau ulama yang dirujuk untuk tiap pernyataan sama?
6. BAHASA: apakah tiap kalimat BARU lengkap dan bisa dipahami tanpa membaca ASAL? Kalimat tanpa subjek dan "-nya" yang tidak jelas rujukannya itu salah.

Yang BOLEH: sinonim dan urutan lain; kalimat digabung atau dipecah; kalimat aktif menjadi pasif; kata ganti diganti dengan benda yang dimaksudnya; "kitab madzhab X menyebut" menjadi "madzhab X" atau "ulama X"; dan membuang kalimat yang hanya mengomentari tulisan ("ada tiga hal", "jawaban yang jujur ...").

Format, satu baris per nomor, tanpa teks lain:
[nomor] SAMA
[nomor] BEDA: kutip bagian BARU yang salah, lalu yang benar menurut ASAL"""


def saksi(pasangan):
    """{nomor: alasan} untuk pasangan (asal, baru) yang dinilai berubah maknanya.

    Satu paragraf per panggilan. Diperiksa delapan sekaligus, model yang sama meluputkan 11 dari 11 kesalahan nyata.
    """
    def satu(n):
        a, b = pasangan[n]
        t = panggil([{"role": "system", "content": SAKSI}, {"role": "user", "content": f"[1]\nASAL: {a}\nBARU: " + (
            "(paragraf ini dihapus; SAMA hanya jika ASAL tidak memuat hukum, contoh, atau batas cakupan apa pun)"
            if b == "HAPUS" else b)}])
        return n, urai(t).get(1, "tidak dijawab pemeriksa")
    with ThreadPoolExecutor(8) as ex:  # dua suara: satu suara saja hasilnya naik turun 7-10 dari 11
        return {n: v for n, v in ex.map(satu, [n for n in pasangan for _ in range(2)]) if not v.upper().startswith("SAMA")}


def panggil(pesan):
    kunci = os.environ.get("LITELLM_API_KEY") or (Path.home() / ".config/jev/key").read_text().strip()
    b = {"model": MODEL, "messages": pesan, "max_tokens": 8000, "temperature": 0.3, "stream": False,
         "reasoning_effort": EFFORT}
    for i in range(6):
        try:
            r = urllib.request.Request(URL, data=json.dumps(b).encode(), headers={
                "Content-Type": "application/json", "Authorization": "Bearer " + kunci})
            with JALUR, urllib.request.urlopen(r, timeout=90) as f:
                d = json.JSONDecoder().raw_decode(f.read().decode().lstrip())[0]  # 9router menempel "data: [DONE]"
            return d["choices"][0]["message"].get("content") or ""
        except Exception as x:
            if getattr(x, "code", 0) in (400, 401, 403, 404) or i == 5:
                raise
            time.sleep(min(3 * 2 ** i, 30) + random.random() * 3)


def urai(teks):
    out = {}
    for m in re.finditer(r"^\s*\[(\d+)\]\s*(.*?)(?=^\s*\[\d+\]|\Z)", teks, re.S | re.M):
        t = " ".join(m.group(2).split())
        out[int(m.group(1))] = re.sub(r"^\((?:JUDUL|PENGANTAR)\)\s*", "", t)
    return out


def rapikan(t, jenis, asal=""):
    t = re.sub(r"\s*\u2014\s*|\s+--\s+", ", ", t.replace("**", "")).strip()
    if jenis == "PENGANTAR":
        t = re.sub(r"[\s.:,;]+$", "", t) + ","
    elif jenis == "JUDUL":
        t = re.sub(r"^#+\s*|[\s.:]+$", "", t)
        if asal.rstrip().endswith("?") and not t.endswith("?"):
            t += "?"
    return t


def bagi(baris_mentah, kenal):
    """Butir = (indeks baris, jenis, awalan, teks). Dikelompokkan sampai sekitar 350 kata per permintaan."""
    tubuh = C.baris("\n".join(baris_mentah))
    prosa, butir, sisa = set(C.prosa(tubuh)), [], Counter(tubuh)
    fm = baris_mentah[:1] == ["---"]
    for i, b in enumerate(baris_mentah):
        if fm:
            fm = not (i and b == "---")
            continue
        awal = re.match(r"\s*(?:#+\s+)?(?:\d{1,2}\.\s+(?=[^.?!]*\??\s*$))?", b).group(0)
        t = b.strip()
        inti = re.sub(r"^\s*(?:#+|>|!)\s+", "", b).strip()
        if not t or not sisa[inti]:
            continue
        sisa[inti] -= 1
        judul = bool(C.JUDUL.match(inti)) or t.startswith("#") or (inti in prosa and not re.search(r"[.?!:,;)\"]$", inti)
                                              and len(inti.split()) <= 14)
        if not (judul or inti in prosa) or C.RUMUS.match(inti) or (inti in prosa and C.sidik(inti) in kenal):
            continue
        if judul and not butir:  # judul naskah
            continue
        n = next((x for x in baris_mentah[i + 1:] if x.strip()), "")
        jenis = "JUDUL" if judul else "PENGANTAR" if n and C.blok_arab(n) and t[-1] in ":," else ""
        butir.append((i, jenis, awal if judul else "", b[len(awal):].strip() if judul else t))
    kel, kata = [[]], 0
    for x in butir:
        if kel[-1] and (kata > 350 or (x[1] == "JUDUL" and kata > 150)):
            kel.append([])
            kata = 0
        kel[-1].append(x)
        kata += len(x[3].split())
    return [[x] for k in kel for x in k]  # satu paragraf per jalur: lebih cepat dan lebih teliti


def konteks_dari(baris_mentah, i):
    """Terjemahan nukilan terdekat: boleh dirujuk, tidak boleh ditulis ulang."""
    dekat = [b.strip() for b in baris_mentah[max(0, i - 8):i + 9] if b.strip()[:1] in tuple(C.KUTIP)]
    return " ".join(dekat)


def pangkas(t, jenis):
    """Buang kalimat komentar yang tidak memuat hukum, nama, atau angka. Hasilnya tetap dinilai saksi."""
    ks = re.split(r"(?<=[.!?])\s+", t)
    kosong = lambda k: (C.komentar(k) and len(k.split()) <= 12 and ":" not in k and not C.nama([k]) and not re.search(r"\d", k)
                        and not any(re.search(p, k, re.I) for p in HUKUM.values()))
    sisa = [k for i, k in enumerate(ks) if not kosong(k) or (jenis == "PENGANTAR" and i == len(ks) - 1)]
    return " ".join(sisa) if sisa and jenis != "JUDUL" else t


# metrik gate -> potongan pesan gaya() yang menyebabkannya
SEBAB = {"naskah/kitab jadi subjek": "membicarakan tulisan", "kata tentang bahasan": "membicarakan tulisan",
         "menghitung isi": "membicarakan tulisan", "menyebut naskah sendiri": "membicarakan tulisan",
         "tersalin": "terlalu mirip", "penunjuk 'X itu' + 'X tersebut'": "penunjuk 'X itu'"}


def penyebab(laporan):
    m = re.search(r"PUTUSAN: GAGAL \((.*)\)", laporan)
    return [SEBAB.get(x, f"pola {x}") for x in m.group(1).split(", ")] if m else []


def kerjakan_aman(kel, mentah, kenal_nama):
    """Gangguan jaringan hanya mengenai paragrafnya; tanpa putusan saksi, paragraf tetap teks asal."""
    try:
        return kerjakan(kel, mentah, kenal_nama)
    except Exception as x:
        if getattr(x, "code", 0) in (400, 401, 403, 404):
            raise  # salah konfigurasi: berhenti, jangan diulang untuk tiap paragraf
        return {}, {n: ([f"panggilan model gagal: {x!r}"[:200]], "") for n in range(1, len(kel) + 1)}


def kerjakan(kel, mentah, kenal_nama):
    """(hasil, gagal). Kandidat dipakai bila maknanya lolos kode dan saksi; sisa gaya diperbaiki selagi ada jatah."""
    salah, tolak, terbaik = {n: [] for n in range(1, len(kel) + 1)}, {}, {}
    for putaran in range(COBA):
        if putaran and time.time() - MULAI > ANGGARAN:
            break
        minta = "\n".join(f"[{n}] {'(' + kel[n - 1][1] + ') ' if kel[n - 1][1] else ''}{kel[n - 1][3]}" for n in salah)
        ctx = " ".join(dict.fromkeys(konteks_dari(mentah, kel[n - 1][0]) for n in salah))[:3000]
        isi = (f"Kutipan di sekitarnya, hanya untuk dipahami, jangan ditulis ulang:\n{ctx}\n\n" if ctx else "") + "Asal:\n" + minta
        catatan = [f"[{n}] jawabanmu sebelumnya: {tolak[n]}\n    salah karena: " + "; ".join(e) for n, e in salah.items() if e]
        if catatan:
            isi += "\n\nPerbaiki kesalahan ini:\n" + "\n".join(catatan)
        jawab = urai(panggil([{"role": "system", "content": SISTEM}, {"role": "user", "content": isi + "\n\nJawaban:"}]))
        calon, baru = {}, {}
        for n in salah:
            i, jenis, _a, asal = kel[n - 1]
            t = jawab.get(n, "")
            t = "HAPUS" if t.strip().upper().rstrip(".") == "HAPUS" else rapikan(t, jenis, asal)
            tolak[n], e = t, periksa(asal, t, konteks_dari(mentah, i), jenis, kenal_nama)
            if e:
                baru[n] = e
            else:
                p = pangkas(t, jenis)
                calon[n] = p if p != t and not periksa(asal, p, konteks_dari(mentah, i), jenis, kenal_nama) else t
        ragu = saksi({n: (kel[n - 1][3], t) for n, t in calon.items() if t != kel[n - 1][3]})
        for n, t in calon.items():
            if n in ragu:
                baru[n] = ["makna berubah, " + ragu[n]]
                continue
            g = gaya(kel[n - 1][3], t, kel[n - 1][1])
            if n not in terbaik or len(g) < len(terbaik[n][1]):
                terbaik[n] = (t, g)
            if [x for x in g if not x.startswith("terlalu mirip")] or (g and not putaran):
                baru[n] = g
        salah = baru
        if not salah:
            break
    return terbaik, {n: (e, tolak.get(n, "")) for n, e in salah.items() if n not in terbaik}


HENTI = ("GAGAL SESUDAH DUA KALI. BERHENTI: jangan jalankan lagi dan jangan menyunting sendiri. "
         "Sampaikan ke user bahwa naskah belum lolos, beserta baris GAGAL di laporan.")


def jalankan(path, dari_asal=False):
    p = Path(path)
    if not C.berkas_asal(p).exists():
        C.kunci(p)
    f_asal = C.berkas_asal(p)
    f_hasil = f_asal.with_suffix(".hasil.json")  # {"teks": keluaran terakhir, "butir": {paragraf asal: [hasil, sisa gaya]}}
    asal, kini = f_asal.read_text(encoding="utf-8"), p.read_text(encoding="utf-8")
    simpan = json.loads(f_hasil.read_text(encoding="utf-8")) if f_hasil.exists() and not dari_asal else {"teks": "", "butir": {}, "kali": 0}
    if kini not in (asal, simpan["teks"]):
        if not dari_asal:
            print("BERHENTI: naskah sudah disunting di luar script ini, jadi tidak ditimpa. Tanyakan ke user. "
                  "--dari-asal mengulang dari teks asal dan menyimpan suntingan itu di *.sebelum-ulang.md")
            return 1
        p.with_suffix(".sebelum-ulang.md").write_text(kini, encoding="utf-8")
    kali = simpan.get("kali", 0) + 1
    if kali > 2 and kini == simpan["teks"]:
        print(HENTI)
        return 1
    mentah = asal.split("\n")
    kel = bagi(mentah, C.lulus() if not simpan["butir"] else set())
    kenal_nama = nama_dok(C.baris(asal))
    acuan, pakai, kembali, kode, laporan = list(mentah), {}, {}, 1, ""
    for (x,) in kel:
        if x[3] in simpan["butir"]:
            t, g = simpan["butir"][x[3]]
            pakai[x[0]] = (x, g, t)
            mentah[x[0]] = "" if t == "HAPUS" else x[2] + t
    if simpan["butir"]:
        o = io.StringIO()
        with contextlib.redirect_stdout(o):
            C.gate(p)
        sebab = penyebab(o.getvalue())
        kel = [[x] for (x,) in kel if x[0] not in pakai or any(b in y for b in sebab for y in pakai[x[0]][1])]
    print(f"model {MODEL} effort {EFFORT}: {sum(map(len, kel))} paragraf dalam {len(kel)} permintaan", flush=True)
    for _ in range(3):  # putaran berikutnya hanya untuk paragraf yang gayanya masih bermasalah
        with ThreadPoolExecutor(20) as ex:
            for k, (hasil, gagal) in zip(kel, ex.map(lambda k: kerjakan_aman(k, acuan, kenal_nama), kel)):
                for n, (t, g) in hasil.items():
                    x = k[n - 1]
                    if x[0] not in pakai or len(g) < len(pakai[x[0]][1]):
                        pakai[x[0]] = (x, g, t)
                        mentah[x[0]] = "" if t == "HAPUS" else x[2] + t
                    kembali.pop(x[0], None)
                for n, (e, _t) in gagal.items():
                    if k[n - 1][0] not in pakai:
                        kembali[k[n - 1][0]] = (k[n - 1], e)
        teks = re.sub(r"\n{3,}", "\n\n", "\n".join(mentah))
        badan = re.sub(r"\A---\n.*?\n---\n", "", teks, flags=re.S)
        teks = re.sub(r"^word_count:.*$", f"word_count: {len(badan.split())}", teks, count=1, flags=re.M)
        p.write_text(teks, encoding="utf-8")
        f_hasil.write_text(json.dumps({"teks": teks, "kali": kali, "butir": {x[3]: [t, g] for x, g, t in pakai.values()}},
                                      ensure_ascii=False), encoding="utf-8")
        o = io.StringIO()
        with contextlib.redirect_stdout(o):
            kode = C.gate(p)
        laporan = o.getvalue().split("\nWAJIB")[0]  # petunjuk menulis sendiri bukan untuk jalur ini
        sebab = penyebab(laporan)
        sisa = [x for x, g, _t in pakai.values() if any(b in y for b in sebab for y in g)] if kode else []
        sisa += [x for x, _e in kembali.values()]
        if not sisa or time.time() - MULAI > ANGGARAN:
            break
        kel = [[x] for x in sisa]
    print(laporan)
    print(f"== DIKEMBALIKAN KE ASAL: {len(kembali)} paragraf ==")
    for x, e in kembali.values():
        print(f"- {x[3][:110]}\n    ditolak: {'; '.join(e)[:300]}")
    if not kode:
        print("SELESAI" if not kembali else f"SELESAI DENGAN CATATAN: {len(kembali)} paragraf di atas masih teks asal. "
              "Sampaikan daftarnya ke user.")
    else:
        print("BELUM SELESAI. Jalankan perintah yang sama SATU kali lagi, ia melanjutkan. Jangan menyunting sendiri."
              if kali < 2 else HENTI)
    return kode


def self_check():
    a = "Al-Khatib memasukkan perbuatan ini ke dalam bid'ah, sedangkan Al-Ramli berhenti pada kata makruh dan tidak sampai haram."
    ok = "Al-Khatib menggolongkan perbuatan ini sebagai bid'ah, sedangkan Al-Ramli hanya memakruhkan dan tidak mengharamkannya."
    assert periksa(a, ok, "") == [], periksa(a, ok, "")
    for x in (ok.replace("memakruhkan", "membolehkan"), ok.replace("Al-Ramli", "Ibnu Hajar"),
              ok.replace("tidak mengharamkannya", "mengharamkannya"), ok.replace("tidak mengharamkannya", "mengharamkannya, tidak membahas yang lain"), ok + " Ini berlaku tiga kali.",
              ok + " Para sahabat dahulu melempar kerikil ketika melihat pelakunya di pasar Madinah.", "HAPUS"):
        assert periksa(a, x, ""), x
    assert periksa("Ibnu Hajar al-Haytami: bid'ah makruhah qabihah", "Ibnu Hajar al-Haytami: bid'ah yang tercela", "", "JUDUL")
    assert periksa("Syafi'i: Tiga sebagai Penanda", "Tiga sebagai penanda", "", "JUDUL", {"Syafi'i"})
    assert gaya(a, "Kitab menyebut makruh.") and not gaya(a, ok)
    assert periksa("Pembedaan ini berguna.", "HAPUS", "") == []
    assert periksa("Imam al-Buhuti merumuskan syaratnya dalam satu kalimat.", "HAPUS", "")
    assert urai("[1] (JUDUL) Satu\n[2] dua\nlanjut\n[3] HAPUS") == {1: "Satu", 2: "dua lanjut", 3: "HAPUS"}
    m = "---\ntitle: x\n---\n\nJudul Naskah Yang Panjang\n\nPara ulama menjelaskan masalah ini dalam kitabnya:\n\n\u0628\u0633\u0645\n\n\"Terjemah.\"\n\n(al-Majmu', 4: 93)\n".split("\n")
    k = bagi(m, set())
    assert [(x[0], x[1]) for y in k for x in y] == [(6, "PENGANTAR")], k
    assert set(SARAN) <= set(C.GAYA) and set(SEBAB) - {"tersalin"} <= set(C.GAYA)
    assert pangkas("Hukumnya makruh. Semuanya masuk bahasan yang sama.", "") == "Hukumnya makruh."
    assert pangkas("Kitab menyebut makruh.", "") == "Kitab menyebut makruh."
    tiga = ("Yang layak dipegang orang yang shalat ialah tiga pertanyaan sebelum bergerak, yaitu apakah gerakan ini bagian "
            "dari shalat, apakah ia diperlukan, dan apakah orang yang melihat masih mengenalinya sedang shalat.")
    buka = "Siapa yang ingin memeriksa sendiri hendaknya membuka al-Majmu' lebih dulu."
    assert pangkas(tiga + " " + buka, "") == tiga + " " + buka  # isi berbentuk pertanyaan pernah terbuang
    assert periksa(tiga + " " + buka, buka, "")
    assert penyebab("PUTUSAN: GAGAL (antitesis, tersalin)") == ["pola antitesis", "terlalu mirip"]
    assert rapikan("Bolehkah aqiqah lebih awal", "JUDUL", "Bolehkah Aqiqah Sebelum Hari Ketujuh?").endswith("?")
    assert periksa("Bayi lahir pukul 14:00.", "Bayi lahir pukul 14.00.", "")
    h = bagi(["# Bolehkah Aqiqah Lebih Awal?", "", "Para ulama membolehkan hal ini dengan syarat.", "", "## Apa Syaratnya?"], set())
    assert [(x[1], x[2]) for (x,) in h] == [("", ""), ("JUDUL", "## ")], h  # judul naskah dibiarkan, '##' terjaga
    assert rapikan("Hari Ketujuh \u2014 Dua Prinsip", "JUDUL") == "Hari Ketujuh, Dua Prinsip"
    global panggil
    asli, panggil = panggil, lambda _p: (_ for _ in ()).throw(TimeoutError("uji"))
    try:
        assert kerjakan_aman(k[0], m, set())[0] == {}  # jaringan mati: tidak ada yang diterima
    finally:
        panggil = asli
    print("self-check OK")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-check"]:
        sys.exit(self_check())
    arg = [x for x in sys.argv[1:] if x != "--dari-asal"]
    if len(arg) != 1 or arg[0].startswith("-"):
        sys.exit(__doc__)
    sys.exit(jalankan(arg[0], "--dari-asal" in sys.argv))
