# Code Wishes — Lyrics Typewriter Player

This project features a Python script (`song_player.py`) that brings your favorite songs to life in your terminal. It downloads any song from YouTube, fetches synchronized lyrics, and plays it with a beautiful typewriter-style karaoke effect.

## Features
- **Instant Search & Play**: Just type a song name (e.g., "Shape of You").
- **Auto-Download**: Fetches high-quality audio using `yt-dlp`.
- **Synced Lyrics**: Automatically searches for `.lrc` files using `syncedlyrics`.
- **Karaoke Display**: Lyrics appear in real-time with a smooth typewriter character-by-character effect.
- **Interactive Controls**: Pause, Resume, and even fine-tune the lyric timing while listening.

## Prerequisites
- Python 3.11+
- [FFmpeg](https://ffmpeg.org/download.html) (Installed automatically via `imageio-ffmpeg` for Python usage)

## Installation

1.  **Clone or Open the Folder**
    Open your terminal in this directory.

2.  **Create a Virtual Environment (Recommended)**
    ```bash
    python3 -m venv .venv
    source .venv/bin/activate  # On Windows: .venv\Scripts\activate
    ```

3.  **Install Dependencies**
    ```bash
    pip install yt-dlp pygame syncedlyrics imageio-ffmpeg
    ```

## Usage

Run the player script:
```bash
python3 song_player.py
```

Then, simply enter the song name when prompted:
```text
Enter song name: Blinding Lights The Weeknd
```

The script will:
1.  Search YouTube.
2.  Download the audio (`.mp3`).
3.  Fetch the lyrics.
4.  Start playing!

## Controls

While the song is playing, you can use these keys in the terminal:

| Key | Action |
| :--- | :--- |
| **`p`** | Pause playback |
| **`r`** | Resume playback |
| **`[`** | **Delay lyrics** (shift earlier/wait longer? Moves lyrics 0.5s earlier) |
| **`]`** | **Advance lyrics** (shift later/appear sooner? Moves lyrics 0.5s later) |
| **`o`** | Show current offset |
| **`s`** / **`q`** | Stop and exit |

*Note: If lyrics are appearing too early or too late, use `[` and `]` to adjust them until they match perfectly.*

## Files
- `song_player.py`: The main interactive player script.
