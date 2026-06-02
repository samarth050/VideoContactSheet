import os
import shutil
import tempfile
import threading
import tkinter as tk

from tkinter import ttk
from tkinter import filedialog
from tkinter import messagebox

from PIL import Image
from PIL import ImageTk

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

        self.build_ui()
        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.on_close
        )

    def build_ui(self):

        top = ttk.Frame(self.root)
        top.pack(fill="x", padx=10, pady=10)

        ttk.Label(
            top,
            text="Video File"
        ).grid(row=0, column=0)

        self.video_entry = ttk.Entry(
            top,
            textvariable=self.video_var,
            width=80
        )

        self.video_entry.grid(
            row=0,
            column=1
        )

        self.video_entry.drop_target_register(
            DND_FILES
        )

        self.video_entry.dnd_bind(
            "<<Drop>>",
            self.on_drop
        )

        ttk.Button(
            top,
            text="Browse",
            command=self.select_video
        ).grid(row=0, column=2)

        ttk.Label(
            top,
            text="Output"
        ).grid(row=1, column=0)

        ttk.Entry(
            top,
            textvariable=self.output_var,
            width=80
        ).grid(row=1, column=1)

        ttk.Button(
            top,
            text="Browse",
            command=self.select_output
        ).grid(row=1, column=2)

        ttk.Label(
            top,
            text="Rows"
        ).grid(row=2, column=0)

        ttk.Spinbox(
            top,
            from_=1,
            to=20,
            textvariable=self.rows_var,
            width=5
        ).grid(row=2, column=1, sticky="w")

        ttk.Label(
            top,
            text="Cols"
        ).grid(row=2, column=1)

        ttk.Spinbox(
            top,
            from_=1,
            to=20,
            textvariable=self.cols_var,
            width=5
        ).grid(row=2, column=1, sticky="e")

        ttk.Button(
            top,
            text="Generate",
            command=self.start_generation
        ).grid(row=3, column=0, sticky="w")

        self.save_button = ttk.Button(
            top,
            text="Save",
            command=self.save_preview,
            state="disabled"
        )
        self.save_button.grid(row=3, column=1)

        ttk.Button(
            top,
            text="Reset",
            command=self.reset_form
        ).grid(row=3, column=2, sticky="e")

        self.progress = ttk.Progressbar(
            top,
            length=500
        )

        self.progress.grid(
            row=4,
            column=1
        )

        self.status = ttk.Label(
            top,
            text="Ready"
        )

        self.status.grid(
            row=5,
            column=1
        )

        self.stats_label = ttk.Label(
            top,
            text="Preview stats: none"
        )

        self.stats_label.grid(
            row=6,
            column=1
        )

        self.preview = ttk.Label(
            self.root
        )

        self.preview.pack(
            expand=True
        )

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
            self.update_status
        )

        self.show_preview(self.preview_file)
        self.update_preview_stats(self.preview_file)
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

    def show_preview(self, image_file):

        img = Image.open(image_file)

        img.thumbnail((900, 600))

        photo = ImageTk.PhotoImage(img)

        self.root.after(
            0,
            lambda:
            self.preview.configure(
                image=photo
            )
        )

        self.preview.image = photo

    def update_preview_stats(self, image_file):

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
            self.stats_label.configure(
                text=stats
            )
        )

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

    def reset_form(self):

        self.video_var.set("")
        self.output_var.set("")
        self.stats_label.configure(
            text="Preview stats: none"
        )
        self.status.configure(
            text="Ready"
        )
        self.progress.configure(
            value=0
        )
        self.preview.configure(
            image=""
        )
        self.preview.image = None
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