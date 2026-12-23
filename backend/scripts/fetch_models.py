"""Download the two face models once (39 MB).

Run from backend/:  python -m scripts.fetch_models

Both come from the OpenCV Zoo: YuNet (MIT) finds faces, SFace (Apache 2.0) compares them.
"""

import hashlib
from pathlib import Path

import httpx

FOLDER = Path(__file__).resolve().parents[1] / "model_files"
ZOO = "https://github.com/opencv/opencv_zoo/raw/main/models"
MODELS = {
    "yunet.onnx": (
        f"{ZOO}/face_detection_yunet/face_detection_yunet_2023mar.onnx",
        "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4",
    ),
    "sface.onnx": (
        f"{ZOO}/face_recognition_sface/face_recognition_sface_2021dec.onnx",
        "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79",
    ),
}


def main() -> None:
    for name, (url, wanted) in MODELS.items():
        path = FOLDER / name
        if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == wanted:
            print(f"{name}: already here")
            continue
        reply = httpx.get(url, follow_redirects=True, timeout=120)
        reply.raise_for_status()
        found = hashlib.sha256(reply.content).hexdigest()
        if found != wanted:
            raise SystemExit(f"{name}: the file is not the one we expect ({found}). Not saved.")
        path.write_bytes(reply.content)
        print(f"{name}: saved, {len(reply.content) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
