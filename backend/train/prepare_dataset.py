import argparse
import os
import random
import shutil
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps


def list_images(src: Path):
    exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
    return [p for p in src.iterdir() if p.suffix.lower() in exts]


def ensure_clean_dir(path: Path):
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def save_image(img: Image.Image, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    img.save(dst)


def make_negative_variants(img: Image.Image, num: int = 2):
    w, h = img.size
    variants = []
    for _ in range(num):
        choice = random.choice(["crop", "blur", "posterize", "solarize"])  # simple anti-slot cues
        if choice == "crop":
            rw = random.randint(int(w * 0.2), int(w * 0.6))
            rh = random.randint(int(h * 0.2), int(h * 0.6))
            x = random.randint(0, max(0, w - rw))
            y = random.randint(0, max(0, h - rh))
            cut = img.crop((x, y, x + rw, y + rh)).resize((w, h))
            variants.append(cut)
        elif choice == "blur":
            variants.append(img.filter(ImageFilter.GaussianBlur(radius=random.uniform(2.0, 6.0))))
        elif choice == "posterize":
            variants.append(ImageOps.posterize(img, bits=random.choice([2, 3, 4])))
        elif choice == "solarize":
            variants.append(ImageOps.solarize(img, threshold=random.randint(64, 192)))
    return variants


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="Folder with slot screenshots (positive class)")
    ap.add_argument("--dst", required=True, help="Output dataset root, will create train/val and slot/not_slot")
    ap.add_argument("--val_ratio", type=float, default=0.15)
    ap.add_argument("--neg_per_img", type=int, default=2, help="How many synthetic negatives per image")
    args = ap.parse_args()

    src = Path(args.src)
    dst = Path(args.dst)
    train_slot = dst / "train" / "slot"
    val_slot = dst / "val" / "slot"
    train_not = dst / "train" / "not_slot"
    val_not = dst / "val" / "not_slot"

    ensure_clean_dir(dst)

    images = list_images(src)
    if not images:
        raise SystemExit(f"No images found in {src}")
    random.shuffle(images)
    n_val = max(1, int(len(images) * args.val_ratio))
    val_imgs = images[:n_val]
    train_imgs = images[n_val:]

    # Copy positives
    for p in train_imgs:
        img = Image.open(p).convert("RGB")
        save_image(img, train_slot / p.name)
    for p in val_imgs:
        img = Image.open(p).convert("RGB")
        save_image(img, val_slot / p.name)

    # Generate synthetic negatives
    for is_val, group in [(False, train_imgs), (True, val_imgs)]:
        for p in group:
            img = Image.open(p).convert("RGB")
            negs = make_negative_variants(img, num=args.neg_per_img)
            for i, neg in enumerate(negs):
                out = (val_not if is_val else train_not) / f"{p.stem}_neg{i}{p.suffix}"
                save_image(neg, out)

    print(f"Dataset prepared at {dst}")
    print(f"Train slot: {len(list((dst/'train'/'slot').iterdir()))}")
    print(f"Train not_slot: {len(list((dst/'train'/'not_slot').iterdir()))}")
    print(f"Val slot: {len(list((dst/'val'/'slot').iterdir()))}")
    print(f"Val not_slot: {len(list((dst/'val'/'not_slot').iterdir()))}")


if __name__ == "__main__":
    main()

