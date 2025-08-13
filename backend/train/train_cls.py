import argparse
from ultralytics import YOLO


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--data_dir', required=True, help='Root with train/ and val/ subdirs, each containing class subfolders')
    p.add_argument('--model', default='yolov8n-cls.pt')
    p.add_argument('--epochs', type=int, default=30)
    p.add_argument('--img', type=int, default=256)
    p.add_argument('--batch', type=int, default=32)
    p.add_argument('--out', default='runs/cls/slots')
    args = p.parse_args()

    model = YOLO(args.model)
    model.train(
        data=args.data_dir,
        epochs=args.epochs,
        imgsz=args.img,
        batch=args.batch,
        project=args.out,
        name='exp',
        exist_ok=True,
        # лёгкие аугментации для повышения обобщения на слот-скринах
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


if __name__ == '__main__':
    main()

