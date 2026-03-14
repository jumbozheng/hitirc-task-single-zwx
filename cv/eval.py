# pyright: reportMissingImports=false

from ultralytics import YOLO
import cv2
from pathlib import Path


def eval(
    model_path="runs/detect/door_handle_v1/weights/best.pt",
    test_dir="dataset/images/val",
    output_dir="runs/eval",
):
    # 加载模型
    model = YOLO(model_path)
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    test_images = list(Path(test_dir).glob("*.jpg"))

    print(f"找到 {len(test_images)} 张测试图片")

    for img in test_images:
        results = model(str(img))

        # 保存结果
        for _, result in enumerate(results):
            annotated = result.plot()
            output_path = Path(output_dir) / img.name
            cv2.imwrite(str(output_path), annotated)

    print(f"\n结果已保存到: {output_dir}")


if __name__ == "__main__":
    eval()
