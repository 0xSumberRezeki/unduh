"""Antarmuka baris perintah Unduh.

Perintah:
  unduh info   <url>              — lihat metadata & subtitle, tanpa unduh
  unduh ambil  <url> [--maks 720] — unduh video + subtitle + meta.json
  unduh teks   <url>              — ambil subtitle, jadikan transkrip.txt bersih
  unduh potong <berkas> --mulai T --sampai T [--model small]
                                  — potong video LOKAL jadi klip vertikal
                                    9:16 + subtitle bakar (butuh extra
                                    'potong': faster-whisper)
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from . import __version__, inti, potong
from .inti import KesalahanUnduh


def _ambil_info(url: str) -> dict:
    kode, out, err = inti.jalankan_ytdlp(inti.bangun_perintah_info(url))
    if kode != 0:
        pesan, kode_keluar, kategori = inti.klasifikasi_kesalahan(err)
        raise KesalahanUnduh(pesan, kode_keluar, kategori)
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        raise KesalahanUnduh(
            "Gagal membaca metadata yang dikembalikan platform.",
            kode_keluar=1,
            kategori="umum",
        )


def _folder_hasil(keluaran: str, judul: str) -> Path:
    dasar = Path(keluaran)
    folder = inti.pastikan_di_dalam(dasar, inti.sanitasi_nama(judul))
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _unduh_satu_subtitle(url: str, pilihan: dict, folder: Path) -> Path | None:
    """Unduh satu subtitle terpilih ke `folder`, kembalikan berkas mentahnya."""
    kode, _out, err = inti.jalankan_ytdlp(
        inti.bangun_perintah_subtitle(url, pilihan, folder)
    )
    if kode != 0:
        pesan, kode_keluar, kategori = inti.klasifikasi_kesalahan(err)
        raise KesalahanUnduh(pesan, kode_keluar, kategori)
    calon = sorted(
        p for p in folder.glob("submentah.*") if p.suffix.lower() in (".vtt", ".srt")
    )
    return calon[0] if calon else None


def perintah_info(args) -> int:
    info = _ambil_info(args.url)
    judul = info.get("title") or "(tanpa judul)"
    kanal = info.get("uploader") or info.get("channel") or "-"
    durasi = info.get("duration")
    format_list = info.get("formats") or []
    tinggi = [f.get("height") for f in format_list if f.get("height")]
    resolusi = f"{max(tinggi)}p" if tinggi else "-"

    manual = sorted((info.get("subtitles") or {}).keys())
    otomatis = sorted((info.get("automatic_captions") or {}).keys())

    print(f"Judul            : {judul}")
    print(f"Kanal            : {kanal}")
    print(
        f"Durasi           : {inti.format_durasi(durasi)}"
        + (f" ({int(durasi)} detik)" if durasi else "")
    )
    print(f"Resolusi terbaik : {resolusi}")
    print(f"Subtitle manual  : {', '.join(manual) if manual else '(tidak ada)'}")
    if otomatis:
        penting = [
            k for k in otomatis if k in ("id", "en") or k.startswith(("id-", "en-"))
        ]
        lain = len(otomatis) - len(penting)
        ringkas = ", ".join(penting) if penting else ""
        if lain > 0:
            ringkas += f" (+{lain} bahasa lain)"
        print(f"Subtitle otomatis: {ringkas or '(tidak ada id/en)'}")
    else:
        print("Subtitle otomatis: (tidak ada)")
    return 0


def perintah_ambil(args) -> int:
    info = _ambil_info(args.url)
    judul = info.get("title") or "tanpa-judul"
    folder = _folder_hasil(args.keluaran, judul)

    kode, _out, err = inti.jalankan_ytdlp(
        inti.bangun_perintah_ambil_video(args.url, args.maks, folder)
    )
    if kode != 0:
        pesan, kode_keluar, kategori = inti.klasifikasi_kesalahan(err)
        raise KesalahanUnduh(pesan, kode_keluar, kategori)

    video = folder / "video.mp4"
    if not video.exists():
        calon = sorted(folder.glob("video.*"))
        if not calon:
            raise KesalahanUnduh(
                "yt-dlp selesai tetapi berkas video tidak ditemukan.",
                kode_keluar=1,
                kategori="umum",
            )
        video = calon[0]

    subtitle_meta = {}
    for bahasa in ("id", "en"):
        pilihan = inti.pilih_subtitle(info, bahasa)
        if not pilihan:
            continue
        mentah = _unduh_satu_subtitle(args.url, pilihan, folder)
        if mentah is None:
            continue
        kue = inti.urai_kue(mentah.read_text(encoding="utf-8", errors="replace"))
        tujuan = folder / f"sub.{bahasa}.srt"
        tujuan.write_text(inti.kue_ke_srt(kue), encoding="utf-8")
        mentah.unlink()
        subtitle_meta[bahasa] = {
            "berkas": tujuan.name,
            "kode": pilihan["kode"],
            "sumber": pilihan["sumber"],
        }

    format_terpilih = None
    for f in info.get("formats") or []:
        if (
            f.get("height")
            and f["height"] <= args.maks
            and (format_terpilih is None or f["height"] > format_terpilih["tinggi"])
        ):
            format_terpilih = {
                "format_id": f.get("format_id"),
                "tinggi": f["height"],
                "ekstensi": f.get("ext"),
            }

    meta = {
        "judul": judul,
        "url": args.url,
        "kanal": info.get("uploader") or info.get("channel"),
        "durasi_detik": info.get("duration"),
        "tanggal_ambil": datetime.now().astimezone().isoformat(timespec="seconds"),
        "batas_kualitas": f"{args.maks}p",
        "format_terpilih": format_terpilih,
        "berkas_video": video.name,
        "subtitle": subtitle_meta,
        "alat": f"Unduh {__version__}",
        "mesin": f"yt-dlp (versi teruji {inti.VERSI_YTDLP_TERUJI})",
    }
    (folder / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"Berhasil: {judul}")
    print(f"Folder  : {folder}")
    print(f"Video   : {video.name}")
    if subtitle_meta:
        daftar = ", ".join(f"{b} ({m['sumber']})" for b, m in subtitle_meta.items())
        print(f"Subtitle: {daftar}")
    else:
        print("Subtitle: (tidak ada id/en yang tersedia)")
    print("Metadata: meta.json")
    return 0


def perintah_teks(args) -> int:
    info = _ambil_info(args.url)
    judul = info.get("title") or "tanpa-judul"
    pilihan = inti.pilih_subtitle_utama(info)
    if not pilihan:
        raise KesalahanUnduh(
            "Video ini tidak memiliki subtitle Bahasa Indonesia maupun "
            "Inggris (manual atau otomatis), jadi transkrip tidak bisa dibuat.",
            kode_keluar=8,
            kategori="tanpa-subtitle",
        )

    with tempfile.TemporaryDirectory() as tmp:
        mentah = _unduh_satu_subtitle(args.url, pilihan, Path(tmp))
        if mentah is None:
            raise KesalahanUnduh(
                "Subtitle terpilih gagal diunduh dari platform.",
                kode_keluar=1,
                kategori="umum",
            )
        konten = mentah.read_text(encoding="utf-8", errors="replace")

    bersih = inti.bersihkan_transkrip(konten)
    if not bersih:
        raise KesalahanUnduh(
            "Subtitle berhasil diunduh tetapi isinya kosong.",
            kode_keluar=8,
            kategori="tanpa-subtitle",
        )

    folder = _folder_hasil(args.keluaran, judul)
    tujuan = folder / "transkrip.txt"
    catatan = ""
    if pilihan["bahasa"] != "id":
        catatan = (
            "Catatan: subtitle Bahasa Indonesia tidak tersedia; "
            "transkrip ini memakai subtitle Inggris "
            f"({pilihan['sumber']}, kode {pilihan['kode']}).\n\n"
        )
        print(
            "Catatan: subtitle Bahasa Indonesia tidak tersedia; "
            "memakai subtitle Inggris."
        )
    tujuan.write_text(catatan + bersih + "\n", encoding="utf-8")

    print(f"Transkrip tersimpan: {tujuan}")
    print(
        f"Bahasa: {pilihan['bahasa']} | Sumber: {pilihan['sumber']} "
        f"| Kode: {pilihan['kode']} | ±{len(bersih.split())} kata"
    )
    return 0


def perintah_potong(args) -> int:
    berkas = Path(args.berkas)
    if not berkas.exists():
        raise KesalahanUnduh(
            f"Berkas video tidak ditemukan: {berkas}",
            kode_keluar=2,
            kategori="berkas",
        )
    try:
        mulai = potong.urai_waktu(args.mulai)
        sampai = potong.urai_waktu(args.sampai)
    except ValueError as e:
        raise KesalahanUnduh(
            f"Format waktu tidak dikenal: {e}. Contoh yang benar: "
            "00:01:01, 01:30, atau 90.",
            kode_keluar=2,
            kategori="waktu",
        )
    potong.validasi_rentang(mulai, sampai)

    keluaran = (
        Path(args.keluaran)
        if args.keluaran
        else berkas.with_name(berkas.stem + "-klip.mp4")
    )
    berkas_srt_samping = keluaran.with_suffix(".srt")

    with tempfile.TemporaryDirectory() as tmp:
        folder_tmp = Path(tmp)
        if args.srt:
            # SRT dari pengguna: diasumsikan SUDAH tergeser ke nol.
            mentah = Path(args.srt).read_text(encoding="utf-8", errors="replace")
            kue_geser = inti.urai_kue(mentah)
            print(
                f"Memakai SRT sendiri: {args.srt} "
                f"({len(kue_geser)} baris, transkrip dilewati)"
            )
        else:
            kue_absolut, detik_proses = potong.transkrip_segmen(
                berkas, mulai, sampai, args.model, folder_tmp
            )
            kue_geser = potong.geser_kue(
                kue_absolut, round(mulai * 1000), round(sampai * 1000)
            )
            print(
                f"Transkrip selesai: model {args.model}, "
                f"{len(kue_geser)} baris pada segmen, "
                f"proses {detik_proses:.1f} detik"
            )

        path_srt = None
        if kue_geser:
            path_srt = folder_tmp / "segmen.srt"
            konten_srt = inti.kue_ke_srt(potong.kue_rapi(kue_geser))
            path_srt.write_text(konten_srt, encoding="utf-8")
            berkas_srt_samping.write_text(konten_srt, encoding="utf-8")
        else:
            print(
                "Tidak ada ucapan terdeteksi pada segmen; "
                "klip dibuat tanpa subtitle bakar."
            )

        perintah = potong.bangun_perintah_ffmpeg(
            berkas, mulai, sampai, path_srt, keluaran
        )
        proc = subprocess.run(perintah, check=False, capture_output=True, text=True)
        if proc.returncode != 0 or not keluaran.exists():
            baris = [b for b in proc.stderr.splitlines() if b.strip()]
            rincian = baris[-1] if baris else "tidak ada rincian dari ffmpeg"
            raise KesalahanUnduh(
                f"ffmpeg gagal membuat klip: {rincian}",
                kode_keluar=1,
                kategori="ffmpeg",
            )

    proc = subprocess.run(
        potong.bangun_perintah_ffprobe(keluaran),
        check=False,
        capture_output=True,
        text=True,
    )
    if proc.returncode == 0:
        ringkas = potong.ringkasan_probe(json.loads(proc.stdout))
        durasi = ringkas["durasi_detik"]
        ukuran = ringkas["ukuran_byte"]
        print(f"Klip jadi   : {keluaran}")
        print(f"Resolusi    : {ringkas['resolusi']}")
        print(
            f"Durasi      : {durasi:.1f} detik"
            if durasi is not None
            else "Durasi      : -"
        )
        print(
            f"Ukuran      : {ukuran / 1_000_000:.1f} MB"
            if ukuran is not None
            else "Ukuran      : -"
        )
        if kue_geser:
            print(
                f"Subtitle    : terbakar di video; SRT tersimpan di "
                f"{berkas_srt_samping}"
            )
    else:
        print(f"Klip jadi   : {keluaran} (ffprobe gagal membaca hasilnya)")
    return 0


def buat_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="unduh",
        description="Pengunduh video untuk agen AI: ambil videonya, "
        "ambil teksnya, siap dipotong.",
    )
    parser.add_argument("--versi", action="version", version=f"Unduh {__version__}")
    sub = parser.add_subparsers(dest="perintah", required=True)

    p_info = sub.add_parser("info", help="lihat metadata tanpa mengunduh")
    p_info.add_argument("url", help="tautan halaman video")
    p_info.set_defaults(fungsi=perintah_info)

    p_ambil = sub.add_parser("ambil", help="unduh video + subtitle + meta.json")
    p_ambil.add_argument("url", help="tautan halaman video")
    p_ambil.add_argument(
        "--maks",
        type=int,
        default=720,
        help="tinggi video maksimal dalam piksel (bawaan: 720)",
    )
    p_ambil.add_argument(
        "--keluaran",
        default=".",
        help="folder dasar hasil unduhan (bawaan: folder ini)",
    )
    p_ambil.set_defaults(fungsi=perintah_ambil)

    p_teks = sub.add_parser("teks", help="ambil subtitle menjadi transkrip bersih")
    p_teks.add_argument("url", help="tautan halaman video")
    p_teks.add_argument(
        "--keluaran", default=".", help="folder dasar hasil (bawaan: folder ini)"
    )
    p_teks.set_defaults(fungsi=perintah_teks)

    p_potong = sub.add_parser(
        "potong",
        help="potong video lokal jadi klip vertikal 9:16 + subtitle bakar",
    )
    p_potong.add_argument("berkas", help="berkas video lokal (mp4, mkv, ...)")
    p_potong.add_argument(
        "--mulai", required=True, help="waktu mulai, mis. 00:01:01 atau 61.5"
    )
    p_potong.add_argument(
        "--sampai", required=True, help="waktu selesai, mis. 00:02:00"
    )
    p_potong.add_argument(
        "--model",
        default=potong.MODEL_BAWAAN,
        help="model faster-whisper (bawaan: small)",
    )
    p_potong.add_argument(
        "--keluaran",
        default=None,
        help="berkas mp4 hasil (bawaan: <nama>-klip.mp4 di sebelah berkas sumber)",
    )
    p_potong.add_argument(
        "--srt",
        default=None,
        help="pakai berkas SRT sendiri yang SUDAH tergeser "
        "ke nol; tahap transkrip dilewati",
    )
    p_potong.set_defaults(fungsi=perintah_potong)

    return parser


def main(argv=None) -> int:
    parser = buat_parser()
    args = parser.parse_args(argv)
    url = getattr(args, "url", None)
    if url is not None and not inti.validasi_url(url):
        print(f"Gagal: '{url}' bukan URL http/https yang valid.", file=sys.stderr)
        return 2
    try:
        return args.fungsi(args)
    except KesalahanUnduh as e:
        print(f"Gagal: {e.pesan}", file=sys.stderr)
        return e.kode_keluar


if __name__ == "__main__":
    raise SystemExit(main())
