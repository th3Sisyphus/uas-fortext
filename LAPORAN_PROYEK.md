# LAPORAN TUGAS PEMROGRAMAN AKHIR

## DETEKSI DUPLIKAT DAN HAMPIR DUPLIKAT DOKUMEN TEKS MENGGUNAKAN ALGORITMA SIMHASH DAN JARAK HAMMING

---

**Mata Kuliah:** Forensic Text (IT9443)  
**Jenis Tugas:** Tugas Pemrograman Akhir – Tugas A (*Deteksi Duplikat atau Hampir Duplikat*)  
**Dosen Pengampu:** Lucia Dwi Krisnawati  
**Program Studi:** Informatika  
**Fakultas:** Fakultas Teknologi Informasi  
**Universitas:** Universitas Kristen Duta Wacana, Yogyakarta  

**Disusun oleh (Kelompok ...):**

| No. | NIM | Nama Lengkap |
| :-: | :--- | :--- |
| 1 | *(isi NIM)* | *(isi Nama)* |
| 2 | *(isi NIM)* | *(isi Nama)* |
| 3 | *(isi NIM)* | *(isi Nama)* |

---

## Abstrak

Pertumbuhan dokumen digital dari situs web dan media akademik mendorong kebutuhan akan metode deteksi duplikat dan hampir duplikat (*near-duplicate detection*) yang cepat, konsisten, dan dapat ditelusuri secara forensik. Laporan ini membahas perancangan, implementasi, dan evaluasi aplikasi deteksi kemiripan dokumen teks bernama **`uas-fortext`** sebagai pemenuhan Tugas Pemrograman Akhir mata kuliah *Forensic Text* (IT9443) – Tugas A. Sistem dibangun dengan bahasa Python menggunakan algoritma **SimHash** berbasis fitur *unigram* berbobot *Term Frequency (TF)* lokal pada tingkat kalimat, fungsi hash deterministik MD5, serta metrik **Jarak Hamming** (*XOR* dan *popcount*). Selain perbandingan penuh seluruh pasangan kalimat antar dokumen ($A \times B$), aplikasi turut mengimplementasikan pencarian kandidat berbasis **rotasi bit ke kanan dan pengurutan nilai desimal**, perhitungan **persentase kemiripan sangat minimal** (fitur bonus), serta antarmuka web interaktif berbasis **Streamlit**. Pengujian fungsional otomatis menggunakan 14 kasus uji (*unit test* logika inti dan *integration test* antarmuka) seluruhnya lulus tanpa galat. Pengujian empiris terhadap korpus mini 10 dokumen (45 pasangan unik) pada parameter baku ($b=64$, ambang $=10$, ambang minimal $=3$) berhasil mengklasifikasikan dengan tepat 3 pasangan `DUPLIKAT`, 1 pasangan `HAMPIR DUPLIKAT`, dan 41 pasangan `TIDAK DUPLIKAT`, termasuk mendeteksi perbedaan satu kata pada dokumen panjang dengan jarak Hamming 2 hingga 4 bit.

**Kata kunci:** *Forensic Text*, *Near-Duplicate Detection*, *SimHash*, *Hamming Distance*, *Bit Rotation*, *Streamlit*.

---

## BAB 1 — PENDAHULUAN

### 1.1 Latar Belakang

Dalam ranah forensik teks (*text forensics*), pengelolaan informasi digital, serta pemeriksaan keaslian karya tulis, persoalan duplikasi dokumen tidak selalu muncul dalam bentuk salinan identik (*exact duplicate*). Sering kali dokumen yang berasal dari sumber yang sama mengalami penyuntingan ringan, seperti perubahan beberapa kata, perbaikan salah ketik (*typo*), penambahan kalimat pengantar, atau parafrase terbatas — kondisi yang dikenal sebagai **hampir duplikat (*near-duplicate*)**.

Pendekatan hash kriptografis standar (seperti membandingkan langsung MD5 atau SHA-256 keseluruhan dokumen) tidak memadai untuk mendeteksi dokumen hampir duplikat karena sifat *avalanche effect*: perubahan satu huruf saja akan mengubah seluruh nilai hash secara drastis sehingga dua dokumen yang 99% identik tampak sama sekali berbeda. Untuk mengatasi keterbatasan tersebut, dibutuhkan metode *Locality-Sensitive Hashing (LSH)* seperti **SimHash** yang memetakan teks serupa ke dalam representasi biner tetap (*fingerprint*) yang berdekatan secara bit.

Melalui Tugas Pemrograman Akhir mata kuliah *Forensic Text* (IT9443) – Tugas A, dikembangkan aplikasi `uas-fortext` yang mengimplementasikan seluruh tahapan algoritma SimHash dan Jarak Hamming pada tingkat kalimat, lengkap dengan mekanisme rotasi bit dan pengurutan kandidat, perhitungan persentase kemiripan sangat minimal, serta antarmuka grafis agar proses pemeriksaan dokumen dapat dilakukan secara interaktif dan transparan.

### 1.2 Rumusan Masalah

1. Bagaimana merancang dan mengimplementasikan *pipeline* deteksi duplikat dan hampir duplikat dokumen teks secara modular menggunakan algoritma SimHash dan Jarak Hamming sesuai ketentuan Tugas A (IT9443)?
2. Bagaimana menyajikan hasil perbandingan banyak dokumen sekaligus — mencakup status klasifikasi, persentase kemiripan, persentase kemiripan sangat minimal, kandidat hasil rotasi bit dan pengurutan, serta fingerprint biner/desimal — secara informatif melalui antarmuka web?
3. Bagaimana performa dan sensitivitas sistem terhadap perubahan parameter panjang bit ($b$) dan ambang jarak Hamming pada korpus mini dokumen berbahasa Indonesia?

### 1.3 Tujuan

1. Membangun korpus mini dalam format `.txt` yang memuat variasi dokumen duplikat, hampir duplikat, dan tidak duplikat.
2. Mengimplementasikan algoritma SimHash tingkat kalimat, perhitungan Jarak Hamming, operasi geser kanan (*bit rotation*) disertai pengurutan nilai desimal, serta perhitungan persentase kemiripan dan kemiripan sangat minimal.
3. Menyediakan antarmuka web interaktif berbasis Streamlit yang mendukung unggah berkas `.txt`, input teks langsung, pengaturan parameter secara dinamis, dan visualisasi hasil pemeriksaan.
4. Melakukan pengujian fungsional otomatis serta evaluasi empiris pada korpus mini untuk mengukur ketepatan klasifikasi dan sensitivitas parameter.

### 1.4 Batasan Masalah

- Masukan sistem berupa dokumen teks polos (`.txt`) atau teks yang ditempelkan langsung melalui antarmuka (minimal 2 dokumen).
- Pendekatan bersifat deterministik berbasis aturan (*rule-based*) dengan fitur leksikal *unigram* tanpa pelatihan model *machine learning*.
- Pra-pemrosesan mencakup normalisasi huruf kecil (*case folding*), segmentasi kalimat berbasis ekspresi reguler, dan tokenisasi alfanumerik tanpa *stemming*, *lemmatization*, atau penghapusan *stopword*.
- Status dokumen diklasifikasikan ke dalam tiga kategori berdasarkan ambang persentase tetap: `DUPLIKAT` ($\ge 80\%$), `HAMPIR DUPLIKAT` ($30\% \le p < 80\%$), dan `TIDAK DUPLIKAT` ($< 30\%$).

---

## BAB 2 — LANDASAN TEORI

### 2.1 Deteksi Duplikat dan Hampir Duplikat Dokumen

Deteksi duplikat bertujuan mengidentifikasi pasangan dokumen yang memiliki kesamaan isi identik, sedangkan deteksi hampir duplikat (*near-duplicate detection*) mencari dokumen yang sebagian besar isinya sama meskipun terdapat modifikasi minor. Analisis pada tingkat **kalimat** memberikan granularitas lebih rinci dibandingkan tingkat dokumen tunggal karena memungkinkan pelacakan bagian kalimat mana saja yang saling cocok beserta bukti tekstualnya.

### 2.2 Pra-Pemrosesan Teks dan *Unigram Shingling*

Tahap pra-pemrosesan menstandarkan teks mentah agar variasi format tidak mengganggu pencocokan:
- **Normalisasi (*Case Folding*)**: Mengubah seluruh karakter ke huruf kecil sehingga token `"Yogyakarta"` dan `"yogyakarta"` dianggap fitur yang sama.
- **Segmentasi Kalimat**: Memisahkan dokumen menjadi unit kalimat dengan identitas urut (`id = 1, 2, ...`).
- **Tokenisasi Unigram**: Mengekstrak kata individual (*1-gram / unigram*) dengan mengabaikan tanda baca.

### 2.3 Pembobotan *Term Frequency* (TF)

Setiap token unik $t$ di dalam kalimat $s$ diberi bobot berdasarkan frekuensi kemunculannya pada kalimat tersebut:

$$\text{TF}(t, s) = f_{t,s}$$

Token yang muncul lebih sering dalam sebuah kalimat memiliki pengaruh lebih besar dalam menentukan arah komponen vektor SimHash.

### 2.4 Fungsi Hash Deterministik (MD5)

Algoritma SimHash membutuhkan pemetaan setiap token menjadi deretan bit acak yang seragam dan **konsisten antar eksekusi**. Fungsi `hash()` bawaan Python tidak dapat digunakan karena nilainya diacak setiap kali proses dimulai (*hash randomization*). Oleh karena itu digunakan fungsi **MD5** yang dipotong ke $b$ bit melalui operasi modulo $2^b$:

$$h_b(t) = \text{MD5}(\text{UTF8}(t)) \bmod 2^b$$

### 2.5 Algoritma SimHash

SimHash diperkenalkan oleh Moses Charikar (2002) sebagai teknik *Locality-Sensitive Hashing* yang memproyeksikan dokumen atau kalimat berdimensi tinggi ke dalam *fingerprint* biner berukuran tetap $b$ bit (umumnya $b = 64$). Untuk sebuah kalimat $s$ dengan himpunan token unik beserta bobot $w_t = \text{TF}(t, s)$:

1. Inisialisasi vektor bilangan bulat $V = [0, 0, \dots, 0]$ berukuran $b$.
2. Untuk setiap token $t$ dan indeks bit $i \in \{0, 1, \dots, b-1\}$ dari kiri ke kanan:
   $$V[i] \leftarrow \begin{cases} V[i] + w_t, & \text{jika bit ke-}i\text{ dari } h_b(t) = 1 \\ V[i] - w_t, & \text{jika bit ke-}i\text{ dari } h_b(t) = 0 \end{cases}$$
3. Bangun *fingerprint* biner $\text{FP}$ sepanjang $b$ bit:
   $$\text{FP}[i] = \begin{cases} 1, & \text{jika } V[i] > 0 \\ 0, & \text{jika } V[i] \le 0 \end{cases}$$

### 2.6 Jarak Hamming dan Teknik Rotasi-Pengurutan

**Jarak Hamming** mengukur banyaknya posisi bit yang berbeda antara dua *fingerprint* $x$ dan $y$ berukuran sama:

$$d_H(x, y) = \text{popcount}(x \oplus y)$$

Semakin kecil $d_H(x, y)$, semakin mirip kedua kalimat. Untuk efisiensi pencarian pada kumpulan *fingerprint*, Manku, Jain, dan Das Sarma (2007) memperkenalkan teknik permutasi/rotasi bit: seluruh *fingerprint* digeser secara siklis (*circular right shift*) sejumlah posisi bit, lalu diurutkan berdasarkan nilai desimalnya sehingga *fingerprint* yang hanya berbeda di beberapa bit akan berkumpul bersebelahan dan dapat dideteksi melalui pemeriksaan elemen bertetangga.

---

## BAB 3 — ANALISIS DAN PERANCANGAN SISTEM

### 3.1 Kesesuaian terhadap Spesifikasi Tugas A (IT9443)

Sistem dirancang memenuhi seluruh 17 butir ketentuan teknis pada *Panduan Tugas Pemrograman Akhir ForTex (IT9443) – Tugas A*:

1. **Korpus Mini (Butir 1–2)**: Disiapkan 10 berkas `.txt` di folder `contoh/` (melebihi syarat minimum 5 dokumen) yang mencakup teks duplikat, hampir duplikat, dan topik berbeda.
2. **Normalisasi, Segmentasi, dan Unigram (Butir 3–6)**: Diterapkan pada modul `fortext/preprocessing.py`. *(Catatan: pada butir 9 panduan sempat tertulis "unigram dan bigram", namun sesuai butir 6 "dengan ukuran unigram (token)", implementasi difokuskan secara konsisten pada fitur unigram.)*
3. **Hash Token, TF, Dimensi $b$, Vektor, dan Fingerprint (Butir 7–11)**: Diterapkan pada modul `fortext/fingerprint.py` dengan dimensi $b$ yang dapat dikonfigurasi (default `64` bit).
4. **Jarak Hamming, Geser Kanan, dan Sortir Desimal (Butir 12–15)**: Diterapkan pada modul `fortext/hamming.py` dengan operasi XOR-popcount, rotasi bit kanan (`0`, `2`, dan `4` bit), pengurutan nilai desimal menaik, dan pengecekan jarak Hamming antartetangga beda dokumen.
5. **Ambang Kemiripan, Klasifikasi, & Bonus Persentase Sangat Minimal (Butir 16–17)**: Diterapkan pada modul `fortext/comparison.py` dengan formula persentase simetris untuk `persen_mirip` ($d_H < \text{ambang}$) maupun fitur bonus `persen_minimal` ($d_H \le \text{ambang\_min}$).

### 3.2 Arsitektur Perangkat Lunak

Aplikasi dirancang menggunakan arsitektur berlapis (*layered architecture*) untuk memisahkan logika pemrosesan teks dari lapisan presentasi:

```mermaid
flowchart LR
    subgraph UI["Lapisan Antarmuka (Streamlit)"]
        APP["app.py"]
        STATE["ui/state.py"]
        COMP["ui/components.py + styles.css"]
    end
    subgraph CORE["Lapisan Inti Algoritma (Pure Python)"]
        PRE["fortext/preprocessing.py"]
        FP["fortext/fingerprint.py"]
        HAM["fortext/hamming.py"]
        CMP["fortext/comparison.py"]
    end
    subgraph DATA["Data & Pengujian"]
        CORPUS["contoh/*.txt (10 dokumen)"]
        TEST["tests/ (14 kasus uji)"]
    end

    APP --> STATE
    APP --> COMP
    APP --> CMP
    STATE --> CORPUS
    CMP --> FP
    CMP --> HAM
    FP --> PRE
    TEST --> CORE
    TEST --> APP
```

Keunggulan pemisahan ini adalah seluruh modul di bawah `fortext/` tidak bergantung pada Streamlit sehingga mudah diuji melalui `unittest` maupun dipakai ulang pada aplikasi CLI atau API.

### 3.3 Rancangan Pipeline Pemrosesan

Alur data berjalan deterministik melalui tahapan berikut:

```text
Dokumen Mentah (≥ 2 dokumen)
  → Validasi jumlah & isi dokumen
  → Pembentukan C(N, 2) pasangan unik dokumen
  → Normalisasi huruf kecil (lowercase)
  → Segmentasi kalimat + pemberian ID (1..M)
  → Tokenisasi unigram (\w+) & perhitungan TF per kalimat
  → Hash MD5 mod 2^b → akumulasi vektor SimHash V → fingerprint b-bit
  → [Jalur Utama] Matriks jarak Hamming A × B → nearest neighbor → persen_mirip & persen_minimal → status
  → [Jalur Diagnostik] Rotasi kanan (0, 2, 4 bit) → sortir desimal → kandidat tetangga beda dokumen
  → Visualisasi metrik, diagram donat SVG, tabel ringkasan, dan rincian per pasangan
```

### 3.4 Rancangan Antarmuka Pengguna

Antarmuka disusun secara vertikal dalam tiga bagian utama dengan tata letak lebar (*wide layout*):
1. **Panel Dokumen**: Grid 2 kolom berisi kartu dokumen yang dapat ditambah/dihapus dinamis (minimal 2), mendukung unggah `.txt`, tempel teks langsung, dan tombol **Muat contoh**.
2. **Panel Parameter**: Kontrol numerik untuk panjang bit `b` (`8–128`, default `64`), `Ambang jarak Hamming` (`1–64`, default `10`), `Ambang "sangat minimal"` (`0–64`, default `3`), serta tombol aksi **Bandingkan dokumen**.
3. **Panel Hasil**: Ringkasan 4 metrik jumlah pasangan per status, diagram lingkaran donat SVG, tabel ringkasan ber-lencana status (menggabungkan warna + ikon SVG + teks untuk aksesibilitas), dan daftar *expander* per pasangan berisi rincian pasangan kalimat mirip, kandidat rotasi, dan tabel fingerprint desimal serta biner.

---

## BAB 4 — IMPLEMENTASI SISTEM

### 4.1 Lingkungan Pengembangan dan Dependensi

- **Bahasa Pemrograman**: Python 3.9+ (diuji pada Python 3.13 dalam virtual environment `.venv`).
- **Pustaka Inti (`fortext/`)**: 100% *Python Standard Library* (`re`, `hashlib`, `collections.Counter`).
- **Pustaka Antarmuka (`requirements.txt`)**: `streamlit>=1.40`.
- **Kerangka Pengujian**: `unittest` (bawaan Python) dan `streamlit.testing.v1.AppTest`.

### 4.2 Ringkasan Implementasi Modul

| Modul | Tanggung Jawab Utama | Fungsi Kunci |
| :--- | :--- | :--- |
| `fortext/preprocessing.py` | Normalisasi, pemecahan kalimat, ekstraksi token unigram | `normalisasi()`, `segmentasi_kalimat()`, `tokenisasi()` |
| `fortext/fingerprint.py` | Hashing MD5 $b$-bit, pembobotan TF, akumulasi vektor, binarisasi | `hash_token()`, `fingerprint_kalimat()`, `proses_dokumen()` |
| `fortext/hamming.py` | Jarak Hamming XOR, rotasi kanan siklis, pencarian kandidat terurut | `hamming()`, `geser_kanan()`, `bin_str()`, `cari_kandidat_urut()` |
| `fortext/comparison.py` | Perbandingan penuh $A \times B$, persentase simetris, klasifikasi 3 status, multi-dokumen | `bandingkan()`, `bandingkan_banyak()` |
| `ui/state.py` | Manajemen daftar dokumen dan unggahan pada `st.session_state` | `init()`, `tambah()`, `hapus()`, `muat_berkas()`, `muat_contoh()` |
| `ui/components.py` | Generator HTML aman (`html.escape`), lencana SVG, diagram donat SVG, tabel rincian | `muat_css()`, `lencana()`, `diagram_lingkaran()`, `tabel_ringkasan()`, `rincian_pasangan()` |
| `app.py` | Orkestrasi halaman Streamlit dari input hingga visualisasi | Eksekusi top-level Streamlit |

*(Source code lengkap seluruh modul disertai penjelasan rinci per tahap tersedia pada dokumen terpisah: `DOKUMENTASI_PIPELINE.md`.)*

### 4.3 Formulasi Persentase Kemiripan dan Fitur Bonus

Agar hasil perbandingan tidak berat sebelah apabila panjang dua dokumen berbeda jauh, aplikasi menghitung persentase kemiripan secara **simetris** menggunakan jarak terdekat (*nearest neighbor*) setiap kalimat terhadap dokumen lawannya:

$$\text{Persen Mirip} = \frac{\bigl|\{a \in A \mid d_{\min}(a) < \text{ambang}\}\bigr| + \bigl|\{b \in B \mid d_{\min}(b) < \text{ambang}\}\bigr|}{|A| + |B|} \times 100\%$$

Aturan keputusan klasifikasi:
- **DUPLIKAT**: $\text{Persen Mirip} \ge 80\%$
- **HAMPIR DUPLIKAT**: $30\% \le \text{Persen Mirip} < 80\%$
- **TIDAK DUPLIKAT**: $\text{Persen Mirip} < 30\%$

Untuk memenuhi **butir bonus (butir 17)**, sistem turut menghitung **Persentase Kemiripan Sangat Minimal** dengan rumus simetris yang sama pada batas ketat $d_{\min} \le \text{ambang\_min}$ (default `3`):

$$\text{Persen Minimal} = \frac{\bigl|\{a \in A \mid d_{\min}(a) \le \text{ambang\_min}\}\bigr| + \bigl|\{b \in B \mid d_{\min}(b) \le \text{ambang\_min}\}\bigr|}{|A| + |B|} \times 100\%$$

---

## BAB 5 — PENGUJIAN DAN ANALISIS HASIL

### 5.1 Deskripsi Korpus Mini

Korpus mini disimpan pada folder `contoh/` sebanyak **10 berkas `.txt`** yang mencakup variasi panjang teks (3 hingga 241 kalimat) dan variasi hubungan kemiripan:

| Berkas | Ukuran (Byte) | Jumlah Kalimat | Jumlah Token | Topik / Karakteristik |
| :--- | :---: | :---: | :---: | :--- |
| `contoh1.txt` | 196 | 4 | 24 | Teks pendek tentang UKDW & Forensik Teks (acuan) |
| `contoh2.txt` | 201 | 4 | 25 | Hampir duplikat dari `contoh1.txt` (2 kalimat sama persis, 2 kalimat diparafrase ringan) |
| `contoh3.txt` | 136 | 3 | 18 | Berita pendek harga cabai (topik berbeda total) |
| `contoh4.txt` | 25.171 | 241 | 3.345 | Artikel panjang tentang Fotosintesis |
| `contoh5.txt` | 25.176 | 241 | 3.345 | Salinan `contoh4.txt` dengan 1 perubahan kata pada kalimat #213 (`"karena"` → `"dikarenakan"`) |
| `contoh6.txt` | 10.313 | 85 | 1.499 | Artikel tentang Siklus Air / Daur Hidrologi |
| `contoh7.txt` | 10.314 | 85 | 1.499 | Salinan `contoh6.txt` dengan 1 perbaikan typo pada kalimat #36 (`"atapun"` → `"ataupun"`) |
| `contoh8.txt` | 522 | 7 | 78 | Artikel singkat tentang Embun |
| `contoh9.txt` | 5.620 | 54 | 799 | Artikel tentang Pelangi |
| `contoh10.txt` | 5.620 | 54 | 799 | Duplikat identik 100% dari `contoh9.txt` |

### 5.2 Hasil Pengujian Fungsional Otomatis

Pengujian otomatis dijalankan melalui `python -m unittest discover -s tests -v`. Seluruh **14 kasus uji** (10 uji unit logika inti + 4 uji integrasi antarmuka Streamlit) **berhasil lulus (`OK`)** dalam waktu **5,702 detik**:

| Berkas Uji | Nama Pengujian | Target Verifikasi | Hasil |
| :--- | :--- | :--- | :---: |
| `test_fortext.py` | `test_segmentasi` | Pemecahan kalimat pada `.`, `!`, `?`, `\n` dan penomoran ID `1..3` | **OK** |
| `test_fortext.py` | `test_tokenisasi` | Ekstraksi unigram alfanumerik dan penghapusan tanda baca | **OK** |
| `test_fortext.py` | `test_hamming` | Perhitungan jarak Hamming biner `0b1010` vs `0b0110` = `2` | **OK** |
| `test_fortext.py` | `test_geser_rotasi` | Rotasi siklis kanan `0b0001` geser 1 (4-bit) = `0b1000` | **OK** |
| `test_fortext.py` | `test_fingerprint_stabil` | Determinisme fingerprint & penanganan kalimat tanpa token (`None`) | **OK** |
| `test_fortext.py` | `test_identik_duplikat` | Dokumen identik diklasifikasikan `DUPLIKAT` | **OK** |
| `test_fortext.py` | `test_contoh1_contoh2_hampir_duplikat` | `contoh1.txt` vs `contoh2.txt` → `HAMPIR DUPLIKAT` | **OK** |
| `test_fortext.py` | `test_contoh1_contoh3_tidak_duplikat` | `contoh1.txt` vs `contoh3.txt` → `TIDAK DUPLIKAT` | **OK** |
| `test_fortext.py` | `test_banyak_dokumen_semua_pasangan` | 3 dokumen menghasilkan tepat $\binom{3}{2} = 3$ pasangan | **OK** |
| `test_fortext.py` | `test_error` | Validasi galat untuk `< 2` dokumen dan dokumen kosong | **OK** |
| `test_ui.py` | `test_render_awal_dua_dokumen` | Aplikasi terbuka tanpa exception dengan 2 kartu dokumen awal | **OK** |
| `test_ui.py` | `test_tambah_dan_hapus` | Penambahan dokumen & proteksi batas minimum 2 dokumen | **OK** |
| `test_ui.py` | `test_dokumen_kosong_error` | Pesan galat muncul saat membandingkan dokumen kosong | **OK** |
| `test_ui.py` | `test_muat_contoh_lalu_bandingkan` | Muat 10 contoh, bandingkan 45 pasangan, render 45 expander tanpa galat | **OK** |

### 5.3 Hasil Eksperimen Korpus Mini (45 Pasangan Dokumen)

Seluruh 10 dokumen pada folder `contoh/` dibandingkan sekaligus menggunakan parameter baku (`b = 64`, `ambang = 10`, `ambang_min = 3`), menghasilkan $\binom{10}{2} = 45$ pasangan unik dengan komposisi status:

- **`DUPLIKAT`**: **3 pasangan** (`6,7%`)
- **`HAMPIR DUPLIKAT`**: **1 pasangan** (`2,2%`)
- **`TIDAK DUPLIKAT`**: **41 pasangan** (`91,1%`)

Tabel rincian pasangan yang terdeteksi memiliki kemiripan beserta sampel pasangan tidak duplikat:

| Pasangan Dokumen | Jumlah Kalimat (A, B) | Kalimat Mirip (`< 10`) | Kemiripan Sangat Minimal (`<= 3`) | Pasangan Kalimat Mirip | Kandidat Rotasi | Status Akhir |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `contoh4.txt` – `contoh5.txt` | (241, 241) | **100,0%** | **99,59%** | 243 | 723 | **DUPLIKAT** |
| `contoh6.txt` – `contoh7.txt` | (85, 85) | **100,0%** | **100,0%** | 87 | 258 | **DUPLIKAT** |
| `contoh9.txt` – `contoh10.txt` | (54, 54) | **100,0%** | **100,0%** | 54 | 162 | **DUPLIKAT** |
| `contoh1.txt` – `contoh2.txt` | (4, 4) | **50,0%** | **50,0%** | 2 | 6 | **HAMPIR DUPLIKAT** |
| `contoh1.txt` – `contoh3.txt` | (4, 3) | **0,0%** | **0,0%** | 0 | 0 | **TIDAK DUPLIKAT** |
| `contoh2.txt` – `contoh3.txt` | (4, 3) | **0,0%** | **0,0%** | 0 | 0 | **TIDAK DUPLIKAT** |
| *(39 pasangan lintas topik lain)* | bervariasi | **0,0%** | **0,0%** | 0 | 0 | **TIDAK DUPLIKAT** |

### 5.4 Analisis Studi Kasus Mendalam

1. **Kasus Hampir Duplikat Pendek (`contoh1.txt` vs `contoh2.txt`)**:
   - Kalimat #1 dan #2 identik persis ($d_H = 0$).
   - Kalimat #3 (*"mahasiswa belajar pemrograman dan forensik teks."* vs *"para mahasiswa mempelajari pemrograman dan forensik teks."*) menghasilkan $d_H = 17$, sedangkan kalimat #4 (*"kegiatan perkuliahan dimulai setiap pagi."* vs *"perkuliahan dimulai setiap pagi hari."*) menghasilkan $d_H = 13$.
   - Karena kedua kalimat yang diubah berjarak di atas ambang `10`, hanya 2 dari 4 kalimat di tiap dokumen yang cocok sehingga `persen_mirip = 50,0%` dan diklasifikasikan **`HAMPIR DUPLIKAT`**. Hal ini menunjukkan bahwa pada kalimat pendek (5–7 kata), perubahan 2 kata sudah menggeser cukup banyak bit pada ruang 64-bit.

2. **Kasus Modifikasi 1 Kata pada Dokumen Panjang (`contoh4.txt` vs `contoh5.txt`)**:
   - Dari 241 kalimat, 240 kalimat identik ($d_H = 0$) dan 1 kalimat (#213) berubah satu kata (`"karena"` → `"dikarenakan"`).
   - Perubahan tersebut menghasilkan jarak Hamming **$d_H = 4$** (masih $< 10$, namun $> 3$). Akibatnya, `persen_mirip = 100,0%` (`DUPLIKAT`), sedangkan fitur bonus `persen_minimal` secara presisi turun menjadi $\frac{240 + 240}{241 + 241} = \mathbf{99,59\%}$. Di sini terlihat manfaat nyata metrik kemiripan sangat minimal dalam membedakan duplikat identik penuh dari duplikat dengan penyuntingan mikro.

3. **Kasus Perbaikan Typo pada Kalimat Panjang (`contoh6.txt` vs `contoh7.txt`)**:
   - Kalimat #36 yang sangat panjang mengalami perubahan 1 token (`"atapun"` → `"ataupun"`). Karena mayoritas token lainnya tetap sama, vektor SimHash tetap didominasi token bersama sehingga hanya 2 bit yang berubah ($d_H = 2$). Baik `persen_mirip` maupun `persen_minimal` bernilai **100,0%** (`DUPLIKAT`).

4. **Kasus Identik & Lintas Topik (`contoh9` vs `contoh10`, dan `contoh1` vs `contoh3`)**:
   - `contoh9.txt` dan `contoh10.txt` identik byte-per-byte sehingga seluruh 54 kalimat menghasilkan $d_H = 0$ (`100,0%` `DUPLIKAT`).
   - Seluruh 41 pasangan berbeda topik menghasilkan `0,0%` (`TIDAK DUPLIKAT`) tanpa satu pun *false positive*.

### 5.5 Analisis Sensitivitas Parameter (`b` dan `ambang`)

Untuk memahami pengaruh pemilihan panjang bit $b$ dan ambang jarak Hamming, dilakukan pengujian silang pada 5 pasangan representatif:

| `b` | `ambang` | `c1–c2` (Hampir) | `c1–c3` (Beda) | `c4–c5` (1 kata beda) | `c6–c7` (1 typo) | `c9–c10` (Identik) |
| :-: | :-: | :---: | :---: | :---: | :---: | :---: |
| 16 | 5 | 100,0% (D) | 0,0% (T) | 100,0% (D) | 100,0% (D) | 100,0% (D) |
| 16 | 10 | 100,0% (D) | **100,0% (D)** | 100,0% (D) | 100,0% (D) | 100,0% (D) |
| 32 | 5 | 50,0% (H) | 0,0% (T) | 100,0% (D) | 100,0% (D) | 100,0% (D) |
| 32 | 10 | 100,0% (D) | 0,0% (T) | 100,0% (D) | 100,0% (D) | 100,0% (D) |
| 32 | 15 | 100,0% (D) | **71,43% (H)** | 100,0% (D) | 100,0% (D) | 100,0% (D) |
| **64** | **5** | **50,0% (H)** | **0,0% (T)** | **100,0% (D)** | **100,0% (D)** | **100,0% (D)** |
| **64** | **10** *(default)* | **50,0% (H)** | **0,0% (T)** | **100,0% (D)** | **100,0% (D)** | **100,0% (D)** |
| 64 | 15 | 75,0% (H) | 0,0% (T) | 100,0% (D) | 100,0% (D) | 100,0% (D) |
| 128 | 5 | 50,0% (H) | 0,0% (T) | 99,59% (D) | 98,82% (D) | 100,0% (D) |
| 128 | 10 | 50,0% (H) | 0,0% (T) | 99,59% (D) | 100,0% (D) | 100,0% (D) |
| 128 | 15 | 50,0% (H) | 0,0% (T) | 100,0% (D) | 100,0% (D) | 100,0% (D) |

*(Keterangan: D = DUPLIKAT, H = HAMPIR DUPLIKAT, T = TIDAK DUPLIKAT)*

**Temuan Utama Eksperimen Sensitivitas:**
1. **Rasio `ambang / b` sangat menentukan**: Ketika $b = 16$ dan $\text{ambang} = 10$ (lebih dari 60% total bit), pasangan yang sama sekali berbeda (`c1–c3`) mengalami *false positive* total (`100%` DUPLIKAT), karena dua hash acak secara rata-rata memiliki jarak Hamming sekitar $b/2 = 8$. Hal serupa terjadi pada $b = 32, \text{ambang} = 15$ (`c1–c3` menjadi `71,43%` HAMPIR DUPLIKAT).
2. **Stabilitas pada `b = 64` dan `ambang = 10`**: Konfigurasi baku ini berada pada rasio ideal ($\approx 15,6\%$ dari total bit), sehingga seluruh 5 skenario uji terklasifikasi akurat tanpa *false positive*.
3. **Efek memperbesar `b` menjadi `128`**: Ruang bit yang lebih luas membuat jarak Hamming absolut sedikit meningkat, namun rasio kemiripan tetap stabil dan akurat.

### 5.6 Kelebihan dan Keterbatasan Sistem

**Kelebihan:**
- Arsitektur bersih dan modular; inti SimHash bebas dari ketergantungan pustaka eksternal.
- Sepenuhnya deterministik berkat penggunaan hash MD5.
- Mendukung perbandingan banyak dokumen sekaligus ($\binom{N}{2}$ pasangan) dengan transparansi bukti hingga level fingerprint biner dan kandidat rotasi.
- Terverifikasi oleh 14 pengujian otomatis (`unittest` + `AppTest`).

**Keterbatasan:**
- Hanya menangkap kemiripan leksikal (berbasis kesamaan token unigram), belum mampu mendeteksi parafrase semantik yang menggunakan kosakata berbeda total (sinonim).
- Segmentasi kalimat berbasis regex dapat keliru memecah singkatan bertitik yang diikuti spasi (misalnya `"Dr. Andi"`).
- Pada jumlah dokumen dan kalimat yang sangat besar, perbandingan penuh $O(N^2 \cdot M^2)$ dan pemrosesan ulang fingerprint tiap pasangan akan memakan waktu komputasi lebih besar.
- Antarmuka belum membatasi nilai maksimum input `ambang` secara dinamis mengikuti nilai `b` ketika `b < 64`.

---

## BAB 6 — KESIMPULAN DAN SARAN

### 6.1 Kesimpulan

1. Aplikasi deteksi duplikat dan hampir duplikat dokumen teks **`uas-fortext`** berhasil dirancang dan diimplementasikan secara modular menggunakan algoritma **SimHash** berbasis unigram berbobot *Term Frequency*, fungsi hash deterministik MD5, dan **Jarak Hamming**, memenuhi seluruh 17 butir ketentuan Tugas A mata kuliah *Forensic Text* (IT9443) termasuk fitur bonus persentase kemiripan sangat minimal serta antarmuka interaktif berbasis Streamlit.
2. Pengujian otomatis terhadap 14 kasus uji (*unit test* dan *UI integration test*) lulus 100%, memastikan keandalan pra-pemrosesan, perhitungan bitwise, validasi masukan, dan alur antarmuka.
3. Pengujian pada korpus mini 10 dokumen (45 pasangan) dengan parameter default (`b = 64`, `ambang = 10`, `ambang_min = 3`) menghasilkan klasifikasi yang akurat: 3 pasangan `DUPLIKAT`, 1 pasangan `HAMPIR DUPLIKAT`, dan 41 pasangan `TIDAK DUPLIKAT` tanpa *false positive*, serta memperlihatkan efektivitas metrik kemiripan sangat minimal dalam mendeteksi perubahan satu kata pada dokumen panjang.
4. Uji sensitivitas membuktikan bahwa menjaga rasio $\text{ambang} \ll b/2$ (seperti konfigurasi default `b = 64`, `ambang = 10`) krusial untuk mencegah *false positive* pada pasangan dokumen berbeda.

### 6.2 Saran Pengembangan

1. Menambahkan opsi fitur **n-gram (bigram/trigram)** serta opsi opsional *stopword removal* dan *stemming* bahasa Indonesia (misalnya Sastrawi) agar lebih peka terhadap urutan kata dan imbuhan.
2. Melakukan *caching* hasil `proses_dokumen()` per dokumen di `bandingkan_banyak()` serta memanfaatkan indeks hasil rotasi-pengurutan sebagai tahap *filtering* awal agar skalabel untuk ratusan hingga ribuan dokumen.
3. Membatasi nilai maksimum widget `ambang` dan `ambang_min` di antarmuka secara dinamis agar tidak melebihi nilai `b`, serta menambahkan fitur ekspor laporan hasil ke CSV/PDF.
4. Melakukan evaluasi kuantitatif menggunakan dataset berlabel (*precision*, *recall*, *F1-score*) untuk mengkalibrasi batas klasifikasi (`80%` dan `30%`) secara empiris.

---

## DAFTAR PUSTAKA

1. Charikar, M. S. (2002). Similarity Estimation Techniques from Rounding Algorithms. *Proceedings of the 34th Annual ACM Symposium on Theory of Computing (STOC '02)*, 380–388.
2. Manku, G. S., Jain, A., & Das Sarma, A. (2007). Detecting Near-Duplicates for Web Crawling. *Proceedings of the 16th International Conference on World Wide Web (WWW '07)*, 141–150.
3. Krisnawati, L. D. (2026). *Panduan Tugas Pemrograman Akhir Forensic Text (IT9443)*. Program Studi Informatika, Fakultas Teknologi Informasi, Universitas Kristen Duta Wacana, Yogyakarta.
4. Dokumentasi Resmi Python 3 (`hashlib`, `re`, `collections`, `unittest`). Tersedia di https://docs.python.org/3/
5. Dokumentasi Resmi Streamlit (`st.session_state`, `streamlit.testing.v1.AppTest`). Tersedia di https://docs.streamlit.io/

---

## LAMPIRAN — PANDUAN MENJALANKAN PROGRAM DAN PENGUJIAN

### A. Persyaratan Sistem
- Python versi 3.9 atau lebih baru.
- Dependensi: `streamlit>=1.40` (tercantum pada `requirements.txt`).

### B. Instalasi dan Menjalankan Aplikasi

```bash
pip install -r requirements.txt
streamlit run app.py
```

Setelah dijalankan, antarmuka web terbuka otomatis di `http://localhost:8501`. Untuk pengujian cepat menggunakan 10 dokumen korpus mini, klik tombol **Muat contoh** lalu klik **Bandingkan dokumen**.

### C. Menjalankan Pengujian Otomatis

```bash
python -m unittest discover -s tests -v
```
