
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
        """
        Record microphone audio for the specified duration.

        Returns:
            A flattened float32 NumPy audio array.
        """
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
