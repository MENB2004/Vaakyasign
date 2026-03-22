# backend/train/train.py
import argparse
from pathlib import Path
import platform
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torchvision.models.video import r3d_18

# Try to import the weights enum for torchvision >= 0.13. If it's not available,
# define the name as None so static analyzers (Pylance) won't report it as undefined.
try:
    from torchvision.models.video import R3D_18_Weights  # type: ignore
except Exception:
    R3D_18_Weights = None  # type: ignore

from dataset import ISLVideoDataset
from tqdm import tqdm
import json
import os
import sys

def build_model(num_classes, pretrained=False):
    """
    Build r3d_18 model compatible with multiple torchvision versions.
    - If torchvision exposes R3D_18_Weights and pretrained=True, use that enum to set weights.
    - Otherwise prefer weights=None to explicitly request no pretrained weights (avoids deprecation warning).
    - Falls back to pretrained=... for very old torchvision versions.
    """
    try:
        if pretrained and R3D_18_Weights is not None:
            model = r3d_18(weights=R3D_18_Weights.DEFAULT)
        else:
            model = r3d_18(weights=None)
    except Exception:
        # fallback for older torchvision that doesn't accept weights=...
        model = r3d_18(pretrained=pretrained)

    # replace final fc to match number of classes
    model.fc = nn.Linear(model.fc.in_features, num_classes)
    return model

def train_epoch(model, dataloader, criterion, optimizer, device):
    model.train()
    running_loss = 0.0
    correct = 0
    total = 0
    pbar = tqdm(dataloader, desc="train", unit="batch")
    for inputs, labels in pbar:
        inputs = inputs.to(device)
        labels = labels.to(device)
        outputs = model(inputs)  # expects (B, C, T, H, W)
        loss = criterion(outputs, labels)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        running_loss += loss.item() * inputs.size(0)
        preds = outputs.argmax(1)
        correct += (preds == labels).sum().item()
        total += labels.size(0)
        pbar.set_postfix(loss=running_loss/total if total else 0.0, acc=100*correct/total if total else 0.0)
    return running_loss/total if total else 0.0, 100*correct/total if total else 0.0

def val_epoch(model, dataloader, criterion, device):
    model.eval()
    running_loss = 0.0
    correct = 0
    total = 0
    with torch.no_grad():
        for inputs, labels in dataloader:
            inputs = inputs.to(device)
            labels = labels.to(device)
            outputs = model(inputs)
            loss = criterion(outputs, labels)
            running_loss += loss.item() * inputs.size(0)
            preds = outputs.argmax(1)
            correct += (preds == labels).sum().item()
            total += labels.size(0)
    return (running_loss/total if total else 0.0), (100*correct/total if total else 0.0)

def main(args):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("Using device:", device)

    data_root = Path(args.data)
    train_dir = data_root / "train"
    val_dir = data_root / "val"

    if not train_dir.exists():
        print("ERROR: train directory not found:", train_dir)
        sys.exit(1)

    # detect classes from train folder
    classes = sorted([d.name for d in train_dir.iterdir() if d.is_dir()])
    if len(classes) == 0:
        print("ERROR: No class folders found under:", train_dir)
        sys.exit(1)
    print("Classes:", classes)

    # if val not present, use a fraction of train as validation (debug/micro mode)
    val_exists = val_dir.exists() and any(val_dir.iterdir())
    if not val_exists:
        print("Warning: val/ not found. Continuing with val split taken from train folder (first few samples).")

    # num_workers handling for Windows
    is_windows = platform.system().lower().startswith("win")
    num_workers = 0 if is_windows else args.workers
    if is_windows and args.workers > 0:
        print("Windows detected — forcing num_workers=0 to avoid multiprocessing issues in DataLoader.")

    # create datasets
    train_ds = ISLVideoDataset(args.data, classes=classes, split="train", frames=args.frames)
    if val_exists:
        val_ds = ISLVideoDataset(args.data, classes=classes, split="val", frames=args.frames)
    else:
        # crude fallback: use train dataset for val but smaller loader (not ideal for real eval)
        val_ds = ISLVideoDataset(args.data, classes=classes, split="train", frames=args.frames)

    train_loader = DataLoader(train_ds, batch_size=args.batch, shuffle=True, num_workers=num_workers, pin_memory=not is_windows)
    val_loader = DataLoader(val_ds, batch_size=args.batch, shuffle=False, num_workers=num_workers, pin_memory=not is_windows)

    model = build_model(len(classes), pretrained=args.pretrained).to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)

    # ensure output directory exists
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    best_acc = -1.0
    for epoch in range(args.epochs):
        print(f"\n=== Epoch {epoch+1}/{args.epochs} ===")
        train_loss, train_acc = train_epoch(model, train_loader, criterion, optimizer, device)
        val_loss, val_acc = val_epoch(model, val_loader, criterion, device)
        print(f"Epoch {epoch+1}: train_loss={train_loss:.4f} train_acc={train_acc:.2f}%  val_loss={val_loss:.4f} val_acc={val_acc:.2f}%")
        # save best
        if val_acc > best_acc:
            best_acc = val_acc
            torch.save({
                "model_state": model.state_dict(),
                "classes": classes
            }, str(out_path))
            print("Saved best model to",(out_path))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=str, default="data/ISL_SUBSET")
    parser.add_argument("--out", type=str, default="backend/models/vakyasign_subset_v1.pth")
    parser.add_argument("--frames", type=int, default=16)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--epochs", type=int, default=25)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--pretrained", action="store_true")
    parser.add_argument("--workers", type=int, default=4, help="num_workers for DataLoader (0 on Windows recommended)")
    args = parser.parse_args()
    main(args)
