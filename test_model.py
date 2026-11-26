
from ultralytics import YOLO
import torch

# Existing trained model
model_path = r"C:\wheat_ai_project\runs\classify\wheat_pest_disease_yolo11s_cls-3\weights\best.pt"

# Load weights without retraining
model = YOLO(model_path)

print("Model loaded successfully!")
print("Available classes:", model.names)
print("CUDA available:", torch.cuda.is_available())

# Evaluate an individual image
image_path = input("Enter the full path of your test image: ").strip().strip('"')

results = model.predict(
    source=image_path,
    imgsz=224,
    device=0 if torch.cuda.is_available() else "cpu",
    verbose=False
)

for result in results:
    probs = result.probs
    print("\n===== PREDICTION =====")
    print("Predicted class:", model.names[probs.top1])
    print(f"Confidence: {probs.top1conf.item() * 100:.2f}%")
    result.show()
