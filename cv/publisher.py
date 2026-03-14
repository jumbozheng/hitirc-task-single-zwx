# pyright: reportMissingImports=false

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Point
import cv2
from pathlib import Path
from ultralytics import YOLO


class Publisher(Node):
    def __init__(self):
        super().__init__("pixel_publisher")

        self.publisher = self.create_publisher(Point, "pixel", 10)

        # 加载模型
        model_path = "runs/detect/door_handle_v1/weights/best.pt"
        self.get_logger().info(f"加载YOLO模型: {model_path}")
        self.model = YOLO(model_path)

        test_dir = "data/handler/"
        self.image_paths = list(Path(test_dir).glob("*.jpg"))
        self.get_logger().info(f"找到 {len(self.image_paths)} 张图片")

        self.idx = 0

        self.timer = self.create_timer(1.0, self.timer_callback)
        self.get_logger().info("坐标发布节点已启动")

    def timer_callback(self):
        if self.idx >= len(self.image_paths):
            self.get_logger().info("坐标发布完成")
            self.timer.cancel()  # 停止定时器
            return

        img_path = str(self.image_paths[self.idx])
        frame = cv2.imread(img_path)

        if frame is None:
            self.get_logger().warning(f"无法读取图片: {img_path}")
            self.idx += 1
            return

        self.get_logger().info(
            f"[处理图片 {self.idx + 1}/{len(self.image_paths)}]: {Path(img_path).name}"
        )

        # YOLO推理
        results = self.model(frame, verbose=False)
        annotated_frame = results[0].plot()

        # 遍历检测框并发布中心点坐标
        for result in results:
            boxes = result.boxes
            for box in boxes:

                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()

                cx = float((x1 + x2) / 2.0)
                cy = float((y1 + y2) / 2.0)

                msg = Point()
                msg.x = cx
                msg.y = cy
                msg.z = 0.0

                self.publisher.publish(msg)
                self.get_logger().info(f"识别到目标发布坐标: x={cx:.1f}, y={cy:.1f}")

                cv2.circle(annotated_frame, (int(cx), int(cy)), 5, (0, 0, 255), -1)

        # 显示画面
        cv2.imshow("Handler Detection", annotated_frame)
        cv2.waitKey(1)

        self.idx += 1

    def destroy_node(self):
        cv2.destroyAllWindows()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = Publisher()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
