# Unduh

**Pengunduh video untuk agen AI: ambil videonya, ambil teksnya, siap dipotong.**

Unduh adalah lapisan berbahasa Indonesia di atas [yt-dlp](https://github.com/yt-dlp/yt-dlp),
dibangun untuk alur clipping channel **@naya.ids**: unduh video sumber beserta
subtitle-nya, ubah subtitle menjadi transkrip bersih yang enak dibaca agen
maupun manusia, lalu serahkan ke tahap pemotongan.

## Latar, sejujurnya

- **Mesinnya bukan tulisan kami.** Ekstraksi & pengunduhan dilakukan oleh
  yt-dlp, proyek open-source mapan berlisensi Unlicense. Unduh
  menyatakannya terbuka sebagai dependensi (lihat `NOTICES`), bukan
  mengklaimnya sebagai karya sendiri.
- **Yang milik kami adalah lapisannya:** perintah berbahasa Indonesia,
  bawaan yang sesuai alur clipping (video ≤720p + subtitle id/en +
  transkrip bersih), penamaan berkas yang rapi, dan berkas `meta.json`
  yang menemani setiap unduhan.
- **Tool ini tidak menembus gerbang anti-bot.** Bila sebuah platform
  menolak unduhan tamu dari suatu jaringan — seperti YouTube dari alamat
  IP VM kami, terbukti saat pengujian 2 Desember 2026 — Unduh melaporkan
  penolakan itu apa adanya dengan pesan Bahasa Indonesia. Dari jaringan
  yang tidak digerbang (misalnya PC/rumahmu sendiri), tool yang sama
  berjalan normal.
- **Tidak ada opsi cookie/login di v0.1 — ini keputusan desain.**
  Unduh tidak akan pernah memakai kredensial akun sebagai jalan pintas
  melewati gerbang platform.

Gunakan hanya untuk konten yang kamu miliki atau yang pemiliknya
mengizinkan. Hormati hak cipta dan syarat layanan platform asal.

## Pasang

Butuh Python ≥ 3.10. Dari folder repo ini:

```bash
pip install .
```

Itu memasang perintah `unduh` beserta yt-dlp (versi teruji: 2026.11.23).
ffmpeg hanya dibutuhkan yt-dlp bila video perlu digabung/dikonversi.

## Tiga perintah v0.1

### `unduh info <url>` — lihat dulu, tanpa mengunduh

Format keluarannya seperti ini (ilustrasi):

```
$ unduh info https://youtu.be/xxxx
Judul            : Judul Video Contoh
Kanal            : Nama Kanal
Durasi           : 42:17 (2537 detik)
Resolusi terbaik : 1080p
Subtitle manual  : (tidak ada)
Subtitle otomatis: id (+120 bahasa lain)
```

### `unduh ambil <url> [--maks 720]` — unduh paket clipping

Menghasilkan satu folder rapi bernama judul video:

```
<judul-video>/
├── video.mp4     — video mp4, tinggi maksimal sesuai --maks (bawaan 720)
├── sub.id.srt    — subtitle Bahasa Indonesia (bila ada)
├── sub.en.srt    — subtitle Bahasa Inggris (bila ada)
└── meta.json     — judul, url, kanal, durasi, tanggal ambil, format terpilih
```

Pemilihan subtitle per bahasa: manual diutamakan, otomatis jadi cadangan.
Unduh menolak menulis di luar folder keluaran (`--keluaran`, bawaan:
folder kerja saat ini).

### `unduh teks <url>` — transkrip bersih saja

Mengambil subtitle terbaik (urutan: manual id → otomatis id → manual en →
otomatis en) dan menulis `transkrip.txt`: **tanpa stempel waktu, tanpa
baris ganda berturut-turut** (ciri khas subtitle otomatis YouTube),
digabung menjadi paragraf. Bila Bahasa Indonesia tidak tersedia dan
Inggris yang dipakai, berkasnya diberi catatan di bagian atas dan
terminal juga memberitahu.

## Kesalahan ditangani dengan sopan

URL tidak valid, gerbang anti-bot platform, video privat, video tak
tersedia, dan gangguan jaringan masing-masing menghasilkan pesan Bahasa
Indonesia yang jelas dan kode keluar non-nol — bukan tumpukan traceback.

Contoh nyata dari VM yang digerbang YouTube (2 Des 2026):

```
$ unduh info https://youtu.be/BXhDWwFWKT0
Gagal: Gagal terhubung ke platform. Periksa koneksi internet lalu coba lagi.
(kode keluar 7)
```

## Hasil uji v0.1.0

- **30 tes unit, semua lulus** — tanpa jaringan: sanitasi nama berkas,
  pembersihan VTT/SRT → teks, konversi ke SRT, pemilihan subtitle,
  susunan perintah yt-dlp (termasuk memastikan tidak ada opsi cookie),
  klasifikasi kesalahan, penjagaan folder keluaran, validasi URL.
- **Demo unduh nyata:** berkas contoh publik dari SampleLib
  (`sample-5s.mp4`) terunduh utuh — terverifikasi ffprobe: H.264 + AAC,
  5,76 detik, 2.848.208 byte, ditemani `meta.json` yang benar.
- **Demo YouTube dari VM kami:** ditolak di tingkat jaringan oleh
  YouTube (gerbang anti-bot) dan ditangani dengan pesan sopan di atas —
  sesuai catatan kejujuran di bagian Latar.

## Peta jalan

- Perintah `unduh potong` — menyambung hasil unduhan langsung ke alur
  clipping (potong momen + reframe vertikal + subtitle bakar).
- Integrasi **Sambung** — menjalankan unduhan dari PC pengguna sendiri
  (jaringan rumah yang tidak digerbang) atas perintah agen.
- Pilihan model transkrip cadangan (Whisper lokal) untuk video tanpa
  subtitle sama sekali.

## Lisensi

Kode lapisan Unduh: **Apache License 2.0** (berkas `LICENSE`).
Mesin yt-dlp: **Unlicense** (berkas `NOTICES`).

---

## English summary

**Unduh** ("download") is an Indonesian-language layer on top of yt-dlp,
built for the @naya.ids clipping workflow. yt-dlp is the extraction
engine — openly declared as a dependency, not our work. Ours is the
layer: three commands (`info`, `ambil`, `teks`), clipping-friendly
defaults (≤720p mp4 + id/en subtitles + a cleaned, timestamp-free,
de-duplicated `transkrip.txt`), tidy per-video folders with `meta.json`,
and polite Indonesian error messages. By design there is **no
cookie/login option**: when a platform bot-gates guest downloads from a
network (as YouTube does from our VM, proven 2 Dec 2026), Unduh reports
the refusal honestly instead of working around it; from an ungated
network (e.g. your own PC) the same tool just works. Layer code:
Apache-2.0. yt-dlp: Unlicense.
