import os
import shutil
import tempfile
import threading
import tkinter as tk
import tkinter.font as tkfont

from tkinter import ttk
from tkinter import filedialog
from tkinter import messagebox
from tkinter import colorchooser

from PIL import Image
from PIL import ImageTk
from PIL import ImageFont
from PIL import ImageDraw
from PIL import ImageOps

from tkinterdnd2 import (
    TkinterDnD,
    DND_FILES
)

from worker import generate_sheet

from settings import (
    load_settings,
    save_settings
)


class App:

    def __init__(self, root):

        self.root = root

        self.root.title(
            "Video Contact Sheet Generator"
        )

        self.root.geometry(
            "1200x800"
        )

        settings = load_settings()

        self.video_var = tk.StringVar()

        self.output_var = tk.StringVar(
            value=settings["output_folder"]
        )

        self.rows_var = tk.IntVar(
            value=settings["rows"]
        )

        self.cols_var = tk.IntVar(
            value=settings["cols"]
        )

        self.format_var = tk.StringVar(
            value=settings["format"]
        )

        self.preview_file = None
        self.cover_preview_file = None
        self.snapshot_paths = []
        self.snapshot_var = tk.StringVar()
        self.font_color_var = tk.StringVar(value="white")
        self.cover_sample_font = tkfont.Font(family="Arial", size=48)

        self.build_ui()
        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.on_close
        )

    def build_ui(self):

        # Notebook with two tabs: Contact Sheet and Cover Creator
        self.notebook = ttk.Notebook(self.root)

        contact_tab = ttk.Frame(self.notebook)
        cover_tab = ttk.Frame(self.notebook)

        self.notebook.add(contact_tab, text="Contact Sheet")
        self.notebook.add(cover_tab, text="Cover Creator")

        self.notebook.pack(fill="both", expand=True)

        contact_container = ttk.Frame(contact_tab)
        contact_container.pack(fill="both", expand=True, padx=10, pady=10)
        contact_container.columnconfigure(0, weight=0)
        contact_container.columnconfigure(1, weight=1)
        contact_container.rowconfigure(0, weight=1)

        controls_frame = ttk.LabelFrame(contact_container, text="Contact Sheet Settings", padding=10)
        controls_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=0)
        controls_frame.columnconfigure(1, weight=1)

        ttk.Label(controls_frame, text="Video File").grid(row=0, column=0, sticky="w", pady=2)
        self.video_entry = ttk.Entry(controls_frame, textvariable=self.video_var, width=60)
        self.video_entry.grid(row=0, column=1, sticky="ew", pady=2)
        self.video_entry.drop_target_register(DND_FILES)
        self.video_entry.dnd_bind("<<Drop>>", self.on_drop)
        ttk.Button(controls_frame, text="Browse", command=self.select_video).grid(row=0, column=2, padx=(8, 0), pady=2)

        ttk.Label(controls_frame, text="Output Folder").grid(row=1, column=0, sticky="w", pady=2)
        ttk.Entry(controls_frame, textvariable=self.output_var, width=60).grid(row=1, column=1, sticky="ew", pady=2)
        ttk.Button(controls_frame, text="Browse", command=self.select_output).grid(row=1, column=2, padx=(8, 0), pady=2)

        ttk.Label(controls_frame, text="Rows").grid(row=2, column=0, sticky="w", pady=2)
        ttk.Spinbox(controls_frame, from_=1, to=20, textvariable=self.rows_var, width=6).grid(row=2, column=1, sticky="w", pady=2)
        ttk.Label(controls_frame, text="Cols").grid(row=2, column=2, sticky="w", padx=(8, 0), pady=2)
        ttk.Spinbox(controls_frame, from_=1, to=20, textvariable=self.cols_var, width=6).grid(row=2, column=2, sticky="e", pady=2)

        ttk.Label(controls_frame, text="Actions").grid(row=3, column=0, sticky="w", pady=(10, 2))
        actions_frame = ttk.Frame(controls_frame)
        actions_frame.grid(row=3, column=1, columnspan=2, sticky="w", pady=(10, 2))
        ttk.Button(actions_frame, text="Generate", command=self.start_generation).grid(row=0, column=0, padx=(0, 4))
        self.save_button = ttk.Button(actions_frame, text="Save", command=self.save_preview, state="disabled")
        self.save_button.grid(row=0, column=1, padx=(0, 4))
        ttk.Button(actions_frame, text="Reset", command=self.reset_form).grid(row=0, column=2)

        ttk.Separator(controls_frame, orient="horizontal").grid(row=4, column=0, columnspan=3, sticky="ew", pady=10)

        self.progress = ttk.Progressbar(controls_frame, length=260)
        self.progress.grid(row=5, column=0, columnspan=3, sticky="ew", pady=2)

        self.status = ttk.Label(controls_frame, text="Ready")
        self.status.grid(row=6, column=0, columnspan=3, sticky="w", pady=(6, 2))

        self.stats_label = ttk.Label(controls_frame, text="Contact preview stats: none")
        self.stats_label.grid(row=7, column=0, columnspan=3, sticky="w", pady=2)

        self.sheet_preview_frame = ttk.LabelFrame(contact_container, text="Contact Sheet Preview", width=380, height=580)
        self.sheet_preview_frame.grid(row=0, column=1, sticky="nsew")
        self.sheet_preview_frame.grid_propagate(False)
        self.sheet_preview = ttk.Label(self.sheet_preview_frame)
        self.sheet_preview.pack(expand=True)

        cover_container = ttk.Frame(cover_tab)
        cover_container.pack(fill="both", expand=True, padx=10, pady=10)
        cover_container.columnconfigure(0, weight=0)
        cover_container.columnconfigure(1, weight=1)
        cover_container.rowconfigure(0, weight=1)

        cover_controls = ttk.LabelFrame(cover_container, text="Cover Creator Settings", padding=10)
        cover_controls.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=0)
        cover_controls.columnconfigure(1, weight=1)

        ttk.Label(cover_controls, text="Video File").grid(row=0, column=0, sticky="w", pady=2)
        ttk.Entry(cover_controls, textvariable=self.video_var, width=60).grid(row=0, column=1, sticky="ew", pady=2)
        ttk.Button(cover_controls, text="Browse", command=self.select_video).grid(row=0, column=2, padx=(8, 0), pady=2)

        ttk.Label(cover_controls, text="Output Folder").grid(row=1, column=0, sticky="w", pady=2)
        ttk.Entry(cover_controls, textvariable=self.output_var, width=60).grid(row=1, column=1, sticky="ew", pady=2)
        ttk.Button(cover_controls, text="Browse", command=self.select_output).grid(row=1, column=2, padx=(8, 0), pady=2)

        ttk.Button(cover_controls, text="Generate Snapshots", command=self.start_generation).grid(row=2, column=0, sticky="w", pady=(8, 2))
        ttk.Label(cover_controls, text="Snapshot").grid(row=2, column=1, sticky="w", pady=(8, 2))
        self.snapshot_cb = ttk.Combobox(cover_controls, textvariable=self.snapshot_var, values=[], state="readonly", width=25)
        self.snapshot_cb.grid(row=2, column=2, pady=(8, 2))
        self.snapshot_cb.bind("<<ComboboxSelected>>", lambda event: self.on_snapshot_selected())

        ttk.Separator(cover_controls, orient="horizontal").grid(row=3, column=0, columnspan=3, sticky="ew", pady=10)

        ttk.Label(cover_controls, text="Cover Layout").grid(row=4, column=0, sticky="w", pady=2)
        self.layout_cb = ttk.Combobox(cover_controls, values=["Center Title", "Top Banner", "Bottom Banner"], state="readonly")
        self.layout_cb.current(0)
        self.layout_cb.grid(row=4, column=1, columnspan=2, sticky="ew", pady=2)

        ttk.Label(cover_controls, text="Title").grid(row=5, column=0, sticky="w", pady=2)
        self.title_var = tk.StringVar()
        ttk.Entry(cover_controls, textvariable=self.title_var, width=60).grid(row=5, column=1, columnspan=2, sticky="ew", pady=2)

        ttk.Label(cover_controls, text="Subtitle").grid(row=6, column=0, sticky="w", pady=2)
        self.subtitle_var = tk.StringVar()
        ttk.Entry(cover_controls, textvariable=self.subtitle_var, width=60).grid(row=6, column=1, columnspan=2, sticky="ew", pady=2)

        ttk.Label(cover_controls, text="Title Size").grid(row=7, column=0, sticky="w", pady=2)
        self.title_size = tk.IntVar(value=48)
        self.title_size.trace_add("write", lambda *args: self._cover_style_changed())
        ttk.Spinbox(cover_controls, from_=8, to=200, textvariable=self.title_size, width=6).grid(row=7, column=1, sticky="w", pady=2)

        ttk.Label(cover_controls, text="Subtitle Size").grid(row=8, column=0, sticky="w", pady=2)
        self.subtitle_size = tk.IntVar(value=24)
        self.subtitle_size.trace_add("write", lambda *args: self._cover_style_changed())
        ttk.Spinbox(cover_controls, from_=8, to=200, textvariable=self.subtitle_size, width=6).grid(row=8, column=1, sticky="w", pady=2)

        ttk.Label(cover_controls, text="Font Color").grid(row=9, column=0, sticky="w", pady=2)
        ttk.Entry(cover_controls, textvariable=self.font_color_var, width=20).grid(row=9, column=1, sticky="w", pady=2)
        ttk.Button(cover_controls, text="Choose Color", command=self.choose_font_color).grid(row=9, column=2, padx=(8, 0), pady=2)
        self.color_swatch = tk.Label(cover_controls, width=3, background=self.font_color_var.get(), relief="groove", borderwidth=1)
        self.color_swatch.grid(row=9, column=3, padx=(8, 0), pady=2)

        self.font_sample = ttk.Label(cover_controls, text="Font sample", foreground=self.font_color_var.get(), font=self.cover_sample_font)
        self.font_sample.grid(row=10, column=0, columnspan=4, sticky="w", pady=(8, 10))

        actions_frame = ttk.Frame(cover_controls)
        actions_frame.grid(row=11, column=0, columnspan=4, sticky="w", pady=(0, 2))
        ttk.Button(actions_frame, text="Preview Cover", command=self.compose_cover_preview).grid(row=0, column=0, padx=(0, 4))
        self.reset_cover_button = ttk.Button(actions_frame, text="Reset", command=self.reset_cover_tab)
        self.reset_cover_button.grid(row=0, column=1, padx=(0, 4))
        self.save_cover_button = ttk.Button(actions_frame, text="Save Cover Image", command=self.save_cover, state="disabled")
        self.save_cover_button.grid(row=0, column=2)

        self.cover_preview_frame = ttk.LabelFrame(cover_container, text="Cover Preview", width=380, height=580)
        self.cover_preview_frame.grid(row=0, column=1, sticky="nsew")
        self.cover_preview_frame.grid_propagate(False)
        self.cover_preview = ttk.Label(self.cover_preview_frame)
        self.cover_preview.pack(expand=True)

        self.cover_stats_label = ttk.Label(self.cover_preview_frame, text="Cover preview stats: none")
        self.cover_stats_label.pack(pady=(6, 0))

    def on_drop(self, event):

        self.video_var.set(
            event.data.strip("{}")
        )

    def select_video(self):

        path = filedialog.askopenfilename()

        if path:
            self.video_var.set(path)

    def select_output(self):

        folder = filedialog.askdirectory()

        if folder:
            self.output_var.set(folder)

    def start_generation(self):

        video = self.video_var.get().strip()

        if not video:
            messagebox.showerror(
                "Missing video file",
                "Please select a video file before generating."
            )
            return

        self.snapshot_paths = []
        self.snapshot_var.set("")
        self.root.after(0, self.update_snapshot_selector)

        if not os.path.exists(video):
            messagebox.showerror(
                "Video file not found",
                "The selected video file does not exist."
            )
            return

        if not os.path.isfile(video):
            messagebox.showerror(
                "Invalid video file",
                "The selected video path must be a file."
            )
            return

        threading.Thread(
            target=self.generate,
            daemon=True
        ).start()

    def generate(self):

        video = self.video_var.get().strip()

        if not os.path.exists(video) or not os.path.isfile(video):
            return

        name = os.path.splitext(
            os.path.basename(video)
        )[0]

        self.preview_file = os.path.join(
            tempfile.gettempdir(),
            f"{name}_preview.jpg"
        )

        generate_sheet(
            video,
            self.preview_file,
            self.rows_var.get(),
            self.cols_var.get(),
            self.update_progress,
            self.update_status,
            frame_callback=self._collect_snapshot
        )

        self.show_preview(self.preview_file, self.sheet_preview)
        self.update_preview_stats(self.preview_file, self.stats_label)
        self.root.after(0, self.update_snapshot_selector)
        self.root.after(
            0,
            lambda:
            self.save_button.configure(
                state="normal"
            )
        )

    def update_progress(self, value):

        self.root.after(
            0,
            lambda:
            self.progress.configure(
                value=value
            )
        )

    def update_status(self, text):

        self.root.after(
            0,
            lambda:
            self.status.configure(
                text=text
            )
        )

    def show_preview(self, image_file, preview_widget):

        try:
            img = Image.open(image_file)
        except Exception as exc:
            self.update_status(f"Preview failed: {exc}")
            return

        img.thumbnail((380, 580), Image.LANCZOS)

        photo = ImageTk.PhotoImage(img)

        self.root.after(
            0,
            lambda:
            preview_widget.configure(
                image=photo
            )
        )

        preview_widget.image = photo

    def update_preview_stats(self, image_file, stats_label=None):
        if stats_label is None:
            stats_label = self.stats_label

        if not image_file or not os.path.exists(image_file):
            stats = "Preview stats: none"
        else:
            try:
                with Image.open(image_file) as img:
                    width, height = img.size

                file_size = os.path.getsize(image_file)
                kb_size = file_size / 1024

                stats = (
                    f"Preview image: {width}x{height}, "
                    f"{kb_size:.1f} KB"
                )
            except Exception:
                stats = "Preview stats unavailable"

        self.root.after(
            0,
            lambda:
            stats_label.configure(
                text=stats
            )
        )

    def on_snapshot_selected(self):

        index = self.snapshot_cb.current()

        if index >= 0 and index < len(self.snapshot_paths):
            self.show_preview(self.snapshot_paths[index], self.cover_preview)
            self.update_preview_stats(self.snapshot_paths[index], self.cover_stats_label)

    def update_snapshot_selector(self):

        values = [f"Snapshot {i+1}" for i in range(len(self.snapshot_paths))]
        self.snapshot_cb.configure(values=values)

        if values:
            if not self.snapshot_var.get() or self.snapshot_var.get() not in values:
                self.snapshot_var.set(values[0])
            self.on_snapshot_selected()
        else:
            self.snapshot_var.set("")

    def _collect_snapshot(self, path):

        self.snapshot_paths.append(path)

    def save_preview(self):

        if not self.preview_file or not os.path.exists(self.preview_file):
            messagebox.showerror(
                "No preview",
                "Generate a preview before saving."
            )
            return

        output = self.output_var.get().strip()

        if not output:
            messagebox.showerror(
                "Missing output folder",
                "Please select an output folder before saving."
            )
            return

        if not os.path.isdir(output):
            messagebox.showerror(
                "Invalid output folder",
                "The selected output folder does not exist."
            )
            return

        name = os.path.splitext(
            os.path.basename(
                self.video_var.get().strip()
            )
        )[0]

        output_file = os.path.join(
            output,
            f"{name}_csheet.jpg"
        )

        try:
            shutil.copy2(self.preview_file, output_file)
        except Exception as exc:
            messagebox.showerror(
                "Save failed",
                f"Could not save the image: {exc}"
            )
            return

        messagebox.showinfo(
            "Saved",
            f"Saved preview to:\n{output_file}"
        )
        self.update_status("Saved preview")

    def choose_font_color(self):

        chosen = colorchooser.askcolor(color=self.font_color_var.get(), title="Choose font color")

        if chosen and chosen[1]:
            self.font_color_var.set(chosen[1])
            self._cover_style_changed()

    def _cover_style_changed(self):

        self.cover_sample_font.configure(
            size=self.title_size.get()
        )

        self.font_sample.configure(
            foreground=self.font_color_var.get(),
            text=f"Sample Title {self.title_size.get()} / Subtitle {self.subtitle_size.get()}"
        )
        self.color_swatch.configure(
            background=self.font_color_var.get()
        )

        if self.cover_preview_file and os.path.exists(self.cover_preview_file):
            self.compose_cover_preview()

    def reset_cover_tab(self):

        self.title_var.set("")
        self.subtitle_var.set("")
        self.title_size.set(48)
        self.subtitle_size.set(24)
        self.font_color_var.set("white")
        self.layout_cb.current(0)
        self.cover_sample_font.configure(size=48)
        self.font_sample.configure(
            foreground=self.font_color_var.get(),
            text="Font sample",
            font=self.cover_sample_font
        )
        self.color_swatch.configure(background=self.font_color_var.get())
        self.save_cover_button.configure(state="disabled")
        self.cover_preview_file = None
        self.cover_preview.configure(image="")
        self.cover_preview.image = None
        self.update_preview_stats("", self.cover_stats_label)
        self.update_status("Ready")

    def compose_cover_preview(self):

        if not self.preview_file or not os.path.exists(self.preview_file):
            messagebox.showerror(
                "No snapshots",
                "Generate snapshots first by clicking 'Generate' or 'Generate Snapshots'."
            )
            return

        start_file = self.preview_file
        if self.snapshot_paths and self.snapshot_cb.current() >= 0:
            selected = self.snapshot_cb.current()
            if selected < len(self.snapshot_paths):
                start_file = self.snapshot_paths[selected]

        try:
            with Image.open(start_file) as base:
                cover = base.copy().convert("RGB")

            # Force the cover image to standard size 380x580
            target_width, target_height = 380, 580
            cover = ImageOps.fit(cover, (target_width, target_height), Image.LANCZOS, centering=(0.5, 0.5))
            w, h = cover.size

            draw = ImageDraw.Draw(cover)

            # helper to compute text size with Pillow compatibility
            def _text_size(d, txt, fnt):
                try:
                    return d.textsize(txt, font=fnt)
                except Exception:
                    try:
                        return fnt.getsize(txt)
                    except Exception:
                        try:
                            bbox = fnt.getbbox(txt)
                            return (bbox[2] - bbox[0], bbox[3] - bbox[1])
                        except Exception:
                            return (0, 0)

            def _load_font(size):
                for font_name in ("arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"):
                    try:
                        return ImageFont.truetype(font_name, size)
                    except Exception:
                        continue
                default_font = ImageFont.load_default()
                return default_font

            def _fit_font(text, desired_size, max_width, max_height=None):
                if not text:
                    return _load_font(desired_size)
                for size in range(desired_size, 7, -1):
                    font = _load_font(size)
                    tw, th = _text_size(draw, text, font)
                    if tw <= max_width and (max_height is None or th <= max_height):
                        return font
                return _load_font(8)

            title = self.title_var.get().strip()
            subtitle = self.subtitle_var.get().strip()
            layout = self.layout_cb.get()
            text_color = self.font_color_var.get() or "white"
            margin = int(w * 0.05)
            max_width = max(w - 2 * margin, 1)

            title_font = _fit_font(title, self.title_size.get(), max_width, int(h * 0.25))
            subtitle_font = _fit_font(subtitle, self.subtitle_size.get(), max_width, int(h * 0.20))

            if layout == "Center Title":
                if title:
                    tw, th = _text_size(draw, title, title_font)
                    draw.text(((w - tw) / 2, h * 0.30), title, font=title_font, fill=text_color)
                if subtitle:
                    sw, sh = _text_size(draw, subtitle, subtitle_font)
                    draw.text(((w - sw) / 2, h * 0.42), subtitle, font=subtitle_font, fill=text_color)

            elif layout == "Top Banner":
                banner_h = int(h * 0.25)
                draw.rectangle([0, 0, w, banner_h], fill=(0, 0, 0))
                if title:
                    tw, th = _text_size(draw, title, title_font)
                    draw.text(((w - tw) / 2, (banner_h - th) / 2), title, font=title_font, fill=text_color)
                if subtitle:
                    sw, sh = _text_size(draw, subtitle, subtitle_font)
                    draw.text(((w - sw) / 2, (banner_h - sh) / 2 + th), subtitle, font=subtitle_font, fill=text_color)

            else:  # Bottom Banner
                banner_h = int(h * 0.25)
                draw.rectangle([0, h - banner_h, w, h], fill=(0, 0, 0))
                if title:
                    tw, th = _text_size(draw, title, title_font)
                    draw.text(((w - tw) / 2, h - banner_h + (banner_h - th) / 2), title, font=title_font, fill=text_color)
                if subtitle:
                    sw, sh = _text_size(draw, subtitle, subtitle_font)
                    draw.text(((w - sw) / 2, h - banner_h + (banner_h - sh) / 2 + th), subtitle, font=subtitle_font, fill=text_color)

            name = os.path.splitext(os.path.basename(self.video_var.get().strip()))[0]
            self.cover_preview_file = os.path.join(tempfile.gettempdir(), f"{name}_cover_preview.jpg")
            cover.save(self.cover_preview_file, quality=95)

            self.show_preview(self.cover_preview_file, self.cover_preview)
            self.update_preview_stats(self.cover_preview_file, self.cover_stats_label)
            self.root.after(0, lambda: self.save_cover_button.configure(state="normal"))

        except Exception as exc:
            messagebox.showerror("Preview failed", f"Could not compose cover preview: {exc}")

    def save_cover(self):

        if not self.cover_preview_file or not os.path.exists(self.cover_preview_file):
            messagebox.showerror(
                "No cover",
                "Generate and preview the cover first before saving."
            )
            return

        output = self.output_var.get().strip()

        if not output:
            messagebox.showerror(
                "Missing output folder",
                "Please select an output folder before saving."
            )
            return

        if not os.path.isdir(output):
            messagebox.showerror(
                "Invalid output folder",
                "The selected output folder does not exist."
            )
            return

        name = os.path.splitext(os.path.basename(self.video_var.get().strip()))[0]
        output_file = os.path.join(output, f"{name}_cover.jpg")

        try:
            shutil.copy2(self.cover_preview_file, output_file)
        except Exception as exc:
            messagebox.showerror("Save failed", f"Could not save the cover image: {exc}")
            return

        messagebox.showinfo("Saved", f"Saved cover to:\n{output_file}")
        self.update_status("Saved cover image")

    def reset_form(self):

        self.video_var.set("")
        self.output_var.set("")
        self.stats_label.configure(
            text="Contact preview stats: none"
        )
        self.status.configure(
            text="Ready"
        )
        self.progress.configure(
            value=0
        )
        self.sheet_preview.configure(
            image=""
        )
        self.sheet_preview.image = None
        self.preview_file = None
        self.save_button.configure(
            state="disabled"
        )

    def on_close(self):

        save_settings({
            "rows": self.rows_var.get(),
            "cols": self.cols_var.get(),
            "format": self.format_var.get(),
            "output_folder": self.output_var.get().strip()
        })
        self.root.destroy()


root = TkinterDnD.Tk()

App(root)

root.mainloop()