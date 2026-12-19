
import sherpa_onnx
import sounddevice as sd
import sentencepiece as spm
from pathlib import Path
from collections import deque
import numpy as np
import wave

# Configuration
WAKE_WORD = "computer"
SAMPLE_RATE = 16000
CHUNK_SIZE = 1600
BUFFER_SECONDS = 2
RECORD_SECONDS = 5

MODEL_DIR = Path(__file__).parent / (
    "sherpa-onnx-kws-zipformer-gigaspeech-3.3M-2024-01-01"
)


def save_audio(chunks):

    audio = np.concatenate(chunks)

    # Convert float32 audio to 16-bit PCM
    audio = (np.clip(audio, -1, 1) * 32767).astype(np.int16)

    with wave.open("command.wav", "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(SAMPLE_RATE)
        file.writeframes(audio.tobytes())

    print("Recording saved to command.wav")


def create_keyword_spotter():

    tokenizer = spm.SentencePieceProcessor(
        model_file=str(MODEL_DIR / "bpe.model")
    )

    tokens = tokenizer.encode(WAKE_WORD.upper(), out_type=str)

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


def on_activation():
    print(f"\n{WAKE_WORD.capitalize()} activated!")


def listen():

    spotter = create_keyword_spotter()
    stream = spotter.create_stream()

    buffer = deque(
        maxlen=BUFFER_SECONDS * SAMPLE_RATE // CHUNK_SIZE
    )

    print(f"Listening for '{WAKE_WORD}'...")

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32"
    ) as microphone:

        while True:

            samples, overflowed = microphone.read(CHUNK_SIZE)

            if overflowed:
                print("Warning: Audio buffer overflow")

            samples = samples.reshape(-1)

            # Store recent audio
            buffer.append(samples.copy())

            # Feed audio to wake-word detector
            stream.accept_waveform(SAMPLE_RATE, samples)

            detected = False

            while spotter.is_ready(stream):

                spotter.decode_stream(stream)

                if spotter.get_result(stream):
                    detected = True
                    break

            if detected:

                on_activation()

                # Preserve audio captured before detection
                recording = list(buffer)

                print("Recording command...")

                # Capture the next 5 seconds
                for _ in range(
                    RECORD_SECONDS * SAMPLE_RATE // CHUNK_SIZE
                ):

                    samples, overflowed = microphone.read(CHUNK_SIZE)

                    if overflowed:
                        print("Warning: Audio buffer overflow")

                    recording.append(samples.reshape(-1).copy())

                save_audio(recording)

                # Reset detector and buffer for next command
                spotter.reset_stream(stream)
                buffer.clear()

                print("\nReady for the next command...")


if __name__ == "__main__":

    try:
        listen()

    except KeyboardInterrupt:
        print("\nWake word detector stopped.")
