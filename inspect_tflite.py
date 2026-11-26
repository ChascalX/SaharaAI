
import tensorflow as tf
from pathlib import Path

MODEL_PATH = Path(r"C:\wheat_ai_project\models\model_new.tflite")

if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

interpreter = tf.lite.Interpreter(
    model_path=str(MODEL_PATH)
)
interpreter.allocate_tensors()

print("\n=== MODEL INFORMATION ===")
print("TensorFlow version:", tf.__version__)
print("Model size (MB):", round(MODEL_PATH.stat().st_size / 1e6, 2))

print("\n=== INPUT TENSORS ===")
for item in interpreter.get_input_details():
    print("Name:", item["name"])
    print("Shape:", item["shape"])
    print("Shape signature:", item["shape_signature"])
    print("Data type:", item["dtype"])
    print("Quantization:", item["quantization"])
    print()

print("\n=== OUTPUT TENSORS ===")
for item in interpreter.get_output_details():
    print("Name:", item["name"])
    print("Shape:", item["shape"])
    print("Data type:", item["dtype"])
    print("Quantization:", item["quantization"])
    print()

print("\n=== SIGNATURES ===")
try:
    print(interpreter.get_signature_list())
except Exception as e:
    print("Signature inspection unavailable:", e)

print("\n=== MODEL INSPECTION COMPLETE ===")

