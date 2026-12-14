"""Tes inti SimHash. Jalankan: python -m unittest discover -s tests -v"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fortext import bandingkan, bandingkan_banyak  # noqa: E402
from fortext.fingerprint import fingerprint_kalimat, rincian_kalimat  # noqa: E402
from fortext.hamming import detail_rotasi, geser_kanan, hamming  # noqa: E402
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
        rot = detail_rotasi([{"id": 1, "fp": 0b0001}], [{"id": 1, "fp": 0b0001}], 4, 1, [0, 2])
        self.assertEqual([t["geser"] for t in rot], [0, 2])
        self.assertEqual(len(rot[0]["urutan"]), 2)
        self.assertEqual(len(rot[0]["kandidat"]), 1)

    def test_fingerprint_stabil(self):
        self.assertEqual(fingerprint_kalimat("a b c", 64), fingerprint_kalimat("a b c", 64))
        self.assertIsNone(fingerprint_kalimat("!!!", 64))

    def test_rincian_kalimat(self):
        r = rincian_kalimat("data data teks", 8)
        self.assertEqual(r["token"], ["data", "data", "teks"])
        self.assertEqual(len(r["detail_token"]), 2)
        self.assertEqual(len(r["vektor"]), 8)
        self.assertEqual(r["fp"], fingerprint_kalimat("data data teks", 8))
        self.assertIsNone(rincian_kalimat("...", 8))


class TesPerbandingan(unittest.TestCase):
    def test_identik_duplikat(self):
        r = bandingkan(baca(1), baca(1))
        self.assertEqual(r["status"], "DUPLIKAT")
        self.assertEqual(len(r["semua_pasangan"]), r["jumlah_kalimat_a"] * r["jumlah_kalimat_b"])
        self.assertEqual(len(r["detail_rotasi"]), 3)
        self.assertTrue(r["kalimat_a"][0]["detail_token"])
        self.assertEqual(len(r["kalimat_a"][0]["vektor"]), 64)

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
