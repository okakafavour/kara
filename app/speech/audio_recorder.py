
from collections import deque
import math

import numpy as np
import sounddevice as sd


class AudioRecorder:
    """Captures audio from the default microphone."""

    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        device=None,
    ):
        self.sample_rate = sample_rate
        self.channels = channels
        self.device = device

    def record(self, duration: float):
        """Record microphone audio for a fixed duration."""
        if duration <= 0:
            raise ValueError("Recording duration must be positive.")

        audio = sd.rec(
            int(duration * self.sample_rate),
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype="float32",
            device=self.device,
        )

        sd.wait()

        return audio.flatten()

    @staticmethod
    def _rms_db(audio):
        """Return audio RMS level in dBFS."""
        rms = np.sqrt(np.mean(np.square(audio)))
        return 20 * np.log10(max(float(rms), 1e-8))

    def record_until_silence(
        self,
        calibration_duration: float = 0.5,
        start_timeout: float = 5.0,
        silence_duration: float = 0.8,
        pre_roll_duration: float = 0.3,
        max_recording_duration: float = 15.0,
        speech_margin_db: float = 8.0,
        chunk_duration: float = 0.1,
    ):
        """
        Record until speech ends.

        The recorder calibrates background noise, waits for speech,
        preserves a short pre-roll, and stops after sustained silence.
        """
        if any(
            value <= 0
            for value in (
                calibration_duration,
                start_timeout,
                silence_duration,
                max_recording_duration,
                chunk_duration,
            )
        ):
            raise ValueError("Recording durations must be positive.")

        if pre_roll_duration < 0:
            raise ValueError("Pre-roll duration cannot be negative.")

        if speech_margin_db <= 0:
            raise ValueError("Speech margin must be positive.")

        frames_per_chunk = int(self.sample_rate * chunk_duration)

        if frames_per_chunk <= 0:
            raise ValueError("Chunk duration is too short.")

        calibration_chunks = math.ceil(
            calibration_duration / chunk_duration
        )
        timeout_chunks = math.ceil(start_timeout / chunk_duration)
        silence_chunks = math.ceil(silence_duration / chunk_duration)
        preroll_chunks = math.ceil(pre_roll_duration / chunk_duration)
        maximum_chunks = math.ceil(
            max_recording_duration / chunk_duration
        )

        audio_chunks = []
        preroll = deque(maxlen=max(1, preroll_chunks))

        with sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype="float32",
            device=self.device,
            blocksize=frames_per_chunk,
        ) as stream:

            # 1. Measure background noise.
            noise_levels = []

            for _ in range(calibration_chunks):
                audio, _ = stream.read(frames_per_chunk)
                audio = audio.flatten()
                noise_levels.append(self._rms_db(audio))

            noise_floor_db = float(np.median(noise_levels))
            speech_threshold_db = noise_floor_db + speech_margin_db

            # 2. Wait for speech while retaining recent audio.
            speech_started = False
            silence_count = 0
            recording_count = 0

            for _ in range(timeout_chunks):
                audio, _ = stream.read(frames_per_chunk)
                audio = audio.flatten()

                level_db = self._rms_db(audio)

                if level_db >= speech_threshold_db:
                    audio_chunks.extend(preroll)
                    audio_chunks.append(audio)

                    speech_started = True
                    recording_count = 1
                    break

                preroll.append(audio)

            if not speech_started:
                return np.array([], dtype=np.float32)

            # 3. Continue until sustained silence or maximum duration.
            while recording_count < maximum_chunks:
                audio, _ = stream.read(frames_per_chunk)
                audio = audio.flatten()

                audio_chunks.append(audio)
                recording_count += 1

                if self._rms_db(audio) < speech_threshold_db:
                    silence_count += 1
                else:
                    silence_count = 0

                if silence_count >= silence_chunks:
                    break

        if not audio_chunks:
            return np.array([], dtype=np.float32)

        return np.concatenate(audio_chunks).astype(np.float32)
