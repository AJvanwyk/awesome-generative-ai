"""
generate_tutorial_video.py
Generates a tutorial video from scenes (title + narration text).
Outputs: tutorial_video.mp4
"""

import os
import io
import uuid
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import (
    AudioFileClip,
    ImageClip,
    concatenate_videoclips,
    CompositeVideoClip,
    afx
)
import pyttsx3
# Optional: from gtts import gTTS

# ---------- CONFIG ----------
OUTPUT_DIR = "output"
FPS = 24
VIDEO_SIZE = (1280, 720)  # 16:9
FONT_PATH = None  # path to a .ttf file for consistent text rendering, optional
FONT_SIZE_TITLE = 46
FONT_SIZE_BODY = 28
LOGO_PATH = "logo.png"  # optional: include your logo in each card if exists
USE_GTTS = True  # set True to use gTTS (requires internet & gTTS installed)
# ---------------------------

# Example scenes - edit these to match your tutorial script
SCENES = [
    {
        "title": "Intro — NobleStudio",
        "text": "Welcome to NobleStudio. Today I'll show you exactly how to set up a website from scratch: buy a domain, set up hosting, install WordPress, and deliver it to clients.",
        "duration": 12
    },
    {
        "title": "Step 1 — Choose Hosting",
        "text": "Choose a hosting provider such as Hostinger. Use a business plan so you can host multiple client websites and get free SSL and one-click WordPress installs.",
        "duration": 10
    },
    {
        "title": "Step 2 — Buy a Domain",
        "text": "Buy a domain from Namecheap or Hostinger domains. Domains typically cost between ten and fifteen dollars per year.",
        "duration": 8
    },
    {
        "title": "Step 3 — Add Website in Hostinger",
        "text": "Inside Hostinger go to Websites, add a new website, enter the domain and install WordPress with one click.",
        "duration": 8
    },
    {
        "title": "Step 4 — Install Theme & Plugins",
        "text": "Install a lightweight theme like Astra, then install Elementor, WPForms, RankMath, and Click to Chat.",
        "duration": 9
    },
    {
        "title": "Step 5 — Connect Domain (DNS)",
        "text": "Edit the A record to point to your host IP and the CNAME record for www to your domain. Wait a few minutes for DNS propagation.",
        "duration": 10
    },
    {
        "title": "Step 6 — Activate SSL",
        "text": "Activate the free SSL certificate in your hosting dashboard so the lock icon appears in browsers.",
        "duration": 6
    },
    {
        "title": "Step 7 — Deliver the Website",
        "text": "You can keep hosting for recurring income, host for them while they own the domain, or export the site for full transfer.",
        "duration": 10
    },
    {
        "title": "Outro — Start Building",
        "text": "That's it! Build your first client site, charge for the build and monthly maintenance, and scale NobleStudio.",
        "duration": 7
    }
]

# ---------- Helpers ----------
def ensure_dir(path):
    if not os.path.exists(path):
        os.makedirs(path)

def tts_pyttsx3_save(text, out_path):
    """Save TTS using pyttsx3 to an mp3/wav file."""
    engine = pyttsx3.init()
    # Optionally set voice/rate properties:
    try:
        engine.setProperty('rate', 150)  # speaking rate
        # engine.setProperty('voice', 'some-voice-id')  # optional
    except Exception:
        pass

    # pyttsx3 can save to a WAV by using the 'save_to_file' API then runAndWait
    engine.save_to_file(text, out_path)
    engine.runAndWait()

def tts_gtts_save(text, out_path, lang="en"):
    """Save TTS using gTTS (requires internet)."""
    from gtts import gTTS
    t = gTTS(text=text, lang=lang)
    t.save(out_path)

def render_card_image(title, body_lines, size=VIDEO_SIZE, logo_path=None):
    """Create an image with title and body text using Pillow, return path to image file."""
    img = Image.new("RGB", size, color=(18, 18, 18))  # dark bg
    draw = ImageDraw.Draw(img)

    # Load fonts
    if FONT_PATH and os.path.exists(FONT_PATH):
        title_font = ImageFont.truetype(FONT_PATH, FONT_SIZE_TITLE)
        body_font = ImageFont.truetype(FONT_PATH, FONT_SIZE_BODY)
    else:
        # default fonts
        title_font = ImageFont.load_default()
        body_font = ImageFont.load_default()

    padding = 60
    x = padding
    y = padding

    # Title
    # If using default font, scale up by drawing multiple lines or using built-in size
    draw.text((x, y), title, font=title_font, fill=(255, 255, 255))
    y += 60

    # Body lines
    for line in body_lines:
        draw.text((x, y), line, font=body_font, fill=(200, 200, 200))
        y += 36

    # Draw logo bottom-right if available
    if logo_path and os.path.exists(logo_path):
        logo = Image.open(logo_path).convert("RGBA")
        # resize logo to fit
        max_w = 180
        ratio = min(max_w / logo.width, 1.0)
        new_size = (int(logo.width * ratio), int(logo.height * ratio))
        logo = logo.resize(new_size, Image.ANTIALIAS)
        img.paste(logo, (size[0] - new_size[0] - 30, size[1] - new_size[1] - 30), logo)

    out_file = os.path.join(OUTPUT_DIR, f"card_{uuid.uuid4().hex}.png")
    img.save(out_file, "PNG")
    return out_file

def wrap_text(text, max_chars=60):
    """Simple text wrapper returning a list of lines."""
    words = text.split()
    lines = []
    line = ""
    for w in words:
        if len(line) + len(w) + 1 <= max_chars:
            line = (line + " " + w).strip()
        else:
            lines.append(line)
            line = w
    if line:
        lines.append(line)
    return lines

# ---------- Main Pipeline ----------
def create_scene_assets(scenes):
    ensure_dir(OUTPUT_DIR)
    scene_assets = []
    for i, s in enumerate(scenes):
        title = s.get("title", f"Scene {i+1}")
        text = s.get("text", "")
        duration = s.get("duration", max(6, int(len(text.split())/2)))  # fallback duration

        # 1) Generate audio file
        audio_filename = os.path.join(OUTPUT_DIR, f"audio_{i+1}.mp3")
        if USE_GTTS:
            print(f"[TTS] Generating audio (gTTS) for scene {i+1}")
            tts_gtts_save(text, audio_filename)
        else:
            # pyttsx3: produces wav reliably on many systems; save as wav and moviepy will accept
            # pyttsx3 'save_to_file' sometimes produces wav; ensure extension .wav for safety
            if not audio_filename.lower().endswith(".wav"):
                audio_filename = audio_filename.rsplit(".", 1)[0] + ".wav"
            print(f"[TTS] Generating audio (pyttsx3) for scene {i+1} -> {audio_filename}")
            tts_pyttsx3_save(text, audio_filename)

        # 2) Render card image
        lines = wrap_text(text, max_chars=70)
        card_path = render_card_image(title, lines, size=VIDEO_SIZE, logo_path=LOGO_PATH if os.path.exists(LOGO_PATH) else None)

        scene_assets.append({
            "title": title,
            "text": text,
            "duration": duration,
            "audio": audio_filename,
            "image": card_path
        })

    return scene_assets

def build_video(scene_assets, output_filename="tutorial_video.mp4"):
    clips = []
    for idx, a in enumerate(scene_assets):
        print(f"[BUILD] Creating clip for scene {idx+1}: {a['title']}")
        # audio clip
        audio_clip = AudioFileClip(a["audio"])
        # compute video duration: use audio duration or specified duration (use the longer one)
        audio_dur = audio_clip.duration
        target_dur = max(a["duration"], audio_dur)

        # image clip
        img_clip = ImageClip(a["image"]).set_duration(target_dur).set_fps(FPS)

        # set audio (loop audio if shorter)
        if audio_dur < target_dur:
            # loop by concatenating audio or just set audio and let silence play; we'll loop
            audio_clip = afx.audio_loop(audio_clip, duration=target_dur)
        else:
            audio_clip = audio_clip.set_duration(target_dur)

        vid = img_clip.set_audio(audio_clip)

        # add a tiny zoom-in for subtle motion
        vid = vid.fx(afx.audio_fadein, 0.2).fx(afx.audio_fadeout, 0.2)
        clips.append(vid.crossfadein(0.5))

    # concatenate with short crossfade transitions
    final = concatenate_videoclips(clips, method="compose")
    # Add short fadein/out to full video
    final = final.fadein(0.5).fadeout(0.5)
    out_path = os.path.join(OUTPUT_DIR, output_filename)
    print(f"[EXPORT] Writing final video to {out_path} (this may take a while)...")
    final.write_videofile(out_path, fps=FPS, codec="libx264", audio_codec="aac", threads=4, preset="medium")
    print("[DONE] Video exported:", out_path)
    return out_path


if __name__ == "__main__":
    print("Generating assets...")
    assets = create_scene_assets(SCENES)
    create_video = build_video(assets)
    print("All done. Check the output folder.")
