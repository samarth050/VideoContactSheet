import os
import cv2
import tkinter as tk

from tkinter import filedialog
from tkinter import ttk
from tkinter import messagebox

from PIL import Image
from PIL import ImageTk
from PIL import ImageDraw
from PIL import ImageFont


class VideoContactSheetApp:

    def __init__(self, root):

        self.root = root
        self.root.title("Video Contact Sheet Generator")
        self.root.geometry("700x250")

        self.video_path = tk.StringVar()

        self.create_widgets()

    def create_widgets(self):

        frame = ttk.Frame(self.root, padding=10)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame,
            text="Video File:"
        ).grid(row=0, column=0, sticky="w")

        ttk.Entry(
            frame,
            textvariable=self.video_path,
            width=60
        ).grid(row=0, column=1, padx=5)

        ttk.Button(
            frame,
            text="Browse",
            command=self.browse_video
        ).grid(row=0, column=2)

        ttk.Button(
            frame,
            text="Generate Contact Sheet",
            command=self.generate_contact_sheet
        ).grid(
            row=1,
            column=1,
            pady=20
        )

        self.status_label = ttk.Label(
            frame,
            text="Ready"
        )

        self.status_label.grid(
            row=2,
            column=1
        )

    def browse_video(self):

        filename = filedialog.askopenfilename(
            filetypes=[
                ("Video Files",
                 "*.mp4 *.mkv *.avi *.mov *.wmv")
            ]
        )

        if filename:
            self.video_path.set(filename)

    def update_status(self, text):

        self.status_label.config(text=text)
        self.root.update()

    def generate_contact_sheet(self):

        video_file = self.video_path.get()

        if not os.path.exists(video_file):

            messagebox.showerror(
                "Error",
                "Please select a valid video file."
            )

            return

        try:

            self.update_status(
                "Opening video..."
            )

            cap = cv2.VideoCapture(video_file)

            total_frames = int(
                cap.get(
                    cv2.CAP_PROP_FRAME_COUNT
                )
            )

            fps = cap.get(
                cv2.CAP_PROP_FPS
            )

            duration = total_frames / fps

            rows = 5
            cols = 3

            total_snapshots = rows * cols

            positions = []

            for i in range(total_snapshots):

                pos = int(
                    total_frames *
                    (i + 1) /
                    (total_snapshots + 1)
                )

                positions.append(pos)

            thumb_width = 320
            thumb_height = 180

            sheet_width = cols * thumb_width
            sheet_height = rows * thumb_height

            sheet = Image.new(
                "RGB",
                (sheet_width, sheet_height),
                "black"
            )

            for index, frame_number in enumerate(positions):

                self.update_status(
                    f"Extracting frame "
                    f"{index + 1}/{total_snapshots}"
                )

                cap.set(
                    cv2.CAP_PROP_POS_FRAMES,
                    frame_number
                )

                success, frame = cap.read()

                if not success:
                    continue

                frame = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2RGB
                )

                img = Image.fromarray(frame)

                img.thumbnail(
                    (
                        thumb_width,
                        thumb_height
                    )
                )

                x = (
                    index % cols
                ) * thumb_width

                y = (
                    index // cols
                ) * thumb_height

                paste_x = x + (
                    thumb_width -
                    img.width
                ) // 2

                paste_y = y + (
                    thumb_height -
                    img.height
                ) // 2

                sheet.paste(
                    img,
                    (
                        paste_x,
                        paste_y
                    )
                )

                draw = ImageDraw.Draw(sheet)

                timestamp_seconds = (
                    frame_number / fps
                )

                hrs = int(
                    timestamp_seconds // 3600
                )

                mins = int(
                    (
                        timestamp_seconds %
                        3600
                    ) // 60
                )

                secs = int(
                    timestamp_seconds % 60
                )

                timestamp = (
                    f"{hrs:02}:{mins:02}:{secs:02}"
                )

                draw.rectangle(
                    [
                        x,
                        y + thumb_height - 22,
                        x + 100,
                        y + thumb_height
                    ],
                    fill="black"
                )

                draw.text(
                    (
                        x + 5,
                        y + thumb_height - 20
                    ),
                    timestamp,
                    fill="white"
                )

            cap.release()

            video_name = os.path.splitext(
                os.path.basename(video_file)
            )[0]

            output_file = os.path.join(
                os.path.dirname(video_file),
                video_name + "_csheet.jpg"
            )

            self.update_status(
                "Saving image..."
            )

            sheet.save(
                output_file,
                quality=95
            )

            self.update_status(
                "Completed"
            )

            messagebox.showinfo(
                "Success",
                f"Contact sheet saved:\n\n"
                f"{output_file}"
            )

        except Exception as ex:

            messagebox.showerror(
                "Error",
                str(ex)
            )


def main():

    root = tk.Tk()

    app = VideoContactSheetApp(root)

    root.mainloop()


if __name__ == "__main__":
    main()