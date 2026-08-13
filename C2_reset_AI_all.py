import numpy as np
import pyautogui
import time
import glob
import shutil
import re
import gc
from PIL import Image
import os
import threading
import datetime
import cv2
import argparse
from pathlib import Path
import torch
import torch.backends.cudnn as cudnn
from numpy import random

import schedule
import xml.etree.ElementTree as ET
import subprocess
import json
from ultralytics import YOLO,settings

gpu_lock = threading.Lock()
def safe_clear_file(path):
    """安全清空檔案內容"""
    try:
        with open(path, "w") as f:
            f.truncate(0)
    except Exception as e:
        print(f"Clear file failed: {e}")


def process_images(mc, action="delete"):
    """統一處理圖片搬移或刪除"""
    src_dir = rf"\\10.11.35.96\BD80-3000$\c2\reset\{mc}\image"
    dst_dir = rf"\\10.11.35.96\BD80-3000$\c2\reset\png"

    if not os.path.exists(src_dir): return

    try:
        files = os.listdir(src_dir)
        for f in files:
            src_path = os.path.join(src_dir, f)
            if action == "move":
                os.makedirs(dst_dir, exist_ok=True)
                shutil.move(src_path, os.path.join(dst_dir, f))
            else:
                os.remove(src_path)
    except Exception as e:
        print(f"File Op Error ({mc}): {e}")
#def wait():
#    trigger = True
#    while trigger == True:
#        try:
#            with open(rf"\\10.11.35.96\BD80-3000$\c2\reset\wait_time.txt", 'r') as testtxt:
#                x = testtxt.readlines()
#                time.sleep(1)
#                for line in x:
#                    if "detect" in line:
#                        with open(rf"\\10.11.35.96\BD80-3000$\c2\reset\wait_time.txt", "w") as txt:
#                            txt.truncate(0)
#                        time.sleep(1)
#                        detect()
#                        try:
#                            files = os.listdir(r"\\10.11.35.96\BD80-3000$\c2\reset\image")
#                            for file in files:
#                                os.remove(os.path.join(r"\\10.11.35.96\BD80-3000$\c2\reset\image",file))
#                            #hutil.rmtree(r"\\10.11.35.96\BD80-3000$\c2\reset\image")
#                        except Exception as e:
#                            print(e)
#
#        except Exception as e:
#            print(e)
#            trigger = False
def monitor_file(mc):
    base_path = rf"\\10.11.35.96\BD80-3000$\c2\reset\{mc}"
    wait_time_path = f"{base_path}\wait_time.txt"
    image_dir = f"{base_path}\image"
    while True: # 取代 trigger 變數
        try:
            if not os.path.exists(wait_time_path):
                time.sleep(2)
                continue
            with open(wait_time_path, 'r') as f:
                content = f.read()

                if "detect" in content:
                    safe_clear_file(wait_time_path)
                    with gpu_lock:
                        detect(mc)

                    limit_file = rf"\\10.11.35.96\BD80-3000$\c2\reset\{mc}\reset_limit.txt"
                    has_limit = False

                    if os.path.exists(limit_file):
                        with open(limit_file, "r") as f:
                            lines = f.readlines()
                            # 檢查檔案是否不為空且包含 "limit"
                            for line in lines:
                                if "limit" in line:
                                    parts = line.strip().split("_")
                                    if len(parts) >= 5:
                                        # 解析: 假設格式是 skip_type_mc_wafer_act
                                        detect_type, target_mc, wafer, wafer_act = parts[1], parts[2], parts[3], parts[
                                            4]
                                        process_images(mc, action="move")
                                        png2jpg(mc)
                                        reset_limit(wafer, target_mc, detect_type, wafer_act)
                                        has_limit = True
                                        break  # 處理完一個 limit 即可跳出

                    if not has_limit:
                        print(f"No limit found for {mc}, deleting images.")
                        process_images(mc, action="delete")
                elif "marking" in content:
                    safe_clear_file(wait_time_path)
                    with gpu_lock:
                        marking_ai(mc)
                    print("delete")
                    try:
                        files = os.listdir(rf"\\10.11.35.96\BD80-3000$\c2\reset\{mc}\image")
                        for file in files:
                            os.remove(os.path.join(rf"\\10.11.35.96\BD80-3000$\c2\reset\{mc}\image", file))
                    except Exception as e:
                        print(e)
                elif "flip_fail" in content:
                    safe_clear_file(wait_time_path)
                    with open(rf"\\10.11.35.96\BD80-3000$\c2\reset\{mc}\wait_detect.txt", "w") as txt:
                        txt.write("flip_reject_error")
                time.sleep(1)
        except Exception as e:
            print(f"Error reading: {e}")
            time.sleep(5)


def reset_limit(wafer, mc, detect_type, wafer_act):
    try:
        print("limit")
        token = "1dfe56c371da47c5a60c9e94c34fb3c3"
        url = "https://eventhub.kh.asegroup.com/v1/web_api/"
        REQUESTS_PROXIES = {"http": None, "https": None}
        #post_data = {"token": token}
        post_data = {
            "token": token,
            "event_data": {
                "wafer": wafer,
                "mc":mc,
                "detect_type":detect_type,
                "wafer_act":wafer_act
            }}
        response = requests.request("POST", url, json=post_data, verify=False, proxies=REQUESTS_PROXIES)
        print(response.json())
    except Exception as e:
        print(f"reset error {e}")



def wait():
    threads = []
    for i in range(0, 26):  # 从 01 到 25
        mc = f"A{i:02d}"  # 格式化为两位数
        file_path = rf"\\10.11.35.96\BD80-3000$\c2\reset\{mc}\wait_time.txt"

        try:
            with open(file_path, "w") as txt:
                # 以写入模式打开文件会自动清空文件
                pass
        except Exception as e:
            print(f"打开文件 {file_path} 时出错: {e}")
            continue  # 如果出错，跳过到下一个循环

        thread = threading.Thread(target=monitor_file, args=(mc,))
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()  # 等待所有线程完成

def marking_ai(mc):
    def detect_pin(img_path, die_size):
        # 1. 加載 YOLOv12 模型
        # 注意：請確保 weights 路徑正確，且環境已安裝 ultralytics
        model = YOLO(rf'B:\c2\reset\gif\pin_best.pt')

        # 2. 執行推論 (Inference)
        # imgsz: 推論尺寸, conf: 置信度, iou: NMS 閾值, device: 設備
        results = model.predict(
            source=img_path,
            imgsz=die_size,
            conf=0.45,
            iou=0.45,
            device='0',  # 如果沒有 GPU 請改 'cpu'
            save=False,  # 是否儲存結果圖
            verbose=False  # 是否印出詳細資訊
        )

        x0, y0 = 0, 0  # 預設值

        # 3. 處理結果 (Process Results)
        for r in results:
            # r.boxes 包含所有的偵測框
            if len(r.boxes) > 0:
                # 取得第一個偵測到的物件 (假設 pin 只有一個，或取信心值最高的)
                # 如果要過濾類別，可以使用 r.boxes.cls
                box = r.boxes[0]

                # 取得中心點座標 (xywh 格式: x_center, y_center, width, height)
                # .cpu().numpy() 轉為一般數值
                xywh = box.xywh.cpu().numpy()[0]
                x_center = xywh[0]
                y_center = xywh[1]

                # 4. 依照原邏輯計算比例
                x0 = round(x_center / die_size, 2)
                y0 = round(y_center / die_size, 2)

                break  # 找到第一個就跳出，符合原代碼邏輯

        return x0, y0

    def detect_marking(mc, die_size):
        try:
            # 設定參數
            weights = rf'B:\c2\reset\gif\best_marking.pt'
            source_path = fr"B:\c2\reset\{mc}\vision\rotate.jpg"
            remote_path = fr"\\10.11.35.96\BD80-3000$\c2\reset\{mc}\vision"
            wait_txt_path = rf"\\10.11.35.96\BD80-3000$\c2\reset\{mc}\wait_detect.txt"

            # 1. 檢查目錄與檔案
            if not os.path.exists(remote_path):
                with open(wait_txt_path, "w") as txt:
                    txt.write("No images found.\n")
                return
            elif len(os.listdir(remote_path)) == 0:
                with open(wait_txt_path, "w") as txt:
                    txt.write("No images found.\n")
                return

            # 2. 載入 YOLOv12 模型
            model = YOLO(weights)

            # 3. 執行推理
            # conf: 置信度, iou: NMS 閾值, imgsz: 推理尺寸, device: 0 (GPU)
            # stream=False 因為您是單張處理，使用 predict 即可
            t0 = time.time()
            results = model.predict(
                source=source_path,
                imgsz=die_size,
                conf=0.5,
                iou=0.35,
                device='0',
                agnostic_nms=True,
                save=True  # 若需偵錯可改為 True
            )

            # 4. 處理偵測結果
            coorp, marking = [], []
            for result in results:
                if len(result.boxes) > 0:
                    # 呼叫您的處理函式，傳入 result.boxes (包含 xyxy, conf, cls)
                    coorp, marking = process_detections(result.boxes, die_size)

            print(f'Done. ({time.time() - t0:.3f}s)')
            return coorp, marking

        except Exception as e:
            timeymdhms = time.strftime("%Y%m%d-%H%M%S")
            log_dir = fr"B:\c2\reset\log\marking"
            os.makedirs(log_dir, exist_ok=True)
            with open(os.path.join(log_dir, f"{mc}_{timeymdhms}.txt"), "w+") as log:
                log.write(f"marking ai error: {str(e)}")
            print(f"marking ai error: {e}")

    def process_detections(boxes, die_size, y_threshold=0.03):
        whatlable = []
        # YOLOv12 的 boxes 物件包含 cls, xyxy 等屬性
        # 這裡 reversed(boxes) 保持您原本從後往前的邏輯
        for box in reversed(boxes):
            label = int(box.cls[0])
            if label != 0:
                # xyxy[0]: x1, [1]: y1, [2]: x2, [3]: y2
                xyxy = box.xyxy[0]
                x1_center = (xyxy[0].item() + xyxy[2].item()) / 2
                y1_center = (xyxy[1].item() + xyxy[3].item()) / 2

                # 假設 get_label_name 是您自定義的函式
                label_name = get_label_name(label)
                whatlable.append([label_name, round(x1_center / die_size, 2), round(y1_center / die_size, 2)])

        grouped_labels = []
        current_group = []
        # Sort by y coordinate first
        whatlable_sorted = sorted(whatlable, key=lambda item: item[2])
        for label in whatlable_sorted:
            if not current_group:
                current_group.append(label)
            else:
                # Check if the current label's y coordinate is within the threshold of the last group's y coordinate
                if abs(label[2] - current_group[-1][2]) <= y_threshold:
                    current_group.append(label)
                else:
                    # If the current group is complete, sort it by x coordinate and add to grouped_labels
                    grouped_labels.append(sorted(current_group, key=lambda item: item[1]))
                    current_group = [label]
        # Don't forget to add the last group
        if current_group:
            grouped_labels.append(sorted(current_group, key=lambda item: item[1]))
        # for i in range(len(grouped_labels)):
        # print(grouped_labels[i])
        # Flatten the list of grouped labels
        # final_sorted_labels = [item for sublist in grouped_labels for item in sublist]
        marking = ""
        for row in range(len(grouped_labels) - 1):
            for char in range(len(grouped_labels[row])):
                marking += grouped_labels[row][char][0]
            marking += "\n"
        return grouped_labels, marking

    def get_label_name(label):
        label_map = {
            1: "E", 2: "2", 3: "0", 4: "W", 5: "8", 6: "5", 7: "P", 8: "3",
            9: "J", 10: "4", 11: "1", 12: "Y", 13: "F", 14: "Q", 15: "M",
            16: "6", 17: "X", 18: "L", 19: "S", 20: "C", 21: "9", 22: "T",
            23: "7", 24: "Z", 25: "K", 26: "U", 27: "R", 28: "B", 29: "H",
            30: "D", 31: "G", 32: "N", 33: "V", 41: "A", 42: "u", 43: "a",
            44: "l", 45: "c", 46: "o", 47: "m"
        }
        return label_map.get(label, "Unknown")

    dir_path = fr"B:\c2\reset\{mc}\image"
    img_path = os.path.join(dir_path,os.listdir(dir_path)[0])
    #img_path = r"D:\C2\Val\val\20251210\A01_Retry - H EMQM93 EMQM93.07 X033Y001_F6 - 000001"
    time.sleep(0.5)
    try:
        image = cv2.imread(f"{img_path}")
    except:
        time.sleep(2.5)
        image = cv2.imread(f"{img_path}")
    cv2.imwrite(fr"B:\c2\reset\{mc}\vision\org.jpg", image)
    x2, y2 = image.shape[:2]
    angle = 0
    pin_x,pin_y = detect_pin(img_path,x2)
    print(pin_x,pin_y)
    #if "rodna" in recipe:
    #    #image_cut = image_cut
    #    angle = 0
    #else:
    if pin_x < 0.5 and pin_y < 0.5:
        angle = "270"
        image =  cv2.rotate(image, cv2.ROTATE_90_COUNTERCLOCKWISE)
    elif pin_x > 0.5 and pin_y < 0.5:
        angle = "180"
        image = cv2.rotate(image, cv2.ROTATE_180)
    elif pin_x < 0.5 and pin_y > 0.5:
        angle = "0"
        image = image
    elif pin_x > 0.5 and pin_y > 0.5:
        angle = "90"
        image = cv2.rotate(image, cv2.ROTATE_90_CLOCKWISE)
    cv2.imwrite(fr"B:\c2\reset\{mc}\vision\rotate.jpg",image)
    coorp,marking = detect_marking(mc,x2)
    print(coorp)
    print(marking)
    #print(marking)
    with open(rf"\\10.11.35.96\BD80-3000$\c2\reset\{mc}\marking_info.txt", "w") as txt:
        txt.write(f"{pin_x}#{pin_y}#{angle}")
    with open(rf"\\10.11.35.96\BD80-3000$\c2\reset\{mc}\marking_info.json", "w") as txt:
        json.dump(coorp,txt)
    with open(rf"\\10.11.35.96\BD80-3000$\c2\reset\{mc}\wait_detect.txt", "w") as txt:
        txt.write(f"{marking}")




def png2jpg(mc):
    try:
        # 確保目標資料夾存在
        source_folder = rf"B:\c2\reset\png"
        target_folder = rf"B:\c2\reset\reset_limit"
        if not os.path.exists(target_folder):
            os.makedirs(target_folder)

        # 遍歷源資料夾中的所有文件
        for filename in os.listdir(source_folder):
            if filename.endswith('.png'):
                # 構建完整的文件路徑
                png_file_path = os.path.join(source_folder, filename)
                jpg_file_path = os.path.join(target_folder, filename[:-4] + '.jpg')  # 將 .png 改為 .jpg

                # 打開 PNG 文件並轉換為 JPG
                with Image.open(png_file_path) as img:
                    # 將圖像轉換為 RGB 模式（JPG 不支持透明度）
                    rgb_img = img.convert('RGB')
                    # 保存為 JPG 格式
        for file in os.listdir(r"B:\c2\reset\png"):
            os.remove(os.path.join(r"B:\c2\reset\png",file))
                #print(f"已轉換: {png_file_path} -> {jpg_file_path}")
    except Exception as e:
        print(e)


def detect(mc):
    print(f"Processing Machine: {mc}")
    try:
        today = datetime.datetime.now().strftime("%Y%m%d")
        alarm_type = []

        # --- 路徑設定 ---
        weights_path = r'D:\yolov12-main\runs\train\exp\weights\best.pt'
        source_dir = rf"\\10.11.35.96\BD80-3000$\c2\reset\{mc}\image"
        save_base_dir = Path(rf"\\10.11.35.96\BD80-3000$\c2\reset\recent\{today}")
        wait_txt_path = rf"\\10.11.35.96\BD80-3000$\c2\reset\{mc}\wait_detect.txt"

        # 1. 檢查目錄與檔案 (比照原邏輯)
        if not os.path.exists(source_dir) or len(os.listdir(source_dir)) == 0:
            with open(wait_txt_path, "w") as txt:
                txt.write("No images found.\n")
            print("no dir or file")
            return

        # 2. 載入 YOLOv12 模型
        model = YOLO(weights_path)

        # 3. 執行推理
        # YOLOv12 自動處理 Warmup 與 NMS
        results = model.predict(
            source=source_dir,
            conf=0.25,
            iou=0.45,
            imgsz=640,
            device='0',
            save=False,  # 我們自定義存檔邏輯
            save_txt=False
        )

        # 4. 處理結果
        # 類別對照表 (確保 alarm_type 寫入與原邏輯一致)
        class_map = {
            0: "contam", 1: "corner_chipping", 2: "crack", 3: "die",
            4: "double_unit", 5: "edge_chipping", 6: "flip_die",
            7: "grinding_mark", 8: "peeling", 9: "pickup_fail", 10: "die_shift"
        }

        for result in results:
            p = Path(result.path)
            # 如果這張圖有偵測到物件
            if len(result.boxes) > 0:
                # 取得繪製好框的影像 (對應 plot_one_box)
                im0 = result.plot()

                # 遍歷偵測框
                for box in result.boxes:
                    cls_id = int(box.cls)
                    label_name = class_map.get(cls_id, f"unknown_{cls_id}")

                    # 寫入 alarm_type 紀錄
                    alarm_type.append(f"{p.name}")
                    alarm_type.append(label_name)

                    # 分類存檔路徑
                    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    class_dir = save_base_dir / label_name
                    class_dir.mkdir(parents=True, exist_ok=True)

                    save_path = str(class_dir / f"{mc}_{timestamp}_{p.name}")

                    # 儲存影像
                    cv2.imwrite(save_path, im0)
                    print(f"結果圖像已保存到: {save_path}")

        # 5. 釋放記憶體並寫入 txt
        gc.collect()
        with open(wait_txt_path, "w") as txt:
            for alarm in alarm_type:
                txt.write(f"{alarm}\n")

        time.sleep(3)

    except Exception as e:
        print(f"detect_fail_{e}")
        # 發生錯誤時的例外處理 (維持原邏輯)
        if not os.path.exists(source_dir) or len(os.listdir(source_dir)) == 0:
            with open(wait_txt_path, "w") as txt:
                txt.write("No images found.\n")
        else:
            gc.collect()
            with open(wait_txt_path, "w") as txt:
                txt.write("error\n")  # 原邏輯為 fr"detect_fail_{e}" 的簡化或特定內容


if __name__ == "__main__":
    wait()