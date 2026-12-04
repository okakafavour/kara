
import json
import subprocess
import sys
import wave
import io

from piper import PiperVoice


def main():
    model_path = sys.argv[1]
    config_path = model_path.removesuffix(".onnx") + ".onnx.json"

    try:
        voice = PiperVoice.load(
            model_path,
            config_path=config_path,
            use_cuda=False,
        )
    except Exception as error:
        print(
            f"Piper initialization failed: {error}",
            file=sys.stderr,
            flush=True,
        )
        sys.exit(1)

    # Tell Kara that Piper has finished loading.
    print(json.dumps({"ready": True}), flush=True)

    try:
        for line in sys.stdin:
            try:
                request = json.loads(line)
                message = request.get("text")

                if not isinstance(message, str) or not message.strip():
                    print(json.dumps({"ok": False}), flush=True)
                    continue

                buffer = io.BytesIO()

                with wave.open(buffer, "wb") as wav_file:
                    voice.synthesize_wav(message, wav_file)

                subprocess.run(
                    ["aplay", "-q", "-"],
                    input=buffer.getvalue(),
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=True,
                )

                print(json.dumps({"ok": True}), flush=True)

            except Exception as error:
                print(
                    f"Piper speech failed: {error}",
                    file=sys.stderr,
                    flush=True,
                )
                print(json.dumps({"ok": False}), flush=True)

    finally:
        del voice


if __name__ == "__main__":
    main()
