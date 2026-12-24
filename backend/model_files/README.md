# Model files

| File | What it is | Licence |
| --- | --- | --- |
| `people.onnx` | YOLO26 nano, exported at 416 px. Output `(1, 84, 3549)`. Finds people for the camera page | AGPL-3.0, Ultralytics |
| `yunet.onnx`, `sface.onnx` | Find and compare faces. Not in Git: run `python -m scripts.fetch_models` | MIT, Apache-2.0 |

AGPL-3.0 means that this project's code must stay open while it uses `people.onnx`, or a licence must be bought.
`tests/files/bus.jpg` is the standard test picture of the same project.

How `people.onnx` was made, outside this project (SHA-256 `eb9250462f6a40176a076d7fb8dc8f231e606e2a3d854ccf87338103a537f1a0`):

```python
from ultralytics import YOLO

YOLO("yolo26n.pt").export(format="onnx", imgsz=416, opset=17, simplify=True, end2end=False)
```
