from ultralytics import YOLO

model = YOLO("yolov8n.pt")

model.train(
    data="door_handle.yaml", epochs=100, imgsz=640, batch=16, name="door_handle_v1"
)

print("训练完成")
