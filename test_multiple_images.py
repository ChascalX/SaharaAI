
from pathlib import Path
import numpy as np
import tensorflow as tf
from PIL import Image

MODEL = Path(r"C:\wheat_ai_project\models\model_new.tflite")

IMAGES = [
    Path(r"C:\Wheat and pest detection\IP102_v1.1\Detection\VOC2007\JPEGImages\JPEGImages\IP000000000.jpg"),
    Path(r"C:\Wheat and pest detection\IP102_v1.1\Detection\VOC2007\JPEGImages\JPEGImages\IP000000002.jpg"),
    Path(r"C:\Wheat and pest detection\IP102_v1.1\Detection\VOC2007\JPEGImages\JPEGImages\IP000000003.jpg"),
]

interpreter = tf.lite.Interpreter(model_path=str(MODEL))
interpreter.allocate_tensors()
inp = interpreter.get_input_details()[0]
out = interpreter.get_output_details()[0]

for path in IMAGES:
    if not path.exists():
        print("\nMissing:", path)
        continue

    image = Image.open(path).convert("RGB").resize((255, 255))
    x = np.asarray(image, dtype=np.float32)[None, ...]

    interpreter.set_tensor(inp["index"], x)
    interpreter.invoke()
    scores = interpreter.get_tensor(out["index"])[0]

    print("\nImage:", path.name)
    print("Top class:", int(np.argmax(scores)))
    print("Top score:", float(np.max(scores)))
    print("Scores:", np.round(scores, 4))
