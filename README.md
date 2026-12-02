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
- **Tidak ada opsi cookie/login sejak v0.1 — ini keputusan desain,**
  dipertahankan di v0.2. Unduh tidak akan pernah memakai kredensial
  akun sebagai jalan pintas melewati gerbang platform.

Gunakan hanya untuk konten yang kamu miliki atau yang pemiliknya
mengizinkan. Hormati hak cipta dan syarat layanan platform asal.

## Pasang

Butuh Python ≥ 3.10. Dari folder repo ini:

```bash
pip install .
```

Itu memasang perintah `unduh` beserta yt-dlp (versi teruji: 2026.11.23).
ffmpeg hanya dibutuhkan yt-dlp bila video perlu digabung/dikonversi.

Untuk perintah `potong` (v0.2+), pasang extra-nya — ini menambah
faster-whisper untuk transkrip lokal; inti Unduh tetap ringan:

```bash
pip install ".[potong]"
```

`potong` juga butuh `ffmpeg` dan `ffprobe` terpasang di sistem.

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

### `unduh potong <berkas> --mulai T --sampai T` — klip vertikal (BARU di v0.2)

Memotong berkas video **lokal** menjadi klip vertikal 1080×1920 siap
tayang, menyambung langsung ke alur clipping:

```bash
unduh potong sumber.mp4 --mulai 00:01:01,760 --sampai 00:02:00,580 \
    --model small --keluaran klip.mp4
```

Alurnya:

1. **Transkrip segmen saja** — hanya rentang yang diminta (±30 detik
   bantalan) ditranskrip lokal dengan faster-whisper (bahasa `id`;
   model bawaan `small`, ganti dengan `--model`). Model dimuat dari
   folder lokal bila ada (`$UNDUH_FOLDER_MODEL`,
   `~/.cache/unduh/model-<nama>`, atau `./model-<nama>`) — berguna
   bila unduhan Hugging Face kena rate-limit; unduh berkas modelnya
   manual dari domain resmi huggingface.co. Unduh tidak memakai
   cermin pihak ketiga.
2. **Subtitle digeser ke nol**, dipecah maks 2 baris, lalu **dibakar**
   ke video: font tebal putih, outline hitam, bawah-tengah.
3. **Reframe vertikal blur-pad** — video utuh di tengah bingkai
   1080×1920, latar blur dari video itu sendiri (tidak ada wajah
   terpotong seperti pada crop tengah).
4. **Loudnorm −14 LUFS**, H.264 + AAC, 30 fps. SRT segmen ikut
   tersimpan di sebelah klip (`<nama-klip>.srt`) untuk diperiksa.
5. Laporan ffprobe singkat (resolusi/durasi/ukuran) tercetak di
   terminal.

Format waktu fleksibel: `HH:MM:SS`, `MM:SS`, atau detik polos;
pecahan dengan `.` atau `,`. Rentang tidak valid (`--sampai` ≤
`--mulai`) ditolak dengan pesan yang jelas.

Punya SRT sendiri yang sudah dikoreksi dan sudah tergeser ke nol?
Lewati transkrip dengan `--srt berkas.srt` — alur render yang sama
memakai subtitle-mu.

Pemilihan momennya sendiri **masih manual** (agen/manusia membaca
transkrip penuh dari `unduh teks` atau transkrip lokal, lalu
menentukan `--mulai`/`--sampai`) — otomatisasi pemilihan momen
belum ada di v0.2.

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

## Hasil uji v0.2.0

- **61 tes unit, semua lulus** — 30 tes v0.1 plus 31 tes baru untuk
  `potong`, semua tanpa jaringan: penguraian waktu (`HH:MM:SS`,
  `MM:SS`, detik polos, pecahan koma/titik), penolakan rentang tidak
  valid, penggeseran & penjepitan kue segmen ke nol, pemecahan baris
  maks 2, susunan perintah ffmpeg (blur-pad 1080×1920 + `subtitles`
  + `loudnorm=I=-14` terverifikasi hadir), ringkasan ffprobe, dan
  penguraian argumen CLI.
- **Demo perbaikan nyata (2 Des 2026):** perintah `unduh potong`
  dijalankan pada video uji yang sama dengan uji v1 (sketsa komedi
  ±20 menit) dan segmen yang sama (00:01:01,760–00:02:00,580),
  membandingkan transkrip model `base` (v1) vs `small` (v0.2):
  - Salah dengar khas base yang **hilang** di small: "spikap" →
    **"speak up"** (2×), "ngomong awur" → "ngawur", "ngasus" →
    "kasus", "Semangga" → "Semangat", "Ayuh" → "Ayo",
    "Kayak yang" → "Kayaknya", "lemmas" → "lemas".
  - Small **tidak selalu lebih baik**: ia memperkenalkan salah
    dengar baru ("Jadi" → "Lati", sisipan "sama kalian", satu baris
    halusinasi "Naikkan gaji juga deh"), dan keduanya sama-sama
    gagal pada ucapan tumpang-tindih/tertawa ("Dia cuma
    tidur-tiduran" tetap kacau di keduanya; "lebih baik" tetap
    terbaca "lebih balik" 2×). Kesimpulan jujur: small menaikkan
    lantai kualitas secara nyata, tapi koreksi manual atas SRT
    tetap bagian dari alur (di demo ini: 14 teks dibetulkan, 5
    baris tak terverifikasi dibuang — persis pola koreksi v1).
  - Transkrip small untuk segmen ±1 menit (plus bantalan 30 detik
    di kedua sisi, total audio ±119 detik): **44,2 detik** proses
    di CPU mesin kami.
  - Klip hasil terverifikasi: **H.264 1080×1920, 30 fps, AAC,
    58,9 detik, 17,0 MB, loudness terukur −13,58 LUFS**; frame
    contoh diperiksa — kedua wajah utuh (blur-pad), subtitle
    terbaca besar dan jelas.

## Catatan rilis

### v0.2.0 (2 Des 2026)
- **BARU:** perintah `unduh potong` — potong video lokal jadi klip
  vertikal 1080×1920 blur-pad + subtitle bakar + loudnorm −14 LUFS,
  dengan transkrip segmen lokal faster-whisper (extra opsional
  `unduh-video[potong]`; inti tetap hanya yt-dlp).
- Opsi `--srt` untuk memakai SRT terkoreksi sendiri (transkrip
  dilewati); SRT segmen selalu tersimpan di sebelah klip hasil.
- Model Whisper dimuat dari folder lokal bila tersedia — tanpa
  cermin pihak ketiga.
- Tetap **tanpa opsi cookie/login**.

### v0.1.0 (2 Des 2026)
- Rilis pertama: `info`, `ambil`, `teks` di atas yt-dlp.

## Peta jalan

- ~~Perintah `unduh potong`~~ — **SELESAI di v0.2.0** (potong momen +
  reframe vertikal + subtitle bakar; pemilihan momen masih manual).
- Pemilihan momen otomatis dari transkrip (calon segmen berperingkat
  hook) — belum ada; saat ini agen/manusia yang memilih.
- Integrasi **Sambung** — menjalankan unduhan dari PC pengguna sendiri
  (jaringan rumah yang tidak digerbang) atas perintah agen.
- Pilihan model transkrip yang lebih besar (`medium`) sebagai
  preset kualitas untuk materi bicara cepat/ramai.

## Lisensi

Kode lapisan Unduh: **Apache License 2.0** (berkas `LICENSE`).
Mesin yt-dlp: **Unlicense** (berkas `NOTICES`).

---

## English summary

**Unduh** ("download") is an Indonesian-language layer on top of yt-dlp,
built for the @naya.ids clipping workflow. yt-dlp is the extraction
engine — openly declared as a dependency, not our work. Ours is the
layer: four commands (`info`, `ambil`, `teks`, and since v0.2 `potong`),
clipping-friendly defaults (≤720p mp4 + id/en subtitles + a cleaned,
timestamp-free, de-duplicated `transkrip.txt`), tidy per-video folders
with `meta.json`, and polite Indonesian error messages. `potong` cuts a
**local** video file into a vertical 1080×1920 blur-padded clip with
burned-in subtitles and −14 LUFS loudnorm, transcribing just the
requested segment locally with faster-whisper (optional extra
`unduh-video[potong]`; the core stays yt-dlp-only). Moment selection is
still manual. By design there is **no cookie/login option**: when a
platform bot-gates guest downloads from a network (as YouTube does from
our VM, proven 2 Dec 2026), Unduh reports the refusal honestly instead
of working around it; from an ungated network (e.g. your own PC) the
same tool just works. Layer code: Apache-2.0. yt-dlp: Unlicense.
faster-whisper: MIT.
