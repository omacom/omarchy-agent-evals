"""Exchange evaluator requests with a subscription judge on the credential side."""

from itertools import count
import json
from pathlib import Path
import shutil
import time

from control_inputs import verified_path


def subscription_judge(root, directory, *, expected_options, image_count):
    sequence = count(1)

    def judge(prompt, image_paths=None, options=None, *, system=None, default_model):
        paths = image_paths or []
        if (not isinstance(paths, (list, tuple)) or len(paths) != image_count
                or options != expected_options or default_model != "gpt-5.2"):
            raise ValueError("Use the original GPT-5.2 judge request")
        index = next(sequence)
        images = []
        for number, path in enumerate(paths):
            source = verified_path(root, Path(path))
            if not source.is_file() or not 0 < source.stat().st_size <= 16 * 1024 * 1024:
                raise ValueError("Provide a regular evaluator image of at most 16 MiB")
            with source.open("rb") as stream:
                header = stream.read(8)
            if header == b"\x89PNG\r\n\x1a\n":
                extension = ".png"
            elif header.startswith(b"\xff\xd8\xff"):
                extension = ".jpg"
            else:
                raise ValueError("Use an evaluator PNG or JPEG image")
            name = f"{index}-{number}{extension}"
            shutil.copyfile(source, directory / name)
            images.append(name)
        temp = directory / f"{index}.tmp"
        temp.write_text(json.dumps({"model": default_model, "system": system, "prompt": prompt,
                                    "options": options, "images": images}))
        temp.rename(directory / f"{index}.json")
        reply = directory / f"{index}.answer"
        deadline = time.monotonic() + 3600
        while time.monotonic() < deadline:
            if reply.exists():
                response = verified_path(directory, reply)
                if not response.is_file() or not 0 < response.stat().st_size <= 1024 * 1024:
                    raise ValueError("Provide a regular judge reply of at most 1 MiB")
                return response.read_text()
            time.sleep(0.2)
        raise TimeoutError("The protected subscription judge did not return a response")

    return judge
