# Dokumentasi Rinci Pipeline Aplikasi Deteksi Kemiripan Dokumen (`uas-fortext`)

Dokumen ini memaparkan secara mendalam arsitektur, alur pemrosesan (*pipeline*) ujung-ke-ujung (*end-to-end*), formula matematis, contoh penelusuran perhitungan manual, serta **source code lengkap** dari seluruh modul pada proyek **Deteksi Duplikat dan Hampir Duplikat Dokumen Menggunakan SimHash dan Jarak Hamming (`uas-fortext`)**.

---

## Daftar Isi

1. [Ringkasan Arsitektur dan Struktur Direktori](#1-ringkasan-arsitektur-dan-struktur-direktori)
2. [Diagram Alur Pipeline End-to-End](#2-diagram-alur-pipeline-end-to-end)
3. [Pemetaan Pipeline terhadap Ketentuan Tugas A (IT9443)](#3-pemetaan-pipeline-terhadap-ketentuan-tugas-a-it9443)
4. [Penjelasan Rinci Tahap Demi Tahap & Source Code](#4-penjelasan-rinci-tahap-demi-tahap--source-code)
   - [Tahap 0: Lapisan Antarmuka & Manajemen State (`app.py`, `ui/state.py`)](#tahap-0-lapisan-antarmuka--manajemen-state)
   - [Tahap 1: Validasi Input & Pembentukan Pasangan Dokumen (`fortext/comparison.py`)](#tahap-1-validasi-input--pembentukan-pasangan-dokumen)
   - [Tahap 2: Pra-Pemrosesan Teks (`fortext/preprocessing.py`)](#tahap-2-pra-pemrosesan-teks)
   - [Tahap 3: Pembentukan Fingerprint SimHash (`fortext/fingerprint.py`)](#tahap-3-pembentukan-fingerprint-simhash)
   - [Tahap 4: Perhitungan Jarak Hamming, Rotasi Bit, & Pencarian Kandidat (`fortext/hamming.py`)](#tahap-4-perhitungan-jarak-hamming-rotasi-bit--pencarian-kandidat)
   - [Tahap 5: Perbandingan Pasangan Dokumen, Persentase Kemiripan, & Klasifikasi (`fortext/comparison.py`)](#tahap-5-perbandingan-pasangan-dokumen-persentase-kemiripan--klasifikasi)
   - [Tahap 6: Rendering Visualisasi & Komponen Antarmuka (`ui/components.py`, `ui/styles.css`)](#tahap-6-rendering-visualisasi--komponen-antarmuka)
   - [Tahap 7: Pengujian Otomatis (`tests/test_fortext.py`, `tests/test_ui.py`)](#tahap-7-pengujian-otomatis)
5. [Penelusuran Perhitungan Manual (*Worked Example*)](#5-penelusuran-perhitungan-manual-worked-example)
6. [Struktur Data Input dan Output Pipeline](#6-struktur-data-input-dan-output-pipeline)
7. [Analisis Kompleksitas Waktu dan Ruang](#7-analisis-kompleksitas-waktu-dan-ruang)
8. [Catatan Teknis dan Batasan Implementasi](#8-catatan-teknis-dan-batasan-implementasi)

---

## 1. Ringkasan Arsitektur dan Struktur Direktori

Aplikasi `uas-fortext` dibangun dengan prinsip **pemisahan tanggung jawab (*separation of concerns*)** menjadi tiga lapisan utama:

1. **Lapisan Inti Algoritma (`fortext/`)**: Murni Python standar (`re`, `hashlib`, `collections.Counter`) tanpa ketergantungan pada pustaka eksternal maupun Streamlit. Dapat dijalankan dan diuji secara independen.
2. **Lapisan Antarmuka (`app.py`, `ui/`)**: Menggunakan **Streamlit** (`streamlit>=1.40`) dengan manajemen state sesi (`st.session_state`) serta rendering komponen HTML/SVG/CSS khusus.
3. **Lapisan Pengujian (`tests/`)**: Menguji logika inti dengan `unittest` standar Python serta alur interaksi UI dengan `streamlit.testing.v1.AppTest`.

```text
uas-fortext/
├── app.py                   # Entry point aplikasi Streamlit (tata letak & orkestrasi UI)
├── requirements.txt         # Dependensi runtime (streamlit>=1.40)
├── .streamlit/
│   └── config.toml          # Konfigurasi tema dasar Streamlit
├── fortext/                 # Paket inti algoritma SimHash & Jarak Hamming
│   ├── __init__.py          # Ekspor API publik: bandingkan, bandingkan_banyak
│   ├── preprocessing.py     # Tahap pra-pemrosesan: normalisasi, segmentasi kalimat, tokenisasi
│   ├── fingerprint.py       # Tahap SimHash: hash MD5, TF, vektor bobot, fingerprint b-bit
│   ├── hamming.py           # Tahap Hamming: XOR+popcount, rotasi bit, kandidat terurut
│   └── comparison.py        # Tahap agregasi: matriks A×B, persentase, klasifikasi, multi-dokumen
├── ui/                      # Paket komponen antarmuka Streamlit
│   ├── __init__.py          # Penanda paket UI
│   ├── state.py             # Manajemen daftar dokumen di st.session_state
│   ├── components.py        # Generator HTML tabel, lencana status, diagram donat SVG
│   └── styles.css           # Stylesheet khusus tema pemeriksaan forensik teks
├── contoh/                  # Korpus mini uji (contoh1.txt s.d. contoh10.txt)
└── tests/                   # Pengujian otomatis
    ├── test_fortext.py      # 10 unit test logika inti
    └── test_ui.py           # 4 integration test antarmuka Streamlit (AppTest)
```

> **Catatan:** Direktori kerja juga memuat berkas pendukung non-runtime seperti `README.md`, `PIPELINE.md`, `TugasPemrogramanAkhirForTex26.pdf`, `pyproject.toml`, `index.html` (purwarupa antarmuka HTML statis awal yang tidak dipanggil oleh `app.py`), serta `src/uas_fortext/__init__.py` (kerangka awal bawaan `uv`). Pipeline aplikasi aktif sepenuhnya dijalankan melalui `app.py` → `fortext/` + `ui/`.

### Sifat Sistem

- **Algoritma Utama**: SimHash berbasis *unigram* dengan bobot *Term Frequency (TF)* lokal per kalimat dan metrik *Jarak Hamming*.
- **Deterministik (*Rule-Based*)**: Sistem **tidak** melatih model *machine learning* (tidak ada *training*, *epoch*, *loss*, atau bobot terpelajar). Masukan yang sama dengan parameter yang sama akan selalu menghasilkan keluaran yang 100% identik di setiap eksekusi.

---

## 2. Diagram Alur Pipeline End-to-End

```mermaid
flowchart TD
    U["Pengguna: Unggah .txt / Tempel Teks / Muat Contoh"] --> S["ui/state.py: Simpan di st.session_state"]
    S --> P["app.py: Baca Parameter b, ambang, ambang_min"]
    P --> V{"Validasi bandingkan_banyak"}
    V -->|"Dokumen < 2 atau kosong"| ERR["Tampilkan st.error"]
    V -->|"Valid"| PAIR["Bentuk C(n,2) Pasangan Unik Dokumen A, B"]

    PAIR --> NORM["preprocessing.normalisasi: Lowercase"]
    NORM --> SEG["preprocessing.segmentasi_kalimat: Regex & ID 1..N"]
    SEG --> TOK["preprocessing.tokenisasi: Unigram regex w+"]
    TOK --> TF["fingerprint: Hitung Term Frequency per Kalimat"]
    TF --> HASH["fingerprint.hash_token: MD5 mod 2^b"]
    HASH --> VEC["fingerprint: Akumulasi Vektor V berdimensi b"]
    VEC --> FP["fingerprint: Konversi V > 0 jadi 1, <= 0 jadi 0"]

    FP --> FULL["comparison: Perbandingan Penuh A x B dengan Jarak Hamming"]
    FP --> ROT["hamming.cari_kandidat_urut: Rotasi 0, 2, 4 bit + Sort + Cek Tetangga"]

    FULL --> NN["Cari Jarak Terkecil Nearest Neighbor per Kalimat"]
    NN --> PCT1["Hitung persen_mirip: jarak < ambang"]
    NN --> PCT2["Hitung persen_minimal: jarak <= ambang_min"]

    PCT1 --> CLS{"Klasifikasi Status"}
    CLS -->|">= 80%"| D["DUPLIKAT"]
    CLS -->|">= 30% dan < 80%"| H["HAMPIR DUPLIKAT"]
    CLS -->|"< 30%"| T["TIDAK DUPLIKAT"]

    D --> OUT["Kembalikan Dictionary Hasil"]
    H --> OUT
    T --> OUT
    PCT2 --> OUT
    ROT --> OUT

    OUT --> UI["ui/components.py: Metrik, Donat SVG, Tabel Ringkasan, Expander Rincian"]
```

---

## 3. Pemetaan Pipeline terhadap Ketentuan Tugas A (IT9443)

Tabel berikut memetakan secara eksplisit langkah teknis pada *Panduan Tugas Pemrograman Akhir ForTex (IT9443) – Tugas A* ke fungsi dan berkas aktual dalam kode sumber:

| Langkah Panduan | Deskripsi Ketentuan Teknis | Implementasi pada Kode Sumber |
| :---: | :--- | :--- |
| **1–2** | Korpus mini minimal 5 dokumen `.txt` | Folder `contoh/` berisi 10 berkas (`contoh1.txt` s.d. `contoh10.txt`) |
| **3** | Program pembanding dokumen dengan SimHash | `fortext/comparison.py` (`bandingkan`, `bandingkan_banyak`) & `app.py` |
| **4** | Normalisasi teks menjadi huruf kecil | `fortext/preprocessing.py` → `normalisasi()` |
| **5** | Segmentasi kalimat & pemberian ID tiap kalimat | `fortext/preprocessing.py` → `segmentasi_kalimat()` |
| **6** | Membentuk *shingles* ukuran unigram (token) | `fortext/preprocessing.py` → `tokenisasi()` |
| **7** | Generasi nilai hash unik per token (desimal) | `fortext/fingerprint.py` → `hash_token()` (MD5 deterministik) |
| **8** | Hitung *term frequency* (`tf`) sebagai bobot | `fortext/fingerprint.py` → `Counter(token)` di `fingerprint_kalimat()` |
| **9** | Tentukan dimensi `b` dan ubah hash ke biner `b`-bit | `fortext/fingerprint.py` → `nilai % (2 ** b)` & ekstraksi bit `(h >> (b - 1 - i)) & 1` |
| **10** | Akumulasi vektor `v` (`+tf` jika bit 1, `-tf` jika bit 0) | `fortext/fingerprint.py` → loop vektor `v[i]` di `fingerprint_kalimat()` |
| **11** | Konversi vektor ke fingerprint `b`-bit (`> 0` → `1`, `<= 0` → `0`) | `fortext/fingerprint.py` → pembentukan `fp` di `fingerprint_kalimat()` |
| **12–13** | Simpan fingerprint & hitung jarak Hamming (XOR) antar kalimat | `fortext/hamming.py` → `hamming()`, dipanggil di `fortext/comparison.py` |
| **14** | Operasi geser kanan 2 bit (`2 >> B`) & hitung ulang Hamming | `fortext/hamming.py` → `geser_kanan()` (rotasi bit 0, 2, 4) |
| **15** | Sortir nilai desimal kecil ke tinggi & hitung Hamming tetangga | `fortext/hamming.py` → `cari_kandidat_urut()` |
| **16** | Pasangan kalimat dengan jarak `< ambang` dianggap mirip & tentukan status dokumen | `fortext/comparison.py` → `persen_mirip` & klasifikasi 3 kelas |
| **17 (Bonus)** | Tambahkan persentase kemiripan dengan jarak Hamming sangat minimal | `fortext/comparison.py` → `persen_minimal` (dengan parameter `ambang_min`) |

---

## 4. Penjelasan Rinci Tahap Demi Tahap & Source Code

---

### Tahap 0: Lapisan Antarmuka & Manajemen State

Tahap ini bertanggung jawab atas interaksi pengguna, pengelolaan daftar dokumen dinamis di memori sesi Streamlit (`st.session_state`), pengambilan parameter eksekusi, serta pemanggilan mesin perbandingan `bandingkan_banyak()`.

#### Cara Kerja Manajemen State (`ui/state.py`)

1. **`init()`**: Saat sesi pertama kali dibuka, sistem langsung membuat 2 slot dokumen kosong (`Dokumen 1` dan `Dokumen 2`) dengan `next_id = 1`.
2. **`tambah(nama=None, teks="")`**: Menambahkan entri baru ke `st.session_state.docs` dengan ID menaik (`next_id`) agar key widget Streamlit (`teks_<id>`, `berkas_<id>`, `hapus_<id>`) tidak pernah bertabrakan meski dokumen sebelumnya dihapus.
3. **`hapus(doc_id)`**: Menghapus dokumen berdasarkan ID. Sistem menerapkan penjagaan minimum: jika jumlah dokumen `<= 2`, penghapusan ditolak dan `st.session_state.pesan` diisi `"Minimal harus ada 2 dokumen."`.
4. **`muat_berkas(doc_id)`**: Callback ketika berkas `.txt` diunggah via `st.file_uploader`. Isi berkas didekode sebagai UTF-8 (`errors="replace"` untuk mencegah crash akibat karakter non-UTF-8), lalu diisikan ke `textarea` dokumen tersebut sekaligus mengubah nama kartu dokumen menjadi nama berkas.
5. **`muat_contoh()`**: Mengosongkan semua dokumen saat ini, membaca seluruh berkas `*.txt` di folder `contoh/` secara terurut alfabetis, memuatnya ke dalam state, serta menghapus hasil perbandingan sebelumnya.

#### Source Code: `ui/state.py`

```python
"""Pengelolaan daftar dokumen di st.session_state."""

from pathlib import Path

import streamlit as st

DIR_CONTOH = Path(__file__).resolve().parent.parent / "contoh"


def init():
    if "docs" not in st.session_state:
        st.session_state.docs = []     # [{"id": int, "nama": str}]
        st.session_state.next_id = 1
        tambah()
        tambah()


def tambah(nama=None, teks=""):
    i = st.session_state.next_id
    st.session_state.next_id += 1
    st.session_state.docs.append({"id": i, "nama": nama or "Dokumen {}".format(i)})
    st.session_state["teks_{}".format(i)] = teks


def hapus(doc_id):
    if len(st.session_state.docs) <= 2:
        st.session_state.pesan = "Minimal harus ada 2 dokumen."
        return
    st.session_state.pesan = ""
    st.session_state.docs = [d for d in st.session_state.docs if d["id"] != doc_id]
    st.session_state.pop("teks_{}".format(doc_id), None)
    st.session_state.pop("berkas_{}".format(doc_id), None)


def muat_berkas(doc_id):
    """Callback file_uploader: isi textarea dengan isi berkas, nama dokumen = nama berkas."""
    f = st.session_state.get("berkas_{}".format(doc_id))
    if f is None:
        return
    st.session_state["teks_{}".format(doc_id)] = f.getvalue().decode("utf-8", errors="replace")
    for d in st.session_state.docs:
        if d["id"] == doc_id:
            d["nama"] = f.name


def muat_contoh():
    """Ganti semua dokumen dengan berkas di folder contoh/."""
    for d in st.session_state.docs:
        st.session_state.pop("teks_{}".format(d["id"]), None)
        st.session_state.pop("berkas_{}".format(d["id"]), None)
    st.session_state.docs = []
    for p in sorted(DIR_CONTOH.glob("*.txt")):
        tambah(p.name, p.read_text(encoding="utf-8"))
    st.session_state.pesan = ""
    st.session_state.pop("hasil", None)
```

#### Cara Kerja Entry Point (`app.py`)

- Mengatur konfigurasi halaman (`layout="wide"`), menyisipkan CSS khusus (`muat_css()`), dan menginisialisasi state (`state.init()`).
- Merender kartu dokumen dalam grid 2 kolom (`st.columns(2)`), masing-masing dilengkapi tombol `Hapus`, `st.file_uploader` (khusus `.txt`), dan `st.text_area`.
- Menyediakan panel parameter runtime:
  - `b` (*Jumlah bit*): rentang `8`–`128`, default `64`.
  - `ambang` (*Ambang jarak Hamming*): rentang `1`–`64`, default `10`.
  - `ambang_min` (*Ambang "sangat minimal"*): rentang `0`–`64`, default `3`.
- Ketika tombol **"Bandingkan dokumen"** ditekan, `app.py` mengumpulkan seluruh dokumen aktif lalu memanggil `bandingkan_banyak(dokumen, int(b), int(ambang), int(ambang_min))` dan menyimpan hasilnya di `st.session_state.hasil`.
- Merender ringkasan (4 kartu metrik, diagram lingkaran SVG, tabel ringkasan) serta rincian per pasangan di dalam `st.expander` (pasangan kalimat mirip, kandidat hasil geser kanan & pengurutan, dan tabel fingerprint lengkap desimal & biner).

#### Source Code: `app.py`

```python
"""
Tugas Pemrograman Akhir Forensic Text (IT9443) - Tugas A
Deteksi Duplikat / Hampir Duplikat dengan SimHash

NIM  : ........ (isi)
Nama : ........ (isi)

Cara menjalankan:
    pip install -r requirements.txt
    streamlit run app.py
Browser akan terbuka otomatis di http://localhost:8501
"""

import streamlit as st

from fortext import bandingkan_banyak
from ui import state
from ui.components import (IKON_STATUS, diagram_lingkaran, esc, muat_css,
                           rincian_pasangan, tabel_ringkasan)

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
        for r in hasil["hasil"]:
            if "error" in r:
                continue
            judul = "{} {} – {} ({})".format(IKON_STATUS[r["status"]], r["nama_a"],
                                            r["nama_b"], r["status"])
            with st.expander(judul):
                mirip, kandidat, fingerprint = rincian_pasangan(r)
                st.markdown('<div class="ft-h3">Pasangan kalimat mirip (A = {}, B = {})'
                            "</div>".format(esc(r["nama_a"]), esc(r["nama_b"])) + mirip,
                            unsafe_allow_html=True)
                st.markdown('<div class="ft-h3">Kandidat setelah geser kanan dan '
                            "pengurutan</div>"
                            '<p class="ft-note">Fingerprint digeser ke kanan 0, 2, dan 4 '
                            "bit, diurutkan menurut nilai desimal, lalu kalimat yang "
                            "bertetangga dihitung jarak Hamming-nya.</p>" + kandidat,
                            unsafe_allow_html=True)
                st.markdown('<div class="ft-h3">Fingerprint tiap kalimat</div>'
                            + fingerprint, unsafe_allow_html=True)
```

---

### Tahap 1: Validasi Input & Pembentukan Pasangan Dokumen

Paket `fortext/` mengekspor dua fungsi publik melalui `fortext/__init__.py`:

#### Source Code: `fortext/__init__.py`

```python
"""Paket inti deteksi duplikat / hampir duplikat dengan SimHash (tanpa dependensi luar)."""

from .comparison import bandingkan, bandingkan_banyak

__all__ = ["bandingkan", "bandingkan_banyak"]
```

Sebelum proses SimHash dijalankan secara berpasangan di `bandingkan_banyak()`:
1. Memastikan jumlah dokumen minimal 2 (`len(dokumen) < 2` → kembalikan pesan galat).
2. Memastikan setiap dokumen memiliki setidaknya satu kalimat bertoken dengan memanggil `proses_dokumen(d["teks"], b)`. Jika ada dokumen kosong atau hanya berisi tanda baca/spasi, sistem langsung menghentikan proses dan menyebutkan daftar nama dokumen yang kosong.
3. Membentuk semua kombinasi pasangan unik dokumen tanpa pengulangan dengan loop bersarang `for i in range(len(dokumen))` dan `for j in range(i + 1, len(dokumen))`. Untuk $N$ dokumen, jumlah pasangan adalah:

$$P = \binom{N}{2} = \frac{N(N - 1)}{2}$$

Sebagai contoh, untuk 10 dokumen pada folder `contoh/`, terbentuk $\frac{10 \times 9}{2} = 45$ pasangan unik.

*(Source code lengkap `fortext/comparison.py` disajikan pada Tahap 5.)*

---

### Tahap 2: Pra-Pemrosesan Teks

Modul `fortext/preprocessing.py` menjalankan tiga operasi berurutan pada teks dokumen:

1. **Normalisasi (`normalisasi`)**:
   Mengubah seluruh karakter menjadi huruf kecil (*case folding*) via `teks.lower()`. Tujuannya agar kata yang sama dengan kapitalisasi berbeda (misalnya `"Universitas"`, `"UNIVERSITAS"`, `"universitas"`) menghasilkan token dan nilai hash yang identik. Sistem secara sengaja **tidak** melakukan *stemming*, *lemmatization*, atau penghapusan *stopword*, sesuai spesifikasi tugas.
2. **Segmentasi Kalimat (`segmentasi_kalimat`)**:
   Memecah teks berdasarkan ekspresi reguler `r"(?<=[.!?])\s+|\n+"`:
   - `(?<=[.!?])\s+` (*positive lookbehind*): memotong pada spasi/whitespace yang muncul tepat setelah tanda `.`, `!`, atau `?`, sehingga tanda baca akhir kalimat tetap melekat pada kalimat sebelumnya.
   - `|\n+`: memotong pada satu atau lebih karakter baris baru (*newline*), berguna untuk judul, subbab, atau poin daftar tanpa titik akhir.
   - Potongan kosong dibuang setelah `.strip()`, lalu setiap kalimat diberi indeks urut mulai dari `1` dalam format `{"id": i + 1, "teks": p}`.
3. **Tokenisasi Unigram (`tokenisasi`)**:
   Memecah satu kalimat menjadi daftar kata (*unigram shingles*) menggunakan `re.findall(r"\w+", kalimat)`. Pola `\w+` mengekstrak rangkaian karakter alfanumerik (huruf Unicode, angka, dan underscore), sehingga tanda baca seperti koma, titik, tanda kutip, atau tanda hubung otomatis terbuang.

#### Source Code: `fortext/preprocessing.py`

```python
"""
BAGIAN 1 - PRA-PEMROSESAN TEKS (langkah 4 s.d. 6 di panduan)
"""

import re


def normalisasi(teks):
    """Langkah 4: ubah semua huruf menjadi huruf kecil."""
    return teks.lower()


def segmentasi_kalimat(teks):
    """
    Langkah 5: pecah teks menjadi kalimat dan beri id tiap kalimat.
    Pemisah kalimat: tanda . ! ? yang diikuti spasi, atau baris baru.
    """
    potongan = re.split(r"(?<=[.!?])\s+|\n+", teks)
    potongan = [p.strip() for p in potongan if p.strip()]
    return [{"id": i + 1, "teks": p} for i, p in enumerate(potongan)]


def tokenisasi(kalimat):
    """Langkah 6: shingle berukuran unigram = satu kata (token)."""
    return re.findall(r"\w+", kalimat)
```

---

### Tahap 3: Pembentukan Fingerprint SimHash

Modul `fortext/fingerprint.py` mengubah setiap kalimat menjadi representasi biner tetap sepanjang $b$ bit (*locality-sensitive hash*) yang disebut **fingerprint SimHash**. Properti utama SimHash adalah dua kalimat yang memiliki banyak token yang sama akan menghasilkan fingerprint yang nilai bit-bitnya hampir sama (jarak Hamming kecil).

#### Rincian Langkah Matematis

1. **Hash Token Deterministik (`hash_token(token, b)`)**:
   Token dikodekan ke UTF-8 lalu di-hash menggunakan **MD5** (menghasilkan digest 128-bit heksadesimal), dikonversi menjadi bilangan bulat basis-10, lalu dipotong ke rentang $b$ bit dengan operasi modulo:
   $$h_b(t) = \text{int}(\text{MD5}(\text{UTF8}(t)), 16) \bmod 2^b$$
   *Alasan pemilihan MD5*: Fungsi `hash()` bawaan Python diacak per sesi proses (*PYTHONHASHSEED*), sehingga tidak reprodusibel. MD5 menjamin nilai hash selalu konsisten di setiap eksekusi dan mesin. (MD5 dipakai untuk konsistensi pemetaan bit, bukan untuk tujuan keamanan kriptografis.)
2. **Pembobotan *Term Frequency* (`Counter(token)`)**:
   Untuk kalimat $s$, dihitung frekuensi kemunculan tiap token unik $t$:
   $$\text{TF}(t, s) = \text{jumlah kemunculan token } t \text{ pada kalimat } s$$
   Jika kalimat tidak memiliki satu pun token alfanumerik (misalnya hanya `"!!!"`), fungsi mengembalikan `None` dan kalimat tersebut dilewati oleh `proses_dokumen()`.
3. **Akumulasi Vektor Bobot $V \in \mathbb{Z}^b$**:
   Vektor $V = [0, 0, \dots, 0]$ sepanjang $b$ diinisialisasi nol. Untuk setiap pasangan $(t, w)$ dengan $w = \text{TF}(t, s)$ dan setiap posisi bit $i \in \{0, 1, \dots, b-1\}$ dari kiri (*Most Significant Bit* ke *Least Significant Bit*, yakni `bit = (h >> (b - 1 - i)) & 1`):
   $$V[i] \leftarrow \begin{cases} V[i] + w, & \text{jika bit ke-}i\text{ dari } h_b(t) = 1 \\ V[i] - w, & \text{jika bit ke-}i\text{ dari } h_b(t) = 0 \end{cases}$$
4. **Binarisasi Menjadi Fingerprint $b$-bit**:
   Setiap komponen vektor $V[i]$ diproyeksikan menjadi satu bit:
   $$\text{FP}[i] = \begin{cases} 1, & \text{jika } V[i] > 0 \\ 0, & \text{jika } V[i] \le 0 \end{cases}$$
   Deretan bit tersebut disusun kembali menjadi integer `fp` melalui operasi geser kiri dan OR bit: `fp = (fp << 1) | (1 if v[i] > 0 else 0)`.
5. **Orkestrasi Satu Dokumen (`proses_dokumen(teks, b)`)**:
   Menjalankan `normalisasi` → `segmentasi_kalimat` → `fingerprint_kalimat`, lalu melampirkan field `"fp"` pada setiap kamus kalimat yang valid.

#### Source Code: `fortext/fingerprint.py`

```python
"""
BAGIAN 2 - PEMBENTUKAN FINGERPRINT SIMHASH (langkah 7 s.d. 11)
"""

import hashlib
from collections import Counter

from .preprocessing import normalisasi, segmentasi_kalimat, tokenisasi


def hash_token(token, b):
    """
    Langkah 7: ubah token menjadi bilangan desimal (hash) lalu
    potong menjadi b bit. Dipakai MD5 agar hasilnya selalu sama
    setiap program dijalankan (hash() bawaan Python berubah-ubah).
    """
    nilai = int(hashlib.md5(token.encode("utf-8")).hexdigest(), 16)
    return nilai % (2 ** b)


def fingerprint_kalimat(kalimat, b):
    """
    Langkah 8 s.d. 11: membuat fingerprint b bit untuk satu kalimat.
      - hitung tf tiap token (bobot)
      - vektor v (b komponen), awalnya 0 semua
      - bit hash = 1 -> v[i] += tf ; bit hash = 0 -> v[i] -= tf
      - fingerprint: v[i] > 0 jadi 1, selain itu (<= 0) jadi 0
    Mengembalikan (fingerprint dalam bentuk integer, None jika kalimat kosong).
    """
    token = tokenisasi(kalimat)
    if not token:
        return None

    tf = Counter(token)            # langkah 8: frekuensi term
    v = [0] * b                    # langkah 9: vektor berdimensi b

    for kata, bobot in tf.items():
        h = hash_token(kata, b)
        for i in range(b):
            bit = (h >> (b - 1 - i)) & 1   # bit ke-i dari kiri
            if bit == 1:
                v[i] += bobot              # langkah 10: tambah
            else:
                v[i] -= bobot              # langkah 10: kurang

    fp = 0
    for i in range(b):                     # langkah 11: vektor -> bit
        fp = (fp << 1) | (1 if v[i] > 0 else 0)
    return fp


def proses_dokumen(teks, b):
    """Jalankan normalisasi -> segmentasi -> fingerprint untuk satu dokumen."""
    teks = normalisasi(teks)
    hasil = []
    for k in segmentasi_kalimat(teks):
        fp = fingerprint_kalimat(k["teks"], b)
        if fp is not None:
            k["fp"] = fp
            hasil.append(k)
    return hasil
```

---

### Tahap 4: Perhitungan Jarak Hamming, Rotasi Bit, & Pencarian Kandidat

Modul `fortext/hamming.py` menyediakan empat fungsi utilitas berbasis operasi bitwise:

1. **Jarak Hamming (`hamming(x, y)`)**:
   Menghitung jumlah posisi bit yang berbeda antara dua fingerprint `x` dan `y` dengan operasi XOR (`^`) diikuti penghitungan bit `1` (*popcount*):
   $$d_H(x, y) = \text{popcount}(x \oplus y)$$
   Nilai $d_H = 0$ menandakan dua fingerprint identik sempurna; makin besar $d_H$, makin berbeda kedua kalimat.
2. **Rotasi Bit ke Kanan (`geser_kanan(x, n, b)`)**:
   Menggeser bit `x` ke kanan sejauh `n` posisi secara sirkular (*circular right shift*) dalam lebar `b` bit:
   $$\text{ROR}_b(x, n) = \big((x \gg n) \mid (x \ll (b - n))\big) \ \& \ (2^b - 1)$$
   Berbeda dengan geser kanan logis biasa yang membuang bit paling kanan, rotasi memasukkan kembali bit yang keluar di kanan ke posisi paling kiri sehingga informasi bit tetap utuh dan jarak Hamming antar dua fingerprint yang sama-sama dirotasi **tidak berubah** ($d_H(\text{ROR}(x,n), \text{ROR}(y,n)) = d_H(x,y)$).
3. **Format Biner (`bin_str(x, b)`)**:
   Mengubah integer `x` menjadi string biner dengan *zero-padding* tepat sepanjang `b` karakter untuk tampilan rincian UI.
4. **Pencarian Kandidat Terurut (`cari_kandidat_urut(dok_a, dok_b, b, ambang, daftar_geser)`)**:
   Mengimplementasikan teknik permutasi/rotasi & pengurutan (*sorting*) dari langkah 14–15 panduan tugas (terinspirasi skema Manku et al. untuk pencarian near-duplicate skala besar):
   - Untuk setiap offset rotasi $n \in \{0, 2, 4\}$:
     1. Rotasikan seluruh fingerprint kalimat Dokumen A dan Dokumen B ke kanan sebanyak $n$ bit.
     2. Gabungkan keduanya ke satu daftar dan urutkan secara menaik menurut nilai desimal hasil rotasi.
     3. Periksa setiap pasangan elemen bertetangga `(item[i], item[i+1])` yang berasal dari dokumen berbeda (`x[1] != y[1]`).
     4. Hitung jarak Hamming keduanya; jika `jarak <= ambang`, simpan ke daftar `kandidat_urut`.
   - *Intuisi*: Dua fingerprint yang mirip mungkin kebetulan berbeda di bit paling kiri (*MSB*) sehingga terpisah jauh saat diurutkan berdasarkan nilai desimal aslinya. Dengan melakukan rotasi bit lalu mengurutkan ulang, bit yang berbeda berpindah posisi sehingga kedua fingerprint berpeluang bersebelahan dan terdeteksi tanpa perbandingan penuh $O(m \times n)$.

#### Source Code: `fortext/hamming.py`

```python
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
    for n in daftar_geser:
        item = [(geser_kanan(k["fp"], n, b), "A", k["id"]) for k in dok_a]
        item += [(geser_kanan(k["fp"], n, b), "B", k["id"]) for k in dok_b]
        item.sort(key=lambda t: t[0])            # urut berdasarkan desimal

        for i in range(len(item) - 1):
            x, y = item[i], item[i + 1]
            if x[1] != y[1]:                     # harus beda dokumen
                jarak = hamming(x[0], y[0])
                if jarak <= ambang:
                    a, bb = (x, y) if x[1] == "A" else (y, x)
                    hasil.append({"geser": n, "id_a": a[2], "id_b": bb[2],
                                  "jarak": jarak})
    return hasil
```

---

### Tahap 5: Perbandingan Pasangan Dokumen, Persentase Kemiripan, & Klasifikasi

Modul `fortext/comparison.py` mengorkestrasi seluruh pipeline inti untuk satu pasangan dokumen (`bandingkan`) maupun kumpulan banyak dokumen (`bandingkan_banyak`).

#### Rincian Perhitungan pada `bandingkan()`

Misalkan Dokumen A menghasilkan $|A|$ kalimat dan Dokumen B menghasilkan $|B|$ kalimat.

1. **Perbandingan Penuh $A \times B$ & *Nearest Neighbor***:
   Untuk setiap pasangan $(k_a, k_b) \in A \times B$, dihitung $j = d_H(\text{fp}(k_a), \text{fp}(k_b))$. Sistem mencatat jarak minimum terbaik (*nearest neighbor*) dari tiap kalimat terhadap seluruh kalimat di dokumen lawannya:
   $$d_{\min}(k_a) = \min_{k_b \in B} d_H(\text{fp}(k_a), \text{fp}(k_b)), \qquad d_{\min}(k_b) = \min_{k_a \in A} d_H(\text{fp}(k_a), \text{fp}(k_b))$$
2. **Seleksi Pasangan Kalimat Mirip**:
   Semua pasangan kalimat dengan $d_H < \text{ambang}$ (operator ketat `<`) dikumpulkan dan diurutkan berdasarkan jarak terkecil (`pasangan_mirip`).
3. **Persentase Kemiripan Simetris (`persen_mirip`)**:
   Untuk mencegah bias terhadap salah satu dokumen (misalnya dokumen pendek yang seluruh kalimatnya muncul di dokumen sangat panjang), persentase dihitung secara simetris pada gabungan kedua dokumen — tiap kalimat dihitung maksimal satu kali:
   $$\text{sama}_A = \bigl|\{k_a \in A \mid d_{\min}(k_a) < \text{ambang}\}\bigr|, \qquad \text{sama}_B = \bigl|\{k_b \in B \mid d_{\min}(k_b) < \text{ambang}\}\bigr|$$
   $$\text{Persen Mirip} = \frac{\text{sama}_A + \text{sama}_B}{|A| + |B|} \times 100\%$$
4. **Klasifikasi Status Dokumen**:
   $$\text{Status} = \begin{cases} \texttt{DUPLIKAT}, & \text{jika } \text{Persen Mirip} \ge 80\% \\ \texttt{HAMPIR DUPLIKAT}, & \text{jika } 30\% \le \text{Persen Mirip} < 80\% \\ \texttt{TIDAK DUPLIKAT}, & \text{jika } \text{Persen Mirip} < 30\% \end{cases}$$
5. **Persentase Kemiripan Sangat Minimal (Fitur Bonus Langkah 17 — `persen_minimal`)**:
   Menggunakan rumus simetris yang sama, tetapi dengan batas ketat $d_{\min} \le \text{ambang\_min}$ (default `ambang_min = 3`, operator `<=`):
   $$\text{min}_A = \bigl|\{k_a \in A \mid d_{\min}(k_a) \le \text{ambang\_min}\}\bigr|, \qquad \text{min}_B = \bigl|\{k_b \in B \mid d_{\min}(k_b) \le \text{ambang\_min}\}\bigr|$$
   $$\text{Persen Minimal} = \frac{\text{min}_A + \text{min}_B}{|A| + |B|} \times 100\%$$
6. **Diagnostik Kandidat Rotasi**:
   Memanggil `cari_kandidat_urut(dok_a, dok_b, b, ambang, [0, 2, 4])` dan menyertakan hasilnya pada kunci `"kandidat_urut"`.

#### Source Code: `fortext/comparison.py`

```python
"""
BAGIAN 4 - PERBANDINGAN DOKUMEN (langkah 12, 16, 17)
"""

from .fingerprint import proses_dokumen
from .hamming import bin_str, cari_kandidat_urut, hamming


def bandingkan(teks_a, teks_b, b=64, ambang=10, ambang_min=3,
               batas_duplikat=80, batas_hampir=30):
    dok_a = proses_dokumen(teks_a, b)
    dok_b = proses_dokumen(teks_b, b)
    if not dok_a or not dok_b:
        return {"error": "Salah satu dokumen kosong / tidak punya kalimat."}

    # Langkah 12: Hamming semua pasangan kalimat A x B
    pasangan = []
    terbaik_a = {}   # id kalimat A -> jarak terkecil ke kalimat B mana pun
    terbaik_b = {}
    for ka in dok_a:
        for kb in dok_b:
            j = hamming(ka["fp"], kb["fp"])
            pasangan.append({"id_a": ka["id"], "id_b": kb["id"], "jarak": j})
            terbaik_a[ka["id"]] = min(terbaik_a.get(ka["id"], b), j)
            terbaik_b[kb["id"]] = min(terbaik_b.get(kb["id"], b), j)

    # Langkah 16: pasangan dengan jarak < ambang dianggap mirip
    mirip = sorted([p for p in pasangan if p["jarak"] < ambang],
                   key=lambda p: p["jarak"])
    sama_a = sum(1 for j in terbaik_a.values() if j < ambang)
    sama_b = sum(1 for j in terbaik_b.values() if j < ambang)
    persen_mirip = 100.0 * (sama_a + sama_b) / (len(dok_a) + len(dok_b))

    if persen_mirip >= batas_duplikat:
        status = "DUPLIKAT"
    elif persen_mirip >= batas_hampir:
        status = "HAMPIR DUPLIKAT"
    else:
        status = "TIDAK DUPLIKAT"

    # Langkah 17: persentase kalimat dengan jarak Hamming sangat minimal
    min_a = sum(1 for j in terbaik_a.values() if j <= ambang_min)
    min_b = sum(1 for j in terbaik_b.values() if j <= ambang_min)
    persen_min = 100.0 * (min_a + min_b) / (len(dok_a) + len(dok_b))

    # Langkah 14-15: geser kanan 2 bit, urutkan, hitung ulang Hamming
    kandidat = cari_kandidat_urut(dok_a, dok_b, b, ambang, [0, 2, 4])

    def tampil(dok):
        return [{"id": k["id"], "teks": k["teks"], "desimal": str(k["fp"]),
                 "biner": bin_str(k["fp"], b)} for k in dok]

    return {
        "status": status,
        "persen_mirip": round(persen_mirip, 2),
        "persen_minimal": round(persen_min, 2),
        "jumlah_kalimat_a": len(dok_a),
        "jumlah_kalimat_b": len(dok_b),
        "pasangan_mirip": mirip,
        "kandidat_urut": kandidat,
        "kalimat_a": tampil(dok_a),
        "kalimat_b": tampil(dok_b),
        "parameter": {"b": b, "ambang": ambang, "ambang_min": ambang_min},
    }


def bandingkan_banyak(dokumen, b=64, ambang=10, ambang_min=3):
    """
    Membandingkan sejumlah dokumen (minimal 2).
    Setiap pasangan dokumen (1-2, 1-3, 2-3, dst.) dibandingkan
    dengan fungsi bandingkan() di atas.
    dokumen: list berisi {"nama": ..., "teks": ...}
    """
    if len(dokumen) < 2:
        return {"error": "Minimal harus ada 2 dokumen."}
    # Pastikan tiap dokumen punya isi; sebutkan nama dokumen yang kosong
    kosong = [d["nama"] for d in dokumen if not proses_dokumen(d["teks"], b)]
    if kosong:
        return {"error": "Dokumen kosong: " + ", ".join(kosong) +
                ". Isi teksnya atau hapus dokumen tersebut."}
    hasil = []
    for i in range(len(dokumen)):
        for j in range(i + 1, len(dokumen)):
            r = bandingkan(dokumen[i]["teks"], dokumen[j]["teks"],
                           b, ambang, ambang_min)
            r["nama_a"] = dokumen[i]["nama"]
            r["nama_b"] = dokumen[j]["nama"]
            hasil.append(r)
    return {"hasil": hasil}
```

---

### Tahap 6: Rendering Visualisasi & Komponen Antarmuka

Modul `ui/components.py` dan `ui/styles.css` mengubah struktur data hasil dari `fortext` menjadi tampilan antarmuka yang bersih, aman terhadap XSS (semua teks mentah dari dokumen dibersihkan lewat `html.escape` melalui fungsi `esc()`), serta aksesibel (status dibedakan dengan **warna + bentuk ikon SVG + label teks**).

Komponen utama yang dibangun:
- **`muat_css()`**: Memuat Google Fonts (`Fira Sans` dan `Fira Code`) serta menyisipkan isi `ui/styles.css`.
- **`lencana(status)`**: Membuat stempel status (`DUPLIKAT` merah + ikon silang, `HAMPIR DUPLIKAT` kuning/amber + ikon segitiga peringatan, `TIDAK DUPLIKAT` hijau + ikon centang).
- **`diagram_lingkaran(hasil)`**: Membangun grafik donat SVG murni tanpa pustaka chart tambahan, menampilkan komposisi jumlah dan persentase ketiga status beserta total pasangan di tengah lingkaran.
- **`tabel_ringkasan(hasil)`**: Merangkum seluruh pasangan dokumen dalam satu tabel perbandingan (pasangan, lencana status, `% kalimat mirip`, `% kemiripan sangat minimal`).
- **`rincian_pasangan(r)`**: Menghasilkan tiga tabel rinci per pasangan dokumen: (1) tabel pasangan kalimat mirip, (2) tabel kandidat hasil geser kanan 0/2/4 bit dan pengurutan, dan (3) tabel seluruh fingerprint kalimat Dokumen A dan B dalam format desimal serta biner `b`-bit.

#### Source Code: `ui/components.py`

```python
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


def rincian_pasangan(r):
    """Kembalikan tiga potongan HTML: pasangan mirip, kandidat urut, fingerprint."""
    t_a = {k["id"]: k["teks"] for k in r["kalimat_a"]}
    t_b = {k["id"]: k["teks"] for k in r["kalimat_b"]}

    mirip = tabel(
        ["Jarak", "Kalimat A", "Kalimat B"],
        [[p["jarak"], _kalimat(t_a, p["id_a"]), _kalimat(t_b, p["id_b"])]
         for p in r["pasangan_mirip"]])

    kandidat = tabel(
        ["Geser", "Jarak", "Kalimat A", "Kalimat B"],
        [[p["geser"], p["jarak"], _kalimat(t_a, p["id_a"]), _kalimat(t_b, p["id_b"])]
         for p in r["kandidat_urut"]])

    fp = []
    for kode, daftar in (("A", r["kalimat_a"]), ("B", r["kalimat_b"])):
        for k in daftar:
            fp.append([kode, k["id"], esc(k["teks"]), k["desimal"],
                       '<span class="ft-mono">{}</span>'.format(k["biner"])])
    fingerprint = tabel(["Dok", "ID", "Kalimat", "Desimal", "Biner"], fp)
    return mirip, kandidat, fingerprint
```

#### Source Code: `ui/styles.css`

```css
/* Gaya untuk komponen HTML yang disisipkan lewat st.markdown, dan reskin
   widget bawaan Streamlit lewat selector [data-testid] resmi (bukan nama
   kelas hash). Tema: "berkas pemeriksaan teks" - flat, hairline, bertingkat
   jelas antara warna chrome (biru tinta) dan warna vonis (merah/kuning/hijau),
   supaya status pasangan tidak pernah tertukar dengan warna UI biasa. */

@import url('https://fonts.googleapis.com/css2?family=Fira+Code:wght@400;500;600;700&family=Fira+Sans:wght@300;400;500;600;700;800&display=swap');

:root {
  --ft-bg: #EEF1F3;
  --ft-card: #FFFFFF;
  --ft-ink: #15202B;
  --ft-line: #D9DEE3;
  --ft-muted: #57636E;

  --ft-accent: #1B4965;   /* biru tinta: warna chrome/aksi, tidak dipakai utk vonis */
  --ft-accent-ink: #0E2F43;

  --ft-bad: #9A2B2B;      /* DUPLIKAT */
  --ft-warn: #8A5A0E;     /* HAMPIR DUPLIKAT */
  --ft-ok: #1D7A5B;       /* TIDAK DUPLIKAT */

  --ft-radius: 3px;
}

html, body, [class*="css"], [data-testid]:not([data-testid="stIconMaterial"]) {
  font-family: "Fira Sans", system-ui, sans-serif;
}

[data-testid="stAppViewContainer"], [data-testid="stMain"] { background: var(--ft-bg); }

::selection { background: var(--ft-accent); color: #fff; }
:focus-visible { outline: 2px solid var(--ft-accent); outline-offset: 2px; }

/* ---------- Masthead ---------- */
.ft-judul {
  font-size: 2.1rem; font-weight: 800; letter-spacing: -.02em;
  margin: 0 0 10px; line-height: 1.15; color: var(--ft-ink);
}
.ft-sub {
  color: var(--ft-muted); margin: 0 0 16px; max-width: 70ch; font-size: .98rem;
}
.ft-rule { width: 56px; height: 3px; background: var(--ft-accent); margin: 0 0 22px; border: 0; }

.ft-note { color: var(--ft-muted); font-size: .88rem; margin: 6px 0; }
.ft-h3 { font-size: 1rem; font-weight: 600; margin: 18px 0 6px; color: var(--ft-ink); }

/* ---------- Judul seksi (st.subheader) ---------- */
[data-testid="stHeading"] h3 {
  font-weight: 700; color: var(--ft-ink); letter-spacing: -.01em;
}

/* ---------- Kartu berbingkai (st.container(border=True)) ----------
   Spina aksen di kiri menggantikan bingkai SaaS generik + sudut tajam. */
[data-testid="stVerticalBlock"][data-test-wrap] {
  border: 1px solid var(--ft-line) !important;
  border-left: 3px solid var(--ft-accent) !important;
  border-radius: var(--ft-radius) !important;
  background: var(--ft-card) !important;
  box-shadow: none !important;
}

/* ---------- Tombol ---------- */
[data-testid="stBaseButton-primary"] {
  background: var(--ft-accent) !important; border-color: var(--ft-accent) !important;
  border-radius: var(--ft-radius) !important; font-weight: 600;
}
[data-testid="stBaseButton-primary"]:hover {
  background: var(--ft-accent-ink) !important; border-color: var(--ft-accent-ink) !important;
}
[data-testid="stBaseButton-secondary"] {
  border-radius: var(--ft-radius) !important; border-color: var(--ft-line) !important;
  color: var(--ft-ink) !important; background: var(--ft-card) !important;
}
[data-testid="stBaseButton-secondary"]:hover {
  border-color: var(--ft-accent) !important; color: var(--ft-accent) !important;
}

/* ---------- Input: unggah berkas, teks, angka ---------- */
[data-testid="stFileUploaderDropzone"] {
  border-radius: var(--ft-radius) !important; border: 1px dashed var(--ft-line) !important;
  background: var(--ft-bg) !important;
}
[data-testid="stFileUploaderDropzone"]:hover { border-color: var(--ft-accent) !important; }

[data-testid="stTextAreaRootElement"], [data-testid="stNumberInputContainer"] {
  border-radius: var(--ft-radius) !important;
}
[data-testid="stTextAreaRootElement"]:focus-within,
[data-testid="stNumberInputContainer"]:focus-within {
  border-color: var(--ft-accent) !important;
  box-shadow: 0 0 0 1px var(--ft-accent) !important;
}

/* ---------- Metrik ringkasan: nilai sebagai angka ukur (tabular mono) ---------- */
[data-testid="stMetricValue"] {
  font-family: "Fira Code", Consolas, monospace; font-weight: 600; color: var(--ft-ink);
}
[data-testid="stMetricLabel"] { color: var(--ft-muted); }

/* ---------- Expander (rincian tiap pasangan) ---------- */
[data-testid="stExpander"] {
  border: 1px solid var(--ft-line) !important; border-left: 3px solid var(--ft-line) !important;
  border-radius: var(--ft-radius) !important; background: var(--ft-card) !important;
}

/* ---------- Tabel ---------- */
.ft-scroll { overflow-x: auto; }
.ft-tabel { border-collapse: collapse; width: 100%; font-size: .9rem; }
.ft-tabel th, .ft-tabel td {
  text-align: left; padding: 9px 12px; vertical-align: top;
  border-bottom: 1px solid var(--ft-line);
}
.ft-tabel th {
  background: var(--ft-bg); font-weight: 600; color: var(--ft-ink);
  border-top: 1px solid var(--ft-line);
}
.ft-tabel tr:nth-child(even) td { background: #F8FAF9; }
.ft-mono {
  font-family: "Fira Code", Consolas, "Courier New", monospace;
  font-size: .78rem; word-break: break-all;
}

/* ---------- Diagram lingkaran komposisi status ---------- */
.ft-diagram { display: flex; flex-wrap: wrap; align-items: center; gap: 24px;
              margin: 4px 0 16px; }
.ft-diagram svg { width: 180px; height: 180px; flex: none; }
.ft-diagram-angka { fill: var(--ft-ink); font-size: 30px; font-weight: 700;
                    font-family: "Fira Code", monospace; text-anchor: middle; }
.ft-diagram-label { fill: var(--ft-muted); font-size: 12px; text-anchor: middle; }
.ft-legenda { list-style: none; margin: 0; padding: 0; display: grid; gap: 6px;
              font-size: .9rem; color: var(--ft-ink); }
.ft-legenda li { display: flex; align-items: center; gap: 8px; }
.ft-kotak { width: 12px; height: 12px; border-radius: 2px; flex: none; }
.ft-legenda-teks { min-width: 12ch; }
.ft-legenda-angka { font-family: "Fira Code", monospace; color: var(--ft-muted); }

/* ---------- Lencana status: cap tinta, bukan chip SaaS ----------
   Outline + latar transparan tipis + rotasi kecil = gaya stempel berkas.
   Warna masih menyandikan bentuk ikon di atasnya (bukan warna saja). */
.ft-badge {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 3px 10px; border-radius: 2px;
  font-weight: 700; font-size: .78rem; letter-spacing: .02em; white-space: nowrap;
  background: transparent; border: 1.5px solid currentColor;
  box-shadow: 0 0 0 1px var(--ft-card), 0 0 0 2.5px currentColor;
  transform: rotate(-1.2deg);
}
.ft-badge svg { width: 12px; height: 12px; flex: none; }
.ft-duplikat { color: var(--ft-bad); }
.ft-hampir   { color: var(--ft-warn); }
.ft-tidak    { color: var(--ft-ok); }
.ft-err { color: var(--ft-bad); font-weight: 600; }
```

#### Konfigurasi Tema Streamlit: `.streamlit/config.toml`

```toml
[theme]
base = "light"
primaryColor = "#0B3D2E"
backgroundColor = "#F2F6F4"
secondaryBackgroundColor = "#FFFFFF"
textColor = "#0B3D2E"

[browser]
gatherUsageStats = false
```

---

### Tahap 7: Pengujian Otomatis

Seluruh pipeline diverifikasi oleh 14 skenario pengujian otomatis (`10` unit test logika inti + `4` integration test UI Streamlit) menggunakan perintah:

```bash
python -m unittest discover -s tests -v
```

#### Source Code: `tests/test_fortext.py`

```python
"""Tes inti SimHash. Jalankan: python -m unittest discover -s tests -v"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fortext import bandingkan, bandingkan_banyak  # noqa: E402
from fortext.fingerprint import fingerprint_kalimat  # noqa: E402
from fortext.hamming import geser_kanan, hamming  # noqa: E402
from fortext.preprocessing import segmentasi_kalimat, tokenisasi  # noqa: E402


def baca(n):
    return (ROOT / "contoh" / "contoh{}.txt".format(n)).read_text(encoding="utf-8")


class TesPraProses(unittest.TestCase):
    def test_segmentasi(self):
        k = segmentasi_kalimat("Satu. Dua!\nTiga?")
        self.assertEqual([x["teks"] for x in k], ["Satu.", "Dua!", "Tiga?"])
        self.assertEqual([x["id"] for x in k], [1, 2, 3])

    def test_tokenisasi(self):
        self.assertEqual(tokenisasi("halo, dunia 2"), ["halo", "dunia", "2"])


class TesHamming(unittest.TestCase):
    def test_hamming(self):
        self.assertEqual(hamming(0b1010, 0b0110), 2)

    def test_geser_rotasi(self):
        self.assertEqual(geser_kanan(0b0001, 1, 4), 0b1000)

    def test_fingerprint_stabil(self):
        self.assertEqual(fingerprint_kalimat("a b c", 64), fingerprint_kalimat("a b c", 64))
        self.assertIsNone(fingerprint_kalimat("!!!", 64))


class TesPerbandingan(unittest.TestCase):
    def test_identik_duplikat(self):
        self.assertEqual(bandingkan(baca(1), baca(1))["status"], "DUPLIKAT")

    def test_contoh1_contoh2_hampir_duplikat(self):
        self.assertEqual(bandingkan(baca(1), baca(2))["status"], "HAMPIR DUPLIKAT")

    def test_contoh1_contoh3_tidak_duplikat(self):
        self.assertEqual(bandingkan(baca(1), baca(3))["status"], "TIDAK DUPLIKAT")

    def test_banyak_dokumen_semua_pasangan(self):
        d = [{"nama": str(i), "teks": baca(i)} for i in (1, 2, 3)]
        self.assertEqual(len(bandingkan_banyak(d)["hasil"]), 3)

    def test_error(self):
        self.assertIn("error", bandingkan_banyak([{"nama": "x", "teks": "a."}]))
        d = [{"nama": "ok", "teks": baca(1)}, {"nama": "kosong", "teks": "  "}]
        self.assertIn("kosong", bandingkan_banyak(d)["error"])


if __name__ == "__main__":
    unittest.main()
```

#### Source Code: `tests/test_ui.py`

```python
"""Tes UI Streamlit (AppTest). Jalankan: python -m unittest discover -s tests -v"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402


def app():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)
    at.run()
    return at


def tombol(at, label):
    return next(b for b in at.button if b.label == label)


class TesUI(unittest.TestCase):
    def test_render_awal_dua_dokumen(self):
        at = app()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.text_area), 2)

    def test_tambah_dan_hapus(self):
        at = app()
        tombol(at, "Tambah dokumen").click().run()
        self.assertEqual(len(at.text_area), 3)
        tombol(at, "Hapus").click().run()
        self.assertEqual(len(at.text_area), 2)
        tombol(at, "Hapus").click().run()          # tidak boleh di bawah 2
        self.assertEqual(len(at.text_area), 2)
        self.assertTrue(any("Minimal harus ada 2 dokumen." in m.value for m in at.markdown))

    def test_dokumen_kosong_error(self):
        at = app()
        tombol(at, "Bandingkan dokumen").click().run()
        self.assertEqual(len(at.error), 1)
        self.assertIn("Dokumen kosong", at.error[0].value)

    def test_muat_contoh_lalu_bandingkan(self):
        at = app()
        tombol(at, "Muat contoh").click().run()
        jumlah = len(list((ROOT / "contoh").glob("*.txt")))
        self.assertEqual(len(at.text_area), jumlah)
        tombol(at, "Bandingkan dokumen").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.expander), jumlah * (jumlah - 1) // 2)
        isi = " ".join(m.value for m in at.markdown)
        self.assertIn("HAMPIR DUPLIKAT", isi)
        self.assertIn("TIDAK DUPLIKAT", isi)


if __name__ == "__main__":
    unittest.main()
```

---

## 5. Penelusuran Perhitungan Manual (*Worked Example*)

Untuk memperlihatkan cara kerja pipeline secara konkret, berikut penelusuran langsung perbandingan **`contoh1.txt`** (Dokumen A) melawan **`contoh2.txt`** (Dokumen B).

### 5.1 Input Dokumen Mentah

- **Dokumen A (`contoh1.txt`)**:
  > Universitas Kristen Duta Wacana berada di Yogyakarta. Kampus ini memiliki Fakultas Teknologi Informasi. Mahasiswa belajar pemrograman dan forensik teks. Kegiatan perkuliahan dimulai setiap pagi.
- **Dokumen B (`contoh2.txt`)**:
  > Universitas Kristen Duta Wacana berada di Yogyakarta. Kampus ini memiliki Fakultas Teknologi Informasi. Para mahasiswa mempelajari pemrograman dan forensik teks. Perkuliahan dimulai setiap pagi hari.

### 5.2 Hasil Normalisasi & Segmentasi Kalimat

| ID | Dokumen A (Normalisasi) | Dokumen B (Normalisasi) |
| :---: | :--- | :--- |
| **#1** | `universitas kristen duta wacana berada di yogyakarta.` | `universitas kristen duta wacana berada di yogyakarta.` |
| **#2** | `kampus ini memiliki fakultas teknologi informasi.` | `kampus ini memiliki fakultas teknologi informasi.` |
| **#3** | `mahasiswa belajar pemrograman dan forensik teks.` | `para mahasiswa mempelajari pemrograman dan forensik teks.` |
| **#4** | `kegiatan perkuliahan dimulai setiap pagi.` | `perkuliahan dimulai setiap pagi hari.` |

### 5.3 Ilustrasi Vektor SimHash (Skala 8-bit pada Kalimat A#3 vs B#3)

Agar proses penjumlahan dan pengurangan bobot terlihat jelas bit-per-bit, berikut perhitungan aktual fungsi `hash_token(kata, 8)` dan `fingerprint_kalimat(kalimat, 8)` untuk kalimat `#3`:

**Kalimat A#3**: `mahasiswa belajar pemrograman dan forensik teks.`

| Token | TF | `hash_token(t, 8)` | Biner 8-bit | Kontribusi ke Vektor `V` (`+1` / `-1`) |
| :--- | :---: | :---: | :---: | :--- |
| `mahasiswa` | 1 | `95` | `01011111` | `[-1, +1, -1, +1, +1, +1, +1, +1]` |
| `belajar` | 1 | `194` | `11000010` | `[+1, +1, -1, -1, -1, -1, +1, -1]` |
| `pemrograman` | 1 | `32` | `00100000` | `[-1, -1, +1, -1, -1, -1, -1, -1]` |
| `dan` | 1 | `78` | `01001110` | `[-1, +1, -1, -1, +1, +1, +1, -1]` |
| `forensik` | 1 | `29` | `00011101` | `[-1, -1, -1, +1, +1, +1, -1, +1]` |
| `teks` | 1 | `64` | `01000000` | `[-1, +1, -1, -1, -1, -1, -1, -1]` |
| **Total `V`** | | | | **`[-4, 2, -4, -2, 0, 0, 0, -2]`** |
| **Fingerprint (`V > 0`)** | | **`64`** | **`01000000`** | Hanya indeks 1 yang bernilai positif (`2 > 0`) |

**Kalimat B#3**: `para mahasiswa mempelajari pemrograman dan forensik teks.`

| Token | TF | `hash_token(t, 8)` | Biner 8-bit | Kontribusi ke Vektor `V` (`+1` / `-1`) |
| :--- | :---: | :---: | :---: | :--- |
| `para` | 1 | `125` | `01111101` | `[-1, +1, +1, +1, +1, +1, -1, +1]` |
| `mahasiswa` | 1 | `95` | `01011111` | `[-1, +1, -1, +1, +1, +1, +1, +1]` |
| `mempelajari` | 1 | `90` | `01011010` | `[-1, +1, -1, +1, +1, -1, +1, -1]` |
| `pemrograman` | 1 | `32` | `00100000` | `[-1, -1, +1, -1, -1, -1, -1, -1]` |
| `dan` | 1 | `78` | `01001110` | `[-1, +1, -1, -1, +1, +1, +1, -1]` |
| `forensik` | 1 | `29` | `00011101` | `[-1, -1, -1, +1, +1, +1, -1, +1]` |
| `teks` | 1 | `64` | `01000000` | `[-1, +1, -1, -1, -1, -1, -1, -1]` |
| **Total `V`** | | | | **`[-7, 3, -3, 1, 3, 1, -1, -1]`** |
| **Fingerprint (`V > 0`)** | | **`92`** | **`01011100`** | Indeks 1, 3, 4, 5 bernilai positif |

Jarak Hamming 8-bit: `01000000 XOR 01011100 = 00011100` → terdapat **3 bit berbeda** ($d_H = 3$).

### 5.4 Hasil Aktual pada Parameter Default (`b = 64`, `ambang = 10`, `ambang_min = 3`)

Fingerprint 64-bit yang dihasilkan sistem:

| Dok | ID | Fingerprint Desimal | Fingerprint Biner (64-bit) |
| :-: | :-: | :--- | :--- |
| A | #1 | `1620964788906188703` | `0001011001111110110100101110001100100100001010110101111110011111` |
| A | #2 | `6650134689467091440` | `0101110001001010000001100100010000100010001100000100100111110000` |
| A | #3 | `1391828923282769472` | `0001001101010000110001010000100000010000011000100100011001000000` |
| A | #4 | `9916235198525664170` | `1000100110011101100010110101111111100101010110001110101110101010` |
| B | #1 | `1620964788906188703` | `0001011001111110110100101110001100100100001010110101111110011111` |
| B | #2 | `6650134689467091440` | `0101110001001010000001100100010000100010001100000100100111110000` |
| B | #3 | `15516841789656024668` | `1101011101010110111001010110010101011100011000100100011001011100` |
| B | #4 | `12222645185294231720` | `1010100110011111100011110000100110100101000110011110100010101000` |

**Matriks Jarak Hamming $A \times B$ (64-bit)**:

| | B#1 | B#2 | B#3 | B#4 | Jarak Min (`terbaik_a`) |
| :---: | :---: | :---: | :---: | :---: | :---: |
| **A#1** | **0** | 30 | 27 | 37 | **0** (`< 10`, `<= 3`) |
| **A#2** | 30 | **0** | 31 | 31 | **0** (`< 10`, `<= 3`) |
| **A#3** | 32 | 28 | 17 | 35 | 17 (`>= 10`) |
| **A#4** | 36 | 34 | 39 | 13 | 13 (`>= 10`) |
| **Jarak Min (`terbaik_b`)** | **0** | **0** | 17 | 13 | |

**Perhitungan Keputusan Akhir**:
- `sama_a = 2` (A#1, A#2) dan `sama_b = 2` (B#1, B#2).
- `persen_mirip = 100.0 * (2 + 2) / (4 + 4) = 50.0%`.
- `min_a = 2` dan `min_b = 2` → `persen_minimal = 100.0 * (2 + 2) / (4 + 4) = 50.0%`.
- Karena `30% <= 50.0% < 80%`, status klasifikasi akhir adalah **`HAMPIR DUPLIKAT`**.
- Pada pencarian kandidat rotasi (`geser ∈ {0, 2, 4}`), pasangan `(A#1, B#1)` dan `(A#2, B#2)` selalu bertetangga dengan `jarak = 0` di ketiga rotasi, menghasilkan total **6 entri kandidat**.

---

## 6. Struktur Data Input dan Output Pipeline

### Input ke `bandingkan_banyak()`

```python
dokumen = [
    {"nama": "contoh1.txt", "teks": "Universitas Kristen Duta Wacana..."},
    {"nama": "contoh2.txt", "teks": "Universitas Kristen Duta Wacana..."},
]
```

### Output per Pasangan dari `bandingkan()`

```python
{
    "nama_a": "contoh1.txt",          # ditambahkan oleh bandingkan_banyak()
    "nama_b": "contoh2.txt",          # ditambahkan oleh bandingkan_banyak()
    "status": "HAMPIR DUPLIKAT",      # "DUPLIKAT" | "HAMPIR DUPLIKAT" | "TIDAK DUPLIKAT"
    "persen_mirip": 50.0,             # float (dibulatkan 2 desimal)
    "persen_minimal": 50.0,           # float (dibulatkan 2 desimal)
    "jumlah_kalimat_a": 4,            # int
    "jumlah_kalimat_b": 4,            # int
    "pasangan_mirip": [
        {"id_a": 1, "id_b": 1, "jarak": 0},
        {"id_a": 2, "id_b": 2, "jarak": 0},
    ],
    "kandidat_urut": [
        {"geser": 0, "id_a": 1, "id_b": 1, "jarak": 0},
        ...
    ],
    "kalimat_a": [
        {"id": 1, "teks": "...", "desimal": "1620964788906188703", "biner": "00010110..."}
    ],
    "kalimat_b": [...],
    "parameter": {"b": 64, "ambang": 10, "ambang_min": 3},
}
```

---

## 7. Analisis Kompleksitas Waktu dan Ruang

Misalkan terdapat $N$ dokumen, dengan rata-rata $M$ kalimat per dokumen, $T$ token unik per dokumen, panjang fingerprint $b$ bit, dan $R = 3$ variasi rotasi (`[0, 2, 4]`).

| Tahap Pipeline | Kompleksitas Waktu | Kompleksitas Ruang | Keterangan |
| :--- | :---: | :---: | :--- |
| Pra-pemrosesan (1 dokumen) | $O(L)$ | $O(L)$ | $L$ = panjang karakter dokumen |
| Pembentukan Fingerprint (1 dokumen) | $O(T \cdot b)$ | $O(M)$ | Loop $b$ bit per token unik dalam tiap kalimat |
| Perbandingan Penuh $A \times B$ | $O(M_A \cdot M_B \cdot b)$ | $O(M_A \cdot M_B)$ | Menyimpan seluruh daftar `pasangan` |
| Pencarian Kandidat Rotasi | $O(R \cdot (M_A + M_B) \log(M_A + M_B))$ | $O(M_A + M_B)$ | Sortir gabungan fingerprint terrotasi |
| Perbandingan Multi-Dokumen ($N$ dok) | $O(N^2 \cdot M^2 \cdot b)$ | $O(N^2 \cdot M^2)$ | Setiap pasangan memanggil `proses_dokumen()` ulang |

---

## 8. Catatan Teknis dan Batasan Implementasi

1. **Pemrosesan Ulang Dokumen pada Mode Multi-Dokumen**: Pada `bandingkan_banyak()`, validasi awal memanggil `proses_dokumen()` sekali per dokumen, lalu tiap pasangan $(i, j)$ memanggil `bandingkan()` yang kembali menjalankan `proses_dokumen()`. Untuk korpus mini puluhan dokumen hal ini sangat cepat (< 1 detik), tetapi untuk korpus skala besar dapat dioptimalkan dengan melakukan *caching* fingerprint per dokumen sebelum loop pasangan.
2. **Peran Pencarian Kandidat Rotasi**: `cari_kandidat_urut()` berjalan paralel dengan perbandingan penuh sebagai bukti implementasi langkah 14–15 panduan tugas dan bahan inspeksi diagnostik di UI. Keputusan status akhir tetap memakai matriks penuh $A \times B$ sehingga presisi deteksi maksimal tetap terjaga.
3. **Fitur Unigram vs Sensitivitas Kalimat Pendek**: Karena fitur berupa *unigram* tanpa *stemming* maupun pembuangan *stopword*, pada kalimat sangat pendek (5–6 kata seperti `contoh1.txt` kalimat #3 dan #4), perubahan 2 kata sudah dapat mengubah 13–17 bit pada 64-bit SimHash. Sebaliknya, pada kalimat panjang (seperti `contoh6.txt` kalimat #36), perubahan 1 kata hanya mengubah 2 bit.
4. **Konsistensi Operator Batas**: Pasangan kalimat mirip dan `persen_mirip` menggunakan operator ketat `< ambang`, sedangkan `persen_minimal` dan `cari_kandidat_urut` menggunakan operator `<= ambang_min` / `<= ambang`.
5. **Validasi Batas Parameter di UI**: Input `ambang` di `app.py` memiliki rentang tetap `1`–`64` walaupun `b` bisa diatur di bawah `64` (misalnya `b = 8` atau `b = 16`). Pengguna perlu menjaga agar `ambang < b` agar hasil tidak selalu mendeteksi seluruh kalimat sebagai mirip.
6. **Segmentasi Kalimat Berbasis Regex**: Pemisahan pada `(?<=[.!?])\s+` sederhana dan efektif untuk teks umum, namun dapat memotong kalimat pada singkatan bertitik diikuti spasi (seperti `"Dr. Budi"` atau `"dkk. pada"`).
