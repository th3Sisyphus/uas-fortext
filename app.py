"""
Tugas Pemrograman Akhir Forensic Text (IT9443) - Tugas A
Deteksi Duplikat / Hampir Duplikat dengan SimHash

NIM / Nama:
    71231019 - Nicolas Krisna Prawirajati
    71231023 - Yehezkiel Darren Putra Wardoyo
    71231054 - Benedictus Karol Wojtyfa Putra Santoso

Cara menjalankan:
    pip install -r requirements.txt
    streamlit run app.py
Browser akan terbuka otomatis di http://localhost:8501
"""

import streamlit as st

from fortext import bandingkan_banyak
from ui import state
from ui.components import (IKON_STATUS, diagram_lingkaran, esc, muat_css,
                           rincian_pasangan, rincian_token_hash,
                           ringkasan_perhitungan, tabel_hamming_semua,
                           tabel_nearest_neighbor, tabel_ringkasan,
                           tabel_rotasi_detail)

st.set_page_config(page_title="Deteksi Duplikat dengan SimHash", page_icon="🔎",
                   layout="wide")
muat_css()
state.init()

st.markdown(
    '<center><div class="ft-judul">Deteksi Duplikat dan Hampir Duplikat</div>'
    '<p class="ft-sub">Bandingkan dokumen dengan SimHash. Unggah berkas .txt, '
    'atau tempel teks langsung.</p>'
    '<hr class="ft-rule"></center>',
    unsafe_allow_html=True,
)

# ---------- Kartu dokumen ----------
st.subheader("Dokumen")
docs = st.session_state.docs
for baris in range(0, len(docs), 2):
    kolom = st.columns(2)
    for kol, d in zip(kolom, docs[baris:baris + 2]):
        with kol, st.container(border=True):
            kepala, tombol = st.columns([4, 1])
            kepala.subheader(d["nama"])
            tombol.button("Hapus", key="hapus_{}".format(d["id"]),
                          on_click=state.hapus, args=(d["id"],),
                          use_container_width=True)
            st.file_uploader("Unggah " + d["nama"], type=["txt"],
                             key="berkas_{}".format(d["id"]),
                             on_change=state.muat_berkas, args=(d["id"],),
                             label_visibility="collapsed")
            st.text_area("Teks " + d["nama"], key="teks_{}".format(d["id"]),
                         height=170, label_visibility="collapsed")

with st.container(border=True):
    kiri, kanan = st.columns([1, 1])
    kiri.button("Tambah dokumen", on_click=state.tambah)
    kanan.button("Muat contoh", on_click=state.muat_contoh,
                 help="Ganti semua dokumen dengan berkas di folder contoh/")
    st.markdown('<p class="ft-note">Semua dokumen dibandingkan berpasangan '
                "(A–B, A–C, B–C, dan seterusnya).</p>", unsafe_allow_html=True)

# ---------- Parameter ----------
st.subheader("Parameter")
with st.container(border=True):
    c1, c2, c3, c4 = st.columns([1, 1, 1, 1], vertical_alignment="bottom")
    b = c1.number_input("Jumlah bit (b)", 8, 128, 64)
    ambang = c2.number_input("Ambang jarak Hamming", 1, 64, 10)
    ambang_min = c3.number_input('Ambang "sangat minimal"', 0, 64, 3)
    jalankan = c4.button("Bandingkan dokumen", type="primary",
                         use_container_width=True)
    if st.session_state.get("pesan"):
        st.markdown('<p class="ft-err">{}</p>'.format(esc(st.session_state.pesan)),
                    unsafe_allow_html=True)

if jalankan:
    st.session_state.pesan = ""
    dokumen = [{"nama": d["nama"], "teks": st.session_state["teks_{}".format(d["id"])]}
               for d in st.session_state.docs]
    st.session_state.hasil = bandingkan_banyak(dokumen, int(b), int(ambang),
                                               int(ambang_min))

# ---------- Hasil ----------
hasil = st.session_state.get("hasil")
if hasil:
    if "error" in hasil:
        st.error(hasil["error"])
    else:
        with st.container(border=True):
            st.subheader("Ringkasan perbandingan")
            if "error" not in hasil:
                hitung = {"DUPLIKAT": 0, "HAMPIR DUPLIKAT": 0, "TIDAK DUPLIKAT": 0}
                for r in hasil["hasil"]:
                    if "error" not in r:
                        hitung[r["status"]] = hitung.get(r["status"], 0) + 1
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Total pasangan", sum(hitung.values()))
                m2.metric("Duplikat", hitung["DUPLIKAT"])
                m3.metric("Hampir duplikat", hitung["HAMPIR DUPLIKAT"])
                m4.metric("Tidak duplikat", hitung["TIDAK DUPLIKAT"])
            st.markdown(diagram_lingkaran(hasil["hasil"]), unsafe_allow_html=True)
            st.markdown(tabel_ringkasan(hasil["hasil"]), unsafe_allow_html=True)

        st.subheader("Rincian tiap pasangan")
        for idx, r in enumerate(hasil["hasil"]):
            if "error" in r:
                continue
            judul = "{} {} – {} ({})".format(IKON_STATUS[r["status"]], r["nama_a"],
                                            r["nama_b"], r["status"])
            with st.expander(judul):
                mirip, kandidat, fingerprint = rincian_pasangan(r)
                t1, t2, t3, t4, t5 = st.tabs([
                    "Ringkasan & Mirip",
                    "Token, Hash & Vektor",
                    "Perhitungan Hamming",
                    "Rotasi & Pengurutan",
                    "Semua Fingerprint",
                ])

                with t1:
                    st.markdown(ringkasan_perhitungan(r), unsafe_allow_html=True)
                    st.markdown('<div class="ft-h3">Pasangan kalimat mirip (A = {}, B = {})'
                                "</div>".format(esc(r["nama_a"]), esc(r["nama_b"])) + mirip,
                                unsafe_allow_html=True)

                with t2:
                    c_dok, c_kal = st.columns([1, 2])
                    pilihan_dok = [
                        ("A", "Dokumen A: " + r["nama_a"], r["kalimat_a"]),
                        ("B", "Dokumen B: " + r["nama_b"], r["kalimat_b"]),
                    ]
                    dok_idx = c_dok.selectbox(
                        "Pilih dokumen",
                        range(len(pilihan_dok)),
                        format_func=lambda i, pd=pilihan_dok: pd[i][1],
                        key="dok_{}".format(idx),
                    )
                    daftar_kal = pilihan_dok[dok_idx][2]
                    kal_idx = c_kal.selectbox(
                        "Pilih kalimat",
                        range(len(daftar_kal)),
                        format_func=lambda i, dk=daftar_kal: "#{} {}".format(
                            dk[i]["id"], dk[i]["teks"][:80]
                        ),
                        key="kal_{}_{}".format(idx, dok_idx),
                    )
                    bagian_token, tabel_hash, bagian_vektor = rincian_token_hash(
                        daftar_kal[kal_idx], r["parameter"]["b"]
                    )
                    st.markdown(bagian_token, unsafe_allow_html=True)
                    st.markdown('<div class="ft-h3">Hash MD5 dan bobot TF tiap token unik</div>'
                                + tabel_hash, unsafe_allow_html=True)
                    st.markdown('<div class="ft-h3">Akumulasi vektor SimHash dan fingerprint</div>'
                                + bagian_vektor, unsafe_allow_html=True)

                with t3:
                    st.markdown('<div class="ft-h3">Jarak minimum (nearest neighbor) tiap kalimat</div>'
                                + tabel_nearest_neighbor(r), unsafe_allow_html=True)
                    st.markdown('<div class="ft-h3">Perhitungan jarak Hamming (A &times; B)</div>'
                                + tabel_hamming_semua(r), unsafe_allow_html=True)

                with t4:
                    rotasi = r.get("detail_rotasi", [])
                    if rotasi:
                        geser_idx = st.selectbox(
                            "Pilih pergeseran rotasi kanan",
                            range(len(rotasi)),
                            format_func=lambda i, rt=rotasi: "Geser {} bit ({} kandidat)".format(
                                rt[i]["geser"], len(rt[i]["kandidat"])
                            ),
                            key="rot_{}".format(idx),
                        )
                        st.markdown(
                            '<div class="ft-h3">Urutan desimal setelah geser kanan {} bit</div>'.format(
                                rotasi[geser_idx]["geser"]
                            ) + tabel_rotasi_detail(rotasi[geser_idx], r["parameter"]["ambang"]),
                            unsafe_allow_html=True,
                        )
                    st.markdown('<div class="ft-h3">Kandidat setelah geser kanan dan '
                                "pengurutan</div>"
                                '<p class="ft-note">Fingerprint digeser ke kanan 0, 2, dan 4 '
                                "bit, diurutkan menurut nilai desimal, lalu kalimat yang "
                                "bertetangga dihitung jarak Hamming-nya.</p>" + kandidat,
                                unsafe_allow_html=True)

                with t5:
                    st.markdown('<div class="ft-h3">Fingerprint tiap kalimat</div>'
                                + fingerprint, unsafe_allow_html=True)

# ---------- Kredit pembuat ----------
st.markdown(
    '<footer class="ft-credit">'
    '<div class="ft-credit-title">Pembuat — Forensic Text (IT9443)</div>'
    '<ul class="ft-credit-list">'
    '<li><span class="ft-credit-nim">71231019</span> Nicolas Krisna Prawirajati</li>'
    '<li><span class="ft-credit-nim">71231023</span> Yehezkiel Darren Putra Wardoyo</li>'
    '<li><span class="ft-credit-nim">71231054</span> Benedictus Karol Wojtyfa Putra Santoso</li>'
    '</ul>'
    '</footer>',
    unsafe_allow_html=True,
)
