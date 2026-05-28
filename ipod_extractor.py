#!/usr/bin/env python3
"""
iPod Classic Music Extractor
Extracts music from iPod Classic and organizes it with proper filenames.
"""

import queue
import shutil
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
import threading

try:
    from mutagen import File as MutagenFile
except ImportError:
    print(
        "mutagen is required. Install it with:\n"
        "    pip install -r requirements.txt",
        file=sys.stderr,
    )
    sys.exit(1)


AUDIO_EXTENSIONS = {'.mp3', '.m4a', '.mp4', '.aac', '.wav', '.flac', '.aif', '.aiff'}


class iPodExtractor:
    def __init__(self, root):
        self.root = root
        self.root.title("iPod Classic Music Extractor")
        self.root.geometry("600x700")
        self.root.resizable(False, False)

        self.ipod_path = None
        self.destination_path = None
        self._queue = queue.Queue()

        self.setup_ui()
        self.detect_ipod()

    def setup_ui(self):
        tk.Label(
            self.root,
            text="iPod Classic Music Extractor",
            font=("Helvetica", 18, "bold"),
            pady=20,
        ).pack()

        ipod_frame = tk.LabelFrame(self.root, text="iPod Detection", padx=10, pady=10, height=100)
        ipod_frame.pack(padx=20, pady=10, fill="x")
        ipod_frame.pack_propagate(False)

        self.ipod_label = tk.Label(ipod_frame, text="Detecting iPod...", fg="gray")
        self.ipod_label.pack(anchor="w")

        btn_frame = tk.Frame(ipod_frame)
        btn_frame.pack(fill="x", pady=5)
        tk.Button(btn_frame, text="Detect iPod", command=self.detect_ipod).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Select iPod Manually", command=self.select_ipod_manually).pack(side="left", padx=5)

        dest_frame = tk.LabelFrame(self.root, text="Destination Folder", padx=10, pady=10, height=90)
        dest_frame.pack(padx=20, pady=10, fill="x")
        dest_frame.pack_propagate(False)

        self.dest_label = tk.Label(dest_frame, text="No folder selected", fg="gray")
        self.dest_label.pack(anchor="w")
        tk.Button(dest_frame, text="Choose Destination Folder", command=self.choose_destination).pack(pady=5)

        options_frame = tk.LabelFrame(self.root, text="Options", padx=10, pady=10, height=80)
        options_frame.pack(padx=20, pady=10, fill="x")
        options_frame.pack_propagate(False)

        self.organize_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            options_frame,
            text="Organize into Artist/Album folders",
            variable=self.organize_var,
        ).pack(anchor="w")

        self.skip_duplicates_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            options_frame,
            text="Skip files that already exist",
            variable=self.skip_duplicates_var,
        ).pack(anchor="w")

        self.extract_btn = tk.Button(
            self.root,
            text="Extract Music",
            command=self.start_extraction,
            bg="#4CAF50",
            fg="white",
            font=("Helvetica", 12, "bold"),
            pady=10,
            state="disabled",
        )
        self.extract_btn.pack(padx=20, pady=10, fill="x")

        progress_frame = tk.LabelFrame(self.root, text="Progress", padx=10, pady=10, height=150)
        progress_frame.pack(padx=20, pady=10, fill="x")
        progress_frame.pack_propagate(False)

        self.status_label = tk.Label(progress_frame, text="Ready", fg="green")
        self.status_label.pack(anchor="w", pady=5)

        self.progress = ttk.Progressbar(progress_frame, mode='determinate')
        self.progress.pack(fill="x", pady=5)

        self.progress_text = tk.Label(progress_frame, text="0 / 0 files copied")
        self.progress_text.pack(anchor="w")

    def detect_ipod(self):
        """Auto-detect a mounted iPod via /Volumes (macOS only)."""
        self.ipod_label.config(text="Detecting iPod...", fg="gray")
        self.root.update()

        volumes_path = Path("/Volumes")
        if not volumes_path.exists():
            self.ipod_label.config(text="Could not access /Volumes", fg="red")
            return

        for volume in volumes_path.iterdir():
            if volume.is_dir() and (volume / "iPod_Control" / "Music").exists():
                self.ipod_path = volume
                self.ipod_label.config(text=f"✓ iPod found: {volume.name}", fg="green")
                self.check_ready()
                return

        self.ipod_label.config(text="No iPod detected. Try manual selection.", fg="orange")

    def select_ipod_manually(self):
        """Let the user manually select the iPod mount point."""
        path = filedialog.askdirectory(title="Select your iPod volume")
        if not path:
            return
        if (Path(path) / "iPod_Control" / "Music").exists():
            self.ipod_path = Path(path)
            self.ipod_label.config(text=f"✓ iPod selected: {Path(path).name}", fg="green")
            self.check_ready()
        else:
            messagebox.showerror(
                "Invalid iPod",
                "The selected folder doesn't contain iPod_Control/Music.\n"
                "Please select the root iPod volume.",
            )

    def choose_destination(self):
        """Choose destination folder for extracted music."""
        path = filedialog.askdirectory(title="Choose destination folder for your music")
        if path:
            self.destination_path = Path(path)
            self.dest_label.config(text=f"✓ {path}", fg="green")
            self.check_ready()

    def check_ready(self):
        """Enable the extract button once both paths are set."""
        if self.ipod_path and self.destination_path:
            self.extract_btn.config(state="normal")

    @staticmethod
    def sanitize_filename(name):
        """Strip characters that are invalid in file/folder names."""
        for char in '<>:"/\\|?*':
            name = name.replace(char, '')
        return name.strip() or "Unknown"

    @staticmethod
    def get_metadata(filepath):
        """Return (artist, album, title, track) strings from an audio file's tags."""
        try:
            audio = MutagenFile(filepath, easy=True)
            if audio is None:
                return None, None, None, None

            def tag(key):
                values = audio.get(key)
                return values[0] if values else None

            track = None
            raw_track = tag('tracknumber')
            if raw_track:
                track = raw_track.split('/')[0].zfill(2)

            return tag('artist'), tag('album'), tag('title'), track
        except Exception as exc:
            print(f"Warning: could not read tags from {filepath}: {exc}", file=sys.stderr)
            return None, None, None, None

    def _extract_worker(self, organize, skip_duplicates):
        """Scan the iPod and copy files; post progress messages to _queue."""
        music_path = self.ipod_path / "iPod_Control" / "Music"

        music_files = [
            f
            for folder in music_path.iterdir()
            if folder.is_dir() and folder.name.startswith('F')
            for f in folder.iterdir()
            if f.suffix.lower() in AUDIO_EXTENSIONS
        ]

        total = len(music_files)
        if total == 0:
            self._queue.put(('no_files',))
            return

        self._queue.put(('found', total))

        copied = 0
        for i, file in enumerate(music_files, 1):
            artist, album, title, track = self.get_metadata(file)

            artist = self.sanitize_filename(artist or "Unknown Artist")
            album = self.sanitize_filename(album or "Unknown Album")
            title = self.sanitize_filename(title or file.stem)

            dest_folder = (
                self.destination_path / artist / album if organize else self.destination_path
            )
            dest_folder.mkdir(parents=True, exist_ok=True)

            filename = f"{track} - {title}{file.suffix}" if track else f"{title}{file.suffix}"
            dest_file = dest_folder / filename

            if dest_file.exists() and skip_duplicates:
                copied += 1
                self._queue.put(('progress', i, total, copied, True))
                continue

            try:
                shutil.copy2(file, dest_file)
                copied += 1
            except Exception as exc:
                print(f"Error copying {file}: {exc}", file=sys.stderr)

            self._queue.put(('progress', i, total, copied, False))

        self._queue.put(('done', copied, str(self.destination_path)))

    def _poll_queue(self):
        """Drain the worker queue and apply UI updates on the main thread."""
        try:
            while True:
                msg = self._queue.get_nowait()
                kind = msg[0]

                if kind == 'no_files':
                    self.status_label.config(text="No music files found!", fg="red")
                    messagebox.showwarning("No Files", "No music files found on the iPod.")
                    self.extract_btn.config(state="normal")
                    return

                elif kind == 'found':
                    self.progress['maximum'] = msg[1]
                    self.status_label.config(text=f"Found {msg[1]} files. Extracting...", fg="blue")

                elif kind == 'progress':
                    _, i, total, copied, skipped = msg
                    self.progress['value'] = i
                    suffix = " (skipped existing)" if skipped else ""
                    self.progress_text.config(text=f"{copied} / {total} files processed{suffix}")

                elif kind == 'done':
                    _, copied, dest = msg
                    self.status_label.config(text="✓ Extraction complete!", fg="green")
                    self.extract_btn.config(state="normal")
                    messagebox.showinfo(
                        "Complete",
                        f"Successfully extracted {copied} music files!\n\nLocation: {dest}",
                    )
                    return

        except queue.Empty:
            pass

        self.root.after(100, self._poll_queue)

    def start_extraction(self):
        """Capture options, disable the button, and launch the worker thread."""
        self.extract_btn.config(state="disabled")
        self.status_label.config(text="Extracting...", fg="blue")

        organize = self.organize_var.get()
        skip_duplicates = self.skip_duplicates_var.get()

        thread = threading.Thread(
            target=self._extract_worker,
            args=(organize, skip_duplicates),
            daemon=True,
        )
        thread.start()
        self.root.after(100, self._poll_queue)


def main():
    root = tk.Tk()
    iPodExtractor(root)
    root.mainloop()


if __name__ == "__main__":
    main()
