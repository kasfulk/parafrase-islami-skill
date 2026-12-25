#!/usr/bin/env python3
"""Periksa parafrase naskah islamic-knowledge. Stdlib saja, tanpa jaringan.

    cek_parafrase.py NASKAH.md             ukur gaya
    cek_parafrase.py ASAL.md HASIL.md      gaya + bagian terkunci + kalimat tersalin
    cek_parafrase.py --kunci NASKAH.md     simpan teks asal SEBELUM parafrase (--ulang: ganti)
    cek_parafrase.py --gate NASKAH.md      banding dengan teks asal; lulus = paragraf dicatat
    cek_parafrase.py --self-check

gate_bab.py (gate 8) memanggil --gate. Exporter DOCX/PDF memanggil tolak_bila_belum() dan
menolak naskah yang paragrafnya belum tercatat lulus.

Exit 0 lolos, 1 gagal. Makna TIDAK diperiksa; baca baris PERIKSA sendiri.
ponytail: ambang dari 4 sumber gaya, 6 naskah, dan 212 artikel pra-2024; kalibrasi ulang bila korpus berubah.
"""
import hashlib
import math
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

STATE = Path.home() / ".hermes/parafrase"  # bersama untuk semua profil
LULUS = "lulus-v2.txt"  # naikkan versinya bila aturan gaya diperketat, supaya kelulusan lama hangus
SKILL = Path(__file__).resolve().parent.parent / "SKILL.md"
LOKATOR = re.compile(r"\([^()]*?[,\u060c]\s*\d+\s*:\s*\d+[^()]*\)")
RUMUS = re.compile(r"(?:alhamdulillah|wallahu a'lam|amma ba'du|bismillah)", re.I)
ARAB = re.compile(r"[\u0600-\u06FF]")
ARAB_RUN = re.compile(r"[\u0600-\u06FF]+(?:\s+[\u0600-\u06FF]+)*")
LATIN = re.compile(r"[A-Za-z]")
KATA = re.compile(r"[^\W\d_]+(?:['\u2019\u2018-][^\W\d_]+)*")
KURUNG = re.compile(r"\([^()]*\)")
KUTIP = '"\u201c\u201d\u00ab'
JUDUL = re.compile(r"^\d{1,2}\.\s+[^.?!]*\??$")
SALAWAT = re.compile(r"(?:shallallahu|radh?iy?allahu|rahimahu(?:llah|mullah)|subhanahu)[^.,;()]{0,25}?"
                     r"(?:sallam|wasallam|'?anhu(?:ma|m)?|'?anha|ta'ala)\b|rahimahullah", re.I)
AWAL = r"(?:^|(?<=[.!?] ))"

SAMBUNG = re.compile(
    r"(?:Maka|Namun|Jika|Apabila|Adapun|Karena|Oleh|Sedangkan|Dan|Akan|Tetapi|Bahkan|Sehingga|Jadi|Hal|Ini|Begitu|"
    r"Demikian|Selain|Dalam|Kemudian|Sebab|Apalagi|Dengan|Bila|Kalau|Artinya)\b")

GAYA = {  # nama: (pola, batas per 1000 kata)
    "penunjuk 'X itu'": (
        r"(?<![\w'])(?!(?:[Kk]arena|[Ss]ebab|[Ss]elain|[Ss]ementara|[Oo]leh|[Uu]ntuk|[Dd]ari|[Ss]etelah|"
        r"[Ss]aat|[Yy]ang|[Ss]eperti) )[A-Za-z'\u2019-]+ itu(?:lah)?\b", 13),
    "penunjuk 'X itu' + 'X tersebut'": (r"\b[A-Za-z'\u2019-]+ (?:itu(?:lah)?|tersebut)\b", 24),
    "metafora ruang": (
        r"\b(?:pintu lain|sumbu|lapis(?:an)?|jalur|kerangka|celah|poros|fondasi|benang|jembatan|cermin|peta|"
        r"memetakan|membedah|memilah|berdiri (?:tegak|di atas)|duduk (?:bersama|berdampingan)|"
        r"bekerja (?:pada|di|bersama)|mengunci|lahir dari|titik (?:sepakat|sengketa|temu|berangkat))\b", 1),
    "menyebut naskah sendiri": (
        r"\b(?:[Bb]ab ini|[Bb]agian ini|[Bb]agian berikut|[Bb]agian \d+|sub-bab|[Pp]embahasan ini)\b", 1),
    "pembuka 'Yang ... adalah'": (AWAL + r"Yang [^.?!]{3,90}\b(?:adalah|bukan(?:lah)?|ialah)\b", 1),
    "antitesis": (r"\bbukan(?:lah)?\b[^.]{0,120}\b(?:melainkan|tetapi|tapi)\b|, bukan (?!(?:syarat|rukun|wajib|sunnah|haram|makruh|mubah)\b)\w+", 1.5),  # "sunnah, bukan syarat sah" itu isi hukum
    "em dash": (r"\u2014| -- ", 0),
    # Batas di bawah = sekitar p95 dari 212 artikel terbit sebelum 2024 (references/korpus.md).
    "naskah/kitab jadi subjek": (
        AWAL + r"(?:(?:Dengan|Karena|Dalam|Untuk) )?(?:Jawaban|Pertanyaan|Pembahasan|Bahasan|Pembedaan|Pemisahan|"
        r"Kitab(?:-kitab)?|Nukilan|Kalimat|Ungkapan|Redaksi|Ringkasan|Keragaman|Titik|Muaranya|Rincian|Penukilan|"
        r"Penolakan|Perbandingan|Pembaca|Penanya|Lafal)\b(?! (?:suci|Allah))", 3),
    "kata tentang bahasan": (
        r"\b(?:[Jj]awaban|[Pp]ertanyaan|[Pp]embahasan|[Bb]ahasan|[Pp]embedaan|[Pp]emisahan|[Nn]ukilan|[Rr]edaksi|"
        r"[Kk]alimat|[Uu]ngkapan|[Rr]ingkasan|[Pp]embaca|[Pp]enanya)(?:nya)?\b", 6),
    "menghitung isi": (
        r"\b(?:[Ss]atu|[Dd]ua|[Tt]iga|[Ee]mpat|[Ll]ima|[Ee]nam|[Tt]ujuh) (?:hal|lafal|perbuatan|hukum|kitab|kalimat|"
        r"catatan|pengecualian|penegasan|pola|titik|pertanyaan|kesimpulan|nukilan|pembeda|kepastian|lapis|sisi|"
        r"akibat|jawaban|istilah|pembacaan)\b", 1.5),
    "titik dua pengumuman": (r"[\w')]+: [a-z][\w'-]*", 3),
    "ketiganya/semuanya": (r"\b(?:[Kk]eduanya|[Kk]etiganya|[Kk]eempatnya|[Kk]elimanya|[Ss]emuanya)\b", 2.5),
}
HUKUM = "wajib haram makruh sunnah mubah halal boleh batal sah sepakat ijma' sebagian mayoritas kecuali tidak".split()


def baris(teks):
    teks = re.sub(r"\A---\n.*?\n---\n", "", teks, flags=re.S)
    out, rujukan = [], False
    for b in teks.splitlines():
        b = re.sub(r"^\s*(?:#+|>|!)\s+", "", b).strip()  # penanda salinan render
        if re.match(r"Catatan Kaki|DAFTAR (?:RUJUKAN|PUSTAKA)", b):
            rujukan = True
        elif re.match(r"BAB\s+[\dIVXL]+\b", b):  # buku rakitan: rujukan di tengah berkas
            rujukan = False
        if b and not rujukan:
            out.append(b)
    return out


def blok_arab(b):
    return len(ARAB.findall(b)) > len(LATIN.findall(b))


def prosa(bs):
    return [b for b in bs if not blok_arab(b) and b[0] not in KUTIP and b[0] != "("
            and not JUDUL.match(b) and not re.match(r"BAB\s+[\dIVXL]+\b", b) and len(b.split()) > 3]


def kalimat(ps):
    out = []
    for p in ps:
        out += [k for k in re.split(r"(?<=[.!?])\s+", KURUNG.sub("", p)) if LATIN.search(k)]
    return out


def terkunci(bs):
    """Pasangan (blok Arab, terjemahan+lokator), Arab sebaris, dan isi kurung."""
    c = Counter()
    for i, b in enumerate(bs):
        nxt = bs[i + 1] if i + 1 < len(bs) else ""
        if blok_arab(b):
            c[("blok+terjemahan", b, nxt if nxt[:1] in KUTIP + "(" else "")] += 1
        elif b[0] in KUTIP or b[0] == "(":
            c[("terjemahan/lokator", b)] += 1
        else:
            c.update(("arab sebaris", x) for x in ARAB_RUN.findall(b))
            c.update(("kurung", x) for x in KURUNG.findall(b) if re.search(r"\d", x))
    return c


def nama(ps):
    """Kata berkapital yang bukan awal kalimat."""
    out = set()
    for k in kalimat(ps):
        ws = KATA.findall(k.lstrip(KUTIP))
        out |= {w for w in ws[1:] if w[0].isupper() or re.match(r"(?:al|a[a-z]{1,2})-[A-Z]", w)}
    return out


def komentar(k):
    """Kalimat yang mengomentari naskah, bukan masalahnya. Memang harus dibuang, jadi tidak dihitung isi."""
    return any(re.search(GAYA[g][0], k, re.M) for g in ("naskah/kitab jadi subjek", "kata tentang bahasan",
                                                       "menghitung isi", "menyebut naskah sendiri"))


def ngram(teks, n=8):
    ws = [w.lower() for w in KATA.findall(SALAWAT.sub("", teks))]
    return {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}


def sidik(p):
    ws = [w.lower() for w in KATA.findall(KURUNG.sub("", p)) if LATIN.search(w)]
    return hashlib.sha256(" ".join(ws).encode()).hexdigest()[:20]


def lulus():
    f = STATE / LULUS
    return set(f.read_text().split()) if f.exists() else set()


def wajib(bs):
    """Naskah = blok Arab + lokator kitab + prosa Indonesia. Mode S dan dokumen umum tidak kena."""
    return (any(map(blok_arab, bs)) and any(LOKATOR.search(b) for b in bs)
            and sum(len(KATA.findall(p)) for p in prosa(bs)) >= 100)


def berkas_asal(path):
    return STATE / "asal" / (hashlib.sha256(str(Path(path).resolve()).encode()).hexdigest()[:20] + ".md")


def petunjuk(path):
    return (f"WAJIB. Cara termudah, satu perintah (beri timeout 600 detik):\n"
            f"  python3 {Path(__file__).resolve().parent / 'parafrase_murah.py'} {path}\n"
            f"Atau menulis sendiri: baca {SKILL} lalu ikuti prosedurnya.\n"
            f"  1. python3 {Path(__file__).resolve()} --kunci {path}\n"
            f"  2. tulis ulang prosa di {path} dari butir isinya; Arab, terjemahan, lokator tetap\n"
            f"  3. python3 {Path(__file__).resolve()} --gate {path}   sampai exit 0")


def kunci(path, ulang=False):
    f = berkas_asal(path)
    if f.exists() and not ulang:
        sys.exit(f"GAGAL: teks asal sudah dikunci ({f}). Pakai --ulang hanya bila nukilannya dikoreksi.")
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(Path(path).read_text(encoding="utf-8"), encoding="utf-8")
    print(f"terkunci: {f}")
    return 0


def gate(path):
    bs = baris(Path(path).read_text(encoding="utf-8"))
    if not wajib(bs):
        print("TIDAK WAJIB: bukan naskah berprosa Indonesia dengan nukilan ber-lokator")
        return 0
    f = berkas_asal(path)
    kenal = lulus()
    if all(sidik(p) in kenal for p in prosa(bs)):
        print("LOLOS: semua paragraf sudah tercatat lulus parafrase")
        return 0
    if not f.exists():
        print("GAGAL: naskah belum diparafrase (teks asal tidak pernah dikunci)\n" + petunjuk(path))
        return 1
    gagal = cek_gaya(bs) + banding(baris(f.read_text(encoding="utf-8")), bs, kenal)
    print("\nPUTUSAN:", "GAGAL (" + ", ".join(dict.fromkeys(gagal)) + ")" if gagal else "LOLOS")
    if gagal:
        print(petunjuk(path))
        return 1
    with open(STATE / LULUS, "a") as h:
        h.writelines(sidik(p) + "\n" for p in prosa(bs) if sidik(p) not in kenal)
    return 0


def tolak_bila_belum(path):
    """Dipanggil exporter. Keluar 1 bila ada paragraf prosa yang belum lulus."""
    bs = baris(Path(path).read_text(encoding="utf-8"))
    kenal = lulus()
    belum = [p for p in prosa(bs) if sidik(p) not in kenal] if wajib(bs) else []
    if not belum:
        return
    print(f"EKSPOR DITOLAK: {len(belum)} paragraf belum lulus parafrase, mis. \"{belum[0][:90]}\"\n"
          + petunjuk(path), file=sys.stderr)
    if sys.stdin.isatty() and sys.stderr.isatty():  # hanya manusia di terminal
        print("Ketik LEWATI untuk tetap mengekspor: ", end="", file=sys.stderr, flush=True)
        if input().strip() == "LEWATI":
            return
    sys.exit(1)


def cek_gaya(bs):
    ps, gagal = prosa(bs), []
    teks = "\n".join(ps)
    n = len(KATA.findall(teks)) or 1
    print(f"kata prosa: {n}\n== GAYA (temuan / batas) ==")
    for nm, (pola, batas) in GAYA.items():
        hits = [m.group(0) for m in re.finditer(pola, teks, re.M)]
        maks = max(1, math.ceil(batas * n / 1000)) if batas else 0
        buruk = len(hits) > maks
        gagal += [nm] if buruk else []
        print(f"{'GAGAL' if buruk else 'ok':5s} {len(hits):4d} / {maks:<3d} {nm}")
        if buruk:
            print("        " + " | ".join(h[:60] for h in hits[:6]))
    ks = [len(k.split()) for k in kalimat(ps)]
    if len(ks) > 9:
        cv = statistics.pstdev(ks) / statistics.mean(ks)
        sambung = sum(bool(SAMBUNG.match(k)) for k in kalimat(ps)) / len(ks)
        print(f"info  kata/kalimat {statistics.mean(ks):.1f}, variasi {cv:.2f} (artikel manusia 0,51-0,82)")
        print(f"info  kalimat yang menyambung ke sebelumnya {sambung:.0%} (artikel manusia 14-40%, tengah 26%)")
    return gagal


def banding(asal, hasil, kenal=frozenset()):
    gagal, pa, ph = [], prosa(asal), prosa(hasil)
    print("== TERKUNCI ==")
    a, h = terkunci(asal), terkunci(hasil)
    for tanda, beda in (("HILANG", a - h), ("BARU", h - a)):
        for x in beda:
            gagal.append("terkunci")
            print(f"GAGAL {tanda} {x[0]}: {' / '.join(x[1:])[:160]}")
    ta = "\n".join(asal)
    angka = set(re.findall(r"\d+", "\n".join(ph))) - set(re.findall(r"\d+", ta))
    kata_a = {w.lower() for w in KATA.findall(ta)}
    baru = {w for w in nama(ph) if w.lower() not in kata_a}
    if angka or baru:
        gagal.append("fakta baru")
        print("GAGAL angka/nama tidak ada di asal:", sorted(angka | baru))
    if len(asal) and sum(map(bool, map(JUDUL.match, asal))) != sum(map(bool, map(JUDUL.match, hasil))):
        gagal.append("jumlah sub-bagian")
        print("GAGAL jumlah judul sub-bagian berubah")
    if "terkunci" not in gagal:
        print(f"ok    {sum(a.values())} unsur terkunci sama persis")

    print("== KALIMAT TERSALIN (8 kata berurutan sama dengan asal) ==")
    ga = set().union(*(ngram(k) for k in kalimat(pa)), set())
    ks = [k for k in kalimat([p for p in ph if sidik(p) not in kenal]) if not RUMUS.match(k)]
    salin = [k for k in ks if ngram(k) & ga]
    maks = max(1, len(ks) // 2)  # kalimat asal yang sudah wajar boleh tinggal; memaksa semua berubah melahirkan kalimat pelintiran
    print(f"{'GAGAL' if len(salin) > maks else 'ok':5s} {len(salin)} / {maks} dari {len(ks)} kalimat")
    if len(salin) > maks:
        gagal.append("tersalin")
    for k in salin[:10]:
        print("        " + k[:140])

    print("== PERIKSA (baca manual) ==")
    kata_h = {w.lower() for w in KATA.findall("\n".join(hasil))}
    print("nama hilang dari prosa:", sorted(w for w in nama(pa) if w.lower() not in kata_h) or "-")
    ca, ch = (Counter(w.lower() for w in KATA.findall("\n".join(p))) for p in (pa, ph))
    print("kata hukum berubah:", ", ".join(f"{w} {ca[w]}->{ch[w]}" for w in HUKUM if ca[w] != ch[w]) or "-")
    na, nh = sum(ca.values()), sum(ch.values())
    print(f"panjang prosa: {na} -> {nh} kata ({(nh - na) / max(na, 1):+.0%})")
    inti = sum(len(KATA.findall(k)) for k in kalimat(pa) if not komentar(k))
    print(f"isi asal tanpa kalimat komentar: {inti} kata")
    hilang = [w for w, c in ca.most_common() if c > 1 and len(w) > 5 and w not in kata_h]
    print("kata berulang di asal yang lenyap (pastikan bukan isi):", ", ".join(hilang[:40]) or "-")
    if na >= 100 and nh < 0.6 * inti:
        gagal.append("prosa hilang")
        print("GAGAL hasil kurang dari 60% isi asal: isi dibuang, bukan diparafrase")
    return gagal


def self_check():
    asal = baris("1. Judul Lama\nImam an-Nawawi merumuskan pemisahan itu dengan sangat tegas dalam al-Majmu'.\n"
                 "\u0628\u0633\u0645 \u0627\u0644\u0644\u0647\n\"Terjemahan.\" (al-Majmu', 4: 93)\n")
    baik = baris("1. Judul Baru\nImam an-Nawawi menjelaskan dalam al-Majmu',\n"
                 "\u0628\u0633\u0645 \u0627\u0644\u0644\u0647\n\"Terjemahan.\" (al-Majmu', 4: 93)\n")
    assert banding(asal, baik) == []
    ubah = lambda x, y: [b.replace(x, y) for b in baik]
    assert "terkunci" in banding(asal, ubah("93", "94"))
    assert "terkunci" in banding(asal, ubah("Terjemahan", "Ringkasan"))
    assert "fakta baru" in banding(asal, ubah("menjelaskan", "dan Ibnu Hajar menjelaskan"))
    assert "tersalin" in banding(asal, asal[:1] + [asal[1] + " " + asal[1]] + asal[2:])
    isi = ["Shalat orang yang banyak bergerak tanpa keperluan menjadi batal menurut mereka."]
    assert "prosa hilang" in banding(isi * 16, isi)
    assert "DAFTAR" not in " ".join(baris("BAB 1 x\nDAFTAR RUJUKAN\nkitab\nBAB 2 y\nisi")) and \
        baris("DAFTAR RUJUKAN\nkitab\nBAB 2 y\nisi") == ["BAB 2 y", "isi"]
    assert sidik("Shalat itu wajib (al-Umm, 1: 2).") == sidik("shalat itu wajib.")
    assert "em dash" in cek_gaya(["Shalat itu wajib \u2014 tanpa kecuali bagi muslim."])
    slop = cek_gaya(["Kitab menyebut kubur lalu tabut. Jawaban yang jujur mengaku batas. Pembedaan empat lafal ini berguna."])
    assert "naskah/kitab jadi subjek" in slop and "kata tentang bahasan" in slop
    anti = GAYA["antitesis"][0]
    assert re.search(anti, "Ini penanda, bukan definisi.") and not re.search(anti, "Hukumnya sunnah, bukan syarat sah.")
    assert cek_gaya(["Shalat hukumnya wajib bagi setiap muslim yang baligh."]) == []
    print("\nself-check OK")


def main():
    a = sys.argv[1:]
    if a == ["--self-check"]:
        return self_check()
    if len(a) == 2 and a[0] in ("--kunci", "--gate"):
        return kunci(a[1]) if a[0] == "--kunci" else gate(a[1])
    if len(a) == 3 and a[:2] == ["--kunci", "--ulang"]:
        return kunci(a[2], True)
    if len(a) not in (1, 2) or a[0].startswith("-"):
        sys.exit(__doc__)
    isi = [baris(open(p, encoding="utf-8").read()) for p in a]
    if not prosa(isi[-1]):
        sys.exit("GAGAL: tidak ada prosa Latin yang bisa diperiksa")
    gagal = cek_gaya(isi[-1])
    if len(isi) == 2:
        gagal += banding(*isi)
    print("\nPUTUSAN:", "GAGAL (" + ", ".join(dict.fromkeys(gagal)) + ")" if gagal else "LOLOS")
    return 1 if gagal else 0


if __name__ == "__main__":
    sys.exit(main())
