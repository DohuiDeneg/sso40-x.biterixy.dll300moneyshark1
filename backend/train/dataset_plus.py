import os
import random
import shutil
from pathlib import Path
from typing import List

from PIL import Image, ImageEnhance, ImageFilter, ImageOps


def list_images(src: Path) -> List[Path]:
    exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
    return [p for p in src.iterdir() if p.suffix.lower() in exts]


def ensure_dir(path: Path):
    path.mkdir(parents=True, exist_ok=True)


def save(img: Image.Image, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    img.save(dst)


def _aug_slot(img: Image.Image) -> Image.Image:
    """Mild augmentations that preserve slot semantics (text/UI visible)."""
    w, h = img.size
    choice = random.choice(["brightness", "contrast", "sharp", "color", "noise", "rotate", "shift"])  # keep readable
    if choice == "brightness":
        return ImageEnhance.Brightness(img).enhance(random.uniform(0.85, 1.15))
    if choice == "contrast":
        return ImageEnhance.Contrast(img).enhance(random.uniform(0.9, 1.2))
    if choice == "sharp":
        return ImageEnhance.Sharpness(img).enhance(random.uniform(0.8, 1.4))
    if choice == "color":
        return ImageEnhance.Color(img).enhance(random.uniform(0.85, 1.15))
    if choice == "noise":
        return img.filter(ImageFilter.GaussianBlur(radius=random.uniform(0.2, 0.8)))
    if choice == "rotate":
        angle = random.uniform(-2.0, 2.0)
        return img.rotate(angle, expand=False, fillcolor=(0, 0, 0))
    if choice == "shift":
        dx = int(random.uniform(-w * 0.01, w * 0.01))
        dy = int(random.uniform(-h * 0.01, h * 0.01))
        return ImageOps.offset(img, dx, dy)
    return img


def _aug_negative(img: Image.Image) -> Image.Image:
    """Heavier degradations to break slot cues for negatives."""
    w, h = img.size
    choice = random.choice(["crop", "strong_blur", "posterize", "solarize", "downscale"])  # break structure
    if choice == "crop":
        rw = random.randint(int(w * 0.2), int(w * 0.6))
        rh = random.randint(int(h * 0.2), int(h * 0.6))
        x = random.randint(0, max(0, w - rw))
        y = random.randint(0, max(0, h - rh))
        return img.crop((x, y, x + rw, y + rh)).resize((w, h))
    if choice == "strong_blur":
        return img.filter(ImageFilter.GaussianBlur(radius=4.0))
    if choice == "posterize":
        return ImageOps.posterize(img, bits=random.choice([2, 3]))
    if choice == "solarize":
        return ImageOps.solarize(img, threshold=random.randint(96, 176))
    if choice == "downscale":
        small = img.resize((w // 4, h // 4)).resize((w, h))
        return small
    return img


def build_dataset(
    positive_dirs: List[Path],
    negative_dirs: List[Path],
    out_root: Path,
    val_ratio: float = 0.15,
    pos_aug_per_img: int = 1,
    neg_aug_per_img: int = 2,
) -> None:
    """Builds a high-quality binary dataset slot/not_slot with augmentations."""
    if out_root.exists():
        shutil.rmtree(out_root)
    (out_root / "train" / "slot").mkdir(parents=True, exist_ok=True)
    (out_root / "val" / "slot").mkdir(parents=True, exist_ok=True)
    (out_root / "train" / "not_slot").mkdir(parents=True, exist_ok=True)
    (out_root / "val" / "not_slot").mkdir(parents=True, exist_ok=True)

    positives: List[Path] = []
    for d in positive_dirs:
        if d.exists():
            positives.extend(list_images(d))
    negatives: List[Path] = []
    for d in negative_dirs:
        if d.exists():
            negatives.extend(list_images(d))
    random.shuffle(positives)
    random.shuffle(negatives)
    if not positives:
        raise RuntimeError("No positive images for slots were found.")

    n_val = max(1, int(len(positives) * val_ratio))
    val_pos = positives[:n_val]
    train_pos = positives[n_val:]

    # write positives + mild aug
    for p in train_pos:
        try:
            img = Image.open(p).convert("RGB")
        except Exception:
            continue
        save(img, out_root / "train" / "slot" / p.name)
        for i in range(pos_aug_per_img):
            aug = _aug_slot(img)
            save(aug, out_root / "train" / "slot" / f"{p.stem}_aug{i}{p.suffix}")
    for p in val_pos:
        try:
            img = Image.open(p).convert("RGB")
        except Exception:
            continue
        save(img, out_root / "val" / "slot" / p.name)

    # negatives: copy + heavy aug from positives to enlarge not_slot
    for p in negatives:
        try:
            img = Image.open(p).convert("RGB")
        except Exception:
            continue
        bucket = "val" if random.random() < val_ratio else "train"
        save(img, out_root / bucket / "not_slot" / p.name)

    synth_sources = val_pos + train_pos
    for p in synth_sources:
        try:
            img = Image.open(p).convert("RGB")
        except Exception:
            continue
        for i in range(neg_aug_per_img):
            neg = _aug_negative(img)
            bucket = "val" if random.random() < val_ratio else "train"
            save(neg, out_root / bucket / "not_slot" / f"{p.stem}_neg{i}{p.suffix}")

