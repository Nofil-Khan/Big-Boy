
import sounddevice as sd
import numpy as np
import torch
import wave
import time

from silero_vad import load_silero_vad, VADIterator

# ==============================
# CONFIGURATION
# ==============================

SAMPLE_RATE = 16000
CHUNK_SIZE = 512  # Silero expects 512 samples at 16 kHz

SILENCE_DURATION = 3000  # Stop after 1 second of silence
MAX_RECORD_SECONDS = 15

OUTPUT_FILE = "vad_recording.wav"


# ==============================
# AUDIO SAVING
# ==============================

def save_audio(chunks):

    audio = np.concatenate(chunks)

    audio = (
        np.clip(audio, -1, 1) * 32767
    ).astype(np.int16)

    with wave.open(OUTPUT_FILE, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(SAMPLE_RATE)
        file.writeframes(audio.tobytes())

    duration = len(audio) / SAMPLE_RATE

    print(f"\nRecording saved to {OUTPUT_FILE}")
    print(f"Speech recording duration: {duration:.2f} seconds")


# ==============================
# VAD MODEL
# ==============================

def create_vad():

    print("Loading Silero VAD...")

    model = load_silero_vad()

    vad_iterator = VADIterator(
        model,
        sampling_rate=SAMPLE_RATE,
        threshold=0.5,
        min_silence_duration_ms=SILENCE_DURATION,
        speech_pad_ms=300
    )

    print("VAD loaded successfully!")

    return vad_iterator


# ==============================
# RECORDING
# ==============================

def record_speech(vad_iterator):

    recording = False
    speech_chunks = []

    start_time = None

    print("\nWaiting for speech...")

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        blocksize=CHUNK_SIZE
    ) as microphone:

        while True:

            samples, overflowed = microphone.read(CHUNK_SIZE)

            if overflowed:
                print("Warning: Audio buffer overflow")

            samples = samples.reshape(-1)

            # Convert audio to PyTorch tensor
            audio_tensor = torch.from_numpy(samples.copy())

            # Detect speech activity
            event = vad_iterator(audio_tensor)

            if event and "start" in event:

                recording = True
                start_time = time.perf_counter()

                speech_chunks.append(samples.copy())

                print("Speech detected! Recording...")

            elif recording:

                speech_chunks.append(samples.copy())

                # Stop if recording exceeds maximum duration
                elapsed = time.perf_counter() - start_time

                if elapsed >= MAX_RECORD_SECONDS:
                    print("Maximum recording duration reached.")
                    break

                # Stop when sufficient silence is detected
                if event and "end" in event:
                    print("Silence detected! Recording stopped.")
                    break

    if speech_chunks:
        save_audio(speech_chunks)
    else:
        print("No speech was detected.")

    # Reset VAD state for another experiment
    vad_iterator.reset_states()


# ==============================
# MAIN
# ==============================

if __name__ == "__main__":

    try:

        vad_iterator = create_vad()
        record_speech(vad_iterator)

    except KeyboardInterrupt:
        print("\nVAD test stopped.")

