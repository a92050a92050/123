import os
import time
import glob
import shutil
import threading
import pyperclip
import ctypes
import subprocess
import datetime
import pyautogui
import schedule
from collections import Counter
import sys
import xml.etree.ElementTree as ET
from difflib import SequenceMatcher
pyautogui.FAILSAFE = False
# 102003	Vision_Fail_Reach_Limit_Flipper_Vision___Angle_Fail
# 102006	Vision_Fail_Reach_Limit_Flipper_Vision___Chipping_Fail
# 102007	Vision_Fail_Reach_Limit_Flipper_Vision___Contamination_Fail
# 102008	Vision_Fail_Reach_Limit_Flipper_Vision___Crack_Fail
# 102000	Vision_Fail_Reach_Limit_Flipper_Vision___Empty_Fail
# 102002	Vision_Fail_Reach_Limit_Flipper_Vision___Other_Fail
#<ALID description="Vision Fail At Flipper Vision - Empty Fail" id="202000" logicalName="202000" enabled="true" eventClear="9" eventSet="8" category="EquipmentStatusWarning"/>
#<ALID description="Vision Fail At Flipper Vision - Other Fail" id="202002" logicalName="202002" enabled="true" eventClear="9" eventSet="8" category="EquipmentStatusWarning"/>
#<ALID description="Vision Fail At Flipper Vision - Angle Fail" id="202003" logicalName="202003" enabled="true" eventClear="9" eventSet="8" category="EquipmentStatusWarning"/>
#<ALID description="Vision Fail At Flipper Vision - Chipping Fail" id="202006" logicalName="202006" enabled="true" eventClear="9" eventSet="8" category="EquipmentStatusWarning"/>
#<ALID description="Vision Fail At Flipper Vision - Contamination Fail" id="202007" logicalName="202007" enabled="true" eventClear="9" eventSet="8" category="EquipmentStatusWarning"/>
#<ALID description="Vision Fail At Flipper Vision - Crack Fail" id="202008" logicalName="202008" enabled="true" eventClear="9" eventSet="8" category="EquipmentStatusWarning"/>
#<ALID description="Vision Fail At Flipper Vision - Marking Fail" id="202011" logicalName="202011" enabled="true" eventClear="9" eventSet="8" category="EquipmentStatusWarning"/>
#<ALID description="Vision Fail At Flipper Vision - Corner Chip Fail" id="202016" logicalName="202016" enabled="true" eventClear="9" eventSet="8" category="EquipmentStatusWarning"/>
#<ALID description="Vision Fail At Flipper Vision - Die Size Fail" id="202017" logicalName="202017" enabled="true" eventClear="9" eventSet="8" category="EquipmentStatusWarning"/>
#<ALID description="Vision Fail At Flipper Vision - No Mark Fail" id="202019" logicalName="202019" enabled="true" eventClear="9" eventSet="8" category="EquipmentStatusWarning"/>
#"{'Angle', 'Crack', 'CornerChip', 'EdgeFail', 'RedZoneChip', 'Contam', 'NoMark', 'Score', 'Empty', 'Marking'}"

#<SVID id="64160" valueType="Ascii" logicalName="Mainr_IsAutoLogOff" description="" value="True" eventTrigger="" isArray="false" />
#<SVID id="64161" valueType="Ascii" logicalName="MainLogOffTimer" description="" value="2" eventTrigger="" isArray="false" />
def paste_uppercase(text):
    # 將文字轉大寫並放入剪貼簿
    pyperclip.copy(text.upper())
    # 執行 Ctrl + V (Mac 使用 command)
    pyautogui.hotkey('ctrl', 'v')
def trigger():#定時回傳狀態 schedule
    def run_stats():
        with open(fr"\\{ip_nas}\BD80-3000$\\c2\reset\runstat\handle\{mc}_run.txt", "w") as txt:
            txt.truncate(0)
            txt.write(time.strftime("%Y%m%d_%H%M"))
    schedule.every().hour.at(":00").do(run_stats)
    schedule.every().hour.at(":30").do(run_stats)
    run_stat = True
    recent_sch = ""
    beforecount = 0
    resetlist = ["102003", "102006", "102007", "102008", "102000", "102002", "102016"]
    alarmlist = ["202002","202006","202007","202008","202016"]
    markinglist = ["16007","202011"]
    #markinglist = ["464684684864"]
    while run_stat:
        try:
            reset_count = 0
            before_wafer = ""
            timestr = time.strftime("%Y%m%d")
            if os.path.exists(rf"C:\DPE\Log\Log_{timestr}.log"):
                with open(rf"C:\DPE\Log\Log_{timestr}.log", 'r') as testtxt:
                    x = testtxt.readlines()
                    time.sleep(1)
                    #print(beforecount)

                    if len(x) != beforecount and beforecount != 0:
                        triggered = False  # Reset the trigger flag for each new read
                        for line in x[beforecount:]:
                            #print(line)
                            for alarmcode in resetlist:
                                if alarmcode in line and "Alarm Occured" in line and not triggered and ("(Operator)" in line or "(Technician)" in line):
                                    result = "No Defect"
                                    detect_result = "error"
                                    notice()
                                    triggered = True  # Set the trigger flag to True
                                    start_time = time.time()
                                    print("run")
                                    num = find_num(alarmcode)
                                    find_image(num,alarmcode)
                                    recipeandrecipe = find_image_name()
                                    recipe = recipeandrecipe.split("_")[0]
                                    wafer = recipeandrecipe.split("_")[1]
                                    reel = recipeandrecipe.split("_")[2]
                                    sch = wafer.split(".")[0]

                                    if sch != recent_sch:
                                        reset_count = 0
                                        recent_sch = sch
                                    else:
                                        recent_sch = sch
                                    wait_time = 0
                                    while wait_time < 150:
                                        with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\wait_detect.txt", "r") as txt:
                                            wait_line = txt.readlines()
                                            if len(wait_line) >= 1:
                                                detect_result = [line.strip() for line in wait_line]
                                                print(detect_result)
                                                wait_time = 500
                                                with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\wait_detect.txt", "w") as txt:
                                                    txt.truncate(0)
                                        time.sleep(1)
                                        wait_time+=1
                                    wait_time = 0
                                    pass_type = ["contam", "die", "die_shift", "edge_chipping", "corner_chipping", "pickup_fail"]
                                    fail_type = ["crack", "double_unit", "flip_die", "grinding_mark", "peeling"]
                                    for type in pass_type:
                                        if type in detect_result:
                                            result = "reset"
                                    for type in fail_type:
                                        if type in detect_result:
                                            result = f"{type}"
                                    if "No images found" in detect_result:
                                        result = "No images found"
                                    if "flip_reject_error" in detect_result:
                                        result = "flip reject error please check"
                                    if "error" in detect_result:
                                        result = "error"
                                    if result == "reset":
                                        wafer_act = len(os.listdir(r"C:\DPE\map\backup"))
                                        #reset_limit("limit", detect_result, mc, wafer, wafer_act)
                                        reset_count += 1
                                        if reset_count >= 2 and find_autosuck(alarmcode,recipe) != 0:
                                            removeonefile()
                                            waitpe()
                                            wafer_act = len(os.listdir(r"C:\DPE\map\backup"))
                                            reset_limit("limit",detect_result,mc,wafer,wafer_act)
                                            reset_count = 0
                                            timeymdhms = time.strftime("%Y%m%d-%H%M%S")
                                            with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\log\{mc}_{timeymdhms}.txt", "w+") as log:
                                                end_time = time.time()
                                                log.write(fr"{detect_result},{str(end_time - start_time)},reset_limit,{mc}")
                                            break
                                        else:
                                            wafer_act = len(os.listdir(r"C:\DPE\map\backup"))
                                            reset_limit("pass",detect_result, mc, wafer,wafer_act)
                                            taskclose()
                                            removeonefile()
                                            time.sleep(1)
                                            reset(alarmcode)
                                            time.sleep(10)

                                            taskopen()
                                            with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\mes.txt","w+") as mes:
                                                mes.write(fr"mes_{wafer}_{reel}")
                                            timeymdhms = time.strftime("%Y%m%d-%H%M%S")
                                            with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\log\{mc}_{timeymdhms}.txt", "w+") as log:
                                                end_time = time.time()
                                                log.write(fr"{detect_result},{str(end_time - start_time)},{result},{mc}")

                                            break
                                    else:
                                        taskopen()
                                        timeymdhms = time.strftime("%Y%m%d-%H%M%S")
                                        removeonefile()
                                        wait_ee(result)
                                        with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\log\{mc}_{timeymdhms}.txt", "w+") as log:
                                            end_time = time.time()
                                            log.write(fr"{detect_result},{str(end_time - start_time)},{result},{mc}")
                                    break
                            for alarmcode in alarmlist:
                                if alarmcode in line and "Alarm Occured" in line and not triggered and ("(Operator)" in line or "(Technician)" in line):
                                    result = "No Defect"
                                    detect_result = "error"
                                    notice()
                                    triggered = True  # Set the trigger flag to True
                                    start_time = time.time()
                                    print("run")
                                    result_list = []
                                    #num = find_num(alarmcode)
                                    image_name = find_image_name()
                                    find_image_alarm(image_name)

                                    wait_time = 0
                                    while wait_time < 150:
                                        with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\wait_detect.txt", "r") as txt:
                                            wait_line = txt.readlines()
                                            if len(wait_line) >= 1:
                                                detect_result = [line.strip() for line in wait_line]
                                                print(detect_result)
                                                wait_time = 500
                                                with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\wait_detect.txt", "w") as txt:
                                                    txt.truncate(0)
                                        time.sleep(1)
                                        wait_time+=1
                                    wait_time = 0
                                    if "die" in detect_result:
                                        result = "No Defect"
                                    pass_type = ["contam", "die_shift", "edge_chipping", "corner_chipping"]
                                    fail_type = ["crack", "double_unit", "flip_die", "grinding_mark", "peeling", "pickup_fail"]
                                    for type in pass_type:
                                        if type in detect_result:
                                            result = "reject"
                                    for type in fail_type:
                                        if type in detect_result:
                                            result_list.append(f"{type}")
                                    if "No images found." in detect_result:
                                        result = "No images found"
                                    if "error" in detect_result:
                                        result = "error"
                                    if len(result_list) != 0:
                                        result = ""
                                        for item in result_list:
                                            if len(result) >0:
                                                result=f"{result},{item}"
                                            else:
                                                result = item
                                    if result == "reject":
                                        taskclose()
                                        removeonefile()
                                        time.sleep(1)
                                        reject()
                                        taskopen()
                                        timeymdhms = time.strftime("%Y%m%d-%H%M%S")
                                        with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\log\{mc}_{timeymdhms}.txt", "w+") as log:
                                            end_time = time.time()
                                            log.write(fr"{detect_result},{str(end_time - start_time)},{result},{mc}")
                                        break
                                    else:
                                        taskopen()
                                        timeymdhms = time.strftime("%Y%m%d-%H%M%S")
                                        removeonefile()

                                        wait_ee(result)
                                        with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\log\{mc}_{timeymdhms}.txt", "w+") as log:
                                            end_time = time.time()
                                            log.write(fr"{alarmcode},{detect_result},{str(end_time - start_time)},{result},{mc}")
                                    break
                            for alarmcode in markinglist:
                                if alarmcode in line and "Alarm Occured" in line and not triggered and ("(Operator)" in line or "(Technician)" in line):
                                    notice()
                                    triggered = True  # Set the trigger flag to True
                                    start_time = time.time()
                                    print("run")
                                    marking = find_marking(r"C:\LogFiles")
                                    recipeandrecipe = find_image_name()
                                    recipe = recipeandrecipe.split("_")[0]
                                    wafer = recipeandrecipe.split("_")[1]
                                    recipe_list = ["AadiN8600BU2", "TokeiN8600BU2", "AzuraN8600BU2","KokoroN8600BU2","NukuN8600BU2"]
                                    if marking!= "":
                                        if recipe not in recipe_list and "N8600BU2" in recipe:
                                            image_name = find_image_name()
                                            with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\c2_reset.txt", "w") as txt:
                                                txt.write(fr"marking{image_name},{recipe}")
                                            marking_char = ""
                                            wait_time = 0
                                            while wait_time < 150:
                                                with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\wait_detect.txt", "r") as txt:
                                                    wait_line = txt.readlines()
                                                    if len(wait_line) >= 1:
                                                        for char in range(len(wait_line)):
                                                            marking_char += wait_line[char]
                                                        marking_char = marking_char.replace("\n", "")
                                                        wait_time = 500
                                                        with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\wait_detect.txt", "w") as txt:
                                                            txt.truncate(0)
                                                time.sleep(1)
                                                wait_time+=1
                                            wait_time = 0
                                            if marking_char != "":
                                                ratio1 = SequenceMatcher(None, marking_char[:-3], marking[:-3]).ratio()
                                                ratio2 = SequenceMatcher(None, marking_char[-3:], marking[-3:]).ratio()
                                                log_timeymdhms = time.strftime("%Y%m%d-%H%M%S")
                                                if ratio1 >= 0.95 and ratio2 >= 0.95:
                                                    reinspect(wafer,recipe)
                                                    wait_time = 0
                                                    while wait_time < 150:
                                                        with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\wait_marking.txt", "r") as txt:
                                                            wait_line = txt.readlines()
                                                            if len(wait_line) >= 1:
                                                                if  "finish" in wait_line[0] :
                                                                    wait_time = 500
                                                                    log_timeymdhms = wait_line[0].split("_")[1]
                                                                    with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\wait_marking.txt", "w") as txt:
                                                                        txt.truncate(0)
                                                                    taskclose()
                                                                    reset_marking()
                                                                    taskopen()
                                                                else:
                                                                    wait_time = 500
                                                                    log_timeymdhms = wait_line[0].split("_")[1]
                                                                    with open(
                                                                            fr"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\wait_marking.txt","w") as txt:
                                                                        txt.truncate(0)
                                                                    wait_ee("marking")
                                                        time.sleep(1)
                                                        wait_time += 1
                                                    with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\log\marking\{mc}_{log_timeymdhms}.txt", "w+") as log:
                                                        end_time = time.time()
                                                        log.write(fr"{marking_char},{marking},{ratio1},{ratio2},pass,{str(end_time - start_time)},{mc}")
                                                        screenshot = pyautogui.screenshot()
                                                        screenshot.save(
                                                            fr"\\{ip_nas}\BD80-3000$\c2\reset\log\marking\{mc}_{log_timeymdhms}_handle.jpg")
                                                    break
                                                else:
                                                    wait_ee("marking")
                                                    with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\log\marking\{mc}_{log_timeymdhms}.txt", "w+") as log:
                                                        end_time = time.time()
                                                        log.write(fr"{marking_char},{marking},{ratio1},{ratio2},fail,{str(end_time - start_time)},{mc}")
                                                    break
                                            else:
                                                timeymdhms = time.strftime("%Y%m%d-%H%M%S")
                                                wait_ee("marking detecting fail")
                                                with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\log\marking\{mc}_{timeymdhms}.txt", "w+") as log:
                                                    end_time = time.time()
                                                    log.write(fr"marking detecting fail,{str(end_time - start_time)},{mc}")
                                                break
                                        else:
                                            taskopen()
                                            timeymdhms = time.strftime("%Y%m%d-%H%M%S")
                                            removeonefile()
                                            wait_ee("recipe")
                                            with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\log\{mc}_{timeymdhms}.txt", "w+") as log:
                                                end_time = time.time()
                                                log.write(fr"marking recipe fail,{str(end_time - start_time)},{mc}")
                                        break
                        beforecount = len(x)

                    else:
                        beforecount = len(x)


        except Exception as e:
            print(f"trigger fail {e}")
            run_stat = False
            taskopen()
            sys.exit()
        schedule.run_pending()
def reinspect(wafer,recipe):
    with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\c2_reset.txt", "w") as txt:
        txt.write(fr"{wafer}teach{recipe}")
def reset_limit():
    token = "1dfe56c371da47c5a60c9e94c34fb3c3"
    url = "https://eventhub.kh.asegroup.com/v1/web_api/"
    REQUESTS_PROXIES = {"http": None, "https": None}
    post_data = {"token": token}
    response = requests.request("POST", url, json=post_data, verify=False, proxies=REQUESTS_PROXIES)
    print(response.json())
def copy_print_sceen(mc,wafer):
    try:
        shutil.copy(rf"C:\DPE\PrintScreen\{wafer.split('.')[0]}\{wafer}_after.png",rf"B:\c2\reset\png\{wafer}_after.png")
    except:
        pass

def reset_limit(type,result,mc,wafer,wafer_act):
    try:
        if type =="pass":
            with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\reset_limit.txt", "w+") as resettxt:
                resettxt.write(f"pass")
        else:
            copy_print_sceen(mc, wafer)
            if not result:
                raise ValueError("结果列表为空。")
            labels = [result[i] for i in range(len(result))]
            counter = Counter(labels)
            # 找到出現次數最多的標記
            if counter:
                most_common_label, most_common_count = counter.most_common(1)[0]
            with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\reset_limit.txt","w+") as resettxt:
                resettxt.write(f"limit_{most_common_label}_{mc}_{wafer}_{wafer_act}")
    except Exception as e:
        print(f"limit_error:{e}")
#<SVID description="Flipper" id="110009" logicalName="VisionFailMonitoringLimit0200" units="" isArray="false" eventTrigger=" " value="" valueType="Ascii"/>
#

#ManualSetResultByCategory0202 112010
#ManualSetResultByCategory0200 112009
#ManualSetResultByCategory0203 112011
#ManualSetResultByCategory0206 112012
#ManualSetResultByCategory0207 112013
#ManualSetResultByCategory0208 112014
#ManualSetResultByCategory0211 112015
#ManualSetResultByCategory0219 112017
#ManualSetResultByCategory0217 112016
#ManualSetResultByCategory0216 112088

#<SVID description="Flipper" id="110010" logicalName="VisionFailMonitoringLimit0202" units="" isArray="false" eventTrigger=" " value="" valueType="Ascii"/>
#
#<SVID description="Flipper" id="110011" logicalName="VisionFailMonitoringLimit0203" units="" isArray="false" eventTrigger=" " value="" valueType="Ascii"/>
#
#<SVID description="Flipper" id="110012" logicalName="VisionFailMonitoringLimit0206" units="" isArray="false" eventTrigger=" " value="" valueType="Ascii"/>
#
#<SVID description="Flipper" id="110013" logicalName="VisionFailMonitoringLimit0207" units="" isArray="false" eventTrigger=" " value="" valueType="Ascii"/>
#
#<SVID description="Flipper" id="110014" logicalName="VisionFailMonitoringLimit0208" units="" isArray="false" eventTrigger=" " value="" valueType="Ascii"/>
#
#<SVID description="Flipper" id="110015" logicalName="VisionFailMonitoringLimit0211" units="" isArray="false" eventTrigger=" " value="" valueType="Ascii"/>
#
#<SVID description="Flipper" id="110016" logicalName="VisionFailMonitoringLimit0217" units="" isArray="false" eventTrigger=" " value="" valueType="Ascii"/>
#
#<SVID description="Flipper" id="110017" logicalName="VisionFailMonitoringLimit0219" units="" isArray="false" eventTrigger=" " value="" valueType="Ascii"/>

def find_marking(directory, search_string="MARKING_LIST", offset=1):
    def text_file_search(txt_file):
        last_found_line = -1  # 初始化为-1，表示未找到
        with open(txt_file, 'r', encoding='utf-8') as f:
            for count, line in enumerate(f):
                if search_string in line:
                    last_found_line = count + 1
        if last_found_line != -1:
            return last_found_line + offset  # 返回标记行
        else:
            return 0  # 如果未找到，返回0



    # 查找最新的日志文件
    txt_file = f"C:/LogFiles/SecsToHost.Net-MyEquipment-{time.strftime('%d%m%Y')}.log"
    marking_line = text_file_search(txt_file)

    # 如果未找到，检查最近的三个日志文件
    if marking_line == 0:
        for i in range(3):
            txt_file = f"C:/LogFiles/SecsToHost.Net-MyEquipment-{time.strftime('%d%m%Y')}{i:03}.log"
            if os.path.exists(txt_file):
                marking_line = text_file_search(txt_file)
            if marking_line != 0:
                break

    # 如果仍未找到，检查昨天的日志文件
    if marking_line == 0:
        yesterday = (datetime.date.today() - datetime.timedelta(days=1)).strftime('%d%m%Y')
        txt_file = f"C:/LogFiles/SecsToHost.Net-MyEquipment-{yesterday}.log"
        if os.path.exists(txt_file):
            marking_line = text_file_search(txt_file)

    if marking_line == 0:
        for i in range(3):
            yesterday = (datetime.date.today() - datetime.timedelta(days=1)).strftime('%d%m%Y')
            txt_file = f"C:/LogFiles/SecsToHost.Net-MyEquipment-{yesterday}{i:03}.log"
            if os.path.exists(txt_file):
                marking_line = text_file_search(txt_file)
            if marking_line != 0:
                break

    # 提取目标行
    if marking_line > 0:
        with open(txt_file, 'r', encoding='utf-8') as f:
            for count, line in enumerate(f):
                if count + 1 == marking_line:  # 注意行数从1开始
                    target_line = line.strip()
                    break
    else:
        target_line = None  # 如果未找到，返回None

        # 处理目标行
    if target_line:
        characters = "'@> -"
        for char in characters:
            target_line = target_line.replace(char, "")
        target_parts = target_line.split("]")
        if len(target_parts) > 1:
            target_values = target_parts[1].split(";")
            marking = "".join(target_values[:-2] if len(target_values) > 2 else target_values)
            marking = marking.replace("CPVAL:", "")
            print(marking)
            return marking  # 返回处理后的标记
    return ""  # 如果未找到标记行，返回None
def find_autosuck(alarm_code,recipe):
    tree = ET.parse(fr'C:\DPE\DeviceNo\{recipe}.xml')
    root = tree.getroot()
    if alarm_code == "102003":
        alarm_type = "0203"
    elif alarm_code == "102006":
        alarm_type = "0206"
    elif alarm_code == "102007":
        alarm_type = "0207"
    elif alarm_code == "102008":
        alarm_type = "0208"
    elif alarm_code == "102000":
        alarm_type = "0200"
    elif alarm_code == "102002":
        alarm_type = "0202"
    elif alarm_code == "102016":
        alarm_type = "0216"
    vision_fail_limit = root.find(f'.//ManualSetResultByCategory{alarm_type}')
    if vision_fail_limit is not None:
        value = vision_fail_limit.text  # 获取元素的文本内容
        return value  # 输出值
    else:
        return "1"
def find_num(alarm_code):
    # 解析XML文件
    tree = ET.parse(r'C:\DPE\Mi Equipment.xml')
    root = tree.getroot()

    # 查找特定的 SVID 元素
    svid = root.find('.//SVID[@id="41002"]')
    # 输出 value 属性
    if svid is not None:
        value = svid.get('value')  # 获取 value 属性
    tree = ET.parse(fr'C:\DPE\DeviceNo\{value}.xml')
    root = tree.getroot()
    if alarm_code == "102003":
        alarm_type = "0203"
    elif alarm_code == "102006":
        alarm_type = "0206"
    elif alarm_code == "102007":
        alarm_type = "0207"
    elif alarm_code == "102008":
        alarm_type = "0208"
    elif alarm_code == "102000":
        alarm_type = "0200"
    elif alarm_code == "102002":
        alarm_type = "0202"
    elif alarm_code == "102016":
        alarm_type = "0216"
    vision_fail_limit = root.find(f'.//VisionFailMonitoringLimit{alarm_type}')
    if vision_fail_limit is not None:
        value = vision_fail_limit.text  # 获取元素的文本内容
        return value  # 输出值
    else:
        return "5"

def find_login():
    # 解析XML文件
    tree = ET.parse(r'C:\DPE\Mi Equipment.xml')
    root = tree.getroot()

    # 查找特定的 SVID 元素
    svid = root.find('.//SVID[@id="41002"]')
    # 输出 value 属性
    if svid is not None:
        value = svid.get('value')  # 获取 value 属性
    tree = ET.parse(fr'C:\DPE\DeviceNo\{value}.xml')
    root = tree.getroot()
    vision_fail_limit = root.find(f'.//LogoutDuration')
    if vision_fail_limit is not None:
        value = vision_fail_limit.text  # 获取元素的文本内容
        return value  # 输出值
    else:
        return "no value"
def find_image_name():
    tree = ET.parse(r'C:\DPE\Mi Equipment.xml')
    root = tree.getroot()

    # 查找特定的 SVID 元素
    svid = root.find('.//SVID[@id="41002"]')
    # 输出 value 属性
    if svid is not None:
        recipe = svid.get('value')  # 获取 value 属性
    svid = root.find('.//SVID[@id="41001"]')
    # 输出 value 属性
    if svid is not None:
        wafer = svid.get('value')  # 获取 value 属性
    svid = root.find('.//SVID[@id="41004"]')
    # 输出 value 属性
    if svid is not None:
        reel = svid.get('value')  # 获取 value 属性
    return f"{recipe}_{wafer}_{reel}"
def find_image(num,alarmcode):
    with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\c2_reset.txt", "w") as txt:
        txt.write(fr"num{num},alarmcode{alarmcode}")
    pass
def find_image_alarm(image_name):
    with open(rf"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\c2_reset.txt", "w") as txt:
        txt.write(fr"alarm{image_name}")
    pass

def removeonefile():
    try:
        os.system(f"taskkill /F /IM Gif_OpenTopOn.exe")
        os.system(f"taskkill /F /IM notice.exe")
        # 設定要刪除的資料夾名稱中包含的關鍵字
        keyword = 'onefile'

        # 設定要刪除的資料夾路徑
        folder_path = 'C:\\Users\\User\\AppData\\Local\\Temp'

        # 取得資料夾中所有檔案和資料夾的清單
        files = os.listdir(folder_path)

        # 迭代所有檔案和資料夾
        for file in files:
            # 組合完整的路徑
            file_path = os.path.join(folder_path, file)

            # 檢查是否為資料夾且包含關鍵字
            if os.path.isdir(file_path) and keyword in file:
                try:
                    # 刪除資料夾
                    shutil.rmtree(file_path)
                except:
                    pass
    except:
        pass


def notice():
    print("notice")
    subprocess.Popen(fr"\\{ip_nas}\BD80-3000$\c2\reset\gif\notice.exe", shell=True)

def waitpe():
    print("waitpe")
    subprocess.Popen(fr"\\{ip_nas}\BD80-3000$\c2\reset\gif\waitpe.exe", shell=True)

def wait_ee(result):
    try:
        os.system("taskkill /F /IM image_creator.exe")
    except:
        pass
    print("waitee")
    subprocess.Popen([fr"\\{ip_nas}\BD80-3000$\c2\reset\gif\image_creator.exe",result], shell=True)
    # 生成圖片的函數

def reject():
    def click():
        pyautogui.mouseDown()
        time.sleep(0.1)
        pyautogui.mouseUp()
        time.sleep(0.1)
        pyautogui.mouseDown()
        time.sleep(0.1)
        pyautogui.mouseUp()
    speed = 0.01
    pyautogui.moveTo(630, 480, duration=speed)

    click()
    time.sleep(0.5)
    pyautogui.moveTo(610, 975, duration=speed)
    click()
    time.sleep(0.5)
    pyautogui.moveTo(370, 990, duration=speed)
    pyautogui.click(clicks=20, interval=0.05)

def reset_marking():
    try:
        os.system("taskkill /F /IM image_creator.exe")
    except:
        pass
    def click():
        pyautogui.mouseDown()
        time.sleep(0.1)
        pyautogui.mouseUp()
        time.sleep(0.1)
        pyautogui.mouseDown()
        time.sleep(0.1)
        pyautogui.mouseUp()
    speed = 0.01
    #pyautogui.moveTo(70, 240, duration=speed)
    #click()
    pyautogui.moveTo(450, 480, duration=speed)
    click()
    pyautogui.moveTo(610, 975, duration=speed)
    click()
#
    pyautogui.moveTo(580, 430, duration=speed)
    click()
    time.sleep(0.2)
    pyautogui.hotkey('ctrl', 'a')
    time.sleep(0.2)
    pyautogui.press("backspace")
    time.sleep(0.2)
    paste_uppercase("K07871")
    time.sleep(0.5)
    # login
    pyautogui.press("tab")
    time.sleep(0.2)
    pyautogui.hotkey('ctrl', 'a')
    time.sleep(0.2)
    pyautogui.press("backspace")
    time.sleep(0.2)
    pyautogui.write("7871")
    pyautogui.press("enter")
    time.sleep(0.5)
#
    #pyautogui.moveTo(1195, 295, duration=speed)
    #click()
    #pyautogui.hotkey('ctrl', 'a')
    #time.sleep(0.2)
    #pyautogui.press("backspace")
    #time.sleep(0.2)
    #pyautogui.write("K07871")
    #time.sleep(0.5)
    ## login
    #pyautogui.press("tab")
    #time.sleep(0.2)
    #pyautogui.hotkey('ctrl', 'a')
    #time.sleep(0.2)
    #pyautogui.press("backspace")
    #time.sleep(0.2)
    #pyautogui.write("7871")
    #pyautogui.press("enter")
    #time.sleep(0.2)
    #pyautogui.moveTo(800, 660, duration=speed)
    #click()
    pyautogui.moveTo(370, 990, duration=speed)
    pyautogui.click(clicks=20, interval=0.05)
    run_retry_times = 0
    while pyautogui.locateCenterOnScreen(rf'\\{ip_nas}\BD80-3000$\c2\reset\image\idle.png') != None and run_retry_times < 10:
        time.sleep(1)
        run_retry_times += 1
        if pyautogui.locateCenterOnScreen(rf'\\{ip_nas}\BD80-3000$\c2\reset\image\login.jpg') != None:
            pyautogui.hotkey('ctrl', 'a')
            time.sleep(0.2)
            pyautogui.press("backspace")
            time.sleep(0.2)
            paste_uppercase("K07871")
            time.sleep(0.5)
            # login1
            pyautogui.press("tab")
            time.sleep(0.2)
            pyautogui.hotkey('ctrl', 'a')
            time.sleep(0.2)
            pyautogui.press("backspace")
            time.sleep(0.2)
            pyautogui.write("7871")
            pyautogui.press("enter")
            pyautogui.moveTo(370, 990, duration=speed)
            pyautogui.click(clicks=10, interval=0.05)
        else:
            pyautogui.moveTo(pyautogui.locateCenterOnScreen(rf'\\{ip_nas}\BD80-3000$\c2\reset\image\close.jpg', confidence=0.6))
            time.sleep(0.2)
            click()
            time.sleep(0.2)
            pyautogui.moveTo(370, 990, duration=speed)
            pyautogui.click(clicks=10, interval=0.05)


def reset(alarm_code):
    start = time.time()

    def click():
        pyautogui.mouseDown()
        time.sleep(0.1)
        pyautogui.mouseUp()
        time.sleep(0.1)
        pyautogui.mouseDown()
        time.sleep(0.1)
        pyautogui.mouseUp()

    # reset
    speed = 0.01
    pyautogui.moveTo(610, 975, duration=speed)
    click()

    # reset
    pyautogui.moveTo(75, 240, duration=speed)
    click()

    # setting
    pyautogui.moveTo(735, 930, duration=speed)
    click()
    time.sleep(5)

    # login
    pyautogui.moveTo(140, 720, duration=speed)
    click()
    pyautogui.moveRel(1050, -605, duration=speed)
    click()
    click()
    click()
    click()
    click()
    pyautogui.moveRel(-500, 0, duration=speed)
    click()
    if alarm_code == "102003":
        pyautogui.moveRel(380, 150, duration=speed)
    elif alarm_code == "102006":
        pyautogui.moveRel(380, 175, duration=speed)
    elif alarm_code == "102007":
        pyautogui.moveRel(380, 205, duration=speed)
    elif alarm_code == "102008":
        pyautogui.moveRel(380, 235, duration=speed)
    elif alarm_code == "102000":
        pyautogui.moveRel(380, 125, duration=speed)
    elif alarm_code == "102002":
        pyautogui.moveRel(380, 100, duration=speed)
    elif alarm_code == "102016":
        pyautogui.moveRel(380, 335, duration=speed)
    click()

    find_time = 0
    find = False
    while find_time <= 20 and find == False:
        find_time += 1
        print(find_time)
        if pyautogui.pixelMatchesColor(1140, 360, (65, 65, 65), tolerance=5):
            find = True
        time.sleep(0.5)


    pyautogui.moveTo(800, 660, duration=speed)
    click()
    time.sleep(2)
    pyautogui.moveTo(580, 430, duration=speed)
    click()
    time.sleep(0.2)
    pyautogui.hotkey('ctrl', 'a')
    time.sleep(0.2)
    pyautogui.press("backspace")
    time.sleep(0.2)
    paste_uppercase("K07871")
    time.sleep(0.5)
    # login
    pyautogui.press("tab")
    time.sleep(0.2)
    pyautogui.hotkey('ctrl', 'a')
    time.sleep(0.2)
    pyautogui.press("backspace")
    time.sleep(0.2)
    pyautogui.write("7871")
    pyautogui.press("enter")
    pyautogui.moveTo(620, 530, duration=speed)
    click()
    time.sleep(0.2)
    pyautogui.moveTo(1020, 870, duration=speed)
    click()
    time.sleep(1.5)
    pyautogui.moveTo(370, 990, duration=speed)
    pyautogui.click(clicks=20, interval=0.05)
    end = time.time()
    print(str(end - start))


#def taskopen():
#    tasklist = subprocess.check_output(['tasklist']).split()
#    ii = 0
#    for i in range(len(tasklist) - 1):
#        dectasklist = str(tasklist[i])
#        if dectasklist.find("InputDirector.exe") != -1:
#            # os.system("taskkill /F /IM InputDirector.exe")
#            pass
#        else:
#            ii = ii + 1
#            if ii == len(tasklist) - 1:
#                os.popen(fr"C:\Program Files (x86)\Input Director\InputDirector.exe")
#                break
#            else:
#                pass
def taskopen():
    try:
        pyautogui.moveTo(75, 240, duration=0.1)
        tasklist = subprocess.check_output(['tasklist']).split()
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
        time.sleep(5)
        if pyautogui.locateCenterOnScreen(rf'\\{ip_nas}\BD80-3000$\c2\reset\image\inputdirect.jpg') != None:
            pyautogui.press("enter")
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
        print(f"taskopen fail {e}")

def taskclose():
    tasklist = subprocess.check_output(['tasklist']).split()
    for i in range(len(tasklist) - 1):

        dectasklist = str(tasklist[i])
        if dectasklist.find("InputDirector.exe") != -1:
            try:
                os.system("taskkill /F /IM InputDirector.exe")
            except:
                pass
tasklist = subprocess.check_output(['tasklist']).split()
total = 0
for i in range(len(tasklist) - 1):
    dectasklist = str(tasklist[i])

    if "b'C2_reset_noAI_H_NC.exe'" == dectasklist or "b'C2_reset_noAI_H_NC'" == dectasklist or "b'C2_reset_noAI" in dectasklist or "b'C2_reset_noAI_H_NC'" in dectasklist:
        total += 1

if total >= 2:
    print("exe is already exist")
    os._exit(0)



try:
    with open(r".\resource\mc.txt") as mc_txt:
        mc = mc_txt.readlines()[0]
except:
    os.chdir(r"D:\c2\python")
    with open(r".\resource\mc.txt") as mc_txt:
        mc = mc_txt.readlines()[0]

result = subprocess.run(['net', 'use'], capture_output=True, text=True)
ip_nas = ""
# 輸出結果
for ip in result.stdout.split():
    #print(ip)
    if "10.11.32" in ip or "10.11.35" in ip:
        ip = ip.split(r"\\")[1].split(r"\B")[0]
        print(len(ip))
        if len(ip) == 11:
            ip_nas = ip
            print(f"IP為 {ip_nas}")
            break
if ip_nas == "":
    print("未找到IP")
    subprocess.run(r"net use \\10.11.35.96 /user:KH\K07871 Zz00000000")
    ip_nas = "10.11.35.96"

try:
    print(mc)
    with open(fr"\\{ip_nas}\BD80-3000$\c2\reset\{mc}\wait_detect.txt", "w") as txt:
        txt.truncate(0)
    trigger()
except Exception as e:
    print(e)
    taskopen()
