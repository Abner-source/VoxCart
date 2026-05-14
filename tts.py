"""
tts.py — Text-to-Speech for Aria (VoxCart Voice Agent)
=========================================================
Phase 2: Converts Aria's text replies to audio and plays them
         through your laptop speakers.

Provider: gTTS (Google Text-to-Speech)
---------------------------------------
gTTS hits the same engine Google Translate uses for its "listen" button.
No API key, no account, no billing — just internet access.
Free and unlimited for reasonable use.

Tradeoff vs ElevenLabs
-----------------------
Voice quality is slightly more "robotic" than ElevenLabs, but completely
intelligible and professional enough for a portfolio demo.

Phase 4 upgrade path
---------------------
When you reach telephony/real-time streaming, swap this file for one
that uses ElevenLabs paid plan (WebSocket streaming) or Google Cloud TTS.
The speak() interface stays identical — nothing else in the project changes.

Dependencies: gTTS, pygame (both already installed)
No API key required.
"""

import io
import os
import sys
import tempfile
import time

import pygame                   # pip install pygame  (already installed)
from gtts import gTTS           # pip install gTTS    (already installed)
from dotenv import load_dotenv

load_dotenv()

# ============================================================================
# ONE-TIME SETUP — initialise pygame audio once when this module is imported
# ============================================================================

def _init_pygame():
    """Initialise pygame.mixer if it hasn't been already."""
    if not pygame.mixer.get_init():
        pygame.mixer.init(frequency=24000, size=-16, channels=1, buffer=512)

_init_pygame()


# ============================================================================
# INTERNAL HELPER
# ============================================================================

def _play_audio_bytes(audio_bytes: bytes) -> None:
    """
    Write MP3 bytes to a temp file and play synchronously via pygame.
    Blocks until playback is complete, then cleans up the temp file.
    """
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name

    try:
        pygame.mixer.music.load(tmp_path)
        pygame.mixer.music.play()
        # Poll every 100ms — keeps CPU usage negligible
        while pygame.mixer.music.get_busy():
            time.sleep(0.1)
    except KeyboardInterrupt:
        # Ctrl+C during playback: stop audio cleanly, don't crash the agent
        pygame.mixer.music.stop()
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass


# ============================================================================
# PUBLIC API
# ============================================================================

def speak(text: str) -> None:
    """
    Convert text to speech and play it through the default audio output device.

    Uses gTTS (Google Translate TTS engine) — no API key required.
    Blocks until audio finishes playing so the terminal loop stays in sync.

    Parameters
    ----------
    text : str
        The text to speak. Punctuation and natural sentence rhythm are
        handled well by gTTS.

    Example
    -------
    >>> from tts import speak
    >>> speak("Hi! I'm Aria from VoxCart. How can I help you today?")
    """
    # ── Guard: skip empty or whitespace-only strings ─────────────────────
    if not text or not text.strip():
        return

    # ── Strip markdown formatting that sounds bad when spoken ─────────────
    clean_text = (
        text
        .replace("**", "")
        .replace("*", "")
        .replace("__", "")
        .replace("`", "")
        .strip()
    )

    try:
        # Generate speech — gTTS returns MP3 audio bytes
        # lang='en' — English. tld='com' uses the standard Google US voice.
        tts = gTTS(text=clean_text, lang="en", tld="com", slow=False)

        # Write to an in-memory buffer instead of disk (faster)
        audio_buffer = io.BytesIO()
        tts.write_to_fp(audio_buffer)
        audio_bytes = audio_buffer.getvalue()

        if not audio_bytes:
            print("[TTS WARNING] gTTS returned empty audio.", file=sys.stderr)
            return

        _play_audio_bytes(audio_bytes)

    except Exception as e:
        err = str(e)
        if "connection" in err.lower() or "network" in err.lower() or "failed to connect" in err.lower():
            print(
                "[TTS WARNING] No internet connection — could not generate speech. "
                "Continuing in text-only mode.",
                file=sys.stderr,
            )
        else:
            print(f"[TTS ERROR] {err}", file=sys.stderr)


# ============================================================================
# PHASE 4 ADDITION — save audio to a file instead of playing it live
# ============================================================================
# In Phase 1-3, speak() played audio through your speakers in real time.
# In Phase 4, Twilio needs a PUBLIC URL pointing to an audio file.
# generate_audio_file() does the same gTTS synthesis but saves to disk
# instead of playing — server.py uses this to create files Twilio can fetch.
#
# Note: server.py has its own inline version of this logic so tts.py stays
# independent.  This version is here as a reusable utility if you need it.

def generate_audio_file(text: str, filepath: str) -> str:
    """
    Convert text to speech and save as an MP3 file (does NOT play audio).

    Used by server.py so Twilio can fetch the audio via a public URL.
    Returns the filepath on success, raises on failure.

    Parameters
    ----------
    text     : str — the text to convert
    filepath : str — full path where the .mp3 should be saved

    Returns
    -------
    str — the same filepath, confirmed saved
    """
    if not text or not text.strip():
        raise ValueError("generate_audio_file: text must not be empty")

    clean_text = (
        text
        .replace("**", "").replace("*", "")
        .replace("__", "").replace("`", "")
        .strip()
    )

    tts = gTTS(text=clean_text, lang="en", tld="com", slow=False)
    tts.save(filepath)
    return filepath


# ============================================================================
# STANDALONE TEST — run this file directly to verify audio works
# ============================================================================

if __name__ == "__main__":
    print("=" * 55)
    print("  TTS Standalone Test")
    print("  Provider: gTTS (Google Translate TTS — no API key)")
    print("=" * 55)

    test_phrases = [
        "Hi! I'm Aria from VoxCart support.",
        "I can help you track orders, check our return policy, and find products.",
        "Testing one, two, three.",
    ]

    for i, phrase in enumerate(test_phrases, 1):
        print(f"\n[Test {i}/{len(test_phrases)}] Speaking: \"{phrase}\"")
        speak(phrase)
        print(f"  Done")
        time.sleep(0.3)

    print("\n" + "=" * 55)
    print("  Test complete!")
    print("  If you heard all 3 phrases, TTS is working perfectly.")
    print()
    print("  If you heard nothing:")
    print("  1. Check Windows volume mixer — is Python muted?")
    print("  2. Run: python -m pygame.examples.sound  (tests pygame audio)")
    print("  3. Make sure you have an internet connection (gTTS needs it)")
    print("=" * 55)
