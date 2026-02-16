# 🎵 YouTube Audio Mashup

**Roll Number:** 102303526  
**Subject:** Probability and Statistics (PAS) — 6th Semester  
**Assignment:** Mashup

---

## 📌 Overview

This project implements a **YouTube Audio Mashup** system that automates the process of downloading songs from YouTube, extracting audio, trimming clips, and merging them into a single mashup MP3 file. The project consists of two deliverables:

| Program | Type | File | Description |
|---------|------|------|-------------|
| **Program 1** | CLI (Command Line) | `102303526.py` | Python script to run the mashup pipeline via terminal |
| **Program 2** | Web Application | `mashup_webapp.py` | Streamlit-based web service with email delivery |

---

## 🔬 Methodology

The mashup pipeline follows a **4-stage audio processing workflow**:

```
┌─────────────────────────────────────────────────────────────────┐
│                    MASHUP PIPELINE                              │
│                                                                 │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐   │
│  │  SEARCH  │───▶│ DOWNLOAD │───▶│   TRIM   │───▶│  MERGE   │   │
│  │ YouTube  │    │  Audio   │    │ First Ys │    │ All Clips│   │
│  └──────────┘    └──────────┘    └──────────┘    └──────────┘   │
│                                                                 │
│  Input: Singer   N audio files   N trimmed       1 output MP3   │
│         Name     (.mp3)          segments                       │
└─────────────────────────────────────────────────────────────────┘
```

### Stage 1: YouTube Search & Discovery
- Uses `yt-dlp` to search YouTube with the query `"<SingerName> songs"`
- Fetches the top **N** video results (where N > 10)
- Extracts video URLs for processing

### Stage 2: Audio Download & Conversion
- Downloads each video in **best audio quality** format
- Uses FFmpeg post-processor to convert to **MP3 (192 kbps)**
- Files are stored in a temporary directory for processing

### Stage 3: Audio Trimming
- Extracts the **first Y seconds** from each audio file (where Y > 20)
- Uses FFmpeg with `libmp3lame` codec for high-quality trimming
- If an audio file is shorter than Y seconds, the entire file is used

### Stage 4: Audio Merging
- Concatenates all trimmed audio segments sequentially
- Uses FFmpeg **concat demuxer** for lossless concatenation
- Outputs a single merged `.mp3` file

---

## 🛠️ Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| YouTube Download | `yt-dlp` | Search & download YouTube videos |
| Audio Processing | `FFmpeg` (via `imageio_ffmpeg`) | Convert, trim, and merge audio |
| Web Framework | `Streamlit` | Interactive web UI for Program 2 |
| Email Delivery | `smtplib` (Python stdlib) | Send result via Gmail SMTP |
| File Compression | `zipfile` (Python stdlib) | ZIP the output for email attachment |

---

## 📋 Input Parameters

| Parameter | CLI Argument | Constraint | Example |
|-----------|-------------|------------|---------|
| Singer Name | `<SingerName>` | Non-empty string | `"Sharry Maan"` |
| Number of Videos | `<NumberOfVideos>` | Integer > 10 | `20` |
| Audio Duration | `<AudioDuration>` | Integer > 20 (seconds) | `25` |
| Output File | `<OutputFileName>` | Valid filename (.mp3) | `102303526-output.mp3` |

---

## 🚀 Installation

### Prerequisites
- Python 3.8+

### Install Dependencies

```bash
pip install yt-dlp moviepy imageio_ffmpeg streamlit
```

> **Note:** `imageio_ffmpeg` bundles the FFmpeg binary — no system-level FFmpeg installation is required.

---

## ▶️ Usage

### Program 1 — Command Line Interface

```bash
python 102303526.py <SingerName> <NumberOfVideos> <AudioDuration> <OutputFileName>
```

**Example:**
```bash
python 102303526.py "Sharry Maan" 20 25 102303526-output.mp3
```

**Error Handling Examples:**
```bash
# No arguments → shows usage message
python 102303526.py

# Too few videos → error
python 102303526.py "Sharry Maan" 5 25 output.mp3
# Output: Error: NumberOfVideos must be greater than 10, got 5

# Duration too short → error
python 102303526.py "Sharry Maan" 20 10 output.mp3
# Output: Error: AudioDuration must be greater than 20, got 10
```

### Program 2 — Web Application

```bash
streamlit run mashup_webapp.py
```

Then open **http://localhost:8501** in your browser.

**Web App Features:**
- Input form with validation for all fields
- Email validation with regex
- Real-time progress bar during processing
- Result delivered as ZIP attachment via email

---

## 📊 Result Table — CLI Argument Validation

| Test Case | Input | Expected Output | Status |
|-----------|-------|-----------------|--------|
| No arguments | `python 102303526.py` | Usage message with correct format | ✅ Pass |
| N ≤ 10 | `"Sharry Maan" 5 25 out.mp3` | Error: must be greater than 10 | ✅ Pass |
| Y ≤ 20 | `"Sharry Maan" 15 10 out.mp3` | Error: must be greater than 20 | ✅ Pass |
| Non-integer N | `"Sharry Maan" abc 25 out.mp3` | Error: must be an integer | ✅ Pass |
| Non-integer Y | `"Sharry Maan" 15 xyz out.mp3` | Error: must be an integer | ✅ Pass |
| Valid input | `"Sharry Maan" 20 25 out.mp3` | Mashup completed successfully | ✅ Pass |

---

## 📈 Result Graph — Pipeline Flow

The following diagram illustrates the complete data flow and processing pipeline:

```mermaid
flowchart TD
    A["🎤 User Input<br/>Singer Name, N, Y, Output"] --> B["🔍 YouTube Search<br/>yt-dlp ytsearch"]
    B --> C{"Found N videos?"}
    C -->|No| D["❌ Error: No videos found"]
    C -->|Yes| E["⬇️ Download Audio<br/>Best quality → MP3 192kbps"]
    E --> F["✂️ Trim Audio<br/>First Y seconds each"]
    F --> G["🔗 Merge Audio<br/>FFmpeg concat demuxer"]
    G --> H["📁 Output MP3 File"]
    
    H --> I{"Web App?"}
    I -->|CLI| J["✅ Done<br/>File saved locally"]
    I -->|Web| K["📦 Create ZIP"]
    K --> L["📧 Send Email<br/>Gmail SMTP"]
    L --> M["✅ Done<br/>Email delivered"]
    
    style A fill:#4CAF50,color:#fff
    style H fill:#2196F3,color:#fff
    style J fill:#FF9800,color:#fff
    style M fill:#FF9800,color:#fff
    style D fill:#f44336,color:#fff
```

---

## 📊 Output Analysis

### Expected Output Characteristics

| Metric | Formula | Example (N=20, Y=25s) |
|--------|---------|----------------------|
| Number of clips | N (max) | 20 clips |
| Duration per clip | Y seconds | 25 seconds |
| Total duration | N × Y seconds | 500 seconds (~8.3 min) |
| Audio quality | 192 kbps MP3 | ~11.7 MB |
| Output format | `.mp3` | `102303526-output.mp3` |

### Web App Email Output

| Component | Format | Details |
|-----------|--------|---------|
| Attachment | `.zip` | Compressed MP3 file |
| Email subject | Text | `"Mashup Result - <SingerName>"` |
| SMTP server | Gmail | `smtp.gmail.com:587` (TLS) |

---

## 📁 Project Structure

```
Assignment-Mashup/
├── 102303526.py          # Program 1: CLI mashup script
├── mashup_webapp.py      # Program 2: Streamlit web app
├── README.md             # This file
└── Assignment - Mashup.pdf  # Assignment specification
```

---

## ⚙️ Exception Handling

The programs handle the following exceptions:

| Exception | Handling |
|-----------|----------|
| Incorrect number of CLI arguments | Shows usage message and exits |
| Invalid numeric inputs | Displays error with received value |
| Out-of-range values (N ≤ 10, Y ≤ 20) | Shows constraint violation message |
| YouTube search failure | Displays error and exits gracefully |
| Download failure (per video) | Warns and continues with remaining videos |
| Audio processing failure | Warns and skips the problematic file |
| Email delivery failure | Displays SMTP error message |
| Keyboard interrupt | Graceful cancellation with cleanup |
| Temporary file cleanup | Always runs in `finally` block |

---

## 📝 Notes

- The program uses `imageio_ffmpeg` which bundles FFmpeg, so **no separate FFmpeg installation** is needed.
- For the web app email feature, a **Gmail App Password** is required (enable 2FA first, then generate at [Google App Passwords](https://myaccount.google.com/apppasswords)).
- Temporary files are automatically cleaned up after processing completes.
- If a video download fails, the program continues with the remaining videos rather than stopping entirely.
