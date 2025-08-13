YOLOv8 Classification (Slots vs Not-Slots / Providers)

1) Dataset structure

Place your images in a folder with subfolders per class. For binary classification:

dataset/
  train/
    slot/
      ... images of real slot screenshots from providers (casino)
    not_slot/
      ... other images (lobbies, chats, non-casino, random)
  val/
    slot/
    not_slot/

For provider classes, replace slot/not_slot with provider names.

2) Train

Install deps (inside backend image or local venv):

pip install -r backend/requirements.txt

Run training (binary example):

python backend/train/train_cls.py \
  --data_dir /path/to/dataset \
  --epochs 30 \
  --img 256 \
  --batch 32 \
  --model yolov8n-cls.pt \
  --out runs/cls/slots

# Notes on augmentations
- Enabled light color/contrast jitter, mild left-right flip, tiny mosaic/mixup to improve generalization to various slot UIs.
- Increase epochs (50–80) and image size (320–384) for higher accuracy when you have more data.

3) Export weights

After training, take best weights from runs dir, e.g. `runs/cls/slots/weights/best.pt`.

4) Use in app

Set env vars:

- CLASSIFIER_WEIGHTS=/models/best.pt
- CLS_SLOT_THRESH=0.6 (default)
- ALLOWED_SLOT_CLASSES=slot (for binary) or comma-separated provider names

Optionally:

- REQUIRE_1WIN=true/false
- SLOT_SCORE_THRESHOLD=3

Restart backend. The classifier will be used in validation.

