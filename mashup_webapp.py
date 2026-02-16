"""
Mashup Web App — Streamlit-based web service for the YouTube audio mashup.

Run with:
    streamlit run mashup_webapp.py
"""

import streamlit as st
import os
import re
import shutil
import tempfile
import zipfile
import subprocess
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email import encoders
import yt_dlp
import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def validate_email(email):
    """Validate email format using regex."""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def search_and_download(singer_name, num_videos, download_dir, progress_bar,
                        status_text):
    """Search YouTube and download audio files."""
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

    # Search for videos
    status_text.text(f"🔍 Searching YouTube for '{singer_name}' songs...")
    video_urls = []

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

    if not video_urls:
        raise ValueError("No videos found for the given singer name.")

    # Download videos
    for i, url in enumerate(video_urls):
        status_text.text(f"⬇️ Downloading audio {i+1}/{len(video_urls)}...")
        progress_bar.progress((i + 1) / len(video_urls) * 0.5)
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
        except Exception as e:
            st.warning(f"Skipped video {i+1}: {e}")
            continue

    downloaded_files = []
    for f in sorted(os.listdir(download_dir)):
        if f.endswith('.mp3'):
            downloaded_files.append(os.path.join(download_dir, f))

    if not downloaded_files:
        raise ValueError("No audio files were downloaded successfully.")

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
    list_file = output_file + ".txt"
    try:
        with open(list_file, 'w') as f:
            for filepath in audio_files:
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


def trim_and_merge(audio_files, duration_seconds, output_path, progress_bar,
                   status_text):
    """Trim and merge audio files."""
    trimmed_dir = os.path.join(os.path.dirname(output_path), "trimmed")
    os.makedirs(trimmed_dir, exist_ok=True)

    trimmed_files = []
    for i, filepath in enumerate(audio_files):
        status_text.text(f"✂️ Trimming audio {i+1}/{len(audio_files)}...")
        progress_bar.progress(0.5 + (i + 1) / len(audio_files) * 0.3)
        try:
            trimmed_path = os.path.join(trimmed_dir, f"trimmed_{i+1}.mp3")
            trim_audio(filepath, trimmed_path, duration_seconds)
            trimmed_files.append(trimmed_path)
        except Exception as e:
            st.warning(f"Skipped file {i+1}: {e}")
            continue

    if not trimmed_files:
        raise ValueError("No audio segments were processed successfully.")

    status_text.text("🔗 Merging audio segments...")
    progress_bar.progress(0.85)

    merge_audios(trimmed_files, output_path)
    progress_bar.progress(0.9)

    return output_path


def create_zip(mp3_path, zip_path):
    """Create a ZIP file containing the MP3."""
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.write(mp3_path, os.path.basename(mp3_path))
    return zip_path


def send_email(receiver_email, zip_path, singer_name, sender_email,
               sender_password):
    """Send the ZIP file via email using SMTP."""
    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = receiver_email
    msg['Subject'] = f"Mashup Result - {singer_name}"

    body = (
        f"Hello!\n\n"
        f"Your mashup for '{singer_name}' is ready.\n"
        f"Please find the result attached as a ZIP file.\n\n"
        f"Regards,\nMashup Service"
    )
    msg.attach(MIMEText(body, 'plain'))

    with open(zip_path, 'rb') as f:
        part = MIMEBase('application', 'octet-stream')
        part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header(
            'Content-Disposition',
            f'attachment; filename={os.path.basename(zip_path)}'
        )
        msg.attach(part)

    with smtplib.SMTP('smtp.gmail.com', 587) as server:
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)


# ─── Streamlit UI ───────────────────────────────────────────────────────────

st.set_page_config(page_title="Mashup Web App", page_icon="🎵", layout="centered")

st.title("🎵 YouTube Audio Mashup")
st.markdown(
    "Download songs from YouTube, trim them, and merge into a single mashup file. "
    "The result will be emailed to you as a ZIP!"
)

st.divider()

with st.form("mashup_form"):
    singer_name = st.text_input(
        "🎤 Singer Name",
        placeholder="e.g. Sharry Maan"
    )
    num_videos = st.number_input(
        "🎬 Number of Videos",
        min_value=11, max_value=50, value=15, step=1
    )
    duration = st.number_input(
        "⏱️ Duration per clip (seconds)",
        min_value=21, max_value=120, value=25, step=1
    )
    receiver_email = st.text_input(
        "📧 Your Email Address",
        placeholder="e.g. yourname@gmail.com"
    )

    st.divider()
    st.markdown("**Sender Email Settings** *(Gmail with App Password)*")
    col1, col2 = st.columns(2)
    with col1:
        sender_email = st.text_input(
            "Sender Gmail",
            placeholder="mashup.service@gmail.com"
        )
    with col2:
        sender_password = st.text_input(
            "App Password",
            type="password",
            placeholder="xxxx xxxx xxxx xxxx"
        )

    submitted = st.form_submit_button("🚀 Create Mashup & Send Email")

if submitted:
    errors = []
    if not singer_name.strip():
        errors.append("Singer name cannot be empty.")
    if not receiver_email.strip() or not validate_email(receiver_email):
        errors.append("Please enter a valid email address.")
    if not sender_email.strip() or not validate_email(sender_email):
        errors.append("Please enter a valid sender Gmail address.")
    if not sender_password.strip():
        errors.append("Please enter the sender App Password.")

    if errors:
        for err in errors:
            st.error(err)
    else:
        progress_bar = st.progress(0)
        status_text = st.empty()
        temp_dir = tempfile.mkdtemp(prefix="mashup_web_")

        try:
            # Step 1: Download
            audio_files = search_and_download(
                singer_name, num_videos, temp_dir, progress_bar, status_text
            )

            # Step 2: Trim & Merge
            mp3_path = os.path.join(temp_dir, "mashup_output.mp3")
            trim_and_merge(
                audio_files, duration, mp3_path, progress_bar, status_text
            )

            # Step 3: Create ZIP
            status_text.text("📦 Creating ZIP file...")
            zip_path = os.path.join(temp_dir, "mashup_output.zip")
            create_zip(mp3_path, zip_path)
            progress_bar.progress(0.95)

            # Step 4: Send Email
            status_text.text(f"📧 Sending email to {receiver_email}...")
            send_email(
                receiver_email, zip_path, singer_name,
                sender_email, sender_password
            )
            progress_bar.progress(1.0)

            status_text.text("")
            st.success(
                f"✅ Mashup created and sent to **{receiver_email}** successfully!"
            )
            st.balloons()

        except Exception as e:
            st.error(f"❌ An error occurred: {e}")
        finally:
            try:
                shutil.rmtree(temp_dir)
            except Exception:
                pass
