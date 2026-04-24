"""
Whisper-based transcription engine.
Loads model once; transcribes numpy float32 audio arrays.
"""

import whisper
import numpy as np
from typing import Literal

ModelSize = Literal["tiny", "base", "small", "medium", "large"]


class Transcriber:
    def __init__(self, model_size: ModelSize = "base", language: str | None = None):
        """
        language=None lets Whisper auto-detect. Pass "es" to force Spanish,
        "en" for English, etc.
        """
        print(f"[NEOSPEAK] Loading Whisper model '{model_size}'...")
        self.model = whisper.load_model(model_size)
        self.language = language
        print("[NEOSPEAK] Model ready.")

    def transcribe(self, audio: np.ndarray) -> str:
        """
        audio: float32 numpy array at 16 kHz (mono).
        Returns the transcribed text string.
        """
        options: dict = {"fp16": False}
        if self.language:
            options["language"] = self.language

        result = self.model.transcribe(audio, **options)
        text: str = result["text"].strip()
        return text
