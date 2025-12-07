# #!/usr/bin/env python3
# """
# Background voice-to-text typer service
# Continuously listens and types what you say into the active window
# Using OpenAI Whisper API for fast cloud STT.
# """

# import os
# os.environ['ALSA_CARD'] = 'PCH'

# import warnings
# warnings.filterwarnings("ignore", category=DeprecationWarning)

# import sounddevice as sd
# import numpy as np
# import tempfile
# import wave
# import pyautogui
# import time
# import sys
# import getpass
# from pynput import keyboard
# from openai import OpenAI

# def get_openai_api_key():
#     """Resolve OpenAI API key from env, file, or prompt (hidden)."""
#     key = os.getenv("OPENAI_API_KEY")
#     if key:
#         return key

#     try:
#         path = os.path.expanduser("~/.openai_api_key")
#         if os.path.exists(path):
#             with open(path, "r") as fh:
#                 k = fh.read().strip()
#                 if k:
#                     return k
#     except Exception:
#         pass

#     try:
#         k = getpass.getpass("Enter OpenAI API key (input hidden): ").strip()
#         if k:
#             return k
#     except Exception:
#         pass

#     print("OpenAI API key not provided. Set OPENAI_API_KEY or put the key in ~/.openai_api_key")
#     raise SystemExit(1)

# client = OpenAI(api_key=get_openai_api_key())

# class VoiceTyper:
#     def __init__(self):
#         self.is_running = True

#         self.sample_rate = 16000
#         self.duration = 5  

#         print("=" * 60)
#         print("Calibrating microphone... (just ambient noise)")
#         print("=" * 60)
#         time.sleep(1)

#         self.setup_hotkeys()

#     def setup_hotkeys(self):
#         """Keyboard shortcut to quit."""
#         self.listener = keyboard.GlobalHotKeys({
#             '<ctrl>+<shift>+q': self.quit_app
#         })
#         self.listener.start()

#     def quit_app(self):
#         """Quit the application."""
#         print("\nShutting down voice typer...")
#         self.is_running = False
#         self.listener.stop()
#         sys.exit(0)

#     def record_chunk(self):
#         """Record audio chunk from microphone."""
#         print("Listening...")
#         audio = sd.rec(int(self.duration * self.sample_rate),
#                        samplerate=self.sample_rate,
#                        channels=1,
#                        dtype='int16')
#         sd.wait()
#         return audio

#     def transcribe(self, audio_np):
#         """Send audio to Whisper API and get text."""
#         try:
#             # Save chunk to temp WAV file for upload using stdlib 'wave'
#             with tempfile.NamedTemporaryFile(suffix=".wav", delete=True) as f:
#                 # Ensure int16 and flatten channels
#                 audio_int16 = np.asarray(audio_np, dtype=np.int16).flatten()

#                 with wave.open(f.name, "wb") as wf:
#                     wf.setnchannels(1)
#                     wf.setsampwidth(2)  # 16 bits -> 2 bytes
#                     wf.setframerate(self.sample_rate)
#                     wf.writeframes(audio_int16.tobytes())

#                 # Whisper API call
#                 response = client.audio.transcriptions.create(
#                     model="gpt-4o-transcribe",
#                     file=open(f.name, "rb")
#                 )
#                 return response.text

#         except Exception as e:
#             print(f"Whisper API error: {e}")
#             return ""

#     def listen_and_type(self):
#         """Record, transcribe and type."""
#         try:
#             audio = self.record_chunk()
#             text = self.transcribe(audio)

#             if text and text.strip():
#                 print(f"Typing: {text}")
#                 pyautogui.write(text + " ", interval=0.005)

#         except Exception as e:
#             print(f"Error: {e}")
#             time.sleep(1)

#     def run(self):
#         print("=" * 60)
#         print("VOICE TYPER (Whisper API) - Running")
#         print("=" * 60)
#         print("Hotkeys:")
#         print("  Ctrl+Shift+Q : Quit application")
#         print("\nListening continuously...")
#         print("=" * 60)

#         while self.is_running:
#             self.listen_and_type()

# def main():
#     try:
#         typer = VoiceTyper()
#         typer.run()
#     except KeyboardInterrupt:
#         print("\nVoice typer stopped by user")
#     except Exception as e:
#         print(f"\nFatal error: {e}")
#         sys.exit(1)

# if __name__ == "__main__":
#     main()
