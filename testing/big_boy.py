
import time
import wave
from pathlib import Path
from collections import deque

import numpy as np
import sounddevice as sd
import sherpa_onnx
import sentencepiece as spm
import torch

from silero_vad import load_silero_vad, VADIterator
from faster_whisper import WhisperModel


# ==========================================
# CONFIGURATION
# ==========================================

WAKE_WORD = "computer"

SAMPLE_RATE = 16000
CHUNK_SIZE = 512  # Required by Silero VAD at 16 kHz

BUFFER_SECONDS = 2
SILENCE_DURATION = 3000
MAX_RECORD_SECONDS = 15

OUTPUT_FILE = "command.wav"

MODEL_DIR = Path(__file__).parent / (
    "sherpa-onnx-kws-zipformer-gigaspeech-3.3M-2024-01-01"
)


# ==========================================
# AUDIO SAVING
# ==========================================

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

    print(f"Recording saved to {OUTPUT_FILE}")


# ==========================================
# WAKE WORD MODEL
# ==========================================

def create_keyword_spotter():

    tokenizer = spm.SentencePieceProcessor(
        model_file=str(MODEL_DIR / "bpe.model")
    )

    tokens = tokenizer.encode(
        WAKE_WORD.upper(),
        out_type=str
    )

    vocabulary = {
        line.split()[0]
        for line in (MODEL_DIR / "tokens.txt").read_text(
            encoding="utf-8"
        ).splitlines()
        if line.strip()
    }

    for token in tokens:
        if token not in vocabulary:
            raise ValueError(f"Invalid keyword token: {token}")

    keywords_file = MODEL_DIR / "custom_keywords.txt"

    keywords_file.write_text(
        " ".join(tokens) + f" @{WAKE_WORD}\n",
        encoding="utf-8"
    )

    return sherpa_onnx.KeywordSpotter(
        tokens=str(MODEL_DIR / "tokens.txt"),
        encoder=str(
            MODEL_DIR / "encoder-epoch-12-avg-2-chunk-16-left-64.int8.onnx"
        ),
        decoder=str(
            MODEL_DIR / "decoder-epoch-12-avg-2-chunk-16-left-64.int8.onnx"
        ),
        joiner=str(
            MODEL_DIR / "joiner-epoch-12-avg-2-chunk-16-left-64.int8.onnx"
        ),
        keywords_file=str(keywords_file),
        num_threads=1,
        provider="cpu"
    )


# ==========================================
# VAD MODEL
# ==========================================

def create_vad():

    model = load_silero_vad()

    return VADIterator(
        model,
        sampling_rate=SAMPLE_RATE,
        threshold=0.5,
        min_silence_duration_ms=SILENCE_DURATION,
        speech_pad_ms=300
    )


# ==========================================
# WHISPER MODEL
# ==========================================

def create_transcriber():

    print("\nLoading Whisper...")

    start = time.perf_counter()

    model = WhisperModel(
        "base.en",
        device="cpu",
        compute_type="int8",
        cpu_threads=2
    )

    print(f"Whisper loaded in {time.perf_counter() - start:.2f}s")

    return model


def transcribe_command(model):

    print("\nTranscribing command...")

    start = time.perf_counter()

    segments, info = model.transcribe(
        OUTPUT_FILE,
        language="en",
        beam_size=1
    )

    transcript = " ".join(
        segment.text.strip() for segment in segments
    )

    print(f"Recognized command: {transcript}")
    print(
        f"Transcription time: {time.perf_counter() - start:.2f}s"
    )


# ==========================================
# MAIN LISTENING LOOP
# ==========================================

def listen():

    print("Loading wake-word model...")
    spotter = create_keyword_spotter()
    wake_stream = spotter.create_stream()

    print("Loading VAD model...")
    vad_iterator = create_vad()

    print("Loading transcription model...")
    transcriber = create_transcriber()

    buffer = deque(
        maxlen=BUFFER_SECONDS * SAMPLE_RATE // CHUNK_SIZE
    )

    recording = False
    recording_chunks = []
    recording_start = None

    print(f"\nListening for '{WAKE_WORD}'...")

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

            samples = samples.reshape(-1).copy()

            # ----------------------------------
            # RECORDING MODE
            # ----------------------------------

            if recording:

                recording_chunks.append(samples)

                # Run VAD on the current audio chunk
                audio_tensor = torch.from_numpy(samples.copy())
                event = vad_iterator(audio_tensor)

                elapsed = time.perf_counter() - recording_start

                if event and "end" in event:
                    print("Silence detected. Recording stopped.")

                    save_audio(recording_chunks)
                    transcribe_command(transcriber)

                    # Reset all state for next command
                    recording = False
                    recording_chunks = []
                    buffer.clear()

                    vad_iterator.reset_states()
                    spotter.reset_stream(wake_stream)

                    print("\nReady for the next command...")
                    print(f"Listening for '{WAKE_WORD}'...")

                elif elapsed >= MAX_RECORD_SECONDS:
                    print("Maximum recording duration reached.")

                    save_audio(recording_chunks)
                    transcribe_command(transcriber)

                    recording = False
                    recording_chunks = []
                    buffer.clear()

                    vad_iterator.reset_states()
                    spotter.reset_stream(wake_stream)

                    print("\nReady for the next command...")
                    print(f"Listening for '{WAKE_WORD}'...")

                continue

            # ----------------------------------
            # LISTENING MODE
            # ----------------------------------

            buffer.append(samples)

            # Keep VAD updated continuously
            audio_tensor = torch.from_numpy(samples.copy())
            vad_iterator(audio_tensor)

            # Feed wake-word detector
            wake_stream.accept_waveform(
                SAMPLE_RATE,
                samples
            )

            detected = False

            while spotter.is_ready(wake_stream):

                spotter.decode_stream(wake_stream)

                if spotter.get_result(wake_stream):
                    detected = True
                    break

            if detected:

                print(f"\n{WAKE_WORD.capitalize()} activated!")
                print("Recording command...")

                # Preserve audio from before detection
                recording_chunks = list(buffer)

                recording = True
                recording_start = time.perf_counter()


# ==========================================
# PROGRAM ENTRY POINT
# ==========================================

if __name__ == "__main__":

    torch.set_num_threads(1)

    try:
        listen()

    except KeyboardInterrupt:
        print("\nBig Boy stopped.")
