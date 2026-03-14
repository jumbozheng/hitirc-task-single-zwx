# split_dataset.py
import os
import shutil
from pathlib import Path
import random


def split_dataset(source_images, source_labels, output_dir, train_ratio=0.8):
    output_path = Path(output_dir)
    (output_path / "images" / "train").mkdir(parents=True, exist_ok=True)
    (output_path / "images" / "val").mkdir(parents=True, exist_ok=True)
    (output_path / "labels" / "train").mkdir(parents=True, exist_ok=True)
    (output_path / "labels" / "val").mkdir(parents=True, exist_ok=True)

    # 获取所有图片文件
    image_files = []
    for ext in ["*.jpg", "*.jpeg", "*.png", "*.JPG", "*.JPEG", "*.PNG"]:
        image_files.extend(Path(source_images).glob(ext))

    # 打乱顺序
    random.seed(42)
    random.shuffle(image_files)

    # 计算划分点
    train_count = int(len(image_files) * train_ratio)

    print(f"总图片数: {len(image_files)}")
    print(f"训练集: {train_count} 张")
    print(f"验证集: {len(image_files) - train_count} 张")

    # 复制文件
    for idx, img_path in enumerate(image_files):
        # 确定是训练集还是验证集
        subset = "train" if idx < train_count else "val"

        # 复制图片
        dst_img = output_path / "images" / subset / img_path.name
        shutil.copy2(img_path, dst_img)

        # 复制对应的标注文件
        label_name = img_path.stem + ".txt"
        src_label = Path(source_labels) / label_name

        if src_label.exists():
            dst_label = output_path / "labels" / subset / label_name
            shutil.copy2(src_label, dst_label)
        else:
            print(f"警告: 找不到标注文件 {label_name}")

    print("数据集划分完成！")


if __name__ == "__main__":
    # 修改为你的实际路径
    SOURCE_IMAGES = "data/handler"  # 原始图片文件夹
    SOURCE_LABELS = "data/handler_txt"  # 原始标注文件夹
    OUTPUT_DIR = "dataset"  # 输出目录

    split_dataset(SOURCE_IMAGES, SOURCE_LABELS, OUTPUT_DIR, train_ratio=0.8)
