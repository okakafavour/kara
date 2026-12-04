
import io
import json
import subprocess
import sys

import onnxruntime as ort
import soundfile as sf
import kokoro_onnx
from kokoro_onnx import Kokoro


def create_limited_session(model_path):
    """Create an ONNX session with controlled CPU usage."""
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL

    providers = kokoro_onnx.session.resolve_providers()

    return ort.InferenceSession(
        model_path,
        sess_options=options,
        providers=providers,
    )


kokoro_onnx.create_session = create_limited_session


def play_audio(audio_bytes):
    subprocess.run(
        ["aplay", "-q", "-"],
        input=audio_bytes,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )


def speak_with_espeak(message):
    subprocess.run(
        ["espeak-ng", message],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )


def speak_with_kokoro(voice, message):
    audio, sample_rate = voice.create(
        message,
        voice="af_heart",
        speed=1.0,
        lang="en-us",
    )

    buffer = io.BytesIO()

    sf.write(
        buffer,
        audio,
        sample_rate,
        format="WAV",
        subtype="PCM_16",
    )

    play_audio(buffer.getvalue())


def start_piper_worker(python, script, model):
    return subprocess.Popen(
        [str(python), str(script), str(model)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        bufsize=1,
        start_new_session=True,
    )


def speak_with_piper(worker, message):
    worker.stdin.write(json.dumps({"text": message}) + "\n")
    worker.stdin.flush()

    response = worker.stdout.readline()

    if not response:
        raise RuntimeError("Piper worker stopped unexpectedly")

    result = json.loads(response)

    return result.get("ok") is True


def stop_piper_worker(worker):
    if worker is None:
        return

    try:
        if worker.poll() is None:
            if worker.stdin:
                worker.stdin.close()

            worker.wait(timeout=90)

    except (OSError, subprocess.TimeoutExpired):
        try:
            worker.terminate()
            worker.wait(timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            try:
                worker.kill()
            except OSError:
                pass


def main():
    kokoro_model = sys.argv[1]
    kokoro_voices = sys.argv[2]
    piper_python = sys.argv[3]
    piper_script = sys.argv[4]
    piper_model = sys.argv[5]

    kokoro = None
    piper_worker = None

    try:
        try:
            kokoro = Kokoro(kokoro_model, kokoro_voices)
        except Exception as error:
            print(
                f"Kokoro initialization failed: {error}",
                file=sys.stderr,
                flush=True,
            )

        for line in sys.stdin:
            try:
                request = json.loads(line)
                message = request.get("text")

                if not isinstance(message, str) or not message.strip():
                    continue

                spoken = False

                if kokoro is not None:
                    try:
                        speak_with_kokoro(kokoro, message)
                        spoken = True
                    except Exception as error:
                        print(
                            f"Kokoro speech failed: {error}",
                            file=sys.stderr,
                            flush=True,
                        )

                if not spoken:
                    try:
                        if piper_worker is None or piper_worker.poll() is not None:
                            piper_worker = start_piper_worker(
                                piper_python,
                                piper_script,
                                piper_model,
                            )

                        spoken = speak_with_piper(
                            piper_worker,
                            message,
                        )

                    except Exception as error:
                        print(
                            f"Piper fallback failed: {error}",
                            file=sys.stderr,
                            flush=True,
                        )

                        stop_piper_worker(piper_worker)
                        piper_worker = None

                if not spoken:
                    speak_with_espeak(message)

            except (json.JSONDecodeError, TypeError):
                continue

    finally:
        if kokoro is not None:
            kokoro.voices.close()

        stop_piper_worker(piper_worker)


if __name__ == "__main__":
    main()
