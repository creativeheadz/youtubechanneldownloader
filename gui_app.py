#!/usr/bin/env python3
"""
YouTube Channel Downloader - GUI.

Laid out so that what you always need is always on screen: the output folder
in the header, the video-or-audio switch and the action buttons in the bar at
the bottom. The four ways to start a job - channel, single video, livestream,
settings - sit in tabs, so only one set of controls competes for attention at
a time, and the middle of the window belongs to the video table, the preview
and the log.
"""

import os
import subprocess
import sys
import threading
import urllib.request
from io import BytesIO
from pathlib import Path

from tkinter import ttk, filedialog, messagebox

import customtkinter as ctk
from PIL import Image

from downloader_core import (YouTubeChannelDownloader, DownloadConfig,
                             AUDIO_FORMATS, LOSSLESS_AUDIO_FORMATS,
                             FFMPEG_HINT, audio_only_opts, ffmpeg_available)
from livestream_splitter import LivestreamSplitter, SplitterConfig


# Red is spent only on the things that start or drive a job - the selected
# tab, the chosen format, Harvest, Download, the progress bar - so the eye
# always knows where the action is. Everything else stays neutral.
# CustomTkinter takes (light, dark) pairs and picks per appearance mode.
ACCENT = "#e0322c"
ACCENT_HOVER = "#b5231e"
MUTED = ("#6b7280", "#8d939c")
WINDOW = ("#eceef1", "#17181b")
CARD = ("#ffffff", "#26282d")
NEUTRAL = ("#dfe2e6", "#383b42")
NEUTRAL_HOVER = ("#cfd3d9", "#43464e")
ON_NEUTRAL = ("#1f2328", "#e5e7eb")

# ttk's Treeview is the one widget CustomTkinter has no answer for, so it gets
# painted by hand to match whichever appearance mode is active.
TREE_THEME = {
    "dark": dict(bg="#1c1e22", fg="#e5e7eb", head_bg="#2b2e34", head_fg="#c2c6cc",
                 sel="#3d4147", off="#767b83"),
    "light": dict(bg="#ffffff", fg="#1f2328", head_bg="#e9ebee", head_fg="#41464c",
                  sel="#d6dae0", off="#9aa0a6"),
}

TIP = "Click the box to include a video · click the row to preview · Space toggles"


class YouTubeDownloaderGUI:
    """Main GUI application."""

    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Downloader")
        self.root.geometry("1240x800")
        self.root.minsize(1040, 660)

        self.downloader = None
        self.livestream_splitter = None
        self.live_track_count = 0
        self.current_videos = []
        self.visible_videos = []          # what the table is showing right now
        self.row_video = {}               # table row id -> video dict
        self.channel_name = None
        self.current_thumbnail_image = None
        self.last_video_id = None
        self._resize_timer = None
        self._progress_total = 0
        self._progress_done = 0

        self._build_ui()
        self._set_defaults()
        self._load_keys()
        self._report_ffmpeg()

    # ------------------------------------------------------------------ UI

    def _build_ui(self):
        self.font_h1 = ctk.CTkFont(size=20, weight="bold")
        self.font_label = ctk.CTkFont(size=13)
        self.font_small = ctk.CTkFont(size=11)
        self.font_button = ctk.CTkFont(size=13, weight="bold")

        self.root.configure(fg_color=WINDOW)
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(2, weight=1)

        self._build_header()
        self._build_tabs()
        self._build_body()
        self._build_action_bar()
        self._build_status_bar()

    def _build_header(self):
        header = ctk.CTkFrame(self.root, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 2))
        header.columnconfigure(1, weight=1)

        ctk.CTkLabel(header, text="YouTube Downloader",
                     font=self.font_h1).grid(row=0, column=0, sticky="w")

        self.appearance_var = ctk.StringVar(value="Dark")
        ctk.CTkSegmentedButton(header, values=["Dark", "Light"], width=150,
                               variable=self.appearance_var,
                               command=self._set_appearance).grid(row=0, column=2, sticky="e")

        ctk.CTkLabel(header, text="Save to", font=self.font_label,
                     text_color=MUTED).grid(row=1, column=0, sticky="w", pady=(12, 0))

        self.output_entry = ctk.CTkEntry(header, height=34,
                                         placeholder_text="Folder for downloads")
        self.output_entry.grid(row=1, column=1, sticky="ew", padx=10, pady=(12, 0))

        folder_buttons = ctk.CTkFrame(header, fg_color="transparent")
        folder_buttons.grid(row=1, column=2, sticky="e", pady=(12, 0))
        ctk.CTkButton(folder_buttons, text="Browse", width=90, height=34,
                      fg_color=NEUTRAL, hover_color=NEUTRAL_HOVER, text_color=ON_NEUTRAL,
                      command=self._browse).pack(side="left")
        ctk.CTkButton(folder_buttons, text="Open", width=70, height=34,
                      fg_color="transparent", border_width=1, text_color=MUTED,
                      command=self._open_output_folder).pack(side="left", padx=(8, 0))

    def _build_tabs(self):
        self.tabs = ctk.CTkTabview(self.root, height=118, corner_radius=10,
                                   fg_color=CARD, anchor="w",
                                   segmented_button_selected_color=ACCENT,
                                   segmented_button_selected_hover_color=ACCENT_HOVER)
        self.tabs.grid(row=1, column=0, sticky="ew", padx=16, pady=(6, 8))

        self._build_channel_tab(self.tabs.add("Channel / Playlist"))
        self._build_single_tab(self.tabs.add("Single video"))
        self._build_live_tab(self.tabs.add("Livestream"))
        self._build_settings_tab(self.tabs.add("Settings"))

    def _build_channel_tab(self, tab):
        tab.columnconfigure(1, weight=1)

        ctk.CTkLabel(tab, text="Channel URL", font=self.font_label,
                     text_color=MUTED).grid(row=0, column=0, sticky="w")
        self.url_entry = ctk.CTkEntry(tab, height=34,
                                      placeholder_text="youtube.com/@handle, /channel/... or a playlist link")
        self.url_entry.grid(row=0, column=1, sticky="ew", padx=10)
        self.url_entry.bind("<Return>", lambda _e: self._harvest())

        self.harvest_btn = ctk.CTkButton(tab, text="Harvest", width=130, height=34,
                                         font=self.font_button, fg_color=ACCENT,
                                         hover_color=ACCENT_HOVER, command=self._harvest)
        self.harvest_btn.grid(row=0, column=2)

        ctk.CTkLabel(tab, text="Lists every video below. Tick the ones you want, "
                              "then press Download selected.",
                     font=self.font_small, text_color=MUTED).grid(
            row=1, column=1, sticky="w", padx=10, pady=(8, 0))

    def _build_single_tab(self, tab):
        tab.columnconfigure(1, weight=1)

        ctk.CTkLabel(tab, text="Video URL", font=self.font_label,
                     text_color=MUTED).grid(row=0, column=0, sticky="w")
        self.single_video_entry = ctk.CTkEntry(tab, height=34,
                                               placeholder_text="youtube.com/watch?v=... or youtu.be/...")
        self.single_video_entry.grid(row=0, column=1, sticky="ew", padx=10)
        self.single_video_entry.bind("<Return>", lambda _e: self._download_single_video())

        ctk.CTkButton(tab, text="Download", width=130, height=34, fg_color=ACCENT,
                      hover_color=ACCENT_HOVER, font=self.font_button,
                      command=self._download_single_video).grid(row=0, column=2)

        ctk.CTkLabel(tab, text="Starts straight away, in whichever format is "
                              "chosen at the bottom of the window.",
                     font=self.font_small, text_color=MUTED).grid(
            row=1, column=1, sticky="w", padx=10, pady=(8, 0))

    def _build_live_tab(self, tab):
        tab.columnconfigure(1, weight=1)

        ctk.CTkLabel(tab, text="Livestream URL", font=self.font_label,
                     text_color=MUTED).grid(row=0, column=0, sticky="w")
        self.live_url_entry = ctk.CTkEntry(tab, height=34,
                                           placeholder_text="A stream that is live right now")
        self.live_url_entry.grid(row=0, column=1, sticky="ew", padx=10)

        live_buttons = ctk.CTkFrame(tab, fg_color="transparent")
        live_buttons.grid(row=0, column=2, sticky="e")
        self.live_start_btn = ctk.CTkButton(live_buttons, text="Start", width=90, height=34,
                                            font=self.font_button, fg_color=ACCENT,
                                            hover_color=ACCENT_HOVER,
                                            command=self._start_livestream)
        self.live_start_btn.pack(side="left")
        self.live_stop_btn = ctk.CTkButton(live_buttons, text="Stop", width=80, height=34,
                                           fg_color="transparent", border_width=1,
                                           text_color=MUTED, state="disabled",
                                           command=self._stop_livestream)
        self.live_stop_btn.pack(side="left", padx=(8, 0))

        # Splitting tuning - a boundary is a dip this far below the running level.
        # Relative, not absolute: music streams cross-fade and rarely go silent.
        tuning = ctk.CTkFrame(tab, fg_color="transparent")
        tuning.grid(row=1, column=1, columnspan=2, sticky="w", padx=10, pady=(12, 0))

        self.live_drop_entry = self._tuning_field(tuning, "Level drop (dB)", "9")
        self.live_gap_entry = self._tuning_field(tuning, "Min gap (s)", "1.5")
        self.live_min_track_entry = self._tuning_field(tuning, "Min track (s)", "45")

        self.live_keep_var = ctk.BooleanVar(value=True)
        ctk.CTkSwitch(tuning, text="Keep full recording", variable=self.live_keep_var,
                      font=self.font_small, progress_color=ACCENT).pack(side="left", padx=(18, 0))

        self.live_status = ctk.CTkLabel(tab, text="Not recording", font=self.font_small,
                                        text_color=MUTED)
        self.live_status.grid(row=2, column=1, sticky="w", padx=10, pady=(10, 0))

    def _tuning_field(self, parent, label, default):
        """A small labelled number box for the livestream splitter settings."""
        box = ctk.CTkFrame(parent, fg_color="transparent")
        box.pack(side="left", padx=(0, 18))
        ctk.CTkLabel(box, text=label, font=self.font_small,
                     text_color=MUTED).pack(side="left", padx=(0, 6))
        entry = ctk.CTkEntry(box, width=64, height=30)
        entry.insert(0, default)
        entry.pack(side="left")
        return entry

    def _build_settings_tab(self, tab):
        tab.columnconfigure(1, weight=1)

        ctk.CTkLabel(tab, text="YouTube API key", font=self.font_label,
                     text_color=MUTED).grid(row=0, column=0, sticky="w")
        self.api_key_var = ctk.StringVar()
        self.api_key_dropdown = ctk.CTkComboBox(tab, height=34, variable=self.api_key_var,
                                                values=[], button_color=NEUTRAL,
                                                button_hover_color=NEUTRAL_HOVER)
        self.api_key_dropdown.grid(row=0, column=1, sticky="ew", padx=10)
        ctk.CTkButton(tab, text="Save key", width=130, height=34, fg_color=NEUTRAL,
                      hover_color=NEUTRAL_HOVER, text_color=ON_NEUTRAL,
                      command=self._save_key).grid(row=0, column=2)

        ctk.CTkLabel(tab, text="Pause between downloads", font=self.font_label,
                     text_color=MUTED).grid(row=1, column=0, sticky="w", pady=(14, 0))

        sleep_row = ctk.CTkFrame(tab, fg_color="transparent")
        sleep_row.grid(row=1, column=1, sticky="ew", padx=10, pady=(14, 0))
        sleep_row.columnconfigure(0, weight=1)

        self.sleep_var = ctk.DoubleVar(value=1.0)
        ctk.CTkSlider(sleep_row, from_=0, to=10, number_of_steps=40,
                      variable=self.sleep_var, progress_color=ACCENT,
                      command=self._show_sleep_value).grid(row=0, column=0, sticky="ew")
        self.sleep_label = ctk.CTkLabel(sleep_row, text="1.0 s", width=60,
                                        font=self.font_small, text_color=MUTED)
        self.sleep_label.grid(row=0, column=1, padx=(10, 0))

        self.ffmpeg_label = ctk.CTkLabel(tab, text="", font=self.font_small,
                                         text_color=MUTED)
        self.ffmpeg_label.grid(row=2, column=1, sticky="w", padx=10, pady=(12, 0))

    def _build_body(self):
        body = ctk.CTkFrame(self.root, fg_color="transparent")
        body.grid(row=2, column=0, sticky="nsew", padx=16)
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        self._build_video_card(body)
        self._build_side_column(body)

    def _build_video_card(self, parent):
        card = ctk.CTkFrame(parent, corner_radius=10, fg_color=CARD)
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        card.columnconfigure(0, weight=1)
        card.rowconfigure(1, weight=1)

        toolbar = ctk.CTkFrame(card, fg_color="transparent")
        toolbar.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 8))
        toolbar.columnconfigure(0, weight=1)

        self.search_entry = ctk.CTkEntry(toolbar, height=32, placeholder_text="Search titles")
        self.search_entry.grid(row=0, column=0, sticky="ew")
        self.search_entry.bind("<KeyRelease>", lambda _e: self._refresh_table())

        ctk.CTkButton(toolbar, text="All", width=60, height=32, fg_color="transparent",
                      border_width=1, text_color=MUTED,
                      command=self._select_all).grid(row=0, column=1, padx=(8, 0))
        ctk.CTkButton(toolbar, text="None", width=60, height=32, fg_color="transparent",
                      border_width=1, text_color=MUTED,
                      command=self._deselect_all).grid(row=0, column=2, padx=(8, 0))

        table = ctk.CTkFrame(card, fg_color="transparent")
        table.grid(row=1, column=0, sticky="nsew", padx=12)
        table.columnconfigure(0, weight=1)
        table.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(table, columns=("pick", "num", "title", "dur"),
                                 show="headings", style="Videos.Treeview",
                                 selectmode="browse")
        self.tree.heading("pick", text="")
        self.tree.heading("num", text="#", anchor="e")
        self.tree.heading("title", text="Title", anchor="w")
        self.tree.heading("dur", text="Length", anchor="e")
        self.tree.column("pick", width=42, minwidth=42, stretch=False, anchor="center")
        self.tree.column("num", width=52, minwidth=52, stretch=False, anchor="e")
        self.tree.column("title", width=380, minwidth=180, stretch=True, anchor="w")
        self.tree.column("dur", width=80, minwidth=70, stretch=False, anchor="e")
        self.tree.grid(row=0, column=0, sticky="nsew")

        scrollbar = ctk.CTkScrollbar(table, command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.bind("<Button-1>", self._on_tree_click)
        self.tree.bind("<Double-1>", self._on_tree_double_click)
        self.tree.bind("<space>", self._on_tree_space)
        self.tree.bind("<<TreeviewSelect>>", self._on_video_select)

        footer = ctk.CTkFrame(card, fg_color="transparent")
        footer.grid(row=2, column=0, sticky="ew", padx=12, pady=(6, 12))
        footer.columnconfigure(1, weight=1)

        self.video_status = ctk.CTkLabel(footer, text="No videos yet",
                                         font=self.font_small, text_color=MUTED)
        self.video_status.grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(footer, text=TIP, font=self.font_small,
                     text_color=MUTED).grid(row=0, column=2, sticky="e")

        self._style_tree()

    def _build_side_column(self, parent):
        side = ctk.CTkFrame(parent, fg_color="transparent")
        side.grid(row=0, column=1, sticky="nsew")
        side.columnconfigure(0, weight=1)
        side.rowconfigure(0, weight=3, minsize=210)
        side.rowconfigure(1, weight=2, minsize=170)

        preview = ctk.CTkFrame(side, corner_radius=10, fg_color=CARD)
        preview.grid(row=0, column=0, sticky="nsew", pady=(0, 8))
        preview.columnconfigure(0, weight=1)
        preview.rowconfigure(1, weight=1)

        ctk.CTkLabel(preview, text="Preview", font=self.font_small,
                     text_color=MUTED).grid(row=0, column=0, sticky="w", padx=12, pady=(10, 4))
        self.thumbnail_label = ctk.CTkLabel(preview, text="No video selected",
                                            font=self.font_small, text_color=MUTED)
        self.thumbnail_label.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        self.thumbnail_label.bind("<Configure>", self._on_thumbnail_resize)

        log_card = ctk.CTkFrame(side, corner_radius=10, fg_color=CARD)
        log_card.grid(row=1, column=0, sticky="nsew")
        log_card.columnconfigure(0, weight=1)
        log_card.rowconfigure(1, weight=1)

        ctk.CTkLabel(log_card, text="Log", font=self.font_small,
                     text_color=MUTED).grid(row=0, column=0, sticky="w", padx=12, pady=(10, 4))
        self.log_text = ctk.CTkTextbox(log_card, state="disabled", wrap="word",
                                       font=("TkFixedFont", 11), fg_color="transparent")
        self.log_text.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 10))

        self.log_text.tag_config("WARNING", foreground="#e0a336")
        self.log_text.tag_config("ERROR", foreground="#e5534b")
        self.log_text.tag_config("SUCCESS", foreground="#57ab5a")

    def _build_action_bar(self):
        bar = ctk.CTkFrame(self.root, corner_radius=10, fg_color=CARD)
        bar.grid(row=3, column=0, sticky="ew", padx=16, pady=(10, 4))
        bar.columnconfigure(3, weight=1)

        ctk.CTkLabel(bar, text="Save as", font=self.font_label,
                     text_color=MUTED).grid(row=0, column=0, padx=(14, 10), pady=12)

        self.mode_var = ctk.StringVar(value="Video")
        ctk.CTkSegmentedButton(bar, values=["Video", "Audio"], width=180,
                               variable=self.mode_var,
                               selected_color=ACCENT, selected_hover_color=ACCENT_HOVER,
                               command=self._on_mode_change).grid(row=0, column=1)

        audio_box = ctk.CTkFrame(bar, fg_color="transparent")
        audio_box.grid(row=0, column=2, padx=(12, 0))

        self.audio_format_var = ctk.StringVar(value="mp3")
        self.audio_format_menu = ctk.CTkOptionMenu(audio_box, width=90, fg_color=NEUTRAL,
                                                   button_color=NEUTRAL,
                                                   button_hover_color=NEUTRAL_HOVER,
                                                   text_color=ON_NEUTRAL,
                                                   values=list(AUDIO_FORMATS),
                                                   variable=self.audio_format_var,
                                                   command=self._on_mode_change,
                                                   state="disabled")
        self.audio_format_menu.pack(side="left")

        self.audio_quality_var = ctk.StringVar(value="320")
        self.audio_quality_menu = ctk.CTkOptionMenu(audio_box, width=90, fg_color=NEUTRAL,
                                                    button_color=NEUTRAL,
                                                    button_hover_color=NEUTRAL_HOVER,
                                                    text_color=ON_NEUTRAL,
                                                    values=["320", "256", "192", "128"],
                                                    variable=self.audio_quality_var,
                                                    state="disabled")
        self.audio_quality_menu.pack(side="left", padx=(8, 0))
        self.audio_hint = ctk.CTkLabel(audio_box, text="kbps", font=self.font_small,
                                       text_color=MUTED)
        self.audio_hint.pack(side="left", padx=(8, 0))

        self.download_btn = ctk.CTkButton(bar, text="Download selected", height=38, width=180,
                                          font=self.font_button, fg_color=ACCENT,
                                          hover_color=ACCENT_HOVER, command=self._download)
        self.download_btn.grid(row=0, column=4, padx=(10, 8), pady=12)

        self.stop_btn = ctk.CTkButton(bar, text="Stop", height=38, width=90,
                                      fg_color="transparent", border_width=1,
                                      text_color=MUTED, state="disabled", command=self._stop)
        self.stop_btn.grid(row=0, column=5, padx=(0, 14), pady=12)

    def _build_status_bar(self):
        bar = ctk.CTkFrame(self.root, fg_color="transparent")
        bar.grid(row=4, column=0, sticky="ew", padx=20, pady=(0, 12))
        bar.columnconfigure(1, weight=1)

        self.progress = ctk.CTkProgressBar(bar, width=220, height=8, progress_color=ACCENT)
        self.progress.set(0)
        self.progress.grid(row=0, column=0, sticky="w")

        self.status_var = ctk.StringVar(value="Ready")
        ctk.CTkLabel(bar, textvariable=self.status_var, font=self.font_small,
                     text_color=MUTED).grid(row=0, column=1, sticky="w", padx=12)

    # -------------------------------------------------------------- styling

    def _style_tree(self):
        """Paint the ttk table to match the current CustomTkinter appearance."""
        colors = TREE_THEME[ctk.get_appearance_mode().lower()]
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Videos.Treeview",
                        background=colors["bg"], fieldbackground=colors["bg"],
                        foreground=colors["fg"], rowheight=30, borderwidth=0,
                        font=("TkDefaultFont", 11))
        style.configure("Videos.Treeview.Heading",
                        background=colors["head_bg"], foreground=colors["head_fg"],
                        relief="flat", borderwidth=0, padding=(6, 6))
        style.map("Videos.Treeview.Heading", background=[("active", colors["head_bg"])])
        style.map("Videos.Treeview",
                  background=[("selected", colors["sel"])],
                  foreground=[("selected", colors["fg"])])
        style.layout("Videos.Treeview", [("Videos.Treeview.treearea", {"sticky": "nswe"})])

        # Rows that are switched off are greyed rather than hidden, so the
        # list stays in one stable order while you pick through it.
        self.tree.tag_configure("off", foreground=colors["off"])

    def _set_appearance(self, choice: str):
        ctk.set_appearance_mode(choice.lower())
        self._style_tree()
        self._resize_and_display_thumbnail()

    def _set_defaults(self):
        self.output_entry.insert(0, str(Path.home() / "Downloads" / "YouTube"))

    def _report_ffmpeg(self):
        """Say once, up front, whether audio conversion will work at all."""
        if ffmpeg_available():
            self.ffmpeg_label.configure(text="ffmpeg found - audio formats available")
        else:
            self.ffmpeg_label.configure(text="ffmpeg missing - audio downloads unavailable",
                                        text_color="#e0a336")

    def _show_sleep_value(self, value):
        self.sleep_label.configure(text=f"{float(value):.1f} s")

    # ------------------------------------------------------------ utilities

    def _ui(self, fn):
        """Run a UI update on the main thread; workers must not touch widgets."""
        self.root.after(0, fn)

    def _log(self, message: str, level: str = "INFO"):
        """
        Add a message to the log.

        The downloader hands over one preformatted string, so when no level is
        given it is read back out of the text - that is what colours its
        warnings and errors here.
        """
        if level == "INFO":
            for name in ("ERROR", "WARNING", "SUCCESS"):
                if f" {name}: " in message:
                    level = name
                    break

        def write():
            self.log_text.configure(state="normal")
            self.log_text.insert("end", message + "\n")
            if level != "INFO":
                self.log_text.tag_add(level, f"end-{len(message) + 1}c", "end-1c")
            self.log_text.see("end")
            self.log_text.configure(state="disabled")

        self._ui(write)

    def _browse(self):
        directory = filedialog.askdirectory(title="Select output folder")
        if directory:
            self.output_entry.delete(0, "end")
            self.output_entry.insert(0, directory)

    def _open_output_folder(self):
        """Open the output folder in the system file manager."""
        path = Path(self.output_entry.get().strip())
        if not path.exists():
            messagebox.showinfo("Not there yet",
                                f"{path} does not exist - it is created on the first download.")
            return
        try:
            if sys.platform == "win32":
                os.startfile(path)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(path)])
            else:
                subprocess.Popen(["xdg-open", str(path)])
        except Exception as e:
            self._log(f"Could not open folder: {e}", "WARNING")

    def _load_keys(self):
        """Load API keys from .env file."""
        keys = []
        if os.path.exists(".env"):
            with open(".env", "r") as f:
                keys = [line.strip() for line in f if line.strip()]
        self.api_key_dropdown.configure(values=keys)
        if keys:
            self.api_key_var.set(keys[0])

    def _save_key(self):
        """Save new API key to .env file."""
        new_key = self.api_key_var.get().strip()
        if not new_key:
            messagebox.showerror("Error", "Enter an API key to save.")
            return

        keys = []
        if os.path.exists(".env"):
            with open(".env", "r") as f:
                keys = [line.strip() for line in f]

        if new_key not in keys:
            with open(".env", "a") as f:
                f.write(new_key + "\n")
            self._load_keys()
            self.api_key_var.set(new_key)
            self._log("✓ API key saved.", "SUCCESS")
        else:
            messagebox.showinfo("Info", "API key already saved.")

    def _number(self, entry, default: float, low: float, high: float) -> float:
        """Read a number out of one of the small tuning boxes, or fall back."""
        try:
            return min(max(float(entry.get().strip()), low), high)
        except ValueError:
            return default

    # ------------------------------------------------------------- format

    def _audio_only(self) -> bool:
        return self.mode_var.get() == "Audio"

    def _on_mode_change(self, *_):
        """Only offer the audio settings that apply to the current choice."""
        on = self._audio_only()
        lossy = self.audio_format_var.get().lower() not in LOSSLESS_AUDIO_FORMATS
        self.audio_format_menu.configure(state="normal" if on else "disabled")
        self.audio_quality_menu.configure(state="normal" if on and lossy else "disabled")
        self.audio_hint.configure(text="kbps" if lossy else "lossless")

    def _apply_audio_config(self, config) -> bool:
        """
        Copy the audio settings onto a DownloadConfig.

        Returns False if audio was asked for but ffmpeg is missing, so the
        caller can complain before spending a download on it.
        """
        config.audio_only = self._audio_only()
        config.audio_format = self.audio_format_var.get().lower()
        config.audio_quality = self.audio_quality_var.get()

        if config.audio_only and not ffmpeg_available():
            self._log(FFMPEG_HINT, "ERROR")
            messagebox.showerror("ffmpeg not found", FFMPEG_HINT)
            return False
        return True

    # -------------------------------------------------------------- preview

    def _load_thumbnail(self, video_id: str):
        """Load thumbnail from YouTube in a background thread."""
        if video_id == self.last_video_id:
            return
        self.last_video_id = video_id

        def load_thread():
            # Highest quality first; small results are YouTube's placeholder.
            urls = [f"https://i.ytimg.com/vi/{video_id}/{name}.jpg"
                    for name in ("maxresdefault", "sddefault", "hqdefault", "mqdefault")]
            image = None
            for url in urls:
                try:
                    with urllib.request.urlopen(url, timeout=5) as response:
                        image = Image.open(BytesIO(response.read()))
                        if image.size[0] >= 320:
                            break
                except Exception:
                    continue
            self._ui(lambda img=image: self._update_thumbnail_display(img))

        threading.Thread(target=load_thread, daemon=True).start()

    def _update_thumbnail_display(self, image):
        self.current_thumbnail_image = image
        if image is None:
            self.thumbnail_label.configure(image=None, text="No preview available")
            return
        self._resize_and_display_thumbnail()

    def _resize_and_display_thumbnail(self):
        """Fit the current thumbnail into whatever space the preview card has."""
        if not self.current_thumbnail_image:
            return

        try:
            width = self.thumbnail_label.winfo_width()
            height = self.thumbnail_label.winfo_height()
            if width <= 1:
                width = 420
            if height <= 1:
                height = 240

            # Keep 16:9, and never let the picture push the log off screen.
            target_w = width
            target_h = int(target_w * 9 / 16)
            if target_h > height:
                target_h = height
                target_w = max(1, int(target_h * 16 / 9))

            img = self.current_thumbnail_image.copy()
            aspect, target_aspect = img.width / img.height, 16 / 9
            if aspect > target_aspect:
                new_width = int(img.height * target_aspect)
                left = (img.width - new_width) // 2
                img = img.crop((left, 0, left + new_width, img.height))
            elif aspect < target_aspect:
                new_height = int(img.width / target_aspect)
                top = (img.height - new_height) // 2
                img = img.crop((0, top, img.width, top + new_height))

            photo = ctk.CTkImage(light_image=img, dark_image=img,
                                 size=(target_w, target_h))
            self.thumbnail_label.configure(image=photo, text="")
            self.thumbnail_label.image = photo  # keep a reference alive
        except Exception:
            pass

    def _on_thumbnail_resize(self, _event):
        if self._resize_timer:
            self.root.after_cancel(self._resize_timer)
        self._resize_timer = self.root.after(120, self._resize_and_display_thumbnail)

    def _on_download_thumbnail(self, video_id: str):
        """The downloader calls this as each video starts - drives progress too."""
        self._progress_done += 1
        done, total = self._progress_done, self._progress_total
        if total:
            self._ui(lambda: self.progress.set(done / total))
            self._ui(lambda: self.status_var.set(f"Downloading {done} of {total}"))
        self._load_thumbnail(video_id)

    # --------------------------------------------------------------- table

    @staticmethod
    def _format_duration(seconds) -> str:
        try:
            seconds = int(seconds or 0)
        except (TypeError, ValueError):
            return "-"
        if not seconds:
            return "-"
        hours, rest = divmod(seconds, 3600)
        minutes, secs = divmod(rest, 60)
        return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"

    def _refresh_table(self):
        """Rebuild the table from current_videos, honouring the search box."""
        term = self.search_entry.get().strip().lower()
        self.visible_videos = [v for v in self.current_videos
                               if term in v.get('title', '').lower()]

        self.tree.delete(*self.tree.get_children())
        self.row_video.clear()
        for number, video in enumerate(self.visible_videos, 1):
            row = f"row{number}"
            self.row_video[row] = video
            on = video.get('selected', True)
            self.tree.insert('', 'end', iid=row, tags=() if on else ('off',),
                             values=("☑" if on else "☐", number,
                                     video.get('title', 'Unknown'),
                                     self._format_duration(video.get('duration'))))
        self._update_counts()

    def _update_counts(self):
        total = len(self.current_videos)
        selected = sum(1 for v in self.current_videos if v.get('selected', True))
        if not total:
            self.video_status.configure(text="No videos yet")
        elif len(self.visible_videos) != total:
            self.video_status.configure(
                text=f"{len(self.visible_videos)} of {total} shown · {selected} selected")
        else:
            self.video_status.configure(text=f"{total} videos · {selected} selected")

    def _toggle_row(self, row: str):
        video = self.row_video.get(row)
        if not video:
            return
        on = not video.get('selected', True)
        video['selected'] = on
        self.tree.set(row, "pick", "☑" if on else "☐")
        self.tree.item(row, tags=() if on else ('off',))
        self._update_counts()

    def _on_tree_click(self, event):
        """A click in the tick column toggles; anywhere else just previews."""
        if self.tree.identify("region", event.x, event.y) != "cell":
            return
        if self.tree.identify_column(event.x) != "#1":
            return
        row = self.tree.identify_row(event.y)
        if row:
            self._toggle_row(row)

    def _on_tree_double_click(self, event):
        row = self.tree.identify_row(event.y)
        if row:
            self._toggle_row(row)
        return "break"

    def _on_tree_space(self, _event):
        row = self.tree.focus()
        if row:
            self._toggle_row(row)
        return "break"

    def _on_video_select(self, _event):
        video = self.row_video.get(self.tree.focus())
        if video and video.get('id'):
            self._load_thumbnail(video['id'])

    def _select_all(self):
        """Tick everything the search box is currently showing."""
        for video in self.visible_videos:
            video['selected'] = True
        self._refresh_table()

    def _deselect_all(self):
        for video in self.visible_videos:
            video['selected'] = False
        self._refresh_table()

    # ------------------------------------------------------------- harvest

    def _harvest(self):
        """Harvest videos from a channel or playlist."""
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showerror("Error", "Enter a channel or playlist URL")
            return

        self.harvest_btn.configure(state="disabled", text="Harvesting…")
        self.status_var.set("Harvesting…")

        def harvest_thread():
            try:
                config = DownloadConfig()
                config.youtube_api_key = self.api_key_var.get().strip() or None

                self.downloader = YouTubeChannelDownloader(config, self._log)
                videos = self.downloader.harvest_channel_info(url)
                self.current_videos = videos

                # The API gives us the channel title; otherwise read the handle.
                if videos and 'channel_title' in videos[0]:
                    self.channel_name = videos[0]['channel_title']
                    self._log(f"Channel: {self.channel_name}")
                else:
                    self.channel_name = self._extract_channel_name_from_url(url)

                self._ui(self._refresh_table)
                self._log(f"✓ Found {len(videos)} videos", "SUCCESS")
            except Exception as e:
                self._log(f"✗ Error: {e}", "ERROR")
                self._ui(lambda err=e: messagebox.showerror("Error", f"Failed: {err}"))
            finally:
                self._ui(lambda: self.harvest_btn.configure(state="normal", text="Harvest"))
                self._ui(lambda: self.status_var.set("Ready"))

        threading.Thread(target=harvest_thread, daemon=True).start()

    def _extract_channel_name_from_url(self, url: str) -> str:
        """Extract channel name/handle from URL as fallback."""
        import re
        match = re.search(r'@([^/]+)', url) or re.search(r'/channel/([^/]+)', url)
        return match.group(1) if match else "Unknown Channel"

    def _sanitize_folder_name(self, name: str) -> str:
        """Remove characters that are invalid in a Windows folder name."""
        import re
        return re.sub(r'[<>:"/\\|?*]', '', name).strip(' .') or "Unknown Channel"

    def _get_final_output_dir(self, base_output_dir: str) -> str:
        """
        Put the downloads in a subfolder named after the channel, unless the
        chosen folder is already that channel's folder.
        """
        if not self.channel_name:
            return base_output_dir

        base_path = Path(base_output_dir)
        sanitized = self._sanitize_folder_name(self.channel_name)
        if base_path.name.lower() == sanitized.lower():
            return base_output_dir
        return str(base_path / sanitized)

    # ------------------------------------------------------------ download

    def _start_job(self, status: str, total: int = 0):
        """Put the window into 'working' state for a download."""
        self._progress_total = total
        self._progress_done = 0
        self.stop_btn.configure(state="normal")
        self.download_btn.configure(state="disabled")
        self.status_var.set(status)
        if total:
            self.progress.configure(mode="determinate")
            self.progress.set(0)
        else:
            self.progress.configure(mode="indeterminate")
            self.progress.start()

    def _end_job(self, status: str = "Ready"):
        def finish():
            self.progress.stop()
            self.progress.configure(mode="determinate")
            self.progress.set(1 if self._progress_total else 0)
            self.stop_btn.configure(state="disabled")
            self.download_btn.configure(state="normal")
            self.status_var.set(status)
        self._ui(finish)

    def _download(self):
        """Download the ticked videos."""
        selected = [v for v in self.current_videos if v.get('selected', True)]
        if not selected:
            messagebox.showerror("Error", "Harvest a channel and tick some videos first")
            return

        base_output_dir = self.output_entry.get().strip()
        if not base_output_dir:
            messagebox.showerror("Error", "Select output folder")
            return

        # Auto-create channel subfolder if needed
        output_dir = self._get_final_output_dir(base_output_dir)
        if output_dir != base_output_dir:
            self._log(f"Auto-creating channel folder: {Path(output_dir).name}")

        config = DownloadConfig()
        config.sleep_interval = self.sleep_var.get()
        if not self._apply_audio_config(config):
            return

        what = f"audio ({config.audio_format})" if config.audio_only else "videos"
        self._start_job(f"Downloading {len(selected)} {what}…", total=len(selected))

        def download_thread():
            try:
                downloader = YouTubeChannelDownloader(config, self._log,
                                                      self._on_download_thumbnail)
                # Stop has to reach *this* downloader, not the one harvesting did.
                self.downloader = downloader
                video_ids = [v['id'] for v in selected]
                results = downloader.download_channel_videos(
                    self.url_entry.get(), output_dir, video_ids)

                ok, failed = len(results['ok']), len(results['failed'])
                if failed:
                    self._log(f"✗ {failed} of {ok + failed} downloads failed", "ERROR")
                    self._log(f"Files saved to: {output_dir}")
                    self._ui(lambda: messagebox.showwarning(
                        "Finished with errors",
                        f"{ok} downloaded, {failed} failed.\n\n"
                        f"See the log for the reason on each.\n\nSaved to:\n{output_dir}"))
                    self._end_job(f"Finished - {failed} failed")
                else:
                    self._log("✓ Download complete!", "SUCCESS")
                    self._log(f"Files saved to: {output_dir}")
                    self._ui(lambda: messagebox.showinfo(
                        "Success", f"Download complete!\n\nSaved to:\n{output_dir}"))
                    self._end_job(f"Done - {ok} saved")
            except Exception as e:
                self._log(f"✗ Error: {e}", "ERROR")
                self._ui(lambda err=e: messagebox.showerror("Error", f"Download failed: {err}"))
                self._end_job("Failed")

        threading.Thread(target=download_thread, daemon=True).start()

    def _download_single_video(self):
        """Download one video by URL."""
        video_url = self.single_video_entry.get().strip()
        if not video_url:
            messagebox.showerror("Error", "Enter a video URL")
            return

        if 'youtube.com/watch?v=' not in video_url and 'youtu.be/' not in video_url:
            messagebox.showerror("Error", "Invalid YouTube video URL")
            return

        output_dir = self.output_entry.get().strip()
        if not output_dir:
            messagebox.showerror("Error", "Select output folder")
            return

        audio_config = DownloadConfig()
        if not self._apply_audio_config(audio_config):
            return

        self._start_job("Downloading audio…" if audio_config.audio_only
                        else "Downloading video…")

        def download_thread():
            try:
                from yt_dlp import YoutubeDL
                output_path = Path(output_dir)
                output_path.mkdir(parents=True, exist_ok=True)

                self._log(f"Downloading: {video_url}")

                ydl_opts = {
                    'format': 'bestvideo+bestaudio/best',
                    'merge_output_format': 'mp4',
                    'outtmpl': str(output_path / '%(title)s.%(ext)s'),
                    'quiet': True,
                    'no_warnings': True,
                    'no_color': True,
                    'js_runtimes': {'node': {}},
                    'remote_components': {'ejs:github': {}},
                }

                if audio_config.audio_only:
                    del ydl_opts['merge_output_format']
                    ydl_opts.update(audio_only_opts(audio_config.audio_format,
                                                    audio_config.audio_quality))
                    self._log(f"Audio only: {audio_config.audio_format}")

                # Use browser cookies to avoid 403
                for browser in ('firefox', 'chrome', 'brave', 'edge'):
                    try:
                        from yt_dlp.cookies import extract_cookies_from_browser
                        extract_cookies_from_browser(browser)
                        ydl_opts['cookiesfrombrowser'] = (browser,)
                        self._log(f"Using cookies from: {browser}")
                        break
                    except Exception:
                        continue

                with YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(video_url, download=True)
                    video_title = info.get('title', 'Unknown')
                    self._log(f"✓ Downloaded: {video_title}", "SUCCESS")

                self._log(f"Saved to: {output_path}")
                kind = "Audio" if audio_config.audio_only else "Video"
                self._ui(lambda: messagebox.showinfo(
                    "Success",
                    f"{kind} downloaded!\n\nTitle: {video_title}\nSaved to: {output_path}"))
                self._end_job("Done")
            except Exception as e:
                self._log(f"✗ Error: {e}", "ERROR")
                self._ui(lambda err=e: messagebox.showerror("Error", f"Download failed: {err}"))
                self._end_job("Failed")

        threading.Thread(target=download_thread, daemon=True).start()

    def _stop(self):
        """Stop the running download."""
        if self.downloader:
            self.downloader.request_stop()
            self._log("Stopping…", "WARNING")
            self.status_var.set("Stopping…")

    # ----------------------------------------------------------- livestream

    def _start_livestream(self):
        """Record a livestream, splitting it into one file per track."""
        url = self.live_url_entry.get().strip()
        if not url:
            messagebox.showerror("Error", "Enter a livestream URL")
            return

        base_output_dir = self.output_entry.get().strip()
        if not base_output_dir:
            messagebox.showerror("Error", "Select output folder")
            return

        config = SplitterConfig()
        config.drop_db = self._number(self.live_drop_entry, 9.0, 3, 30)
        config.min_gap_seconds = self._number(self.live_gap_entry, 1.5, 0.5, 15)
        config.min_track_seconds = self._number(self.live_min_track_entry, 45.0, 5, 600)
        config.keep_recording = self.live_keep_var.get()

        self.live_track_count = 0
        self.live_start_btn.configure(state="disabled")
        self.live_stop_btn.configure(state="normal")
        self.live_status.configure(text="Connecting to stream…")

        # The splitter runs on a worker thread, so every UI touch is marshalled
        # back to the main thread.
        def live_log(message, level="INFO"):
            self._log(message, level)

        def on_track(record):
            self.live_track_count += 1
            text = (f"Recording - {self.live_track_count} track(s) saved "
                    f"| latest: {record['file']}")
            self._ui(lambda: self.live_status.configure(text=text))

        self.livestream_splitter = LivestreamSplitter(config, live_log, on_track)

        def record_thread():
            try:
                self._ui(lambda: self.live_status.configure(text="Recording…"))
                tracks = self.livestream_splitter.run(url, base_output_dir)
                count = len(tracks)
                self._ui(lambda: self.live_status.configure(
                    text=f"Stopped - {count} track(s) saved"))
            except Exception as e:
                self._log(f"✗ Livestream error: {e}", "ERROR")
                self._ui(lambda: self.live_status.configure(text="Stopped (error)"))
            finally:
                self._ui(lambda: self.live_start_btn.configure(state="normal"))
                self._ui(lambda: self.live_stop_btn.configure(state="disabled"))

        threading.Thread(target=record_thread, daemon=True).start()

    def _stop_livestream(self):
        """Stop the recording; the track in progress is flushed first."""
        if self.livestream_splitter:
            self.live_stop_btn.configure(state="disabled")
            self.live_status.configure(text="Stopping - finishing current track…")
            self.livestream_splitter.request_stop()


def main():
    """Main entry point."""
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    root = ctk.CTk()
    YouTubeDownloaderGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
