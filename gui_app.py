#!/usr/bin/env python3
"""
YouTube Channel Downloader - GUI Application
Modern tkinter interface with:
- Channel URL input and harvesting
- Video list with checkboxes for selective downloading
- Log viewer with real-time scrolling
- Configuration panel for advanced options
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import os
from pathlib import Path
from downloader_core import YouTubeChannelDownloader, DownloadConfig


class YouTubeDownloaderGUI:
    """Main GUI application."""

    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Channel Downloader")
        self.root.geometry("1200x800")
        self.root.minsize(900, 600)

        # Set modern style
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('Title.TLabel', font=('Arial', 14, 'bold'))
        style.configure('Heading.TLabel', font=('Arial', 11, 'bold'))

        self.downloader = None
        self.download_thread = None
        self.current_videos = []

        self._create_widgets()
        self._set_default_values()

    def _create_widgets(self):
        """Create all GUI widgets."""
        # Main container with padding
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        # Title
        title_label = ttk.Label(main_frame, text="YouTube Channel Downloader", style='Title.TLabel')
        title_label.grid(row=0, column=0, columnspan=4, pady=(0, 15))

        # --- Input Section ---
        input_frame = ttk.LabelFrame(main_frame, text="Channel Settings", padding="10")
        input_frame.grid(row=1, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(0, 10))
        input_frame.columnconfigure(1, weight=1)

        ttk.Label(input_frame, text="Channel URL:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        self.url_entry = ttk.Entry(input_frame, width=60)
        self.url_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 5))

        ttk.Label(input_frame, text="Output Directory:").grid(row=1, column=0, sticky=tk.W, padx=(0, 5))
        self.output_entry = ttk.Entry(input_frame, width=60)
        self.output_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(0, 5))

        self.browse_btn = ttk.Button(input_frame, text="Browse", command=self._browse_output)
        self.browse_btn.grid(row=1, column=2, padx=5)

        # Harvest button
        self.harvest_btn = ttk.Button(input_frame, text="Harvest Channel", command=self._harvest_channel)
        self.harvest_btn.grid(row=0, column=3, padx=5, rowspan=2)

        # --- Configuration Section ---
        config_frame = ttk.LabelFrame(main_frame, text="Advanced Options", padding="10")
        config_frame.grid(row=2, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(0, 10))

        # Sleep interval
        ttk.Label(config_frame, text="Sleep between videos (sec):").grid(row=0, column=0, sticky=tk.W)
        self.sleep_var = tk.DoubleVar(value=2.0)
        sleep_spin = ttk.Spinbox(config_frame, from_=0, to=60, textvariable=self.sleep_var, width=10)
        sleep_spin.grid(row=0, column=1, sticky=tk.W, padx=(0, 20))

        # Cookies checkbox
        self.cookies_var = tk.BooleanVar(value=False)
        cookies_check = ttk.Checkbutton(config_frame, text="Use cookies for authentication", variable=self.cookies_var)
        cookies_check.grid(row=0, column=2, sticky=tk.W, padx=20)

        # Proxy checkbox
        self.proxy_var = tk.BooleanVar(value=False)
        proxy_check = ttk.Checkbutton(config_frame, text="Use proxy", variable=self.proxy_var, command=self._toggle_proxy)
        proxy_check.grid(row=1, column=0, sticky=tk.W)

        ttk.Label(config_frame, text="Proxy URL:").grid(row=1, column=1, sticky=tk.W)
        self.proxy_entry = ttk.Entry(config_frame, width=30, state='disabled')
        self.proxy_entry.grid(row=1, column=1, sticky=tk.E, padx=(65, 0))

        # --- Content area (Paned window for videos and logs) ---
        paned = ttk.PanedWindow(main_frame, orient=tk.HORIZONTAL)
        paned.grid(row=3, column=0, columnspan=4, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        main_frame.rowconfigure(3, weight=1)
        main_frame.columnconfigure(0, weight=1)

        # --- Video List Section ---
        video_frame = ttk.LabelFrame(paned, text="Harvested Videos", padding="5")
        paned.add(video_frame, weight=1)

        # Create frame for search
        search_frame = ttk.Frame(video_frame)
        search_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(search_frame, text="Search:").pack(side=tk.LEFT, padx=(0, 5))
        self.search_var = tk.StringVar()
        self.search_var.trace("w", self._filter_videos)
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=40)
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Select all / Deselect all buttons
        ttk.Button(search_frame, text="Select All", command=self._select_all).pack(side=tk.LEFT, padx=5)
        ttk.Button(search_frame, text="Deselect All", command=self._deselect_all).pack(side=tk.LEFT, padx=2)

        # Video list with scrollbar
        list_frame = ttk.Frame(video_frame)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.video_listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set, height=15)
        self.video_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.video_listbox.yview)

        # Status label for video list
        self.video_status_label = ttk.Label(video_frame, text="No videos harvested yet")
        self.video_status_label.pack(fill=tk.X, padx=5, pady=(0, 5))

        # --- Log Section ---
        log_frame = ttk.LabelFrame(paned, text="Download Log", padding="5")
        paned.add(log_frame, weight=1)

        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, width=50, state='disabled')
        self.log_text.pack(fill=tk.BOTH, expand=True)

        # Configure log text colors
        self.log_text.tag_config("INFO", foreground="black")
        self.log_text.tag_config("WARNING", foreground="orange")
        self.log_text.tag_config("ERROR", foreground="red")
        self.log_text.tag_config("SUCCESS", foreground="green")

        # --- Button Section ---
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=4, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(0, 0))

        self.download_btn = ttk.Button(button_frame, text="Download Selected Videos", command=self._start_download)
        self.download_btn.pack(side=tk.LEFT, padx=5)

        self.stop_btn = ttk.Button(button_frame, text="Stop Download", command=self._stop_download, state='disabled')
        self.stop_btn.pack(side=tk.LEFT, padx=5)

        # Progress indicator
        self.progress_var = tk.StringVar(value="Ready")
        progress_label = ttk.Label(button_frame, textvariable=self.progress_var)
        progress_label.pack(side=tk.RIGHT, padx=5)

    def _set_default_values(self):
        """Set default values."""
        default_output = str(Path.home() / "Downloads" / "YouTube")
        self.output_entry.insert(0, default_output)

    def _browse_output(self):
        """Browse for output directory."""
        directory = filedialog.askdirectory(title="Select output directory")
        if directory:
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, directory)

    def _toggle_proxy(self):
        """Toggle proxy entry state."""
        if self.proxy_var.get():
            self.proxy_entry.config(state='normal')
        else:
            self.proxy_entry.config(state='disabled')

    def _log(self, message: str, level: str = "INFO"):
        """Add message to log."""
        self.log_text.config(state='normal')
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.tag_add(level, f"end-{len(message)+1}c", "end-1c")
        self.log_text.see(tk.END)
        self.log_text.config(state='disabled')
        self.root.update()

    def _harvest_channel(self):
        """Harvest channel videos in a separate thread."""
        channel_url = self.url_entry.get().strip()

        if not channel_url:
            messagebox.showerror("Error", "Please enter a channel URL")
            return

        self.harvest_btn.config(state='disabled')
        self._log("Starting channel harvest...", "INFO")

        def harvest():
            try:
                config = DownloadConfig()
                config.use_cookies = self.cookies_var.get()
                config.use_proxy = self.proxy_var.get()
                config.proxy_url = self.proxy_entry.get() if self.proxy_var.get() else None
                config.sleep_interval = self.sleep_var.get()

                self.downloader = YouTubeChannelDownloader(config, self._log)
                videos = self.downloader.harvest_channel_info(channel_url)

                self.current_videos = videos
                self._update_video_list()

                self._log(f"Successfully harvested {len(videos)} videos!", "SUCCESS")

            except Exception as e:
                self._log(f"Error harvesting channel: {e}", "ERROR")
                messagebox.showerror("Error", f"Failed to harvest channel: {e}")

            finally:
                self.harvest_btn.config(state='normal')

        thread = threading.Thread(target=harvest, daemon=True)
        thread.start()

    def _update_video_list(self):
        """Update the video listbox with current videos."""
        self.video_listbox.delete(0, tk.END)

        for video in self.current_videos:
            duration = video.get('duration', 0)
            duration_str = f"{duration // 60}:{duration % 60:02d}" if duration else "N/A"
            title = video.get('title', 'Unknown')[:70]
            checkbox = "☑" if video['selected'] else "☐"
            item_text = f"{checkbox} {title} ({duration_str})"
            self.video_listbox.insert(tk.END, item_text)

        count = len(self.current_videos)
        selected_count = sum(1 for v in self.current_videos if v['selected'])
        self.video_status_label.config(text=f"Total: {count} | Selected: {selected_count}")

    def _filter_videos(self, *args):
        """Filter videos based on search term."""
        search_term = self.search_var.get().lower()

        self.video_listbox.delete(0, tk.END)

        for video in self.current_videos:
            title = video.get('title', '').lower()
            if search_term in title:
                duration = video.get('duration', 0)
                duration_str = f"{duration // 60}:{duration % 60:02d}" if duration else "N/A"
                title_display = video.get('title', 'Unknown')[:70]
                checkbox = "☑" if video['selected'] else "☐"
                item_text = f"{checkbox} {title_display} ({duration_str})"
                self.video_listbox.insert(tk.END, item_text)

    def _select_all(self):
        """Select all videos."""
        for video in self.current_videos:
            video['selected'] = True
        self._update_video_list()

    def _deselect_all(self):
        """Deselect all videos."""
        for video in self.current_videos:
            video['selected'] = False
        self._update_video_list()

    def _start_download(self):
        """Start downloading selected videos in a separate thread."""
        if not self.downloader:
            messagebox.showerror("Error", "Please harvest channel first")
            return

        selected_videos = [v for v in self.current_videos if v['selected']]
        if not selected_videos:
            messagebox.showerror("Error", "No videos selected for download")
            return

        channel_url = self.url_entry.get().strip()
        output_dir = self.output_entry.get().strip()

        if not output_dir:
            messagebox.showerror("Error", "Please select an output directory")
            return

        self.download_btn.config(state='disabled')
        self.stop_btn.config(state='normal')
        self.harvest_btn.config(state='disabled')
        self.progress_var.set(f"Downloading {len(selected_videos)} videos...")

        def download():
            try:
                config = DownloadConfig()
                config.use_cookies = self.cookies_var.get()
                config.use_proxy = self.proxy_var.get()
                config.proxy_url = self.proxy_entry.get() if self.proxy_var.get() else None
                config.sleep_interval = self.sleep_var.get()

                downloader = YouTubeChannelDownloader(config, self._log)

                # Get list of selected video IDs
                video_ids = [v['id'] for v in selected_videos]

                downloader.download_channel_videos(channel_url, output_dir, video_ids)

                self._log("Download complete!", "SUCCESS")
                messagebox.showinfo("Success", "Download complete!")

            except Exception as e:
                self._log(f"Download error: {e}", "ERROR")
                messagebox.showerror("Error", f"Download failed: {e}")

            finally:
                self.download_btn.config(state='normal')
                self.stop_btn.config(state='disabled')
                self.harvest_btn.config(state='normal')
                self.progress_var.set("Ready")

        self.download_thread = threading.Thread(target=download, daemon=True)
        self.download_thread.start()

    def _stop_download(self):
        """Stop the current download."""
        if self.downloader:
            self.downloader.request_stop()
            self._log("Stop requested...", "WARNING")


def main():
    """Main entry point."""
    root = tk.Tk()
    app = YouTubeDownloaderGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
