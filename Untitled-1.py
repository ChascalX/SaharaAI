
from ultralytics import YOLO
from pathlib import Path

# 1. Load your existing trained model
model_path = r"C:\wheat_ai_project\runs\classify\wheat_pest_disease_yolo11s_cls-3\weights\best.pt"
dataset_path = r"C:\wheat_ai_project\datasets\wheat_pest_disease_cls"

model = YOLO(model_path)

print("Model loaded successfully!")
print("Classes:", model.names)

# 2. Evaluate on the test dataset
results = model.val(
    data=dataset_path,
    split="test",
    imgsz=224,
    batch=16,
    plots=True
)

# 3. Display evaluation metrics
print("\n===== TEST RESULTS =====")
print(f"Top-1 Accuracy: {results.top1:.4f} ({results.top1 * 100:.2f}%)")
print(f"Top-5 Accuracy: {results.top5:.4f} ({results.top5 * 100:.2f}%)")

print("\nEvaluation completed.")
