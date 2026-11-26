import os
import re
import copy
import random
from pathlib import Path
from collections import Counter

import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms, models
from PIL import Image

# ---------------- Configuration ----------------
DATA_DIR = Path(r"C:\wheat_ai_project\datasets\wheat_diseases\data")
OUTPUT_DIR = Path(r"C:\wheat_ai_project\models")
EPOCHS = 15
BATCH_SIZE = 32
NUM_WORKERS = 0  # reliable on Windows
SEED = 42
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

random.seed(SEED)
torch.manual_seed(SEED)
if torch.cuda.is_available():
    torch.cuda.manual_seed_all(SEED)

def canonical_name(folder_name):
    """Normalize train/valid/test folder names to the same class key."""
    name = folder_name.strip().lower()
    # Remove split suffixes, including names like blast_test_valid.
    changed = True
    while changed:
        changed = False
        for suffix in ("_valid", "_test", "_train"):
            if name.endswith(suffix):
                name = name[:-len(suffix)]
                changed = True
    name = name.replace("_", " ")
    name = re.sub(r"\s+", " ", name).strip()
    return name

class SplitFolderDataset(Dataset):
    def __init__(self, split_dir, class_to_idx, transform=None):
        self.split_dir = Path(split_dir)
        self.class_to_idx = class_to_idx
        self.transform = transform
        self.samples = []
        self.ignored_folders = []

        for folder in sorted(self.split_dir.iterdir()):
            if not folder.is_dir():
                continue
            key = canonical_name(folder.name)
            if key not in class_to_idx:
                self.ignored_folders.append(folder.name)
                continue
            label = class_to_idx[key]
            for path in folder.rglob("*"):
                if path.is_file() and path.suffix.lower() in IMAGE_EXTS:
                    self.samples.append((path, label))

        if not self.samples:
            raise RuntimeError(f"No images matched class names in: {self.split_dir}")

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):
        path, label = self.samples[index]
        with Image.open(path) as im:
            image = im.convert("RGB")
        if self.transform:
            image = self.transform(image)
        return image, label

def main():
    if not DATA_DIR.exists():
        raise FileNotFoundError(f"Dataset folder not found: {DATA_DIR}")

    train_dir = DATA_DIR / "train"
    valid_dir = DATA_DIR / "valid"
    test_dir = DATA_DIR / "test"
    for folder in (train_dir, valid_dir, test_dir):
        if not folder.exists():
            raise FileNotFoundError(f"Required split folder not found: {folder}")

    # Use the training folder names as the canonical class list.
    train_folders = sorted(p for p in train_dir.iterdir() if p.is_dir())
    class_names = [p.name for p in train_folders]
    normalized_names = [canonical_name(name) for name in class_names]
    if len(set(normalized_names)) != len(normalized_names):
        raise RuntimeError("Two training folder names normalize to the same class.")
    class_to_idx = {key: i for i, key in enumerate(normalized_names)}

    print("Classes and indices:")
    for i, name in enumerate(class_names):
        print(f"  {i:2d}: {name}")
    print()

    train_transform = transforms.Compose([
        transforms.RandomResizedCrop(224, scale=(0.75, 1.0)),
        transforms.RandomHorizontalFlip(),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406],
                             [0.229, 0.224, 0.225]),
    ])
    eval_transform = transforms.Compose([
        transforms.Resize(256),
        transforms.CenterCrop(224),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406],
                             [0.229, 0.224, 0.225]),
    ])

    train_ds = SplitFolderDataset(train_dir, class_to_idx, train_transform)
    valid_ds = SplitFolderDataset(valid_dir, class_to_idx, eval_transform)
    test_ds = SplitFolderDataset(test_dir, class_to_idx, eval_transform)

    print(f"Train images: {len(train_ds)}")
    print(f"Valid images: {len(valid_ds)}")
    print(f"Test images:  {len(test_ds)}")
    if valid_ds.ignored_folders or test_ds.ignored_folders:
        print("WARNING: Unmatched folders found.")
        print("Validation unmatched:", valid_ds.ignored_folders)
        print("Test unmatched:", test_ds.ignored_folders)
        raise RuntimeError("Fix unmatched validation/test folder names before training.")

    print("Train class counts:", dict(Counter(class_names[y] for _, y in train_ds.samples)))
    print("Valid class counts:", dict(Counter(class_names[y] for _, y in valid_ds.samples)))
    print("Test class counts: ", dict(Counter(class_names[y] for _, y in test_ds.samples)))

    train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True,
                              num_workers=NUM_WORKERS, pin_memory=torch.cuda.is_available())
    valid_loader = DataLoader(valid_ds, batch_size=BATCH_SIZE, shuffle=False,
                              num_workers=NUM_WORKERS, pin_memory=torch.cuda.is_available())
    test_loader = DataLoader(test_ds, batch_size=BATCH_SIZE, shuffle=False,
                             num_workers=NUM_WORKERS, pin_memory=torch.cuda.is_available())

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"\nDevice: {device}")
    if device.type == "cuda":
        print(f"GPU: {torch.cuda.get_device_name(0)}")
        torch.backends.cudnn.benchmark = True

    # Pretrained ImageNet weights; first run may download weights from the internet.
    try:
        weights = models.ResNet18_Weights.DEFAULT
        model = models.resnet18(weights=weights)
    except Exception as exc:
        raise RuntimeError(
            "Could not load pretrained ResNet-18 weights. Check internet access, "
            "then run again. No training was started."
        ) from exc

    model.fc = nn.Linear(model.fc.in_features, len(class_names))
    model = model.to(device)

    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.0003, weight_decay=0.01)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode="max", factor=0.5, patience=2
    )
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    best_path = OUTPUT_DIR / "wheat_resnet18_best.pth"
    last_path = OUTPUT_DIR / "wheat_resnet18_last.pth"
    best_valid_acc = -1.0

    for epoch in range(1, EPOCHS + 1):
        epoch_stats = {}
        for phase, loader in (("train", train_loader), ("valid", valid_loader)):
            model.train(phase == "train")
            running_loss = 0.0
            running_correct = 0
            total = 0

            for images, labels in loader:
                images = images.to(device, non_blocking=True)
                labels = labels.to(device, non_blocking=True)
                if phase == "train":
                    optimizer.zero_grad(set_to_none=True)

                with torch.set_grad_enabled(phase == "train"):
                    with torch.amp.autocast(device_type=device.type,
                                            enabled=(device.type == "cuda")):
                        outputs = model(images)
                        loss = criterion(outputs, labels)
                    preds = outputs.argmax(dim=1)

                    if phase == "train":
                        scaler.scale(loss).backward()
                        scaler.step(optimizer)
                        scaler.update()

                batch_n = labels.size(0)
                running_loss += loss.item() * batch_n
                running_correct += (preds == labels).sum().item()
                total += batch_n

            epoch_stats[phase] = (
                running_loss / max(total, 1),
                running_correct / max(total, 1)
            )

        train_loss, train_acc = epoch_stats["train"]
        valid_loss, valid_acc = epoch_stats["valid"]
        scheduler.step(valid_acc)
        lr = optimizer.param_groups[0]["lr"]
        print(
            f"Epoch {epoch:02d}/{EPOCHS} | "
            f"train loss {train_loss:.4f} acc {train_acc*100:.2f}% | "
            f"valid loss {valid_loss:.4f} acc {valid_acc*100:.2f}% | "
            f"lr {lr:.2e}"
        )

        checkpoint = {
            "epoch": epoch,
            "model_state_dict": model.state_dict(),
            "class_names": class_names,
            "class_to_idx": class_to_idx,
            "valid_accuracy": valid_acc,
        }
        torch.save(checkpoint, last_path)
        if valid_acc > best_valid_acc:
            best_valid_acc = valid_acc
            torch.save(checkpoint, best_path)
            print(f"  -> Best model saved: {best_path} ({best_valid_acc*100:.2f}% validation accuracy)")

    # Load best validation checkpoint, then evaluate test set once at the end.
    checkpoint = torch.load(best_path, map_location=device, weights_only=False)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()
    correct = 0
    total = 0
    class_correct = [0] * len(class_names)
    class_total = [0] * len(class_names)
    confusion = torch.zeros((len(class_names), len(class_names)), dtype=torch.int64)

    with torch.no_grad():
        for images, labels in test_loader:
            images = images.to(device, non_blocking=True)
            labels = labels.to(device, non_blocking=True)
            with torch.amp.autocast(device_type=device.type,
                                    enabled=(device.type == "cuda")):
                outputs = model(images)
            preds = outputs.argmax(dim=1)
            correct += (preds == labels).sum().item()
            total += labels.size(0)
            for true_label, pred_label in zip(labels.cpu(), preds.cpu()):
                t, p = int(true_label), int(pred_label)
                class_total[t] += 1
                class_correct[t] += int(t == p)
                confusion[t, p] += 1

    print("\nFINAL TEST RESULTS (best validation checkpoint)")
    print(f"Test accuracy: {100.0 * correct / max(total, 1):.2f}% ({correct}/{total})")
    print("\nPer-class test accuracy:")
    for i, name in enumerate(class_names):
        acc = 100.0 * class_correct[i] / class_total[i] if class_total[i] else 0.0
        print(f"  {name}: {acc:.2f}% ({class_correct[i]}/{class_total[i]})")

    print("\nConfusion matrix (rows=true class, columns=predicted class)")
    print("Class order:", class_names)
    print(confusion.numpy())
    print(f"\nBest model: {best_path}")
    print(f"Last checkpoint: {last_path}")
    print("Note: accuracy is a measured result; it is not guaranteed in advance.")

if __name__ == "__main__":
    main()
