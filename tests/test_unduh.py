"""Tes unit Unduh — semua berjalan TANPA jaringan.

Pengunduhan sungguhan tidak diuji di sini; yang diuji adalah
logika lapisan kami: sanitasi nama, pembersihan subtitle,
pemilihan subtitle, susunan perintah yt-dlp, klasifikasi
kesalahan, dan penjagaan folder keluaran.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from unduh import inti

VTT_CONTOH = """WEBVTT

00:00:01.000 --> 00:00:03.000
<c>Halo apa kabar</c>

00:00:03.000 --> 00:00:05.500
Halo apa kabar
hari ini kita belajar.

00:00:05.500 --> 00:00:08.000
hari ini kita belajar.
tentang hidup sehat.

00:00:08.000 --> 00:00:10.000
tentang hidup sehat.
Minum air putih itu penting.
"""

SRT_CONTOH = """1
00:00:01,000 --> 00:00:03,000
Selamat pagi semua.

2
00:00:03,000 --> 00:00:06,000
Selamat pagi semua.
Kita mulai sekarang ya.
"""


class TesSanitasiNama(unittest.TestCase):
    def test_karakter_ilegal_diganti(self):
        self.assertEqual(inti.sanitasi_nama('A/B:C*D?E"F<G>H|I'), "A-B-C-D-E-F-G-H-I")

    def test_backslash_diganti(self):
        self.assertEqual(inti.sanitasi_nama("folder\\jahat"), "folder-jahat")

    def test_terlalu_panjang_dipotong(self):
        nama = inti.sanitasi_nama("x" * 200)
        self.assertLessEqual(len(nama), 80)

    def test_unicode_indonesia_bertahan(self):
        nama = inti.sanitasi_nama("Hidup Sehat Bersama dr. Tirta — Kéjar Setoran")
        self.assertIn("Hidup Sehat", nama)
        self.assertIn("Tirta", nama)

    def test_kosong_jadi_tanpa_judul(self):
        self.assertEqual(inti.sanitasi_nama(""), "tanpa-judul")
        self.assertEqual(inti.sanitasi_nama("   "), "tanpa-judul")

    def test_spasi_berlebih_dirapikan(self):
        self.assertEqual(inti.sanitasi_nama("  Halo    Dunia  "), "Halo Dunia")


class TesBersihkanTranskrip(unittest.TestCase):
    def test_vtt_tanpa_stempel_waktu(self):
        teks = inti.bersihkan_transkrip(VTT_CONTOH)
        self.assertNotIn("-->", teks)
        self.assertNotIn("00:00", teks)
        self.assertNotIn("WEBVTT", teks)
        self.assertNotIn("<c>", teks)

    def test_vtt_tanpa_baris_ganda(self):
        teks = inti.bersihkan_transkrip(VTT_CONTOH)
        self.assertEqual(teks.count("Halo apa kabar"), 1)
        self.assertEqual(teks.count("hari ini kita belajar."), 1)
        self.assertEqual(teks.count("tentang hidup sehat."), 1)
        self.assertIn("Minum air putih itu penting.", teks)

    def test_srt_juga_bersih(self):
        teks = inti.bersihkan_transkrip(SRT_CONTOH)
        self.assertNotIn("-->", teks)
        self.assertEqual(teks.count("Selamat pagi semua."), 1)
        self.assertIn("Kita mulai sekarang ya.", teks)

    def test_konten_kosong(self):
        self.assertEqual(inti.bersihkan_transkrip(""), "")
        self.assertEqual(inti.bersihkan_transkrip("WEBVTT\n"), "")


class TesKonversiSrt(unittest.TestCase):
    def test_vtt_jadi_srt_baku(self):
        srt = inti.kue_ke_srt(inti.urai_kue(VTT_CONTOH))
        self.assertIn("1\n00:00:01,000 --> 00:00:03,000", srt)
        self.assertIn("Halo apa kabar", srt)
        self.assertNotIn("00:00:01.000", srt)


class TesPilihSubtitle(unittest.TestCase):
    def test_manual_id_paling_utama(self):
        info = {
            "subtitles": {"id": [], "en": []},
            "automatic_captions": {"id": [], "en": []},
        }
        p = inti.pilih_subtitle_utama(info)
        self.assertEqual((p["bahasa"], p["sumber"]), ("id", "manual"))

    def test_otomatis_id_kalahkan_manual_en(self):
        info = {
            "subtitles": {"en": []},
            "automatic_captions": {"id": [], "en": []},
        }
        p = inti.pilih_subtitle_utama(info)
        self.assertEqual((p["bahasa"], p["sumber"]), ("id", "otomatis"))

    def test_manual_en_kalahkan_otomatis_en(self):
        info = {"subtitles": {"en": []}, "automatic_captions": {"en": []}}
        p = inti.pilih_subtitle_utama(info)
        self.assertEqual((p["bahasa"], p["sumber"]), ("en", "manual"))

    def test_manual_varian_kalahkan_otomatis_persis(self):
        info = {
            "subtitles": {"id-ID": []},
            "automatic_captions": {"id": []},
        }
        p = inti.pilih_subtitle(info, "id")
        self.assertEqual((p["kode"], p["sumber"]), ("id-ID", "manual"))

    def test_tidak_ada_subtitle(self):
        self.assertIsNone(
            inti.pilih_subtitle_utama({"subtitles": {}, "automatic_captions": {}})
        )
        self.assertIsNone(inti.pilih_subtitle({}, "id"))


class TesBangunPerintah(unittest.TestCase):
    URL = "https://contoh.invalid/video/1"

    def test_perintah_info(self):
        args = inti.bangun_perintah_info(self.URL)
        self.assertIn("--dump-single-json", args)
        self.assertIn("--skip-download", args)
        self.assertEqual(args[-1], self.URL)
        self.assertNotIn("--cookies", " ".join(args))
        self.assertNotIn("cookies-from-browser", " ".join(args))

    def test_perintah_ambil(self):
        args = inti.bangun_perintah_ambil_video(self.URL, 720, Path("/tmp/keluar"))
        gabung = " ".join(args)
        self.assertIn("height<=720", gabung)
        self.assertIn("--merge-output-format", args)
        self.assertIn("mp4", args)
        self.assertTrue(any("video.%(ext)s" in a for a in args))

    def test_perintah_ambil_maks_lain(self):
        args = inti.bangun_perintah_ambil_video(self.URL, 480, Path("/tmp/keluar"))
        self.assertIn("height<=480", " ".join(args))

    def test_perintah_subtitle_manual(self):
        pilihan = {"kode": "id", "sumber": "manual", "bahasa": "id"}
        args = inti.bangun_perintah_subtitle(self.URL, pilihan, Path("/tmp/keluar"))
        self.assertIn("--write-subs", args)
        self.assertNotIn("--write-auto-subs", args)
        self.assertIn("--skip-download", args)
        idx = args.index("--sub-langs")
        self.assertEqual(args[idx + 1], "id")

    def test_perintah_subtitle_otomatis(self):
        pilihan = {"kode": "id", "sumber": "otomatis", "bahasa": "id"}
        args = inti.bangun_perintah_subtitle(self.URL, pilihan, Path("/tmp/keluar"))
        self.assertIn("--write-auto-subs", args)
        self.assertNotIn("--write-subs", args)


class TesKlasifikasiKesalahan(unittest.TestCase):
    def test_gerbang_bot(self):
        _pesan, kode, kategori = inti.klasifikasi_kesalahan(
            "ERROR: Sign in to confirm you're not a bot"
        )
        self.assertEqual(kategori, "gerbang-bot")
        self.assertNotEqual(kode, 0)

    def test_privat(self):
        _pesan, _kode, kategori = inti.klasifikasi_kesalahan("ERROR: Private video")
        self.assertEqual(kategori, "privat")

    def test_tidak_didukung(self):
        _pesan, _kode, kategori = inti.klasifikasi_kesalahan(
            "ERROR: Unsupported URL: https://contoh.invalid/x"
        )
        self.assertEqual(kategori, "tidak-didukung")

    def test_403(self):
        _pesan, _kode, kategori = inti.klasifikasi_kesalahan(
            "ERROR: HTTP Error 403: Forbidden"
        )
        self.assertEqual(kategori, "ditolak")

    def test_pesan_indonesia(self):
        pesan, _kode, _kategori = inti.klasifikasi_kesalahan("ERROR: Private video")
        self.assertIn("privat", pesan.lower())


class TesPenjagaanFolder(unittest.TestCase):
    def test_di_dalam_lolos(self):
        hasil = inti.pastikan_di_dalam(Path("/tmp/dasar"), "folder-aman")
        self.assertTrue(str(hasil).startswith("/tmp/dasar"))

    def test_keluar_ditolak(self):
        with self.assertRaises(inti.KesalahanUnduh):
            inti.pastikan_di_dalam(Path("/tmp/dasar"), "../kabur")


class TesValidasiUrl(unittest.TestCase):
    def test_url_sah(self):
        self.assertTrue(inti.validasi_url("https://youtu.be/BXhDWwFWKT0"))
        self.assertTrue(inti.validasi_url("http://contoh.com/v.mp4"))

    def test_url_tidak_sah(self):
        self.assertFalse(inti.validasi_url("bukan url"))
        self.assertFalse(inti.validasi_url("ftp://contoh.com/x"))
        self.assertFalse(inti.validasi_url(""))


if __name__ == "__main__":
    unittest.main()
