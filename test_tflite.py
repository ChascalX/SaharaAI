
from pathlib import Path
import numpy as np
import tensorflow as tf
from PIL import Image

MODEL_PATH = Path(r"C:\wheat_ai_project\models\model_new.tflite")

# Change this to an existing image on your computer.
IMAGE_PATH = Path(
    r"C:\Wheat and pest detection\IP102_v1.1\Detection\VOC2007\JPEGImages\JPEGImages\IP000000000.jpg"
)

interpreter = tf.lite.Interpreter(model_path=str(MODEL_PATH))
interpreter.allocate_tensors()

input_info = interpreter.get_input_details()[0]
output_info = interpreter.get_output_details()[0]

if not IMAGE_PATH.exists():
    raise FileNotFoundError(f"Image not found: {IMAGE_PATH}")

image = Image.open(IMAGE_PATH).convert("RGB").resize((255, 255))
x = np.asarray(image, dtype=np.float32)[None, ...]

# Do not normalize to [0, 1] until the original model's
# preprocessing requirements have been verified.
interpreter.set_tensor(input_info["index"], x)
interpreter.invoke()

output = interpreter.get_tensor(output_info["index"])
values = np.asarray(output).reshape(-1)

print("Output shape:", output.shape)
print("Raw output:", values)
print("Number of values:", len(values))
print("All finite:", np.isfinite(values).all())
print("Output range:", float(values.min()), float(values.max()))
print("Sum:", float(values.sum()))
print("Argmax index:", int(np.argmax(values)))
