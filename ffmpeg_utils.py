import subprocess
import sys
import json
import tempfile
import cv2

FFMPEG = r"D:\Tools\ffmpeg\bin\ffmpeg.exe"
FFPROBE = r"D:\Tools\ffmpeg\bin\ffprobe.exe"

WIN_SUBPROCESS_KWARGS = {
    "creationflags": subprocess.CREATE_NO_WINDOW
} if sys.platform.startswith("win") else {}


def get_video_info(video_file):

    cmd = [
        FFPROBE,
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_streams",
        "-show_format",
        video_file
    ]

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        **WIN_SUBPROCESS_KWARGS
    )

    data = json.loads(result.stdout)

    stream = next(
        s for s in data["streams"]
        if s["codec_type"] == "video"
    )

    return {
        "width": stream["width"],
        "height": stream["height"],
        "codec": stream.get("codec_name", ""),
        "duration": float(
            data["format"]["duration"]
        )
    }


def extract_frame(video_file, seconds):

    temp_file = tempfile.NamedTemporaryFile(
        suffix=".jpg",
        delete=False
    )

    temp_path = temp_file.name
    temp_file.close()

    cmd = [
        FFMPEG,
        "-y",
        "-ss",
        str(seconds),
        "-i",
        video_file,
        "-frames:v",
        "1",
        temp_path
    ]

    subprocess.run(
        cmd,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        **WIN_SUBPROCESS_KWARGS
    )

    frame = cv2.imread(temp_path)

    return frame