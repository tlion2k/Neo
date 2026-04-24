"""
Captures microphone audio in segments using energy-based VAD.
Yields numpy float32 arrays ready for Whisper transcription.
"""

import numpy as np
import sounddevice as sd
import queue
import threading

SAMPLE_RATE = 16000
CHUNK_DURATION = 0.5        # seconds per chunk fed to VAD
SILENCE_THRESHOLD = 0.01    # RMS energy below this = silence
SILENCE_CHUNKS_TO_FLUSH = 6  # ~3 seconds of silence triggers a flush
MIN_SPEECH_CHUNKS = 2        # ignore segments shorter than this


class Recorder:
    def __init__(self, sample_rate: int = SAMPLE_RATE, device=None):
        self.sample_rate = sample_rate
        self.device = device
        self._q: queue.Queue = queue.Queue()
        self._stop_event = threading.Event()

    def _callback(self, indata, frames, time, status):
        self._q.put(indata.copy())

    def stream(self):
        """
        Generator that yields complete speech segments as float32 numpy arrays.
        Blocks until a segment ends (silence detected).
        """
        chunk_frames = int(self.sample_rate * CHUNK_DURATION)
        buffer = []
        silence_count = 0
        speech_count = 0

        with sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="float32",
            blocksize=chunk_frames,
            device=self.device,
            callback=self._callback,
        ):
            while not self._stop_event.is_set():
                try:
                    chunk = self._q.get(timeout=1.0)
                except queue.Empty:
                    continue

                mono = chunk[:, 0]
                rms = float(np.sqrt(np.mean(mono ** 2)))
                is_speech = rms > SILENCE_THRESHOLD

                if is_speech:
                    buffer.append(mono)
                    speech_count += 1
                    silence_count = 0
                else:
                    if buffer:
                        silence_count += 1
                        buffer.append(mono)  # keep trailing silence for natural endings
                        if silence_count >= SILENCE_CHUNKS_TO_FLUSH:
                            if speech_count >= MIN_SPEECH_CHUNKS:
                                yield np.concatenate(buffer)
                            buffer = []
                            silence_count = 0
                            speech_count = 0

    def stop(self):
        self._stop_event.set()
