from ultralytics import YOLO

model = YOLO(r"E:\Project\Code_and_Data\YOLO_Realtime\models\license_plate_recognition_v1.pt")

print(model.names)
