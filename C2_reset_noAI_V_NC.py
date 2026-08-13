import os
import time
import glob
import shutil
import subprocess
import datetime
import ctypes
import json
import pyautogui
import pyperclip
import schedule
import sys
import numpy as np
import ast
import cv2
pyautogui.FAILSAFE = False


def smart_drag_with_offset(p1_x, p1_y, p2_x, p2_y, offset_val, duration_speed):
    """
    確保從物理左上拉到右下，且左上點用 -offset，右下點用 +offset
    """
    # 1. 先找出物理上的極值 (不論傳入順序)
    raw_min_x, raw_max_x = min(p1_x, p2_x), max(p1_x, p2_x)
    raw_min_y, raw_max_y = min(p1_y, p2_y), max(p1_y, p2_y)

    # 2. 依照您的要求：左上(min)點用減，右下(max)點用加
    final_start_x = raw_min_x - offset_val
    final_start_y = raw_min_y - offset_val
    final_end_x = raw_max_x + offset_val
    final_end_y = raw_max_y + offset_val

    # 3. 執行動作
    pyautogui.moveTo(final_start_x, final_start_y, duration=duration_speed)
    pyautogui.mouseDown()
    pyautogui.moveTo(final_end_x, final_end_y, duration=duration_speed)
    pyautogui.mouseUp()
def wait():
    teach_nums = 0
    wafer_before = ""
    def run_stats():
        try:
            with open(fr"\\{ip_nas}\BD80-3000$\\c2\reset\runstat\vision\{mc}_run.txt", "w") as txt:
                txt.truncate(0)
                txt.write(time.strftime("%Y%m%d_%H%M"))
        except Exception as e:
            print(e)

    schedule.every().hour.at(":00").do(run_stats)
    schedule.every().hour.at(":30").do(run_stats)
    trigger = True
    while trigger == True:

        time.sleep(0.5)
        try:
            with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\c2_reset.txt", 'r') as testtxt:
                x = testtxt.readlines()
                time.sleep(1)
                for line in x:
                    if "num" in line:
                        num = line.split("num")[1].split(",")[0]
                        alarmcode = line.split("alarmcode")[1]
                        with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\c2_reset.txt", 'w') as testtxt:
                            testtxt.truncate(0)
                        move_image(num,alarmcode)

                    elif "alarm" in line:
                        taskclose()
                        image_name = line.split("alarm")[1]
                        with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\c2_reset.txt", 'w') as testtxt:
                            testtxt.truncate(0)
                        save_image(image_name,"alarm")
                        #pyautogui.moveTo(80, 310, duration=0.1)
                        taskopen(mc)
                        #pyautogui.mouseDown()
                        #time.sleep(0.1)
                        #pyautogui.mouseUp()
                        #time.sleep(0.1)
                    elif "marking" in line:
                        taskclose()
                        image_name = line.split("marking")[1]
                        with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\c2_reset.txt", 'w') as testtxt:
                            testtxt.truncate(0)
                        save_image(image_name,"marking")
                        taskopen(mc)
                    elif "teach" in line:
                        wafer = line.split("teach")[0].split(".")[0]
                        recipe = line.split("teach")[1]
                        if wafer != wafer_before:
                            teach_nums = 0
                        elif wafer == wafer_before:
                            teach_nums += 1
                        wafer_before = wafer
                        if teach_nums < 3:
                            with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\c2_reset.txt", 'w') as testtxt:
                                testtxt.truncate(0)
                            with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\marking_info.json", 'r+') as f:
                                coorp = json.load(f)
                                #print(coorp)
                                f.seek(0)
                                f.truncate(0)  # 將檔案截斷為 0 位元組
                            with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\marking_info.txt", 'r+') as txt:
                                marking_info = txt.read()
                                print(marking_info)
                                pin_x =  marking_info.split("#")[0]
                                pin_y =  marking_info.split("#")[1]
                                angle =  marking_info.split("#")[2]
                                txt.truncate(0)

                            taskclose()
                            timeymdhms = teach(ip_nas,coorp,angle,recipe,pin_x,pin_y,teach_nums)
                            taskopen(mc)
                            with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\wait_marking.txt", "w") as txt:
                                txt.write(rf"finish_{timeymdhms}")
                            print("finish")
                        else:
                            with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\wait_marking.txt", "w") as txt:
                                txt.write(rf"nums_{timeymdhms}")
                            print("nums")
        except Exception as e:
            taskopen(mc)
            print(f"trigger_{e}")
            trigger = False
            os._exit(0)
        schedule.run_pending()

def teach(ip_nas,coorp,angle,recipe,pin_x,pin_y,teach_nums):
    timeymdhms = time.strftime("%Y%m%d-%H%M%S")
    def find_closest_white_center(image_path):
        # 读取黑白图片
        image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)

        # 二值化处理，将白色区域变为255，黑色区域变为0
        _, binary_image = cv2.threshold(image, 127, 255, cv2.THRESH_BINARY)

        # 查找轮廓
        contours, _ = cv2.findContours(binary_image, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # 获取图像的中心
        height, width = binary_image.shape
        center_x, center_y = width // 2, height // 2

        # 初始化最小距离和最近的白色区域的中心
        min_distance = float('inf')
        closest_center = None

        # 遍历所有轮廓
        for contour in contours:
            # 计算轮廓的中心
            M = cv2.moments(contour)
            if M['m00'] != 0:
                cX = int(M['m10'] / M['m00'])
                cY = int(M['m01'] / M['m00'])

                # 计算中心到轮廓中心的距离
                distance = np.sqrt((cX - center_x) ** 2 + (cY - center_y) ** 2)

                # 更新最小距离和最近的中心
                if distance < min_distance:
                    min_distance = distance
                    cX =int(cX/width*578)
                    cY =int(cY/height*578)
                    closest_center = (cX, cY)

        return closest_center
    speed = 0.25
    def click():
        pyautogui.mouseDown()
        time.sleep(0.1)
        pyautogui.mouseUp()
        time.sleep(0.1)

    def paste_uppercase(text):
        # 將文字轉大寫並放入剪貼簿
        pyperclip.copy(text.upper())
        # 執行 Ctrl + V (Mac 使用 command)
        pyautogui.hotkey('ctrl', 'v')



    try:
        pyautogui.moveTo(500, 255, duration=speed)
        click()
        time.sleep(0.2)
        pyautogui.moveTo(105, 55, duration=speed)  # Production
        click()
        time.sleep(0.8)

        pyautogui.moveTo(35, 55, duration=speed)  # Login
        click()
        time.sleep(1.5)
        pyautogui.moveTo(590, 455, duration=speed)  # User
        click()
        time.sleep(0.2)
        pyautogui.hotkey('ctrl', 'a')
        time.sleep(0.2)
        pyautogui.press("backspace")
        time.sleep(0.2)
        paste_uppercase("K07871")
        time.sleep(0.5)
        pyautogui.press("tab")
        time.sleep(0.2)
        pyautogui.hotkey('ctrl', 'a')
        time.sleep(0.2)
        pyautogui.press("backspace")
        time.sleep(0.2)
        pyautogui.write("7871")
        pyautogui.press("enter")

        # --- 修改後的 While 迴圈重試機制 ---
        retry_count = 0
        max_retries = 3
        img_fail = rf'\\{ip_nas}\BD80-3000$\c2\reset\gif\loginfail.png'

        # 只要偵測到失敗圖示，且重試次數還沒超過，就一直執行
        while pyautogui.locateCenterOnScreen(img_fail, confidence=0.8) is not None:
            retry_count += 1
            pyautogui.press("enter")  # 關閉失敗視窗
            time.sleep(0.5)
            # 重新輸入帳號或確認狀態 (這裡採用你原本的補打邏輯)
            pyautogui.press("capslock")
            paste_uppercase("K07871")
            time.sleep(0.2)
            pyautogui.press("enter")
            time.sleep(0.5)  # 等待登入反應
            if retry_count >= max_retries:
                break
        if pyautogui.locateCenterOnScreen(img_fail, confidence=0.8) is not None:
            return
        pyautogui.moveTo(540, 730, duration=speed)  # Teach
        click()
        time.sleep(1.5)
        time.sleep(1.5)
        pyautogui.moveTo(1263, 763, duration=speed)  # close osk
        click()
        pyautogui.moveTo(1263, 763, duration=speed)  # close osk
        click()
        pyautogui.moveTo(1263, 803, duration=speed)  # close osk
        click()
        pyautogui.moveTo(1263, 803, duration=speed)  # close osk
        click()
        time.sleep(1)


        rotate_centerx = 829
        rotate_centery = 435
        left = rotate_centerx - 829
        top = rotate_centery - 435
        left_new = left + 96
        top_new = top + 213
        try:
            rotate_centerx, rotate_centery = pyautogui.locateCenterOnScreen(rf"\\{ip_nas}\BD80-3000$\c2\reset\image\rotate.png", confidence=0.7)
            left = rotate_centerx - 829
            top = rotate_centery - 435
            left_new = left + 96
            top_new = top + 213
        except Exception as e:
            print(e)


        centerx,centery = find_closest_white_center(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\vision\org.jpg")


        pyautogui.moveTo(left_new+292,top_new+292)
        pyautogui.mouseDown()
        pyautogui.moveTo(centerx+left_new,centery+top_new)
        pyautogui.mouseUp()

        pyautogui.moveTo(rotate_centerx, rotate_centery, duration=speed) # rotate
        click()
        pyautogui.moveTo(rotate_centerx, rotate_centery, duration=speed) # rotate
        click()
        pyautogui.moveTo(rotate_centerx, rotate_centery, duration=speed) # rotate
        click()
        screenshot = pyautogui.screenshot()
        screenshot.save(fr"\\{ip_nas}\BD80-3000$\c2\reset\log\marking\{mc}_{timeymdhms}_locate.jpg")
        pyautogui.moveTo(left+925, top+755, duration=speed)  # next
        click()
        pyautogui.moveTo(left+925, top+755, duration=speed)  # next
        click()
        pyautogui.moveTo(left+925, top+755, duration=speed)  # next
        click()
        pyautogui.moveTo(left+925, top+755, duration=speed)  # next
        click()
        pyautogui.moveTo(left+925, top+755, duration=speed)  # next
        click()
        if pyautogui.locateCenterOnScreen(rf"\\{ip_nas}\BD80-3000$\c2\reset\image\template.jpg", confidence=0.7) != None:
            if teach_nums == 0:
                pyautogui.moveTo(left+830, top+370, duration=speed)  # next
                click()
            elif teach_nums == 1:
                pyautogui.moveTo(left+1030, top+370, duration=speed)  # next
                click()
            elif teach_nums == 2:
                pyautogui.moveTo(left+830, top+580, duration=speed)  # next
                click()
        pyautogui.moveTo(left+925, top+755, duration=speed)  # next
        click()
        try:
            pyautogui.moveTo(pyautogui.locateCenterOnScreen(rf"\\{ip_nas}\BD80-3000$\c2\reset\image\skip.png", confidence=0.5), duration=speed)
            click()
        except:
            print("auto skip fail")
        pyautogui.moveTo(left+596, top+572, duration=speed)  # next
        click()
        pyautogui.moveTo(left+618, top+594, duration=speed)  # next
        click()
        pyautogui.moveTo(left+925, top+755, duration=speed)  # next
        click()
        time.sleep(2)
        pyautogui.moveTo(1263, 763, duration=speed)  # close osk
        click()
        pyautogui.moveTo(1263, 763, duration=speed)  # close osk
        click()
        pyautogui.moveTo(1263, 803, duration=speed)  # close osk
        click()
        pyautogui.moveTo(1263, 803, duration=speed)  # close osk
        click()
        print(recipe)
        marktimes = 0
        while marktimes < 10 and pyautogui.locateCenterOnScreen(rf"\\{ip_nas}\BD80-3000$\c2\reset\image\mark.png", confidence=0.7) == None:
            print(marktimes)
            pyautogui.moveTo(left+925, top+755, duration=speed)  # next
            click()
            marktimes = marktimes + 1
        pyautogui.moveTo(left+930, top+435, duration=speed)  # undo
        click()
        pyautogui.moveTo(left + 930, top + 435, duration=speed)  # undo
        click()
        #txt_coop = open('resource\\coop.txt', 'r')  # 嘗試回推座標
        #word_coop = txt_coop.read().split(' ')
        #ltrb = list(float(i) for i in word_coop)
        diff = 5
        #left = 263
        #top = 119
        width = 576
        height = 576
        #left_new = 96
        #top_new = 213
        right_new = 675
        bottom_new = 790
        sizex = 1280
        sizey = 1024
        #angle = "270"
        def rotate_coordinates(x, y, angle):
            """
            Rotate normalized coordinates (x, y) by a given angle.
            :param x: Normalized x coordinate (center of bndBox)
            :param y: Normalized y coordinate (center of bndBox)
            :param angle: Angle of rotation (90, 180, or 270 degrees)
            :return: New normalized coordinates after rotation
            """
            if angle == "0":
                return x,y
            elif angle == "90":
                return y, 1 - x
            elif angle == "180":
                return 1 - x, 1 - y
            elif angle == "270":
                return 1 - y, x
            else:
                raise ValueError("Angle must be 90, 180, or 270 degrees.")
        print(coorp)
        # 請在程式上方定義 offset 數值
        offset = 10

        def get_abs_pos(c_list, idx1, idx2, ang):
            rx, ry = rotate_coordinates(c_list[idx1][idx2][1], c_list[idx1][idx2][2], ang)
            return left_new + int(rx * 578), top_new + int(ry * 578)
        if len(coorp[-2]) > 4:
            # 輔助函式：取得旋轉後並縮放的絕對座標

            # 計算各點 (對應您原稿中的 coorp_0 ~ coorp_8)
            coorp_0 = get_abs_pos(coorp, 0, 0, angle)

            # p1 點包含特殊的索引組合 (coorp[0][-1] 與 coorp[-3][0])
            p1_rx, p1_ry = rotate_coordinates(coorp[0][-1][1], coorp[-3][0][2], angle)
            coorp_1 = (left_new + int(p1_rx * 578), top_new + int(p1_ry * 578))

            coorp_2 = get_abs_pos(coorp, -2, 0, angle)
            coorp_3 = get_abs_pos(coorp, -2, -4, angle)
            coorp_4 = get_abs_pos(coorp, -2, -3, angle)
            coorp_5 = get_abs_pos(coorp, -2, -1, angle)
            coorp_6 = get_abs_pos(coorp, -2, 1, angle)
            coorp_7 = get_abs_pos(coorp, -2, 2, angle)
            coorp_8 = get_abs_pos(coorp, -2, 3, angle)

            coorp_pin_x = left_new + float(pin_x) * 578
            coorp_pin_y = top_new + float(pin_y) * 578
            coorp_pin = (int(coorp_pin_x), int(coorp_pin_y))

            # --- 流程判斷 ---

            if "Rodna" in recipe:
                if "New" in recipe:
                    print("Newrodna")
                    smart_drag_with_offset(coorp_0[0], coorp_0[1], coorp_1[0], coorp_1[1], offset, speed)
                    pyautogui.moveTo(left + 940, top + 485, duration=speed);
                    click()

                    smart_drag_with_offset(coorp_2[0], coorp_2[1], coorp_3[0], coorp_3[1], offset, speed)
                    pyautogui.moveTo(left + 940, top + 485, duration=speed);
                    click()

                    smart_drag_with_offset(coorp_4[0], coorp_4[1], coorp_5[0], coorp_5[1], offset, speed)
                    pyautogui.moveTo(left + 940, top + 485, duration=speed);
                    click()

                    # 結尾校準
                    smart_drag_with_offset(left_new + 50, top_new + 50, left_new + 530, top_new + 530, 0, speed)
                else:
                    smart_drag_with_offset(coorp_0[0], coorp_0[1], coorp_5[0], coorp_5[1], offset, speed)
                    pyautogui.moveTo(left + 940, top + 535, duration=speed);
                    click()
                    smart_drag_with_offset(left_new + 50, top_new + 50, left_new + 530, top_new + 530, 0, speed)

            elif "New" in recipe or "NEW" in recipe:
                print("New")
                smart_drag_with_offset(coorp_0[0], coorp_0[1], coorp_1[0], coorp_1[1], offset, speed)
                pyautogui.moveTo(left + 940, top + 485, duration=speed);
                click()
                time.sleep(0.5)
                pyautogui.click(left_new + offset, top_new + offset)

                smart_drag_with_offset(coorp_7[0], coorp_7[1], coorp_3[0], coorp_3[1], offset, speed)
                pyautogui.moveTo(left + 940, top + 485, duration=speed);
                click()
                time.sleep(0.5)
                pyautogui.click(left_new + offset, top_new + offset)

                smart_drag_with_offset(coorp_4[0], coorp_4[1], coorp_5[0], coorp_5[1], offset, speed)
                pyautogui.moveTo(left + 940, top + 485, duration=speed);
                click()
                time.sleep(0.5)
                pyautogui.click(left_new + offset, top_new + offset)

                pyautogui.keyDown("ctrl")
                smart_drag_with_offset(coorp_6[0], coorp_6[1], coorp_2[0], coorp_2[1], offset, speed)
                smart_drag_with_offset(coorp_pin[0], coorp_pin[1], coorp_pin[0], coorp_pin[1], offset, speed)
                pyautogui.keyUp("ctrl")
                pyautogui.moveTo(left + 940, top + 485, duration=speed);
                click()
                time.sleep(0.5)

                # 結尾校準
                smart_drag_with_offset(left_new + 50, top_new + 50, left_new + 530, top_new + 530, 0, speed)

            else:
                # Default 模式 (原邏輯中 offset 的正負使用較不規則，這裡統一為擴張模式)
                smart_drag_with_offset(coorp_0[0], coorp_0[1], coorp_5[0], coorp_5[1], offset, speed)
                pyautogui.moveTo(left + 940, top + 535, duration=speed);
                click()

                smart_drag_with_offset(coorp_pin[0], coorp_pin[1], coorp_pin[0], coorp_pin[1], offset * 2, speed)
                pyautogui.moveTo(left + 940, top + 535, duration=speed);
                click()

                smart_drag_with_offset(left_new + 50, top_new + 50, left_new + 530, top_new + 530, 0, speed)

        else:
            # 迴圈模式

            for line in range(len(coorp) - 1):
                x1, y1 = get_abs_pos(coorp, line, 0, angle)
                x2, y2 = get_abs_pos(coorp, line, -1, angle)
                smart_drag_with_offset(x1, y1, x2, y2, offset, speed)
                pyautogui.moveTo(left + 940, top + 535, duration=speed);
                click()

            # Pin 與校準
            coorp_pin_x = left_new + float(pin_x) * 578
            coorp_pin_y = top_new + float(pin_y) * 578
            coorp_pin = (int(coorp_pin_x), int(coorp_pin_y))

            smart_drag_with_offset(coorp_pin[0], coorp_pin[1], coorp_pin[0], coorp_pin[1], 10, speed)
            pyautogui.moveTo(left + 940, top + 535, duration=speed);
            click()

            smart_drag_with_offset(left_new + 50, top_new + 50, left_new + 530, top_new + 530, 0, speed)

        # --- 截圖與完成 ---
        screenshot = pyautogui.screenshot()
        screenshot.save(fr"\\{ip_nas}\BD80-3000$\c2\reset\log\marking\{mc}_{timeymdhms}_marking.jpg")

        pyautogui.moveTo(left + 925, top + 755, duration=speed);
        click()  # Next
        pyautogui.moveTo(left + 1025, top + 755, duration=speed);
        click()  # Finish

        if "New" in recipe or "NEW" in recipe:
            pyautogui.moveTo(1175, 710, duration=speed)
            click()
            time.sleep(2)
            pyautogui.moveTo(1145, 700, duration=speed)
            click()
            time.sleep(2)
            wait_times = 0
            while pyautogui.locateCenterOnScreen(rf'\\{ip_nas}\BD80-3000$\c2\reset\gif\percentage.png', confidence=0.6) is None and wait_times < 20:
                wait_times += 1
                time.sleep(0.5)
            pyautogui.write("40")
            time.sleep(1)
            while pyautogui.locateCenterOnScreen(rf'\\{ip_nas}\BD80-3000$\c2\reset\gif\percentage.png', confidence=0.6) is not None:
                pyautogui.moveTo(pyautogui.locateCenterOnScreen(rf'\\{ip_nas}\BD80-3000$\c2\reset\gif\ok.png', confidence=0.6))
                time.sleep(0.5)
                click()

        time.sleep(2)
        pyautogui.moveTo(35, 55, duration=speed)  # Login
        click()
        time.sleep(2)
        pyautogui.press("tab")
        time.sleep(0.1)
        pyautogui.press("tab")
        time.sleep(0.1)
        pyautogui.press("tab")
        time.sleep(0.1)
        pyautogui.press("tab")
        time.sleep(0.1)
        pyautogui.press("enter")
        time.sleep(1.5)
        pyautogui.press("enter")
        time.sleep(1.5)

        pyautogui.moveTo(105, 55, duration=speed)  # Production
        click()
        time.sleep(0.1)
        time.sleep(1)
        while pyautogui.locateCenterOnScreen(rf'\\{ip_nas}\BD80-3000$\c2\reset\image\idle.png') != None:
            try:
                while pyautogui.locateCenterOnScreen(rf'\\{ip_nas}\BD80-3000$\c2\reset\image\notthis.png') != None:
                    pyautogui.moveTo(pyautogui.locateCenterOnScreen(rf'\\{ip_nas}\BD80-3000$\c2\reset\image\cancel.png'))
                    click()
                    time.sleep(0.5)
                    time.sleep(0.5)
                    pyautogui.moveTo(105, 55, duration=speed)  # Production
                    click()
                    time.sleep(0.5)
                    time.sleep(2)
            except:
                while pyautogui.locateCenterOnScreen(fr'\\{ip_nas}\BD80-3000$\c2\reset\image\notthis.png') != None:
                    pyautogui.moveTo(pyautogui.locateCenterOnScreen(fr'\\{ip_nas}\BD80-3000$\c2\reset\image\cancel.png'))
                    click()
                    time.sleep(0.5)
                    time.sleep(0.5)
                    pyautogui.moveTo(105, 55, duration=speed)  # Production
                    click()
                    time.sleep(0.5)
                    time.sleep(2)
        #登出

        screenshot = pyautogui.screenshot()
        screenshot.save(fr"\\{ip_nas}\BD80-3000$\c2\reset\log\marking\{mc}_{timeymdhms}_finish.jpg")
        return timeymdhms
    except Exception as e:
        print(rf"teach_fail_{e}")
        return timeymdhms
def taskopen(mc):
    try:
        pyautogui.moveTo(80, 310, duration=0.1)
        tasklist = subprocess.check_output(['tasklist'],creationflags=subprocess.CREATE_NO_WINDOW).split()
        ii = 0
        for i in range(len(tasklist) - 1):
            dectasklist = str(tasklist[i])
            if dectasklist.find("InputDirector.exe") != -1:
                # os.system("taskkill /F /IM InputDirector.exe")
                pass
            else:
                ii = ii + 1
                if ii == len(tasklist) - 1:
                    os.popen(r"C:\Program Files (x86)\Input Director\InputDirector.exe")
                    break
                else:
                    pass
        pyautogui.mouseDown()
        time.sleep(0.1)
        pyautogui.mouseUp()
        time.sleep(0.1)
        # 獲取窗口句柄
       #hwnd = ctypes.windll.user32.FindWindowW(None, "Input Director")
       #if hwnd:
       #    # 最小化窗口
       #    ctypes.windll.user32.ShowWindow(hwnd, 2)  # 2 = SW_MINIMIZE
        #else:
        #    print("未找到窗口")
    except Exception as e:
        print(f"taskopen_{e}")
def taskclose():
    try:
        tasklist = subprocess.check_output(['tasklist']).split()
        for i in range(len(tasklist) - 1):

            dectasklist = str(tasklist[i])
            if dectasklist.find("InputDirector.exe") != -1:
                try:
                    os.system("taskkill /F /IM InputDirector.exe")
                except:
                    pass
    except Exception as e:
        print(f"taskclose_{e}")

def save_image(image_name, type, timeout=60):
    start_time = time.time()

    try:
        def click():
            pyautogui.mouseDown()
            time.sleep(0.1)
            pyautogui.mouseUp()
            time.sleep(0.1)

        # 如果目录不存在，则创建目录
        image_dir = rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\image"
        if not os.path.exists(image_dir):
            os.makedirs(image_dir)

        speed = 0.1
        print("start")
        pyautogui.moveTo(500, 255, duration=speed)
        click()
        time.sleep(0.2)
        pyautogui.moveTo(105, 55, duration=speed)  # Production
        click()
        time.sleep(0.8)

        pyautogui.moveTo(315, 55, duration=speed)  # Save
        click()
        time.sleep(1.5)
        pyautogui.hotkey('ctrl', 'a')
        time.sleep(0.2)
        pyautogui.press("backspace")
        time.sleep(0.2)
        pyautogui.write(rf"{image_dir}\{image_name}.jpg")
        time.sleep(0.2)
        pyautogui.press("enter")
        time.sleep(2.5)

        if pyautogui.locateCenterOnScreen(fr'\\{ip_nas}\BD80-3000$\c2\reset\image\saveas.png', confidence=0.7) is not None:
            pyautogui.press("left")
            time.sleep(0.5)
            pyautogui.press("enter")
            time.sleep(2.5)

        pyautogui.moveTo(105, 55, duration=speed)  # Production
        click()

        while time.time() - start_time < timeout:
            if pyautogui.locateCenterOnScreen(fr'\\{ip_nas}\BD80-3000$\c2\reset\gif\idle.png') is not None:
                pyautogui.moveTo(105, 55, duration=speed)  # 生产
                click()
            else:
                break
            if pyautogui.locateCenterOnScreen(fr'\\{ip_nas}\BD80-3000$\c2\reset\gif\notthis.png') is not None:
                pyautogui.moveTo(pyautogui.locateCenterOnScreen('resource/cancel.png'))
                click()
                time.sleep(0.5)
                pyautogui.moveTo(105, 55, duration=speed)  # 生产
                click()


        # 检查图像是否已保存
        wait_sleep = 0
        while len(os.listdir(image_dir)) == 0 and wait_sleep < 10:
            time.sleep(0.5)
            wait_sleep += 1

        if wait_sleep >= 10:
            raise TimeoutError("图像保存超时。")

        with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\wait_time.txt", "w") as txt:
            end_time = time.time()
            if type == "alarm":
                txt.write(rf"detect,{str(end_time - start_time)}")
            else:
                print("marking")
                txt.write(rf"marking,{str(end_time - start_time)}")
        print("done")
    except Exception as e:
        print(f"save_image_{e}")
def move_image(num,alarm_code):
    try:
        if not os.path.exists(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\image"):
            os.makedirs(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\image")
        alarm_type = ""

        if alarm_code == "102003" or alarm_code == 102003:
            alarm_type = "Angle"
        elif alarm_code == "102006" or alarm_code == "202006" or alarm_code == 102006 or alarm_code == 202006:
            alarm_type = "RedZoneChip"
        elif alarm_code == "102007" or alarm_code =="202007" or alarm_code == 102007 or alarm_code == 202007:
            alarm_type = "Contam"
        elif alarm_code == "102008" or alarm_code =="202008" or alarm_code == 102008 or alarm_code == 202008:
            alarm_type = "Crack"
        elif alarm_code == "102000" or alarm_code == 102000:
            alarm_type = "Empty"
        elif alarm_code == "102002" or alarm_code == 102002:
            alarm_type = "EdgeFail"
        elif alarm_code == "102016" or alarm_code == "202016" or alarm_code == 202016 or alarm_code == 102016:
            alarm_type = "CornerChip"

        print("start")
        start_time = time.time()
        target_folder = rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\image"
        today = datetime.date.today().strftime("%Y%m%d")
        num = int(num)
        search_path = os.path.join(rf"E:\{today}", '*', 'Flipper', '1stSnap', '*Fail*', f'{alarm_type}', '0')
        # 获取所有匹配的图片文件
        image_extensions = ('*.jpg', '*.jpeg', '*.png', '*.gif', '*.bmp', '*.tiff')
        files = []
        for ext in image_extensions:
            files.extend(glob.glob(os.path.join(search_path, ext)))
        # 过滤掉非文件项
        files = [f for f in files if os.path.isfile(f)]
        # 获取文件的修改时间并排序
        files.sort(key=os.path.getmtime, reverse=True)
        # 获取最新的 5 个文件
        latest_photos = files[:num]
        check_strings = [f"F{head}" for head in range(8)]  # 生成 ['F0', 'F1', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7']
        # 定義一個列表
        count_dict = {key: 0 for key in check_strings}
        # 指定要檢查的字串

        for file in files:
            for item in check_strings:
                if item in file:
                    count_dict[item] += 1
        flip_fail = any(count >= 3 for count in count_dict.values())
        if flip_fail:
            with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\c2_reset.txt", 'w') as testtxt:
                testtxt.truncate(0)
            with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\wait_time.txt","w") as txt:
                end_time = time.time()
                txt.write(rf"flip_fail,{str(end_time - start_time)}")
            print("done")
        else:
            # 確保目標資料夾存在
            os.makedirs(target_folder, exist_ok=True)
            for photo in latest_photos:
                # 獲取文件名
                file_name = os.path.basename(photo)
                # 構建目標文件的完整路徑
                target_path = os.path.join(target_folder, file_name)
                # 複製文件
                shutil.copy2(photo, target_path)
            time.sleep(2)
            with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\c2_reset.txt", 'w') as testtxt:
                testtxt.truncate(0)
            with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\wait_time.txt","w") as txt:
                end_time = time.time()
                txt.write(rf"detect,{str(end_time - start_time)}")
            print("done")
    except Exception as e:
        print(f"move_image_{e}")



try:
    tasklist = subprocess.check_output(['tasklist']).split()
    total = 0
    for i in range(len(tasklist) - 1):
        dectasklist = str(tasklist[i])

        if "b'C2_reset_noAI_V_NC.exe'" == dectasklist or "b'C2_reset_noAI_V_NC'" == dectasklist or "b'C2_reset_noAI" in dectasklist or "b'C2_reset_noAI_V_NC'" in dectasklist:
            total += 1

    if total >= 2:
        print("exe is already exist")
        os._exit(0)
except Exception as e:
    print(f"init_{e}")

try:
    with open(r".\resource\mc.txt") as mc_txt:
        mc = mc_txt.readlines()[0]
except:
    os.chdir(r"D:\c2\python")
    with open(r".\resource\mc.txt") as mc_txt:
        mc = mc_txt.readlines()[0]
try:
    result = subprocess.run(['net', 'use'], capture_output=True, text=True)
    ip_nas = ""
    # 輸出結果
    for ip in result.stdout.split():
        #print(ip)
        if "10.11.32" in ip or "10.11.35" in ip:
            ip = ip.split(r"\\")[1].split(r"\B")[0]
            #print(len(ip))
            if len(ip) == 11:
                ip_nas = ip
                print(f"IP為 {ip_nas}")
                break
    if ip_nas == "":
        print("未找到IP")
        subprocess.run(r"net use \\10.11.35.96 /user:KH\K07871 Zz00000000")
        ip_nas = "10.11.35.96"

    with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\c2_reset.txt", 'w+') as testtxt:
        testtxt.truncate(0)
except:
    subprocess.run(r"net use \\10.11.35.96 /user:KH\K07871 Zz00000000")
    ip_nas = "10.11.35.96"
    with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\c2_reset.txt", 'w+') as testtxt:
        testtxt.truncate(0)
try:
    with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\c2_reset.txt", 'w+') as testtxt:
        testtxt.truncate(0)
    wait()
except Exception as e:
    print(f"main_{e}")
    taskopen(mc)

#102003	Vision_Fail_Reach_Limit_Flipper_Vision___Angle_Fail
#102006	Vision_Fail_Reach_Limit_Flipper_Vision___Chipping_Fail
#102007	Vision_Fail_Reach_Limit_Flipper_Vision___Contamination_Fail
#102008	Vision_Fail_Reach_Limit_Flipper_Vision___Crack_Fail
#102000	Vision_Fail_Reach_Limit_Flipper_Vision___Empty_Fail
#102002	Vision_Fail_Reach_Limit_Flipper_Vision___Other_Fail
