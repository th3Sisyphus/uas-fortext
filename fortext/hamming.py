"""
BAGIAN 3 - JARAK HAMMING (langkah 12 s.d. 15)
"""


def hamming(x, y):
    """Langkah 12-13: XOR lalu hitung jumlah bit 1."""
    return bin(x ^ y).count("1")


def geser_kanan(x, n, b):
    """
    Langkah 14: geser bit ke kanan sebanyak n posisi.
    Bit yang keluar di kanan dimasukkan lagi di kiri (rotasi),
    supaya tidak ada bit yang hilang.
    """
    mask = (1 << b) - 1
    return ((x >> n) | (x << (b - n))) & mask


def bin_str(x, b):
    return format(x, "0{}b".format(b))


def detail_rotasi(dok_a, dok_b, b, ambang, daftar_geser):
    """
    Langkah 14-15: kembalikan rincian proses rotasi dan pengurutan untuk tiap
    nilai geseran (termasuk nilai asli, hasil geser desimal/biner, serta jarak
    Hamming dengan tetangga berikutnya yang berbeda dokumen).
    """
    semua = []
    for n in daftar_geser:
        item = [(geser_kanan(k["fp"], n, b), "A", k["id"], k["fp"]) for k in dok_a]
        item += [(geser_kanan(k["fp"], n, b), "B", k["id"], k["fp"]) for k in dok_b]
        item.sort(key=lambda t: t[0])            # urut berdasarkan desimal

        baris = []
        kandidat = []
        for i, cur in enumerate(item):
            jarak_next = None
            cocok_next = False
            tetangga_next = None
            if i + 1 < len(item) and cur[1] != item[i + 1][1]:
                nxt = item[i + 1]
                jarak_next = hamming(cur[0], nxt[0])
                cocok_next = jarak_next <= ambang
                tetangga_next = "{}#{}".format(nxt[1], nxt[2])
                if cocok_next:
                    a, bb = (cur, nxt) if cur[1] == "A" else (nxt, cur)
                    kandidat.append({"geser": n, "id_a": a[2], "id_b": bb[2],
                                     "jarak": jarak_next})
            baris.append({
                "urutan": i + 1,
                "dok": cur[1],
                "id": cur[2],
                "desimal_asal": str(cur[3]),
                "desimal_geser": str(cur[0]),
                "biner_geser": bin_str(cur[0], b),
                "tetangga_berikut": tetangga_next,
                "jarak_berikut": jarak_next,
                "kandidat": cocok_next,
            })
        semua.append({"geser": n, "urutan": baris, "kandidat": kandidat})
    return semua


def cari_kandidat_urut(dok_a, dok_b, b, ambang, daftar_geser):
    """
    Langkah 14-15: untuk tiap nilai geseran,
      1) geser semua fingerprint (dokumen A dan B),
      2) urutkan dari nilai desimal kecil ke besar,
      3) hitung Hamming antara kalimat yang bertetangga
         (tetangga yang berasal dari dokumen berbeda).
    Fingerprint yang mirip akan berdekatan setelah diurutkan,
    jadi pasangan mirip bisa ditemukan tanpa membandingkan semua pasangan.
    """
    hasil = []
    for tahap in detail_rotasi(dok_a, dok_b, b, ambang, daftar_geser):
        hasil.extend(tahap["kandidat"])
    return hasil
