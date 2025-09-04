#! /usr/bin/env python3

import sys
from pathlib import Path
import subprocess


def get_ffprobe_chapters(input_file: Path) -> str | None:
    ffprobe_command = [
        "ffprobe",
        "-v",
        "0",
        "-i",
        input_file,
        "-show_chapters",
        "-of",
        "compact=nokey=1",
    ]
    try:
        ffprobe_result = subprocess.run(
            ffprobe_command, capture_output=True, text=True, check=True
        )
        ffprobe_output = ffprobe_result.stdout
    except subprocess.CalledProcessError as e:
        print(f"ffprobe error: {e}")
        print(f"stderror: {e.stderr}")
        return None
    except FileNotFoundError:
        print("Make sure 'ffprobe' is installed")
        return None
    awk_command = [
        "awk",
        "-F",
        "|",
        '{split($5,a, "."); split($7,b,"."); print a[1]"|"b[1]"|"$8}',
    ]
    try:
        awk_result = subprocess.run(
            awk_command,
            input=ffprobe_output,
            capture_output=True,
            text=True,
            check=True,
        )
        return awk_result.stdout
    except subprocess.CalledProcessError as e:
        print(f"Error running awk: {e}")
        print(f"Standard error:\n{e.stderr}")
        return None
    except FileNotFoundError:
        print(
            "Error: awk not found. This command is typically available on Linux/macOS."
        )
        return None


def hms(seconds: int):
    h = seconds // 3600
    remainder = int(seconds) % 3600
    m = remainder // 60
    s = remainder % 60
    return f"{h}:{m}:{s}"


def worker(lines: list[str], basepath, counters):
    if not lines:
        return

    parent_indentation = len(lines[0]) - len(lines[0].lstrip(" "))

    i = 0
    while i < len(lines):
        line = lines[i]
        current_indentation = len(line) - len(line.lstrip(" "))
        start_time, end_time, chap_name = [data.strip() for data in line.split("|")]

        if current_indentation < parent_indentation:
            return

        has_children = False
        if i + 1 < len(lines):
            next_indentation = len(lines[i + 1]) - len(lines[i + 1].lstrip(" "))
            if next_indentation > current_indentation:
                has_children = True

        if current_indentation not in counters:
            counters[current_indentation] = 1
        else:
            counters[current_indentation] += 1
        prefix = f"{counters[current_indentation]:02d}."

        if has_children:
            parent_folder = f"{basepath}/{prefix} {chap_name}"
            j = i + 1
            children = []
            while j < len(lines):
                next_indentation = len(lines[j]) - len(lines[j].lstrip(" "))
                if next_indentation > current_indentation:
                    children.append(lines[j])
                    j += 1
                else:
                    break
            worker(children, parent_folder, {})
            i = j
        else:
            file_name = f"{basepath}/{prefix} {chap_name}{extension}"
            # print(file_name)
            try:
                Path(basepath).mkdir(parents=True, exist_ok=True)
            except Exception as e:
                print(f"Cant create folder {basepath}")
                print(f"Reason: {e}")
                return

            run_ffmpeg(int(start_time), int(end_time), Path(file_name))
            i += 1


def run_ffmpeg(start_time: int, end_time: int, file_name: Path):
    ffmpeg_command = [
        "ffmpeg",
        "-i",
        video_file.resolve(),
        "-ss",
        hms(start_time),
        "-to",
        hms(end_time),
        "-c",
        "copy",
        file_name.resolve(),
    ]
    try:
        ffmpeg_result = subprocess.Popen(
            ffmpeg_command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        return ffmpeg_result.stdout
    except subprocess.CalledProcessError as e:
        print(f"ffmpeg error: {e}")
        print(f"stderror: {e.stderr}")
        return None
    except FileNotFoundError:
        print("Make sure 'ffmpeg' is installed")
        return None


def validate_metadata(video_file: Path, metadata: str | None = None) -> str | None:
    if metadata is not None:
        metadata_path = Path(metadata)
        # Case 1: metadata is a file
        try:
            if metadata_path.exists() and metadata_path.is_file():
                try:
                    with open(metadata_path, "r") as file_content:
                        return file_content.read()
                except Exception as e:
                    print(f"Error: Can't read metadata file: {metadata_path}")
                    print(f"Reason: {e}")
                    return None

        except Exception:
            # Case 2: metadata not a valid file, use it as content
            if len(metadata.strip()) > 0:
                return metadata

        print("Error: The metadata is an empty string or not a valid file path.")
        print("Provide proper metadata")
        return None

    # Case 3: No metadata argument provided. Try to get it from the video file.
    else:
        # Placeholder for the actual ffprobe call
        print("No metadata provided. Attempting to extract from video.")
        ffprobe_result = get_ffprobe_chapters(video_file)  # Mock data

        if not ffprobe_result:
            print(
                f"'{video_file}' has no embedded chapters. Please provide a metadata source."
            )
        return ffprobe_result


if __name__ == "__main__":
    if len(sys.argv) < 2 or len(sys.argv) > 3:
        program = sys.argv[0]
        print("Usage:")
        print("\t", f"{Path(program).name} <VIDEO_FILE> [METADATA]")
        sys.exit(1)

    video_file = Path(sys.argv[1])
    if video_file.exists():
        base_folder = video_file.stem
        extension = video_file.suffix
        try:
            Path(base_folder).mkdir(
                parents=True,
                exist_ok=True,
            )
        except Exception as e:
            print(f"Cant create folder '{base_folder}'")
            print(f"Error: {e}")
            sys.exit(1)

        if len(sys.argv) == 3:
            metadata = validate_metadata(video_file, sys.argv[2])
        else:
            metadata = validate_metadata(video_file)

        if metadata:
            lines = [line for line in metadata.split("\n") if len(line.strip()) != 0]
            worker(lines, base_folder, {})
    else:
        print(f"no such file: {video_file.name}")
        sys.exit(1)
