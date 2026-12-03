English | [Bahasa Indonesia](README.id.md)

# Unduh

**A video downloader for AI agents: fetch the video, fetch the text, ready to clip.**

Unduh is an Indonesian-language layer on top of
[yt-dlp](https://github.com/yt-dlp/yt-dlp), built for the **@naya.ids**
clipping workflow: download a source video together with its subtitles,
turn the subtitles into a clean transcript that agents and humans can
read, then hand it over to the cutting stage.

## The honest background

- **The engine is not ours.** Extraction and downloading are done by
  yt-dlp, an established open-source project under the Unlicense.
  Unduh declares it openly as a dependency (see `NOTICES`) instead of
  claiming it as its own work.
- **What is ours is the layer:** Indonesian-language commands,
  clipping-friendly defaults (video ≤720p + id/en subtitles + a clean
  transcript), tidy file naming, and a `meta.json` file accompanying
  every download.
- **This tool does not punch through anti-bot gates.** When a platform
  refuses guest downloads from a network — as YouTube does from our
  VM's IP address, proven during testing on 2 December 2026 — Unduh
  reports that refusal as-is, with a clear Indonesian message. From a
  network that is not gated (for example your own PC at home), the
  same tool works normally.
- **There is no cookie/login option, since v0.1 — this is a design
  decision,** kept in v0.2. Unduh will never use account credentials
  as a shortcut around a platform gate.

Use it only for content you own or whose owner permits it. Respect
copyright and the source platform's terms of service.

## Install

Requires Python ≥ 3.10. From this repo folder:

```bash
pip install .
```

That installs the `unduh` command together with yt-dlp (tested
version: 2026.11.23). ffmpeg is only needed by yt-dlp when a video has
to be merged or converted.

For the `potong` command (v0.2+), install the extra — it adds
faster-whisper for local transcription; the Unduh core stays light:

```bash
pip install ".[potong]"
```

`potong` also requires `ffmpeg` and `ffprobe` installed on the system.

## The three v0.1 commands

(The CLI speaks Indonesian; outputs below are shown verbatim.)

### `unduh info <url>` — look first, without downloading

Output format (illustration):

```
$ unduh info https://youtu.be/xxxx
Judul            : Judul Video Contoh
Kanal            : Nama Kanal
Durasi           : 42:17 (2537 detik)
Resolusi terbaik : 1080p
Subtitle manual  : (tidak ada)
Subtitle otomatis: id (+120 bahasa lain)
```

### `unduh ambil <url> [--maks 720]` — download a clipping package

Produces one tidy folder named after the video title:

```
<video-title>/
├── video.mp4     — mp4 video, max height per --maks (default 720)
├── sub.id.srt    — Indonesian subtitles (if available)
├── sub.en.srt    — English subtitles (if available)
└── meta.json     — title, url, channel, duration, fetch date, chosen format
```

Subtitle selection per language: manual subtitles are preferred,
automatic ones are the fallback. Unduh refuses to write outside the
output folder (`--keluaran`, default: the current working folder).

### `unduh teks <url>` — clean transcript only

Fetches the best subtitle (order: manual id → automatic id → manual en
→ automatic en) and writes `transkrip.txt`: **no timestamps, no
consecutive duplicate lines** (the hallmark of YouTube automatic
captions), merged into paragraphs. If Indonesian is unavailable and
English is used instead, the file gets a note at the top and the
terminal tells you as well.

### `unduh potong <file> --mulai T --sampai T` — vertical clip (NEW in v0.2)

Cuts a **local** video file into a ready-to-air vertical 1080×1920
clip, connecting straight into the clipping workflow:

```bash
unduh potong sumber.mp4 --mulai 00:01:01,760 --sampai 00:02:00,580 \
    --model small --keluaran klip.mp4
```

The pipeline:

1. **Segment-only transcription** — only the requested range (±30
   seconds of padding) is transcribed locally with faster-whisper
   (language `id`; default model `small`, change with `--model`). The
   model is loaded from a local folder when present
   (`$UNDUH_FOLDER_MODEL`, `~/.cache/unduh/model-<name>`, or
   `./model-<name>`) — useful when Hugging Face downloads hit a rate
   limit; download the model files manually from the official
   huggingface.co domain. Unduh does not use third-party mirrors.
2. **Subtitles shifted to zero**, split to max 2 lines, then
   **burned in**: bold white font, black outline, bottom-centre.
3. **Vertical blur-pad reframe** — the full video sits in the centre
   of the 1080×1920 frame with a blurred background taken from the
   video itself (no faces cropped away like a centre crop would).
4. **Loudnorm −14 LUFS**, H.264 + AAC, 30 fps. The segment SRT is
   saved next to the clip (`<clip-name>.srt`) for inspection.
5. A short ffprobe report (resolution/duration/size) is printed to
   the terminal.

Time formats are flexible: `HH:MM:SS`, `MM:SS`, or plain seconds;
fractions with `.` or `,`. An invalid range (`--sampai` ≤ `--mulai`)
is rejected with a clear message.

Already have your own corrected SRT, shifted to zero? Skip the
transcription with `--srt file.srt` — the same render pipeline uses
your subtitles.

Moment selection itself is **still manual** (the agent/human reads the
full transcript from `unduh teks` or a local transcription, then picks
`--mulai`/`--sampai`) — automatic moment selection does not exist in
v0.2 yet.

## Errors are handled politely

Invalid URLs, platform anti-bot gates, private videos, unavailable
videos, and network problems each produce a clear Indonesian message
and a non-zero exit code — not a traceback pile.

A real example from our YouTube-gated VM (2 Dec 2026):

```
$ unduh info https://youtu.be/BXhDWwFWKT0
Gagal: Gagal terhubung ke platform. Periksa koneksi internet lalu coba lagi.
(kode keluar 7)
```

## Test results v0.1.0

- **30 unit tests, all passing** — no network: file-name sanitising,
  VTT/SRT cleaning → text, conversion to SRT, subtitle selection,
  yt-dlp command construction (including verifying there is no cookie
  option), error classification, output-folder guarding, URL
  validation.
- **Real download demo:** a public sample file from SampleLib
  (`sample-5s.mp4`) downloaded intact — ffprobe-verified: H.264 + AAC,
  5.76 seconds, 2,848,208 bytes, accompanied by a correct `meta.json`.
- **YouTube demo from our VM:** refused at the network level by
  YouTube (anti-bot gate) and handled with the polite message above —
  as noted honestly in the background section.

## Test results v0.2.0

- **61 unit tests, all passing** — the 30 v0.1 tests plus 31 new tests
  for `potong`, all without network: time parsing (`HH:MM:SS`, `MM:SS`,
  plain seconds, comma/dot fractions), invalid-range rejection,
  segment-cue shifting & clamping to zero, max-2-line splitting,
  ffmpeg command construction (blur-pad 1080×1920 + `subtitles` +
  `loudnorm=I=-14` verified present), ffprobe summary, and CLI
  argument parsing.
- **Real improvement demo (2 Dec 2026):** the `unduh potong` command
  was run on the same test video as the v1 trial (a ±20-minute comedy
  sketch) and the same segment (00:01:01.760–00:02:00.580), comparing
  `base` (v1) vs `small` (v0.2) model transcripts:
  - Typical base mishearings **gone** in small: "spikap" → **"speak
    up"** (2×), "ngomong awur" → "ngawur", "ngasus" → "kasus",
    "Semangga" → "Semangat", "Ayuh" → "Ayo", "Kayak yang" →
    "Kayaknya", "lemmas" → "lemas".
  - Small is **not always better**: it introduced new mishearings
    ("Jadi" → "Lati", an inserted "sama kalian", one hallucinated
    line "Naikkan gaji juga deh"), and both models fail on
    overlapping speech/laughter ("Dia cuma tidur-tiduran" is garbled
    in both; "lebih baik" is still read as "lebih balik" 2×). The
    honest conclusion: small raises the quality floor noticeably,
    but manual SRT correction remains part of the workflow (in this
    demo: 14 texts corrected, 5 unverifiable lines dropped — the
    same correction pattern as v1).
  - Small transcription for a ±1-minute segment (plus 30 seconds of
    padding on both sides, ±119 seconds of audio in total): **44.2
    seconds** of processing on our CPU.
  - The resulting clip verified: **H.264 1080×1920, 30 fps, AAC,
    58.9 seconds, 17.0 MB, measured loudness −13.58 LUFS**; sample
    frames inspected — both faces intact (blur-pad), subtitles large
    and clearly readable.

## Honest limits

- Moment selection is still manual; there is no automatic
  hook-ranking yet.
- Even the `small` transcription model still needs manual correction
  on fast/crowded speech; the `medium` preset has not been tried yet.
- The successful live path of `unduh teks` on real YouTube subtitles
  has not been proven from our VM (YouTube is gated there); it awaits
  a first proof on an ungated network.
- Rendering is CPU-bound: about ±2.5 minutes for a 1-minute clip on
  our shared CPU.

## Release notes

### v0.2.0 (2 Dec 2026)
- **NEW:** the `unduh potong` command — cut a local video into a
  vertical 1080×1920 blur-pad clip + burned subtitles + −14 LUFS
  loudnorm, with local faster-whisper segment transcription (optional
  extra `unduh-video[potong]`; the core stays yt-dlp-only).
- A `--srt` option to use your own corrected SRT (transcription
  skipped); the segment SRT is always saved next to the output clip.
- Whisper models load from a local folder when available — no
  third-party mirrors.
- Still **no cookie/login option**.

### v0.1.0 (2 Dec 2026)
- First release: `info`, `ambil`, `teks` on top of yt-dlp.

## Roadmap

- ~~The `unduh potong` command~~ — **DONE in v0.2.0** (moment cutting
  + vertical reframe + burned subtitles; moment selection still
  manual).
- Automatic moment selection from the transcript (hook-ranked segment
  candidates) — not built yet; today the agent/human chooses.
- **Sambung** integration — running downloads from the user's own PC
  (an ungated home network) on the agent's command.
- A larger transcription model option (`medium`) as a quality preset
  for fast/crowded material.

## License

The Unduh layer code: **Apache License 2.0** (the `LICENSE` file).
The yt-dlp engine: **Unlicense** (the `NOTICES` file).
faster-whisper: MIT (also in `NOTICES`).
