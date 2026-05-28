# iPod Classic Music Extractor

A small macOS GUI app that copies music off an iPod Classic and renames the files using their embedded tags — turning the scrambled `F00/ABCD.mp3` names back into `Artist/Album/01 - Track Title.mp3`.

## Requirements

- macOS (auto-detection uses `/Volumes`; manual selection works anywhere Python/Tk runs)
- Python 3.8+
- [mutagen](https://mutagen.readthedocs.io/) for reading audio tags

## Installation

```bash
git clone https://github.com/yourusername/ipod-music-extractor.git
cd ipod-music-extractor
pip install -r requirements.txt
```

> Tip: use a virtual environment to keep dependencies isolated:
> ```bash
> python3 -m venv .venv && source .venv/bin/activate
> pip install -r requirements.txt
> ```

## Usage

1. Plug in your iPod Classic and wait for it to mount.
2. Run the app:
   ```bash
   python ipod_extractor.py
   ```
3. The app will attempt to auto-detect your iPod. If it isn't found, click **Select iPod Manually** and choose the iPod's root volume.
4. Click **Choose Destination Folder** and pick where you want your music saved.
5. Choose your options:
   - **Organize into Artist/Album folders** — creates a `Artist/Album/` hierarchy at the destination (recommended).
   - **Skip files that already exist** — avoids re-copying files from a previous run.
6. Click **Extract Music** and wait for the progress bar to finish.

## Output structure

With *Organize into Artist/Album folders* enabled:

```
Destination/
  The Beatles/
    Abbey Road/
      01 - Come Together.mp3
      02 - Something.mp3
  Unknown Artist/
    Unknown Album/
      untitled.m4a
```

## Supported formats

`.mp3`, `.m4a`, `.mp4`, `.aac`, `.wav`, `.flac`, `.aif`, `.aiff`

## Notes

- **Read-only** — the app never modifies or deletes anything on the iPod.
- Files with missing or unreadable tags fall back to `Unknown Artist` / `Unknown Album` and the original scrambled filename as the track title.
- Auto-detection scans `/Volumes` for a directory containing `iPod_Control/Music`, which is the standard layout for iPod Classic, iPod nano, and iPod mini.

## License

MIT — see [LICENSE](LICENSE).
