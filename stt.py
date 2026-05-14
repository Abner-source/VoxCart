"""
stt.py — Speech-to-Text for Aria (VoxCart Voice Agent)
=========================================================
Phase 3: Records from your microphone and returns transcribed text.

Provider: Google Speech Recognition (free, built into the SpeechRecognition
          library — no API key, no account, no billing required).

How it works
------------
1. Opens your microphone via PyAudio
2. Automatically calibrates for ambient noise (so background noise doesn't
   trigger a false start)
3. Records until you stop talking (silence detection is automatic — no
   push-to-talk needed)
4. Sends the audio to Google's free STT endpoint
5. Returns the transcribed string

Dependencies
------------
    pip install SpeechRecognition PyAudio

Known Windows install issue with PyAudio
-----------------------------------------
`pip install PyAudio` often fails on Windows with:
    "error: Microsoft Visual C++ 14.0 is required"

Fix — run these two commands instead:
    pip install pipwin
    pipwin install pyaudio

If pipwin also fails, download the pre-built wheel manually:
    1. Go to: https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
    2. Download the .whl matching your Python version (e.g. PyAudio-0.2.14-cp311-...)
    3. Run: pip install path\\to\\downloaded.whl

Phase 4 upgrade path
---------------------
For real-time telephony, replace this file with one that streams audio
chunks directly from Twilio/LiveKit to a streaming STT provider
(e.g. Deepgram, Google Cloud Speech streaming, or AssemblyAI).
The listen() interface stays the same — agent.py changes nothing.
"""

import sys
import speech_recognition as sr   # pip install SpeechRecognition

# ============================================================================
# CONFIGURATION
# ============================================================================

# How long to wait for speech to begin before giving up (seconds).
# If the user hasn't said anything in this time, listen() returns "".
LISTEN_TIMEOUT = 8

# Maximum duration of a single utterance (seconds).
# Prevents listen() from hanging if silence detection fails.
PHRASE_TIME_LIMIT = 15

# How long a pause counts as "end of sentence" (seconds).
# 0.8 s feels natural — long enough that you can pause mid-thought,
# short enough that Aria responds promptly.
PAUSE_THRESHOLD = 0.8

# ============================================================================
# MODULE-LEVEL RECOGNIZER — created once, reused every call
# ============================================================================
# Creating a new Recognizer on every listen() call wastes ~50 ms.
# One shared instance is cheaper and holds the ambient noise calibration.

_recognizer = sr.Recognizer()
_recognizer.pause_threshold = PAUSE_THRESHOLD
_recognizer.energy_threshold = 300   # mic sensitivity; auto-adjusted below


# ============================================================================
# PUBLIC API
# ============================================================================

def listen() -> str:
    """
    Record one utterance from the microphone and return the transcribed text.

    Prints "Listening..." before opening the mic so the user knows when to speak.
    Uses Google's free Speech Recognition endpoint — no API key needed.

    Returns
    -------
    str
        The transcribed text, stripped of leading/trailing whitespace.
        Returns an empty string "" if:
          - No speech was detected within LISTEN_TIMEOUT seconds
          - Google could not understand the audio
          - A microphone or network error occurred

    Example
    -------
    >>> from stt import listen
    >>> text = listen()
    Listening...
    >>> print(text)
    "what is your return policy"
    """
    try:
        with sr.Microphone() as source:
            # Calibrate for ambient noise — takes ~1 second.
            # Suppresses background hum, fan noise, etc.
            # We do this every call so it adapts to changing environments.
            _recognizer.adjust_for_ambient_noise(source, duration=0.5)

            print("Listening...")

            # Record until silence or PHRASE_TIME_LIMIT seconds, whichever
            # comes first. timeout= is how long to wait for speech to START.
            audio = _recognizer.listen(
                source,
                timeout=LISTEN_TIMEOUT,
                phrase_time_limit=PHRASE_TIME_LIMIT,
            )

    except sr.WaitTimeoutError:
        # No speech detected within LISTEN_TIMEOUT seconds.
        print("[STT] No speech detected. Try speaking closer to the mic.")
        return ""

    except OSError as e:
        # Microphone not found or permission denied.
        err = str(e)
        if "No Default Input Device Available" in err or "Invalid input device" in err:
            print(
                "[STT ERROR] Microphone not found.\n"
                "  - Make sure a microphone is plugged in.\n"
                "  - Check Windows Settings > Privacy > Microphone — allow access.\n"
                "  - Check Windows Sound Settings > Input and set a default device."
            )
        else:
            print(f"[STT ERROR] Microphone error: {e}")
        return ""

    except Exception as e:
        print(f"[STT ERROR] Could not access microphone: {e}")
        return ""

    # ── Transcribe ────────────────────────────────────────────────────────
    try:
        text = _recognizer.recognize_google(audio, language="en-US")
        return text.strip()

    except sr.UnknownValueError:
        # Audio was recorded but Google couldn't make out the words.
        print("[STT] Could not understand audio. Please speak clearly and try again.")
        return ""

    except sr.RequestError as e:
        # Network error reaching Google's STT endpoint.
        print(f"[STT ERROR] Could not reach Google Speech API: {e}")
        print("  - Check your internet connection.")
        return ""


# ============================================================================
# STANDALONE TEST — run this file directly to verify microphone works
# ============================================================================

if __name__ == "__main__":
    print("=" * 55)
    print("  STT Standalone Test")
    print("  Provider: Google Speech Recognition (no API key)")
    print("=" * 55)
    print()
    print("This will record 3 times. Speak clearly after 'Listening...'")
    print("Press Ctrl+C at any time to stop.")
    print()

    test_prompts = [
        "Say anything — a sentence about the weather, a product name, anything.",
        "Now try mumbling or speaking quietly.",
        "Say 'quit' or just stay silent to test timeout handling.",
    ]

    for i, prompt in enumerate(test_prompts, 1):
        print(f"--- Test {i}/3 ---")
        print(f"Prompt: {prompt}")

        result = listen()

        if result:
            print(f"Heard:  \"{result}\"")
        else:
            print("Heard:  (nothing transcribed)")

        print()

    print("=" * 55)
    print("  Test complete!")
    print()
    print("  What to check:")
    print("  - Did 'Listening...' appear immediately? (mic opened OK)")
    print("  - Was your speech transcribed accurately?")
    print("  - Did silence correctly return an empty string?")
    print()
    print("  If PyAudio failed to install, see the instructions at the")
    print("  top of this file for the Windows wheel workaround.")
    print("=" * 55)
