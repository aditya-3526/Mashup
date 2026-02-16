"""
Mashup - Download YouTube videos of a singer, convert to audio,
trim first Y seconds from each, and merge into a single output file.

Usage:
    python 102303526.py <SingerName> <NumberOfVideos> <AudioDuration> <OutputFileName>
Example:
    python 102303526.py "Sharry Maan" 20 20 102303526-output.mp3
"""

import sys
import os
import shutil
import tempfile
import subprocess
import yt_dlp
import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def validate_args(args):
    """Validate command-line arguments and return parsed values."""
    if len(args) != 5:
        print("Error: Incorrect number of parameters.")
        print()
        print("Usage: python 102303526.py <SingerName> <NumberOfVideos> "
              "<AudioDuration> <OutputFileName>")
        print('Example: python 102303526.py "Sharry Maan" 20 20 '
              "102303526-output.mp3")
        sys.exit(1)

    singer_name = args[1]

    try:
        num_videos = int(args[2])
    except ValueError:
        print(f"Error: NumberOfVideos must be an integer, got '{args[2]}'")
        sys.exit(1)

    try:
        audio_duration = int(args[3])
    except ValueError:
        print(f"Error: AudioDuration must be an integer, got '{args[3]}'")
        sys.exit(1)

    output_file = args[4]

    if num_videos <= 10:
        print(f"Error: NumberOfVideos must be greater than 10, got {num_videos}")
        sys.exit(1)

    if audio_duration <= 20:
        print(f"Error: AudioDuration must be greater than 20, got {audio_duration}")
        sys.exit(1)

    if not singer_name.strip():
        print("Error: SingerName cannot be empty.")
        sys.exit(1)

    # Ensure output file ends with .mp3
    if not output_file.lower().endswith(".mp3"):
        output_file += ".mp3"

    return singer_name, num_videos, audio_duration, output_file


def search_and_download_videos(singer_name, num_videos, download_dir):
    """Search YouTube for singer's videos and download them as audio files."""
    print(f"Searching YouTube for '{singer_name}' songs...")

    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': os.path.join(download_dir, '%(id)s.%(ext)s'),
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'ffmpeg_location': os.path.dirname(FFMPEG),
        'quiet': True,
        'no_warnings': True,
        'noplaylist': True,
    }

    search_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': True,
        'default_search': 'ytsearch',
    }

    video_urls = []
    try:
        with yt_dlp.YoutubeDL(search_opts) as ydl:
            search_query = f"ytsearch{num_videos}:{singer_name} songs"
            result = ydl.extract_info(search_query, download=False)
            if result and 'entries' in result:
                for entry in result['entries']:
                    if entry and 'url' in entry:
                        video_urls.append(entry['url'])
                    elif entry and 'id' in entry:
                        video_urls.append(
                            f"https://www.youtube.com/watch?v={entry['id']}"
                        )
    except Exception as e:
        print(f"Error searching YouTube: {e}")
        sys.exit(1)

    if not video_urls:
        print("Error: No videos found for the given singer name.")
        sys.exit(1)

    print(f"Found {len(video_urls)} videos. Downloading audio...")

    for i, url in enumerate(video_urls, 1):
        try:
            print(f"  Downloading {i}/{len(video_urls)}: {url}")
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
        except Exception as e:
            print(f"  Warning: Failed to download {url}: {e}")
            continue

    # Collect downloaded mp3 files
    downloaded_files = []
    for f in sorted(os.listdir(download_dir)):
        if f.endswith('.mp3'):
            downloaded_files.append(os.path.join(download_dir, f))

    if not downloaded_files:
        print("Error: No audio files were downloaded successfully.")
        sys.exit(1)

    print(f"Successfully downloaded {len(downloaded_files)} audio files.")
    return downloaded_files


def trim_audio(input_path, output_path, duration_seconds):
    """Trim the first Y seconds from an audio file using ffmpeg."""
    cmd = [
        FFMPEG, '-y',
        '-i', input_path,
        '-t', str(duration_seconds),
        '-acodec', 'libmp3lame',
        '-q:a', '2',
        output_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg trim failed: {result.stderr}")


def merge_audios(audio_files, output_file):
    """Merge multiple MP3 files into a single file using ffmpeg concat."""
    # Create a concat list file
    list_file = output_file + ".txt"
    try:
        with open(list_file, 'w') as f:
            for filepath in audio_files:
                # Escape single quotes in file paths
                escaped = filepath.replace("'", "'\\''")
                f.write(f"file '{escaped}'\n")

        cmd = [
            FFMPEG, '-y',
            '-f', 'concat',
            '-safe', '0',
            '-i', list_file,
            '-acodec', 'libmp3lame',
            '-q:a', '2',
            output_file
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"ffmpeg merge failed: {result.stderr}")
    finally:
        if os.path.exists(list_file):
            os.remove(list_file)


def main():
    """Main function — orchestrate the mashup pipeline."""
    singer_name, num_videos, audio_duration, output_file = validate_args(sys.argv)

    # Create a temporary directory for downloads
    temp_dir = tempfile.mkdtemp(prefix="mashup_")
    trimmed_dir = os.path.join(temp_dir, "trimmed")
    os.makedirs(trimmed_dir, exist_ok=True)
    print(f"Using temporary directory: {temp_dir}")

    try:
        # Step 1: Download videos as audio
        audio_files = search_and_download_videos(singer_name, num_videos, temp_dir)

        # Step 2: Trim first Y seconds from each audio
        print(f"Trimming first {audio_duration} seconds from each audio...")
        trimmed_files = []
        for i, filepath in enumerate(audio_files, 1):
            try:
                trimmed_path = os.path.join(trimmed_dir, f"trimmed_{i}.mp3")
                trim_audio(filepath, trimmed_path, audio_duration)
                trimmed_files.append(trimmed_path)
                print(f"  Trimmed {i}/{len(audio_files)}")
            except Exception as e:
                print(f"  Warning: Failed to trim {filepath}: {e}")
                continue

        if not trimmed_files:
            print("Error: No audio files were trimmed successfully.")
            sys.exit(1)

        # Step 3: Merge all trimmed audios
        print(f"Merging {len(trimmed_files)} audio segments...")
        merge_audios(trimmed_files, output_file)

        # Get output file info
        file_size = os.path.getsize(output_file)
        print(f"\nOutput file created: {output_file}")
        print(f"File size: {file_size / 1024:.1f} KB")
        print("\nMashup completed successfully!")

    except KeyboardInterrupt:
        print("\nOperation cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        sys.exit(1)
    finally:
        # Cleanup temporary directory
        try:
            shutil.rmtree(temp_dir)
            print("Temporary files cleaned up.")
        except Exception:
            pass


if __name__ == "__main__":
    main()
