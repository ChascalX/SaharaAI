"""
EfficientNet-B3 fine-tuning for the 15-class wheat pest/disease dataset.
Run from Anaconda Prompt in the wheat_rl environment.

Expected structure:
DATASET_ROOT/
  train/CLASS_NAME/*.jpg
  valid/CLASS_NAME/*.jpg   (or val/)
  test/CLASS_NAME/*.jpg

This script does not modify the dataset or your existing YOLO checkpoint.
"""
from pathlib import Path
import json, time, copy, random, os
import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader
from torchvision import datasets, transforms, models
from sklearn.metrics import accuracy_score, f1_score, classification_report, confusion_matrix
import matplotlib.pyplot as plt

# ---------------- EDIT THESE IF YOUR PATHS DIFFER ----------------
DATASET_ROOT = Path(r"C:\wheat_ai_project\datasets\wheat_pest_disease_cls")
OUTPUT_DIR = Path(r"C:\wheat_ai_project\runs\efficientnet_b3")
IMAGE_SIZE = 300
BATCH_SIZE = 16           # If CUDA OOM, lower to 8
EPOCHS = 30
PATIENCE = 7
LEARNING_RATE = 3e-4
NUM_WORKERS = 4           # If Windows worker issues occur, change to 0
SEED = 42
# ----------------------------------------------------------------

def seed_everything(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

def find_split(root, names):
    for name in names:
        p = root / name
        if p.is_dir():
            return p
    return None

def main():
    seed_everything(SEED)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Dataset root:", DATASET_ROOT)
    if not DATASET_ROOT.is_dir():
        raise FileNotFoundError(f"Dataset folder not found: {DATASET_ROOT}")

    train_dir = find_split(DATASET_ROOT, ["train", "training"])
    val_dir = find_split(DATASET_ROOT, ["valid", "val", "validation"])
    test_dir = find_split(DATASET_ROOT, ["test", "testing"])
    if not all([train_dir, val_dir, test_dir]):
        print("Top-level folders found:", [p.name for p in DATASET_ROOT.iterdir() if p.is_dir()])
        raise FileNotFoundError(
            "Could not find train, validation (valid/val/validation), and test folders. "
            "Edit DATASET_ROOT or rename nothing; update the split names in this script."
        )

    print("Train:", train_dir, "| Val:", val_dir, "| Test:", test_dir)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("Device:", device)
    if device.type == "cuda":
        print("GPU:", torch.cuda.get_device_name(0))
        print("VRAM GB:", round(torch.cuda.get_device_properties(0).total_memory / 1024**3, 2))

    # Training augmentation is intentionally moderate; validation/test are deterministic.
    train_tfms = transforms.Compose([
        transforms.RandomResizedCrop(IMAGE_SIZE, scale=(0.75, 1.0)),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomRotation(degrees=12),
        transforms.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.12, hue=0.02),
        transforms.ToTensor(),
        transforms.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225)),
    ])
    eval_tfms = transforms.Compose([
        transforms.Resize(IMAGE_SIZE + 32),
        transforms.CenterCrop(IMAGE_SIZE),
        transforms.ToTensor(),
        transforms.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225)),
    ])

    train_ds = datasets.ImageFolder(train_dir, transform=train_tfms)
    val_ds = datasets.ImageFolder(val_dir, transform=eval_tfms)
    test_ds = datasets.ImageFolder(test_dir, transform=eval_tfms)

    if len(train_ds.classes) < 2:
        raise ValueError("Expected multiple class folders inside train/.")
    if train_ds.class_to_idx != val_ds.class_to_idx or train_ds.class_to_idx != test_ds.class_to_idx:
        raise ValueError(
            "Class folders differ between splits. Ensure train, validation, and test contain the same class subfolders."
        )

    class_names = train_ds.classes
    print("Classes:", len(class_names), class_names)
    print(f"Images: train={len(train_ds)}, val={len(val_ds)}, test={len(test_ds)}")

    # Windows-compatible DataLoader. Pin memory helps GPU transfer.
    pin = device.type == "cuda"
    train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True,
                              num_workers=NUM_WORKERS, pin_memory=pin)
    val_loader = DataLoader(val_ds, batch_size=BATCH_SIZE, shuffle=False,
                            num_workers=NUM_WORKERS, pin_memory=pin)
    test_loader = DataLoader(test_ds, batch_size=BATCH_SIZE, shuffle=False,
                             num_workers=NUM_WORKERS, pin_memory=pin)

    print("Loading pretrained EfficientNet-B3 weights...")
    weights = models.EfficientNet_B3_Weights.DEFAULT
    model = models.efficientnet_b3(weights=weights)
    in_features = model.classifier[1].in_features
    model.classifier[1] = nn.Linear(in_features, len(class_names))
    model = model.to(device)

    criterion = nn.CrossEntropyLoss(label_smoothing=0.05)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode="max", factor=0.5, patience=2
    )
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    best_val_acc = 0.0
    best_epoch = 0
    epochs_without_improvement = 0
    history = []
    best_path = OUTPUT_DIR / "efficientnet_b3_best.pth"
    start_all = time.time()

    for epoch in range(1, EPOCHS + 1):
        epoch_start = time.time()
        model.train()
        running_loss, correct, total = 0.0, 0, 0

        for images, labels in train_loader:
            images, labels = images.to(device, non_blocking=True), labels.to(device, non_blocking=True)
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast(device_type=device.type, dtype=torch.float16,
                                enabled=(device.type == "cuda")):
                outputs = model(images)
                loss = criterion(outputs, labels)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            running_loss += loss.item() * labels.size(0)
            correct += (outputs.argmax(1) == labels).sum().item()
            total += labels.size(0)

        train_loss = running_loss / max(total, 1)
        train_acc = correct / max(total, 1)

        model.eval()
        val_loss_sum, val_correct, val_total = 0.0, 0, 0
        with torch.no_grad():
            for images, labels in val_loader:
                images, labels = images.to(device, non_blocking=True), labels.to(device, non_blocking=True)
                with torch.autocast(device_type=device.type, dtype=torch.float16,
                                    enabled=(device.type == "cuda")):
                    outputs = model(images)
                    loss = criterion(outputs, labels)
                val_loss_sum += loss.item() * labels.size(0)
                val_correct += (outputs.argmax(1) == labels).sum().item()
                val_total += labels.size(0)

        val_loss = val_loss_sum / max(val_total, 1)
        val_acc = val_correct / max(val_total, 1)
        scheduler.step(val_acc)
        elapsed = time.time() - epoch_start
        lr_now = optimizer.param_groups[0]["lr"]
        history.append({
            "epoch": epoch, "train_loss": train_loss, "train_accuracy": train_acc,
            "val_loss": val_loss, "val_accuracy": val_acc, "lr": lr_now, "seconds": elapsed
        })
        print(
            f"Epoch {epoch:03d}/{EPOCHS} | "
            f"train_loss={train_loss:.4f} train_acc={train_acc*100:.2f}% | "
            f"val_loss={val_loss:.4f} val_acc={val_acc*100:.2f}% | "
            f"lr={lr_now:.2e} | {elapsed:.1f}s"
        )

        if val_acc > best_val_acc:
            best_val_acc, best_epoch = val_acc, epoch
            epochs_without_improvement = 0
            torch.save({
                "model_state_dict": model.state_dict(),
                "class_names": class_names,
                "class_to_idx": train_ds.class_to_idx,
                "image_size": IMAGE_SIZE,
                "best_val_accuracy": best_val_acc,
                "best_epoch": best_epoch
            }, best_path)
            print(f"  >>> Saved new BEST checkpoint: {best_path} (val acc {best_val_acc*100:.2f}%)")
        else:
            epochs_without_improvement += 1
            if epochs_without_improvement >= PATIENCE:
                print(f"Early stopping: no validation improvement for {PATIENCE} epochs.")
                break

    pd_path = OUTPUT_DIR / "training_history.csv"
    import pandas as pd
    pd.DataFrame(history).to_csv(pd_path, index=False)
    with open(OUTPUT_DIR / "class_names.json", "w", encoding="utf-8") as f:
        json.dump(class_names, f, indent=2)

    # Restore best validation checkpoint for final held-out test evaluation.
    checkpoint = torch.load(best_path, map_location=device, weights_only=False)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()
    all_true, all_pred = [], []
    with torch.no_grad():
        for images, labels in test_loader:
            images = images.to(device, non_blocking=True)
            with torch.autocast(device_type=device.type, dtype=torch.float16,
                                enabled=(device.type == "cuda")):
                logits = model(images)
            preds = logits.argmax(1).cpu().numpy()
            all_pred.extend(preds.tolist())
            all_true.extend(labels.numpy().tolist())

    test_acc = accuracy_score(all_true, all_pred)
    macro_f1 = f1_score(all_true, all_pred, average="macro", zero_division=0)
    report = classification_report(all_true, all_pred, target_names=class_names, digits=4, zero_division=0)
    cm = confusion_matrix(all_true, all_pred)
    (OUTPUT_DIR / "test_classification_report.txt").write_text(report, encoding="utf-8")
    np.savetxt(OUTPUT_DIR / "test_confusion_matrix.csv", cm, delimiter=",", fmt="%d")
    with open(OUTPUT_DIR / "final_metrics.json", "w", encoding="utf-8") as f:
        json.dump({
            "best_epoch": best_epoch,
            "best_validation_accuracy": best_val_acc,
            "test_top1_accuracy": float(test_acc),
            "test_macro_f1": float(macro_f1),
            "test_images": len(test_ds),
            "classes": class_names,
            "best_checkpoint": str(best_path)
        }, f, indent=2)

    print("\\n========== FINAL RESULTS ==========")
    print(f"Best epoch: {best_epoch}")
    print(f"Best validation accuracy: {best_val_acc*100:.2f}%")
    print(f"EfficientNet-B3 test Top-1 accuracy: {test_acc*100:.2f}%")
    print(f"EfficientNet-B3 test macro-F1: {macro_f1:.4f}")
    print("\\nPer-class report saved to:", OUTPUT_DIR / "test_classification_report.txt")
    print("Confusion matrix saved to:", OUTPUT_DIR / "test_confusion_matrix.csv")
    print("Training history saved to:", pd_path)
    print("Best model saved to:", best_path)
    print(f"Total elapsed: {(time.time()-start_all)/60:.1f} minutes")
    print("\\nCompare test accuracy with your existing YOLO11s-cls baseline of 91.60%.")
    print("Do not select hyperparameters based on test accuracy; use validation metrics.")

if __name__ == "__main__":
    main()
