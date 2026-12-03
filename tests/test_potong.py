"""Tes unit perintah `potong` — semua berjalan TANPA jaringan dan
TANPA ffmpeg/faster-whisper sungguhan.

Yang diuji adalah logika murni lapisan kami: penguraian waktu,
validasi rentang, penggeseran kue segmen, pemecahan baris subtitle,
susunan perintah ffmpeg (blur-pad + loudnorm + subtitle), ringkasan
ffprobe, dan penguraian argumen CLI.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from unduh import inti, potong
from unduh.cli import buat_parser


class TesUraiWaktu(unittest.TestCase):
    def test_jam_menit_detik(self):
        self.assertAlmostEqual(potong.urai_waktu("00:01:01"), 61.0)
        self.assertAlmostEqual(potong.urai_waktu("01:00:00"), 3600.0)

    def test_menit_detik(self):
        self.assertAlmostEqual(potong.urai_waktu("01:30"), 90.0)
        self.assertAlmostEqual(potong.urai_waktu("02:00"), 120.0)

    def test_detik_polos(self):
        self.assertAlmostEqual(potong.urai_waktu("90"), 90.0)
        self.assertAlmostEqual(potong.urai_waktu("61.5"), 61.5)

    def test_pecahan_koma_dan_titik(self):
        self.assertAlmostEqual(potong.urai_waktu("00:01:01,760"), 61.76)
        self.assertAlmostEqual(potong.urai_waktu("00:01:01.760"), 61.76)
        self.assertAlmostEqual(potong.urai_waktu("01:01.76"), 61.76)

    def test_spasi_diabaikan(self):
        self.assertAlmostEqual(potong.urai_waktu("  00:02:00  "), 120.0)

    def test_format_rusak_ditolak(self):
        for buruk in ("abc", "", "1:2:3:4", "00:aa:10", "-5", "12:"):
            with self.assertRaises(ValueError, msg=buruk):
                potong.urai_waktu(buruk)


class TesValidasiRentang(unittest.TestCase):
    def test_rentang_sah(self):
        potong.validasi_rentang(61.76, 120.58)  # tidak melempar

    def test_sampai_sama_dengan_mulai_ditolak(self):
        with self.assertRaises(inti.KesalahanUnduh):
            potong.validasi_rentang(60.0, 60.0)

    def test_sampai_lebih_kecil_ditolak(self):
        with self.assertRaises(inti.KesalahanUnduh):
            potong.validasi_rentang(120.0, 60.0)

    def test_mulai_negatif_ditolak(self):
        with self.assertRaises(inti.KesalahanUnduh):
            potong.validasi_rentang(-1.0, 60.0)


def _kue(mulai, selesai, teks):
    return {"mulai_ms": mulai, "selesai_ms": selesai, "baris": [teks]}


class TesGeserKue(unittest.TestCase):
    MULAI, SAMPAI = 61_000, 120_000

    def test_kue_di_dalam_bergeser_ke_nol(self):
        hasil = potong.geser_kue(
            [_kue(65_000, 70_000, "halo")], self.MULAI, self.SAMPAI
        )
        self.assertEqual(len(hasil), 1)
        self.assertEqual(hasil[0]["mulai_ms"], 4_000)
        self.assertEqual(hasil[0]["selesai_ms"], 9_000)
        self.assertEqual(hasil[0]["baris"], ["halo"])

    def test_kue_menembus_awal_dijepit(self):
        hasil = potong.geser_kue(
            [_kue(55_000, 65_000, "awal")], self.MULAI, self.SAMPAI
        )
        self.assertEqual(hasil[0]["mulai_ms"], 0)
        self.assertEqual(hasil[0]["selesai_ms"], 4_000)

    def test_kue_menembus_akhir_dijepit(self):
        hasil = potong.geser_kue(
            [_kue(115_000, 130_000, "akhir")], self.MULAI, self.SAMPAI
        )
        self.assertEqual(hasil[0]["mulai_ms"], 54_000)
        self.assertEqual(hasil[0]["selesai_ms"], 59_000)

    def test_kue_di_luar_dibuang(self):
        kue = [
            _kue(0, 30_000, "jauh sebelum"),
            _kue(200_000, 210_000, "jauh sesudah"),
            _kue(50_000, 61_000, "berakhir tepat di mulai"),
        ]
        self.assertEqual(potong.geser_kue(kue, self.MULAI, self.SAMPAI), [])

    def test_urutan_dan_isi_bertahan(self):
        kue = [_kue(62_000, 63_000, "satu"), _kue(70_000, 72_000, "dua")]
        hasil = potong.geser_kue(kue, self.MULAI, self.SAMPAI)
        self.assertEqual([h["baris"][0] for h in hasil], ["satu", "dua"])


class TesPecahBaris(unittest.TestCase):
    def test_teks_pendek_satu_baris(self):
        self.assertEqual(potong.pecah_baris("Halo apa kabar"), ["Halo apa kabar"])

    def test_teks_panjang_maks_dua_baris(self):
        teks = (
            "Kita kadang kadang harus berani menyampaikan pendapat "
            "dengan jelas di depan komandan kantor polisi"
        )
        baris = potong.pecah_baris(teks)
        self.assertLessEqual(len(baris), 2)
        self.assertEqual(" ".join(baris), teks)

    def test_kosong(self):
        self.assertEqual(potong.pecah_baris(""), [])
        self.assertEqual(potong.pecah_baris("   "), [])


class TesBangunPerintahFfmpeg(unittest.TestCase):
    def setUp(self):
        self.args = potong.bangun_perintah_ffmpeg(
            Path("/tmp/sumber.mp4"),
            61.76,
            120.58,
            Path("/tmp/segmen.srt"),
            Path("/tmp/klip.mp4"),
        )
        self.gabung = " ".join(self.args)

    def test_rentang_potong_hadir(self):
        self.assertIn("-ss", self.args)
        self.assertEqual(self.args[self.args.index("-ss") + 1], "61.760")
        self.assertIn("-to", self.args)
        self.assertEqual(self.args[self.args.index("-to") + 1], "120.580")

    def test_blur_pad_vertikal_hadir(self):
        self.assertIn("gblur", self.gabung)
        self.assertIn("1080:1920", self.gabung)
        self.assertIn("overlay", self.gabung)
        self.assertIn("force_original_aspect_ratio=increase", self.gabung)

    def test_subtitle_bakar_hadir(self):
        self.assertIn("subtitles=", self.gabung)
        self.assertIn("segmen.srt", self.gabung)
        self.assertIn("force_style=", self.gabung)
        self.assertIn("Bold=1", self.gabung)

    def test_loudnorm_hadir(self):
        self.assertIn("loudnorm=I=-14", self.gabung)

    def test_keluaran_terakhir_dan_mp4(self):
        self.assertEqual(self.args[-1], "/tmp/klip.mp4")
        self.assertIn("libx264", self.args)
        self.assertIn("aac", self.args)

    def test_tanpa_subtitle_bila_tidak_ada_kue(self):
        args = potong.bangun_perintah_ffmpeg(
            Path("/tmp/sumber.mp4"), 0, 10, None, Path("/tmp/klip.mp4")
        )
        self.assertNotIn("subtitles=", " ".join(args))
        self.assertIn("gblur", " ".join(args))

    def test_tidak_ada_opsi_aneh(self):
        # Perintah potong bekerja atas berkas lokal; tidak boleh ada
        # opsi jaringan/cookie apa pun yang menyelinap.
        self.assertNotIn("cookie", self.gabung.lower())
        self.assertNotIn("http", self.gabung)


class TesRingkasanProbe(unittest.TestCase):
    def test_ringkas(self):
        data = {
            "streams": [
                {"codec_type": "audio", "codec_name": "aac"},
                {
                    "codec_type": "video",
                    "codec_name": "h264",
                    "width": 1080,
                    "height": 1920,
                },
            ],
            "format": {"duration": "58.900000", "size": "21670769"},
        }
        r = potong.ringkasan_probe(data)
        self.assertEqual(r["resolusi"], "1080x1920")
        self.assertAlmostEqual(r["durasi_detik"], 58.9)
        self.assertEqual(r["ukuran_byte"], 21670769)

    def test_data_kosong(self):
        r = potong.ringkasan_probe({})
        self.assertEqual(r["resolusi"], "-")
        self.assertIsNone(r["durasi_detik"])
        self.assertIsNone(r["ukuran_byte"])


class TesParserPotong(unittest.TestCase):
    def test_argumen_potong(self):
        args = buat_parser().parse_args(
            ["potong", "video.mp4", "--mulai", "00:01:01", "--sampai", "00:02:00"]
        )
        self.assertEqual(args.perintah, "potong")
        self.assertEqual(args.berkas, "video.mp4")
        self.assertEqual(args.model, "small")
        self.assertIsNone(args.keluaran)
        self.assertIsNone(args.srt)

    def test_model_bisa_diganti(self):
        args = buat_parser().parse_args(
            [
                "potong",
                "v.mp4",
                "--mulai",
                "0",
                "--sampai",
                "10",
                "--model",
                "base",
                "--keluaran",
                "out.mp4",
            ]
        )
        self.assertEqual(args.model, "base")
        self.assertEqual(args.keluaran, "out.mp4")

    def test_potong_tidak_punya_url(self):
        args = buat_parser().parse_args(
            ["potong", "v.mp4", "--mulai", "0", "--sampai", "10"]
        )
        self.assertFalse(hasattr(args, "url"))


class TesCariFolderModel(unittest.TestCase):
    def test_folder_tanpa_model_bin_dilewati(self):
        # Folder cache bawaan hampir pasti tidak ada di mesin uji;
        # yang penting fungsi tidak melempar dan mengembalikan None
        # atau folder yang benar-benar berisi model.bin.
        hasil = potong.cari_folder_model("model-yang-tidak-ada-xyz")
        self.assertIsNone(hasil)


if __name__ == "__main__":
    unittest.main()
