"""Pembuat HTML untuk tabel dan lencana hasil perbandingan."""

import html
from pathlib import Path

import streamlit as st

CSS_PATH = Path(__file__).with_name("styles.css")

KELAS_STATUS = {
    "DUPLIKAT": "ft-duplikat",
    "HAMPIR DUPLIKAT": "ft-hampir",
    "TIDAK DUPLIKAT": "ft-tidak",
}
IKON_STATUS = {"DUPLIKAT": "[D]", "HAMPIR DUPLIKAT": "[H]", "TIDAK DUPLIKAT": "[T]"}

# Ikon inline status (warna + bentuk, bukan warna saja). aria-hidden: teks sudah bermakna.
IKON_SVG = {
    "DUPLIKAT": '<svg viewBox="0 0 16 16" aria-hidden="true" fill="none" '
                'stroke="currentColor" stroke-width="2"><path d="M3 3l10 10M13 3L3 13"/></svg>',
    "HAMPIR DUPLIKAT": '<svg viewBox="0 0 16 16" aria-hidden="true" fill="none" '
                       'stroke="currentColor" stroke-width="2"><path d="M8 2l6 11H2z"/>'
                       '<path d="M8 6v3M8 11v.5"/></svg>',
    "TIDAK DUPLIKAT": '<svg viewBox="0 0 16 16" aria-hidden="true" fill="none" '
                      'stroke="currentColor" stroke-width="2"><path d="M3 8l3 3 7-7"/></svg>',
}


def muat_css():
    """Sisipkan link font + styles.css ke halaman."""
    st.html(
        '<link rel="preconnect" href="https://fonts.googleapis.com">'
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
        'family=Fira+Code:wght@400;500;600;700&family=Fira+Sans:wght@300;400;500;600;700'
        '&display=swap">'
    )
    css = CSS_PATH.read_text(encoding="utf-8")
    st.html("<style>" + css + "</style>")


def esc(s):
    return html.escape(str(s))


def lencana(status):
    return '<span class="ft-badge {}">{}{}</span>'.format(
        KELAS_STATUS[status], IKON_SVG[status], esc(status))


def tabel(kepala, baris):
    """Tabel HTML. Sel sudah harus berupa HTML aman (gunakan esc() untuk teks)."""
    if not baris:
        return '<p class="ft-note">Tidak ada data.</p>'
    th = "".join('<th scope="col">{}</th>'.format(k) for k in kepala)
    tr = "".join("<tr>" + "".join("<td>{}</td>".format(c) for c in r) + "</tr>"
                 for r in baris)
    return ('<div class="ft-scroll"><table class="ft-tabel"><tr>' + th + "</tr>"
            + tr + "</table></div>")


def _potong_lingkaran(cx, cy, r, tebal, mulai, porsi):
    """Satu irisan donat sebagai elemen <path> SVG.

    mulai/porsi dalam satuan 1/1 penuh (0..1), mulai dari jam 12 dan searah jarum.
    """
    if porsi <= 0:
        return ""
    akhir = mulai + porsi
    if porsi >= 0.9999:  # lingkaran penuh: busur tidak boleh berimpit
        akhir = 0.9999
    besar = 1 if porsi > 0.5 else 0

    def titik(u):
        import math
        sudut = (u - 0.25) * 2 * math.pi
        return (cx + r * math.cos(sudut), cy + r * math.sin(sudut))

    luar_mulai = titik(mulai)
    luar_akhir = titik(akhir)
    dalam_akhir = titik(akhir)
    d = ("M {:.2f} {:.2f} A {:.2f} {:.2f} 0 {} 1 {:.2f} {:.2f} L {:.2f} {:.2f} "
         "A {:.2f} {:.2f} 0 {} 0 {:.2f} {:.2f} Z").format(
        luar_mulai[0], luar_mulai[1], r, r, besar, luar_akhir[0], luar_akhir[1],
        dalam_akhir[0], dalam_akhir[1], r - tebal, r - tebal, besar,
        luar_mulai[0], luar_mulai[1])
    return '<path d="{}"></path>'.format(d)


def diagram_lingkaran(hasil):
    """Diagram lingkaran (donat) komposisi status pasangan dokumen."""
    hitung = {"DUPLIKAT": 0, "HAMPIR DUPLIKAT": 0, "TIDAK DUPLIKAT": 0}
    total = 0
    for r in hasil:
        if "error" in r:
            continue
        hitung[r["status"]] = hitung.get(r["status"], 0) + 1
        total += 1
    if not total:
        return ""

    urutan = ["DUPLIKAT", "HAMPIR DUPLIKAT", "TIDAK DUPLIKAT"]
    warna = {"DUPLIKAT": "var(--ft-bad)", "HAMPIR DUPLIKAT": "var(--ft-warn)",
             "TIDAK DUPLIKAT": "var(--ft-ok)"}

    segmen = {s: hitung[s] for s in urutan if hitung[s]}
    if len(segmen) == 1:
        status_tunggal = next(iter(segmen))
        isi = ('<circle cx="90" cy="90" r="70" fill="none" stroke="{}" '
               'stroke-width="34"></circle>').format(warna[status_tunggal])
    else:
        irisan = []
        mulai = 0.0
        for s in urutan:
            if not hitung[s]:
                continue
            porsi = hitung[s] / float(total)
            potong = _potong_lingkaran(90, 90, 70, 34, mulai, porsi)
            if potong:
                irisan.append(potong.replace(">", ' style="fill:{}">'.format(warna[s]), 1))
            mulai += porsi
        isi = "".join(irisan)

    legenda = "".join(
        '<li><span class="ft-kotak" style="background:{}"></span>'
        "<span class=\"ft-legenda-teks\">{}</span>"
        '<span class="ft-legenda-angka">{} ({}%)</span></li>'.format(
            warna[s], esc(s), hitung[s], round(100.0 * hitung[s] / total, 1))
        for s in urutan)

    return (
        '<div class="ft-diagram">'
        '<svg viewBox="0 0 180 180" role="img" '
        'aria-label="Komposisi status {} pasangan dokumen">{}'
        '<text class="ft-diagram-angka" x="90" y="86">{}</text>'
        '<text class="ft-diagram-label" x="90" y="104">pasangan</text>'
        "</svg>"
        '<ul class="ft-legenda">{}</ul>'
        "</div>".format(total, isi, total, legenda)
    )


def tabel_ringkasan(hasil):
    baris = []
    for r in hasil:
        pasangan = esc(r["nama_a"]) + " – " + esc(r["nama_b"])
        if "error" in r:
            baris.append([pasangan, '<span class="ft-err">{}</span>'.format(esc(r["error"])),
                          "-", "-"])
        else:
            baris.append([pasangan, lencana(r["status"]),
                          "{}%".format(r["persen_mirip"]),
                          "{}%".format(r["persen_minimal"])])
    return tabel(["Pasangan dokumen", "Status",
                  "Kalimat mirip (jarak &lt; ambang)", "Kemiripan sangat minimal"], baris)


def _kalimat(teks_per_id, id_):
    return "#{} {}".format(id_, esc(teks_per_id[id_]))


def _xor_biner(fp_a, fp_b, b):
    return format(int(fp_a) ^ int(fp_b), "0{}b".format(b))


def ringkasan_perhitungan(r):
    """Ringkasan rumus persentase kemiripan & kemiripan sangat minimal."""
    p = r["parameter"]
    na, nb = r["jumlah_kalimat_a"], r["jumlah_kalimat_b"]
    sa, sb = r.get("sama_a", 0), r.get("sama_b", 0)
    ma, mb = r.get("min_a", 0), r.get("min_b", 0)
    return (
        '<div class="ft-box">'
        '<div><strong>Persentase kalimat mirip</strong> '
        '(<code>d_H &lt; {amb}</code>): '
        'A cocok = <code>{sa}/{na}</code>, B cocok = <code>{sb}/{nb}</code> '
        '&rarr; <code>({sa} + {sb}) / ({na} + {nb}) &times; 100% = {pm}%</code> '
        '&rarr; {badge}</div>'
        '<div style="margin-top:6px"><strong>Kemiripan sangat minimal</strong> '
        '(<code>d_H &le; {amin}</code>): '
        'A cocok = <code>{ma}/{na}</code>, B cocok = <code>{mb}/{nb}</code> '
        '&rarr; <code>({ma} + {mb}) / ({na} + {nb}) &times; 100% = {pmin}%</code></div>'
        '</div>'
    ).format(
        amb=p["ambang"], amin=p["ambang_min"],
        sa=sa, sb=sb, na=na, nb=nb, pm=r["persen_mirip"],
        ma=ma, mb=mb, pmin=r["persen_minimal"],
        badge=lencana(r["status"]),
    )


def rincian_token_hash(kalimat, b):
    """HTML rincian normalisasi, token unigram, TF, hash MD5, vektor V, dan fingerprint."""
    daftar_token = kalimat.get("token", [])
    detail = kalimat.get("detail_token", [])
    vektor = kalimat.get("vektor", [])

    chips = "".join('<span class="ft-token">{}</span>'.format(esc(t))
                    for t in daftar_token)
    bagian_token = (
        '<div class="ft-box">'
        '<div><strong>Teks normalisasi (lowercase):</strong> {}</div>'
        '<div style="margin-top:6px"><strong>Token unigram ({} token, {} unik):</strong></div>'
        '<div class="ft-tokens">{}</div>'
        '</div>'
    ).format(esc(kalimat["teks"]), len(daftar_token), len(detail), chips)

    tabel_hash = tabel(
        ["Token", "TF (Bobot)", "Hash MD5 (Desimal)", "Hash MD5 (Biner {}-bit)".format(b)],
        [[esc(d["token"]), d["tf"], d["hash_desimal"],
          '<span class="ft-mono">{}</span>'.format(d["hash_biner"])]
         for d in detail],
    )

    sel_vektor = "".join(
        '<span class="ft-vbit {}" title="bit ke-{} -> {}">b{}:{}</span>'.format(
            "ft-vpos" if val > 0 else "ft-vneg",
            idx, 1 if val > 0 else 0, idx, val,
        )
        for idx, val in enumerate(vektor)
    )
    bagian_vektor = (
        '<div class="ft-box">'
        '<div><strong>Vektor SimHash V[0..{}]</strong> '
        '(positif &rarr; bit <code>1</code>, &le; 0 &rarr; bit <code>0</code>):</div>'
        '<div class="ft-vec">{}</div>'
        '<div><strong>Fingerprint Desimal:</strong> <code>{}</code></div>'
        '<div style="margin-top:4px"><strong>Fingerprint Biner ({}-bit):</strong> '
        '<span class="ft-mono">{}</span></div>'
        '</div>'
    ).format(b - 1, sel_vektor, esc(kalimat["desimal"]), b, esc(kalimat["biner"]))

    return bagian_token, tabel_hash, bagian_vektor


def tabel_nearest_neighbor(r):
    """Tabel jarak Hamming terkecil (nearest neighbor) tiap kalimat Dok A dan B."""
    ambang = r["parameter"]["ambang"]
    ambang_min = r["parameter"]["ambang_min"]
    terbaik_a = r.get("terbaik_a", {})
    terbaik_b = r.get("terbaik_b", {})
    baris = []
    for kode, daftar, terbaik in (("A", r["kalimat_a"], terbaik_a),
                                  ("B", r["kalimat_b"], terbaik_b)):
        for k in daftar:
            j = terbaik.get(k["id"])
            if j is None:
                continue
            cocok = '<span class="ft-tag-ok">Ya (&lt; {})</span>'.format(ambang) if j < ambang else '<span class="ft-tag-muted">Tidak</span>'
            minimal = '<span class="ft-tag-ok">Ya (&le; {})</span>'.format(ambang_min) if j <= ambang_min else '<span class="ft-tag-muted">Tidak</span>'
            baris.append([kode, k["id"], esc(k["teks"]), j, cocok, minimal])
    return tabel(["Dok", "ID", "Kalimat", "Jarak Min (d_min)", "Mirip", "Sangat Minimal"], baris)


def tabel_hamming_semua(r, batas=200):
    """Tabel perhitungan jarak Hamming A x B lengkap dengan hasil XOR biner."""
    b = r["parameter"]["b"]
    ambang = r["parameter"]["ambang"]
    ambang_min = r["parameter"]["ambang_min"]
    t_a = {k["id"]: k["teks"] for k in r["kalimat_a"]}
    t_b = {k["id"]: k["teks"] for k in r["kalimat_b"]}
    fp_a = {k["id"]: k["desimal"] for k in r["kalimat_a"]}
    fp_b = {k["id"]: k["desimal"] for k in r["kalimat_b"]}

    semua = r.get("semua_pasangan", r["pasangan_mirip"])
    tampil = semua[:batas]
    baris = []
    for p in tampil:
        j = p["jarak"]
        if j <= ambang_min:
            ket = '<span class="ft-tag-ok">Sangat minimal (&le; {})</span>'.format(ambang_min)
        elif j < ambang:
            ket = '<span class="ft-tag-warn">Mirip (&lt; {})</span>'.format(ambang)
        else:
            ket = '<span class="ft-tag-muted">Tidak mirip</span>'
        xor_str = _xor_biner(fp_a[p["id_a"]], fp_b[p["id_b"]], b)
        baris.append([
            j,
            _kalimat(t_a, p["id_a"]),
            _kalimat(t_b, p["id_b"]),
            '<span class="ft-mono">{}</span>'.format(xor_str),
            ket,
        ])
    catatan = ""
    if len(semua) > batas:
        catatan = (
            '<p class="ft-note">Menampilkan {} pasangan teratas (terurut jarak terkecil) '
            'dari total {} pasangan kalimat A &times; B.</p>'
        ).format(batas, len(semua))
    return catatan + tabel(["Jarak", "Kalimat A", "Kalimat B", "FP A XOR FP B (Biner)", "Status"], baris)


def tabel_rotasi_detail(tahap, ambang, batas=200):
    """Tabel urutan fingerprint setelah rotasi kanan n bit dan pengurutan desimal."""
    urutan = tahap["urutan"]
    tampil = urutan[:batas]
    baris = []
    for u in tampil:
        if u["tetangga_berikut"] is None:
            cek = '<span class="ft-tag-muted">- (dokumen sama / akhir)</span>'
        else:
            cls = "ft-tag-ok" if u["kandidat"] else "ft-tag-muted"
            tanda = " &le; {} (kandidat)".format(ambang) if u["kandidat"] else " &gt; {}".format(ambang)
            cek = '<span class="{}">vs {}: d_H = {}{}</span>'.format(
                cls, esc(u["tetangga_berikut"]), u["jarak_berikut"], tanda)
        baris.append([
            u["urutan"],
            u["dok"],
            "#{}".format(u["id"]),
            u["desimal_asal"],
            u["desimal_geser"],
            '<span class="ft-mono">{}</span>'.format(u["biner_geser"]),
            cek,
        ])
    catatan = ""
    if len(urutan) > batas:
        catatan = '<p class="ft-note">Menampilkan {} dari {} baris urutan desimal.</p>'.format(
            batas, len(urutan))
    return catatan + tabel(
        ["Urutan", "Dok", "ID", "Desimal Asli", "Desimal Setelah Geser",
         "Biner Setelah Geser", "Cek Tetangga Berikutnya"],
        baris,
    )


def rincian_pasangan(r):
    """Kembalikan tiga potongan HTML: pasangan mirip, kandidat urut, fingerprint."""
    b = r["parameter"]["b"]
    t_a = {k["id"]: k["teks"] for k in r["kalimat_a"]}
    t_b = {k["id"]: k["teks"] for k in r["kalimat_b"]}
    fp_a = {k["id"]: k["desimal"] for k in r["kalimat_a"]}
    fp_b = {k["id"]: k["desimal"] for k in r["kalimat_b"]}

    mirip = tabel(
        ["Jarak", "Kalimat A", "Kalimat B", "FP A XOR FP B (Biner)"],
        [[p["jarak"], _kalimat(t_a, p["id_a"]), _kalimat(t_b, p["id_b"]),
          '<span class="ft-mono">{}</span>'.format(_xor_biner(fp_a[p["id_a"]], fp_b[p["id_b"]], b))]
         for p in r["pasangan_mirip"]])

    kandidat = tabel(
        ["Geser", "Jarak", "Kalimat A", "Kalimat B"],
        [[p["geser"], p["jarak"], _kalimat(t_a, p["id_a"]), _kalimat(t_b, p["id_b"])]
         for p in r["kandidat_urut"]])

    fp = []
    for kode, daftar in (("A", r["kalimat_a"]), ("B", r["kalimat_b"])):
        for k in daftar:
            fp.append([kode, k["id"], esc(k["teks"]), len(k.get("token", [])), k["desimal"],
                       '<span class="ft-mono">{}</span>'.format(k["biner"])])
    fingerprint = tabel(["Dok", "ID", "Kalimat", "Token", "Desimal", "Biner"], fp)
    return mirip, kandidat, fingerprint
