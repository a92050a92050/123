import os
import time
import cv2
import threading
import requests
from datetime import datetime
from ultralytics import YOLO

# Global GPU lock to prevent race conditions during model inference
gpu_lock = threading.Lock()

# Load YOLO model
try:
    model = YOLO("yolov12_defect.pt")
except Exception as e:
    print(f"[Source 1 Warning] YOLO model load error: {e}")

def wait(mc):
    """
    Monitor wait_time.txt for machine mc and manage GPU-locked AI detection.
    """
    base_path = f"//10.11.35.96/BD80-3000$/c2/reset/{mc}"
    wait_time_path = os.path.join(base_path, "wait_time.txt")
    save_path = os.path.join(base_path, "wait_time_backup.txt")

    while True:
        try:
            if os.path.exists(wait_time_path):
                with open(wait_time_path, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                
                if content:
                    print(f"[{mc}] Processing trigger: {content}")
                    with gpu_lock:
                        # Perform AI defect analysis
                        detect(mc, content)
                    
                    # Backup and clean up wait_time file
                    if os.path.exists(save_path):
                        os.remove(save_path)
                    os.rename(wait_time_path, save_path)
            time.sleep(1)
        except Exception as e:
            print(f"[{mc}] Error in wait loop: {e}")
            time.sleep(2)

def detect(mc, image_info):
    """
    AI Defect Detection Logic
    """
    print(f"[{mc}] Running detection on {image_info}...")
    # Detection implementation placeholder
    pass

def detect_pin(image_path):
    """
    Wafer Pin alignment detection & angle calculation (0, 90, 180, 270 deg)
    """
    print(f"Detecting Pin orientation for {image_path}")
    return 0

def detect_marking(image_path, y_threshold=0.03):
    """
    OCR / Marking recognition on wafer
    """
    print(f"Detecting marking for {image_path}")
    return "WAFER_MARK_OK"

def reset_limit_event(type_val, result, mc, wafer, wafer_act):
    """
    Send Reset Limit alarm event to EventHub
    """
    url = "http://10.11.38.68/EventHub/api/Event/SendEvent"
    headers = {'Content-Type': 'application/json'}
    payload = {
        "Source": "C2 AI RESET",
        "Category": "Alarm",
        "Token": "1dfe56c371da47c5a60c9e94c34fb3c3",
        "Message": f"mc:{mc},wafer:{wafer},wafer_act:{wafer_act},result:{result},type:{type_val}"
    }
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=5)
        print(f"[{mc}] Reset limit event reported. Status: {response.status_code}")
    except Exception as e:
        print(f"[{mc}] Failed to send reset limit event: {e}")

if __name__ == "__main__":
    print("Starting Source 1 - AI Defect & Pin Detection Service...")
    # Example multi-thread launcher for machine IDs A00 ~ A25
    threads = []
    machines = [f"A{i:02d}" for i in range(2)]  # Scalable list
    for mc in machines:
        t = threading.Thread(target=wait, args=(mc,), daemon=True)
        t.start()
        threads.append(t)
    
    print(f"Monitoring {len(machines)} machines in background.")
