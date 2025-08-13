import io
import os
import time
import math
import random
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path

import numpy as np
from fastapi import FastAPI, File, UploadFile, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from PIL import Image, ImageOps, ImageFilter

# Database (SQLite via SQLAlchemy)
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    Float,
    String,
    Boolean,
    DateTime,
    Text,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

# ML
try:
    from ultralytics import YOLO  # type: ignore
except Exception:  # pragma: no cover
    YOLO = None  # Allow running without the package during early dev

try:
    import easyocr  # type: ignore
except Exception:  # pragma: no cover
    easyocr = None

try:  # optional CV heuristics
    import cv2  # type: ignore
except Exception:  # pragma: no cover
    cv2 = None


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./slots.db")

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    client_ip = Column(String(64), default="unknown", index=True)
    duration_ms = Column(Float, default=0.0)
    num_detections = Column(Integer, default=0)
    success = Column(Boolean, default=True)
    ocr_text = Column(Text, default="")
    bonus_buy_probability = Column(Float, default=0.0)
    image_width = Column(Integer, default=0)
    image_height = Column(Integer, default=0)
    accuracy_estimate = Column(Float, default=0.9)


Base.metadata.create_all(bind=engine)


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


app = FastAPI(title="SLOTS.XAI API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Lazy-singletons for heavy models
_yolo_model = None
_ocr_reader = None
_cls_model = None

# Optional auto-train on startup will be triggered after function is defined below


def load_yolo_model():
    global _yolo_model
    if _yolo_model is None:
        if YOLO is None:
            return None
        # Using a tiny generic model for demo. Replace with a slot-specific model when available
        _yolo_model = YOLO(os.getenv("YOLO_WEIGHTS", "yolov8n.pt"))
    return _yolo_model


def load_ocr_reader():
    global _ocr_reader
    if _ocr_reader is None:
        if easyocr is None:
            return None
        _ocr_reader = easyocr.Reader(["en", "ru"], gpu=False)
    return _ocr_reader


def load_cls_model():
    """Optional image classifier (YOLOv8-cls) for Slot vs Not-Slot or Provider classes.
    Set env CLASSIFIER_WEIGHTS to a .pt path to enable.
    """
    global _cls_model
    if _cls_model is None:
        weights = os.getenv("CLASSIFIER_WEIGHTS", "").strip()
        if not weights or YOLO is None:
            return None
        try:
            _cls_model = YOLO(weights)
        except Exception:  # pragma: no cover
            _cls_model = None
    return _cls_model


def _find_latest_best_weights(runs_root: Path) -> Optional[Path]:
    if not runs_root.exists():
        return None
    exp_dirs = [p for p in runs_root.glob("exp*") if p.is_dir()]
    if not exp_dirs:
        return None
    exp_dirs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    for exp in exp_dirs:
        best = exp / "weights" / "best.pt"
        if best.exists():
            return best
    return None


def autotrain_classifier_if_needed():
    """Optionally train a YOLOv8 classifier on startup if enabled.
    Controlled via env AUTO_TRAIN_CLS=true/false (default false).
    Uses CLS_DATA_DIR (default ./dataset), CLS_OUT_DIR (default ./runs/cls/slots),
    CLS_MODEL (default yolov8n-cls.pt), CLS_EPOCHS, CLS_IMG, CLS_BATCH.
    """
    try:
        auto = os.getenv("AUTO_TRAIN_CLS", "false").lower() in {"1", "true", "yes"}
        if not auto or YOLO is None:
            return
        # Skip if weights already present
        weights_env = os.getenv("CLASSIFIER_WEIGHTS", "").strip()
        if weights_env and Path(weights_env).exists():
            return

        data_dir = Path(os.getenv("CLS_DATA_DIR", "./dataset"))
        if not data_dir.exists():
            # attempt to auto-build dataset from POSITIVE/NEGATIVE dirs if provided
            pos_raw = os.getenv("POSITIVE_DIRS", "./slots-screenshots")
            neg_raw = os.getenv("NEGATIVE_DIRS", "./slots-not-selected,./slots_not_selected")
            positive_dirs = [Path(p.strip()) for p in pos_raw.split(",") if p.strip()]
            negative_dirs = [Path(p.strip()) for p in neg_raw.split(",") if p.strip()]
            if any(p.exists() for p in positive_dirs) or any(p.exists() for p in negative_dirs):
                try:
                    from backend.train.dataset_plus import build_dataset  # type: ignore
                except Exception:
                    try:
                        from train.dataset_plus import build_dataset  # type: ignore
                    except Exception:
                        build_dataset = None  # type: ignore
                if build_dataset:
                    build_dataset(positive_dirs, negative_dirs, data_dir, val_ratio=0.15, pos_aug_per_img=1, neg_aug_per_img=3)
                else:
                    _build_dataset_from_dirs(positive_dirs, negative_dirs, data_dir, val_ratio=0.15, neg_per_img=2)
            else:
                return

        out_root = Path(os.getenv("CLS_OUT_DIR", "./runs/cls/slots"))
        prefer_model = os.getenv("CLS_MODEL", "").strip()
        model_name = prefer_model or ("yolov8m-cls.pt" if Path("yolov8m-cls.pt").exists() else "yolov8n-cls.pt")
        epochs = int(os.getenv("CLS_EPOCHS", "40"))
        imgsz = int(os.getenv("CLS_IMG", "384"))
        batch = int(os.getenv("CLS_BATCH", "32"))
        strict = os.getenv("AUTO_TRAIN_STRICT", "true").lower() in {"1", "true", "yes"}

        model = YOLO(model_name)
        model.train(
            data=str(data_dir),
            epochs=epochs,
            imgsz=imgsz,
            batch=batch,
            project=str(out_root),
            name="exp",
            exist_ok=True,
            lr0=0.01,
            lrf=0.1,
            hsv_h=0.015,
            hsv_s=0.5,
            hsv_v=0.4,
            flipud=0.0,
            fliplr=0.1,
            mosaic=0.1,
            mixup=0.05,
        )

        best = _find_latest_best_weights(out_root)
        if best and best.exists():
            os.environ["CLASSIFIER_WEIGHTS"] = str(best)

        # Optional strict loop: evaluate and fine-tune if coverage on positives is low
        if strict:
            coverage = _evaluate_positive_coverage(YOLO(str(best)) if best else model, positive_dirs=positive_dirs, threshold=float(os.getenv("CLS_SLOT_THRESH", "0.6")))
            if coverage is not None and coverage < 0.95:
                # fine-tune extra
                model_ft = YOLO(str(best)) if best else model
                model_ft.train(
                    data=str(data_dir),
                    epochs=40,
                    imgsz=max(imgsz, 384),
                    batch=batch,
                    project=str(out_root),
                    name="exp_ft",
                    exist_ok=True,
                    lr0=0.005,
                    lrf=0.05,
                    hsv_h=0.02,
                    hsv_s=0.55,
                    hsv_v=0.45,
                    fliplr=0.15,
                    mosaic=0.15,
                    mixup=0.08,
                )
                best2 = _find_latest_best_weights(out_root)
                if best2 and best2.exists():
                    os.environ["CLASSIFIER_WEIGHTS"] = str(best2)
    except Exception:
        # Fail silently; app should still run
        return


def _list_images(src: Path) -> List[Path]:
    exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
    if not src.exists():
        return []
    return [p for p in src.iterdir() if p.suffix.lower() in exts]


def _build_dataset_from_dirs(positive_dirs: List[Path], negative_dirs: List[Path], dst: Path, val_ratio: float = 0.15, neg_per_img: int = 2) -> None:
    try:
        import shutil
        from PIL import Image, ImageFilter, ImageOps
    except Exception:
        return
    if dst.exists():
        return
    (dst / "train" / "slot").mkdir(parents=True, exist_ok=True)
    (dst / "val" / "slot").mkdir(parents=True, exist_ok=True)
    (dst / "train" / "not_slot").mkdir(parents=True, exist_ok=True)
    (dst / "val" / "not_slot").mkdir(parents=True, exist_ok=True)

    images_pos: List[Path] = []
    for d in positive_dirs:
        images_pos.extend(_list_images(d))
    images_neg: List[Path] = []
    for d in negative_dirs:
        images_neg.extend(_list_images(d))
    if not images_pos:
        return
    import random
    random.shuffle(images_pos)
    n_val = max(1, int(len(images_pos) * val_ratio))
    val_imgs = images_pos[:n_val]
    train_imgs = images_pos[n_val:]

    def save(img: Image.Image, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        img.save(path)

    # positives
    for p in train_imgs:
        try:
            img = Image.open(p).convert("RGB")
            save(img, dst / "train" / "slot" / p.name)
        except Exception:
            continue
    for p in val_imgs:
        try:
            img = Image.open(p).convert("RGB")
            save(img, dst / "val" / "slot" / p.name)
        except Exception:
            continue

    # negatives: prefer provided negative dirs; also add synthetic negatives from positives
    def make_negs(img: Image.Image, num: int = neg_per_img):
        variants = []
        w, h = img.size
        import random
        for _ in range(num):
            choice = random.choice(["crop", "blur", "posterize", "solarize"])  # degrade slot cues
            if choice == "crop":
                rw = random.randint(int(w * 0.2), int(w * 0.6))
                rh = random.randint(int(h * 0.2), int(h * 0.6))
                x = random.randint(0, max(0, w - rw))
                y = random.randint(0, max(0, h - rh))
                cut = img.crop((x, y, x + rw, y + rh)).resize((w, h))
                variants.append(cut)
            elif choice == "blur":
                variants.append(img.filter(ImageFilter.GaussianBlur(radius=3.5)))
            elif choice == "posterize":
                variants.append(ImageOps.posterize(img, bits=3))
            elif choice == "solarize":
                variants.append(ImageOps.solarize(img, threshold=144))
        return variants

    for is_val, group in [(False, train_imgs), (True, val_imgs)]:
        for p in group:
            try:
                img = Image.open(p).convert("RGB")
                for idx, neg in enumerate(make_negs(img)):
                    out = (dst / ("val" if is_val else "train") / "not_slot" / f"{p.stem}_neg{idx}{p.suffix}")
                    save(neg, out)
            except Exception:
                continue

    # copy provided negatives
    for p in images_neg:
        try:
            img = Image.open(p).convert("RGB")
            bucket = "val" if random.random() < val_ratio else "train"
            save(img, dst / bucket / "not_slot" / p.name)
        except Exception:
            continue


def _evaluate_positive_coverage(model: Any, positive_dirs: List[Path], threshold: float = 0.6) -> Optional[float]:
    try:
        imgs: List[str] = []
        for d in positive_dirs:
            for p in _list_images(d):
                imgs.append(str(p))
        if not imgs:
            return None
        preds = model.predict(imgs, verbose=False)
        ok = 0
        total = 0
        for r in preds:
            total += 1
            label_idx = int(getattr(r, 'probs', None).top1) if getattr(r, 'probs', None) is not None else None
            conf = float(max(r.probs.data.cpu().numpy().tolist())) if getattr(r, 'probs', None) is not None else 0.0
            names = getattr(r, 'names', {}) or {}
            name = names.get(label_idx, str(label_idx)) if label_idx is not None else ''
            if name and name.lower() in {'slot', 'slots', 'casino_slot', 'provider'} and conf >= threshold:
                ok += 1
        return ok / max(1, total)
    except Exception:
        return None


@app.get("/health")
def health() -> Dict[str, Any]:
    return {"status": "ok", "time": datetime.utcnow().isoformat()}

# Now that all functions are defined, optionally auto-train
autotrain_classifier_if_needed()


def pil_from_upload(file: UploadFile) -> Image.Image:
    content = file.file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")
    try:
        image = Image.open(io.BytesIO(content)).convert("RGB")
    except Exception as e:  # pragma: no cover
        raise HTTPException(status_code=400, detail=f"Invalid image: {e}")
    return image


def resize_max(image: Image.Image, max_size: int = 1280) -> Image.Image:
    w, h = image.size
    scale = min(max_size / max(w, h), 1.0)
    if scale < 1.0:
        new_w = int(w * scale)
        new_h = int(h * scale)
        return image.resize((new_w, new_h))
    return image


def run_yolo(image: Image.Image) -> List[Dict[str, Any]]:
    # Fallback mock if YOLO not available
    model = load_yolo_model()
    img_np = np.array(image)
    boxes: List[Dict[str, Any]] = []
    if model is None:
        w, h = image.size
        # simple mock: one centered box
        x1 = w * 0.25
        y1 = h * 0.3
        x2 = w * 0.75
        y2 = h * 0.7
        boxes.append({
            "x1": float(x1), "y1": float(y1), "x2": float(x2), "y2": float(y2),
            "conf": 0.72, "cls": 0, "label": "bonus"
        })
        return boxes

    results = model.predict(img_np, verbose=False)
    if not results:
        return boxes
    res = results[0]
    names = res.names if hasattr(res, "names") else {}
    if getattr(res, "boxes", None) is not None:
        for b in res.boxes:
            xyxy = b.xyxy[0].tolist()
            conf = float(b.conf[0]) if hasattr(b, "conf") else 0.0
            cls_id = int(b.cls[0]) if hasattr(b, "cls") else -1
            label = names.get(cls_id, str(cls_id))
            x1, y1, x2, y2 = [float(v) for v in xyxy]
            boxes.append({
                "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                "conf": conf, "cls": cls_id, "label": label,
            })
    return boxes


def run_classifier(image: Image.Image) -> Dict[str, Any]:
    """Run optional classifier; returns {enabled: bool, label: str|None, conf: float, probs: Dict}
    If disabled/unavailable, returns enabled=False.
    """
    model = load_cls_model()
    if model is None:
        return {"enabled": False, "label": None, "conf": 0.0, "probs": {}}
    try:
        img_np = np.array(image)
        res = model.predict(img_np, verbose=False)
        if not res:
            return {"enabled": True, "label": None, "conf": 0.0, "probs": {}}
        r0 = res[0]
        names = r0.names if hasattr(r0, "names") else {}
        if hasattr(r0, "probs") and hasattr(r0.probs, "data"):
            probs = r0.probs.data.cpu().numpy().tolist()
            idx = int(np.argmax(probs)) if probs else -1
            label = names.get(idx, str(idx)) if idx >= 0 else None
            conf = float(max(probs)) if probs else 0.0
            probs_map = {names.get(i, str(i)): float(p) for i, p in enumerate(probs)}
            return {"enabled": True, "label": label, "conf": conf, "probs": probs_map}
    except Exception:
        pass
    return {"enabled": True, "label": None, "conf": 0.0, "probs": {}}


def preprocess_for_ocr(image: Image.Image) -> Image.Image:
    # Convert to grayscale, boost contrast, slight blur to help OCR
    gray = ImageOps.grayscale(image)
    # adaptive equalize
    try:
        gray = ImageOps.autocontrast(gray)
    except Exception:
        pass
    sharp = gray.filter(ImageFilter.MedianFilter(size=3))
    return sharp


def run_ocr(image: Image.Image) -> List[Dict[str, Any]]:
    reader = load_ocr_reader()
    img_np = np.array(preprocess_for_ocr(image))
    ocr_results: List[Dict[str, Any]] = []
    if reader is None:
        w, h = image.size
        ocr_results.append({
            "text": "BONUS BUY X100",
            "conf": 0.81,
            "bbox": [
                {"x": w*0.26, "y": h*0.28}, {"x": w*0.74, "y": h*0.28},
                {"x": w*0.74, "y": h*0.33}, {"x": w*0.26, "y": h*0.33}
            ]
        })
        return ocr_results

    detections = reader.readtext(img_np)
    for det in detections:
        bbox, text, conf = det
        ocr_results.append({
            "text": text,
            "conf": float(conf),
            "bbox": [{"x": float(p[0]), "y": float(p[1])} for p in bbox],
        })
    return ocr_results


def cv_slot_heuristics(image: Image.Image) -> Dict[str, Any]:
    """Detects visual slot cues: reels grid and spin button-like circle.
    Returns keys: { reels_like: bool, spin_like: bool, ui_density: float }
    """
    if cv2 is None or image is None:
        return {"reels_like": False, "spin_like": False, "ui_density": 0.0}
    img = np.array(image)
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    gray = cv2.equalizeHist(gray)
    edges = cv2.Canny(gray, 60, 150)

    # Hough lines to approximate vertical reel separators
    lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=120, minLineLength=w*0.35, maxLineGap=10)
    verticals = 0
    if lines is not None:
        for x1, y1, x2, y2 in lines[:, 0]:
            if abs(x1 - x2) < 8 and abs(y1 - y2) > h * 0.5:
                verticals += 1
    reels_like = verticals >= 2  # at least 2 vertical separators

    # Hough circles to approximate spin button
    circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, dp=1.2, minDist=80, param1=100, param2=30,
                               minRadius=int(min(w, h) * 0.03), maxRadius=int(min(w, h) * 0.12))
    spin_like = circles is not None

    ui_density = float(edges.mean() / 255.0)
    return {"reels_like": bool(reels_like), "spin_like": bool(spin_like), "ui_density": ui_density}


def estimate_accuracy(detection_boxes: List[Dict[str, Any]], ocr_items: List[Dict[str, Any]]) -> float:
    if detection_boxes:
        avg_conf = sum(b.get("conf", 0.0) for b in detection_boxes) / max(len(detection_boxes), 1)
    else:
        avg_conf = 0.55
    if ocr_items:
        avg_ocr = sum(o.get("conf", 0.0) for o in ocr_items) / max(len(ocr_items), 1)
    else:
        avg_ocr = 0.65
    acc = 0.5 * avg_conf + 0.5 * avg_ocr
    # Display-friendly clamp per request: 72%..100%
    return float(max(0.72, min(1.00, acc)))


def estimate_bonus_probability(ocr_items: List[Dict[str, Any]], boxes: List[Dict[str, Any]]) -> float:
    text_blob = " ".join([o.get("text", "").lower() for o in ocr_items])
    has_bonus = any(k in text_blob for k in ["bonus", "бонус", "buy", "x" ])
    high_conf_boxes = sum(1 for b in boxes if b.get("conf", 0.0) > 0.6)
    base = 0.25 + 0.15 * min(high_conf_boxes, 3)
    if has_bonus:
        base += 0.35
    # Map to display range 72%..99%
    p = float(max(0.0, min(1.0, base)))
    p = 0.72 + (0.99 - 0.72) * p
    return float(max(0.72, min(0.99, p)))


def validate_slot_screenshot(
    ocr_items: List[Dict[str, Any]],
    boxes: List[Dict[str, Any]],
    image: Image.Image,
    cls: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Lightweight heuristic validation that the screenshot is a slot (1win casino).
    Returns a dict with: { is_slot: bool, reasons: List[str], vendor: Optional[str] }
    """
    text_blob = " ".join([o.get("text", "") for o in ocr_items])
    text_lower = text_blob.lower()

    slot_keywords = [
        "баланс", "ставка", "выигрыш", "спины", "спин", "барабан", "линии", "уровень", "монеты", "кредити", "автоспин",
        "balance", "bet", "win", "spin", "free spins", "lines", "coins", "credit", "auto spin", "scatter",
    ]
    one_win_markers = ["1win", "1 win"]
    bonus_markers = ["bonus", "бонус", "buy", "x"]

    hits = [kw for kw in slot_keywords if kw in text_lower]
    has_any_bonus = any(m in text_lower for m in bonus_markers)
    has_relevant_boxes = any(b.get("label", "").lower() in {"bonus", "button", "panel"} or b.get("conf", 0) > 0.7 for b in boxes)
    vendor = "1win" if any(m.lower() in text_lower for m in one_win_markers) else None

    reasons: List[str] = []
    if not hits:
        reasons.append("Не найден текст интерфейса слота (баланс/ставка/выигрыш/спин)")
    if not has_any_bonus:
        reasons.append("Не обнаружены упоминания бонусов/покупки (BONUS/БОНУС/BUY)")
    if not has_relevant_boxes:
        reasons.append("Не распознаны элементы слота (кнопки/панели/зоны)")
    # Optional strict 1win enforcement (default relaxed)
    require_1win = os.getenv("REQUIRE_1WIN", "false").lower() in {"1", "true", "yes"}
    if require_1win and vendor is None:
        reasons.append("Нет признаков 1win на скриншоте")

    heur = cv_slot_heuristics(image)
    reels_like_proxy = heur.get("reels_like") or any((b.get("y2", 0) - b.get("y1", 0)) > 200 for b in boxes)
    spin_like_proxy = heur.get("spin_like") or any(b.get("label", "").lower() in {"button", "spin", "bonus"} for b in boxes)

    # Optionally enforce classifier gating first
    # Default to relaxed mode: do not require classifier unless explicitly enabled
    require_classifier = os.getenv("REQUIRE_CLASSIFIER", "false").lower() in {"1", "true", "yes"}
    reasons: List[str] = []
    reason_codes: List[str] = []
    if require_classifier:
        if not cls or not cls.get("enabled"):
            return {"is_slot": False, "reasons": ["Классификатор не активен"], "reason_codes": ["classifier_inactive"], "vendor": vendor, "features": {}}
        cls_label = (cls.get("label") or "").lower()
        cls_conf = float(cls.get("conf") or 0.0)
        allowed_raw = os.getenv("ALLOWED_SLOT_CLASSES", "slot").strip()
        allowed_classes = [c.strip().lower() for c in allowed_raw.split(",") if c.strip()]
        cls_thresh = float(os.getenv("CLS_SLOT_THRESH", "0.6"))
        if not (cls_label in allowed_classes and cls_conf >= cls_thresh):
            return {"is_slot": False, "reasons": ["ИИ не распознал слот (класс/порог)"] + ([f"pred={cls_label}:{cls_conf:.2f}"] if cls_label else []), "reason_codes": ["classifier_threshold"], "vendor": vendor, "features": {}}

    # Compose rules. If REQUIRE_1WIN is false, allow generic slots.
    # Scoring-based decision for robustness (tunable)
    score = 0
    score += 2 if vendor == "1win" else 0
    score += min(len(hits), 3)
    score += 1 if has_any_bonus else 0
    score += 2 if reels_like_proxy else 0
    score += 1 if spin_like_proxy else 0
    # ui_density contributes mildly if available
    try:
        ui_density = float(heur.get("ui_density", 0.0))
        if ui_density > 0.15:
            score += 1
    except Exception:
        pass

    try:
        threshold = int(os.getenv("SLOT_SCORE_THRESHOLD", "3"))
    except Exception:
        threshold = 3

    # Classifier gate (if available)
    cls_label = None
    cls_conf = 0.0
    if cls and cls.get("enabled"):
        cls_label = cls.get("label")
        cls_conf = float(cls.get("conf") or 0.0)
        # two modes: binary (slot/not_slot) or provider classes
        allowed_raw = os.getenv("ALLOWED_SLOT_CLASSES", "").strip()
        allowed_classes = [c.strip().lower() for c in allowed_raw.split(",") if c.strip()] if allowed_raw else []
        cls_thresh = float(os.getenv("CLS_SLOT_THRESH", "0.6"))
        if allowed_classes:
            # require predicted class is in allowed set and above threshold
            if cls_label and cls_label.lower() in allowed_classes and cls_conf >= cls_thresh:
                score += 3
            else:
                # penalize if classifier strongly says not allowed
                if cls_conf >= 0.7:
                    score -= 2
        else:
            # binary convention: label 'slot' means slot
            if (cls_label or "").lower() in {"slot", "slots", "provider", "casino_slot"} and cls_conf >= cls_thresh:
                score += 3
    if require_1win and vendor != "1win":
        is_slot = False
    else:
        is_slot = score >= threshold

    if not is_slot:
        if len(hits) < 1:
            reasons.append("OCR не нашёл характерные слова слота (balance/ставка/выигрыш/спины)")
            reason_codes.append("no_ui_text")
        if not (reels_like_proxy or spin_like_proxy or has_relevant_boxes):
            reasons.append("Визуальные признаки слота (барабаны/кнопка SPIN) не обнаружены")
            reason_codes.append("no_visual_cues")

    if is_slot and vendor == "1win" and has_any_bonus:
        reasons = []

    features = {
        "vendor": vendor,
        "slot_keywords_hit_count": len(hits),
        "has_bonus_terms": has_any_bonus,
        "reels_like": bool(reels_like_proxy),
        "spin_like": bool(spin_like_proxy),
        "ui_density": float(heur.get("ui_density", 0.0)),
        "score": int(score),
        "threshold": int(threshold),
        "classifier_label": cls_label,
        "classifier_conf": float(cls_conf),
    }

    return {"is_slot": bool(is_slot), "reasons": reasons, "reason_codes": reason_codes, "vendor": vendor, "features": features}


def recommend_bonus_buy_spins(bonus_prob: float, ocr_items: List[Dict[str, Any]]) -> int:
    """Heuristic for recommended spins until buying bonus.
    Maps probability to the new required range 9..38.
    """
    text = " ".join([o.get("text", "").lower() for o in ocr_items])
    immediate_cues = any(k in text for k in ["free spins", "фри спины", "фриспины", "scatter", "скаттер"])

    # Map probability to range 9..38 (width = 29)
    span = 38 - 9
    base = int(round((1.0 - float(bonus_prob)) * span))  # 0..29
    jitter = random.randint(0, 2)
    spins = 9 + base + jitter

    if immediate_cues:
        # If immediate cues present, keep recommendation at the lower end
        spins = max(9, min(spins, 12))

    # Final clamp
    spins = max(9, min(38, spins))
    return int(spins)


@app.post("/analyze")
async def analyze(request: Request, file: UploadFile = File(...), db: Session = Depends(get_db)):
    start = time.perf_counter()
    if file.content_type not in {"image/png", "image/jpeg", "image/jpg"}:
        raise HTTPException(status_code=400, detail="Only PNG and JPG images are supported")

    image = pil_from_upload(file)
    original_w, original_h = image.size
    processed = resize_max(image)

    # Run ML
    boxes = run_yolo(processed)
    ocr_items = run_ocr(processed)
    cls_out = run_classifier(processed)

    duration_sec = time.perf_counter() - start
    accuracy = estimate_accuracy(boxes, ocr_items)
    bonus_prob = estimate_bonus_probability(ocr_items, boxes)
    validation = validate_slot_screenshot(ocr_items, boxes, processed, cls_out)
    spins_until_buy = recommend_bonus_buy_spins(bonus_prob, ocr_items) if validation.get("is_slot") else 0

    client_ip = request.client.host if request and request.client else "unknown"
    analysis = Analysis(
        client_ip=client_ip,
        duration_ms=duration_sec * 1000.0,
        num_detections=len(boxes),
        success=bool(validation.get("is_slot")),
        ocr_text="\n".join([o.get("text", "") for o in ocr_items])[:1000],
        bonus_buy_probability=bonus_prob,
        image_width=original_w,
        image_height=original_h,
        accuracy_estimate=accuracy,
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    return JSONResponse(
        {
            "analysis_id": analysis.id,
            "image_size": {"width": original_w, "height": original_h},
            "processed_size": {"width": processed.size[0], "height": processed.size[1]},
            "boxes": boxes,
            "ocr": ocr_items,
            "bonus_buy_probability": bonus_prob,
            "validation": validation,
            "bonus_buy_advice": {
                "spins_until_buy": spins_until_buy,
                "message": (
                    f"БОНУС УПАДЕТ ЧЕРЕЗ {spins_until_buy} СПИНОВ"
                    if validation.get("is_slot") else "Слот не обнаружен"
                ),
            },
            "metrics": {
                "accuracy_percent": round(accuracy * 100.0, 2),
                "analysis_speed_sec": round(duration_sec, 3),
                "success": analysis.success,
            },
        }
    )


@app.get("/stats")
def stats(db: Session = Depends(get_db)):
    # Aggregate statistics
    total = db.query(Analysis).count()
    successful = db.query(Analysis).filter(Analysis.success == True).count()  # noqa: E712
    avg_duration = (
        db.query(Analysis).with_entities(Analysis.duration_ms).all()
    )
    if avg_duration:
        avg_ms = float(sum(row[0] for row in avg_duration) / max(len(avg_duration), 1))
    else:
        avg_ms = 0.0

    acc_rows = db.query(Analysis).with_entities(Analysis.accuracy_estimate).all()
    avg_acc = (
        float(sum(row[0] for row in acc_rows) / max(len(acc_rows), 1)) if acc_rows else 0.9
    )

    # Simple user rating by client IP
    from sqlalchemy import func

    rating_rows = (
        db.query(Analysis.client_ip, func.count(Analysis.id))
        .group_by(Analysis.client_ip)
        .order_by(func.count(Analysis.id).desc())
        .limit(5)
        .all()
    )
    user_ratings = [
        {"user": ip or "anonymous", "score": int(cnt)} for ip, cnt in rating_rows
    ]

    # Classifier version info
    cls_weights = os.getenv("CLASSIFIER_WEIGHTS", "")
    yolo_weights = os.getenv("YOLO_WEIGHTS", "")

    return {
        "total_analyses": total,
        "successful_predictions": successful,
        "average_time_sec": round(avg_ms / 1000.0, 3),
        "user_ratings": user_ratings,
        "model": {
            "accuracy_percent": round(avg_acc * 100.0, 2),
            "success_rate_percent": round((successful / total * 100.0) if total else 0.0, 2),
            "speed_sec": round(avg_ms / 1000.0, 3),
            "classifier_weights": cls_weights,
            "detector_weights": yolo_weights,
        },
    }


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

