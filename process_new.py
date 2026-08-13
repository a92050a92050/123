import csv
import os
import sys
import time
from fastapi import FastAPI, BackgroundTasks, HTTPException
from pydantic import BaseModel
from typing import List
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.edge.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import requests
import json

app = FastAPI(title="ASE Bumping 自動化中央伺服器")


# 定義 Client 傳過來的資料結構驗證 (Pydantic 格式)
class TaskPayload(BaseModel):
    lots: List[str]
    year_code: str

def login(uid: str, psw: str) -> str:
    '''
    :param uid: 工號
    :param psw: 密碼
    :return MES登入權杖:
    '''
    url = 'https://myvf.kh.asegroup.com:17660/bpmes/BPMES.aspx/ASEKH.CIM.Web.OneWeb.EmbedApi.EmpApi.LoginAd'

    headers = {
        '$view-UserId': '',
        'Accept': 'application/json, text/plain, */*',
        'Accept-Encoding': 'gzip, deflate, br, zstd',
        'Accept-Language': 'zh-TW,zh;q=0.9',
        'Connection': 'keep-alive',
        'Host': 'myvf.kh.asegroup.com:17660',
        'Origin': 'https://myvf.kh.asegroup.com:17660',
        'Refere': 'https://myvf.kh.asegroup.com:17660/bpmes/BPMES.aspx',
        'Sec-Fetch-Dest': 'empty',
        'Sec-Fetch-Mode': 'cors',
        'Sec-Fetch-Site': 'same-origin',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36 Edg/125.0.0.0',
        'sec-ch-ua': '"Microsoft Edge";v="125", "Chromium";v="125", "Not.A/Brand";v="24"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"'
    }
    data = {
        'uid': uid,
        'psw': psw,
        'runAs': ''
    }
    session = requests.Session()
    response = session.post(url, headers=headers, data=json.dumps(data), verify=False)

    # print(response.content)
    if response.content == b'true':
        cookie = session.cookies.get_dict()
        # url = 'https://myvf.kh.asegroup.com:17660/bpmes/BPMES.aspx/BumpingSystem.WebSites.BumpingOneWeb.Classes.BumpingOneWebBase.Invoke'
        # info_url = 'https://myvf.kh.asegroup.com:17660/bpmes/BPMES.aspx?/_OwClientDaemon'
        # headers['$view-UserId'] = cookie['webrpt'].split('=')[1]

        cookie_str = "; ".join([str(x) + "=" + str(y) for x, y in cookie.items()])
        return cookie_str
    return None
def Get_Alarm_info(site,mc_type,lot_id, start_dt_str, end_dt_str):

    start_dt_str = start_dt_str[0:8]
    end_dt_str = end_dt_str[0:8]
    uid = "K07871"
    psw = "Zz00000000"
    cookie = login(uid, psw)
    print(site, mc_type, lot_id, start_dt_str, end_dt_str)
    URL = 'https://myvf.kh.asegroup.com:17660/bpmes/BPMES.aspx/BumpingSystem.WebSites.BumpingOneWeb.Classes.BumpingOneWebBase.Invoke'
    headers = {
        'View-UserId': uid,
        'Accept': 'application/json, text/plain, */*',
        'Accept-Encoding': 'gzip, deflate',
        'Accept-Language': 'zh-TW,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6',
        'Connection': 'keep-alive',
        'Content-Length': '933',
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
        'Cookie': cookie
    }
    # 開單內容在這裡改
    data = {
        "ClassFullName": "Bump.DataObject.MES.EMS.TEQPPmScheduleHelper",
        "MethodName": "GetPMScheduleByStatus",
        "MethodParameter":{"in_f_type":"MRF",
                           "in_Plant":site,
                           "in_F_Step":mc_type,
                           "in_EQP_Name":"",
                           "in_F_SCHEDULE":lot_id,
                           "in_F_STATUS":"",
                           "in_AMR":"false",
                           "in_F_StartTime":start_dt_str,
                           "in_F_EndTime":end_dt_str,
                           "in_F_ISSUEUSER":"",
                           "in_F_StartUser":"",
                           "in_F_EndUser":"",
                           "in_f_eqp_status_sync":"Y",
                           "in_F_Code":"",
            "BumpingOneWebLoginInfo": {
                "ClientComputerName": "20220504-W35",
                "ClientIP": "10.16.220.246",
                "ServerName": "KHBUMPMESWEB11",
                "LoginId": "L2026073000000013946    ",
                "WorkEnv": "Production",
                "AccessMode": "APMode",
                "Browser": "Chrome",
                "BrowserVersion": "105.0",
                "OS": "Windows 10",
                "ClientBrowser": "Chrome",
                "ClientBrowserVersion": "126.0.0.0",
                "UserId": uid,
                "LoginTime": "2025-09-15T05:45:08.000Z",
                "RequestString": "EMS/Query/QueryMRF"
            }
        }
    }

    WIP_info = json.loads(json.loads(requests.post(URL, headers=headers, data=json.dumps(data), verify=False).text)["InvokeResult"])
    print(WIP_info)
    return WIP_info

def csv_filtered(csv_name):
    """CSV 篩選過濾 A, E, F, G, I, K 欄位"""
    keep_indices = [0, 4, 5, 6, 8, 10]
    filtered_csv_path = csv_name.replace(".csv", "_filtered.csv")
    try:
        with open(csv_name, mode='r', encoding='utf-8-sig') as infile:
            reader = csv.reader(infile)
            with open(filtered_csv_path, mode='w', encoding='utf-8-sig', newline='') as outfile:
                writer = csv.writer(outfile)
                for row in reader:
                    if len(row) < 11: continue
                    filtered_row = [row[i] for i in keep_indices]
                    writer.writerow(filtered_row)
        return filtered_csv_path
    except Exception as e:
        print(f"CSV過濾失敗: {e}")
        return None


def server_automation_worker(lot_list: List[str], year_code: str):
    """Server 本地核心自動化背景工作 (由 FastAPI BackgroundTasks 驅動)"""
    print(f"【伺服器背景任務啟動】開始處理任務，單號總數: {len(lot_list)}")
    driver = None
    try:
        os.environ["no_proxy"] = "localhost,127.0.0.1"
        os.environ["NO_PROXY"] = "localhost,127.0.0.1"

        current_dir = os.path.dirname(os.path.abspath(__file__))
        selenium_path = os.path.join(current_dir, "IEDriverServer.exe")
        if not os.path.exists(selenium_path):
            selenium_path = r"D:\ASEKH\K07871\pkgs\IEDriverServer.exe"  # 回退路徑
        service = Service(selenium_path)





        ie_options = webdriver.IeOptions()
        ie_options.ignore_protected_mode_settings = True
        ie_options.attach_to_edge_chrome = True
        ie_options.edge_executable_path = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
        ie_options.add_argument("--disable-gpu")

        driver = webdriver.Ie(service=service, options=ie_options)
        driver.minimize_window()

        def switch_to_target_frame():
            driver.switch_to.default_content()
            try:
                frames = driver.find_elements(By.TAG_NAME, "frame") or driver.find_elements(By.TAG_NAME, "iframe")
                for frame in frames:
                    driver.switch_to.frame(frame)
                    if driver.find_elements(By.ID, "form1"): return True
            except:
                pass
            return False

        # 🔄 循環執行各個單號
        for idx, lot_id in enumerate(lot_list):
            try:
                print(f"Server 正在處理 ({idx + 1}/{len(lot_list)}): {lot_id}")

                # ==================== 階段一：下載並解析報表 ====================
                driver.get("https://myvf.kh.asegroup.com/vf/root/")
                driver.get("http://myvf.kh.asegroup.com:8181/webrpt/BUMP_PAGE_LINK.ASP?REPORTNAME=Bumping_Machine_Output")
                time.sleep(3)

                switch_to_target_frame()
                lot_no_input = driver.find_element(By.ID, "TxtLotNo")
                time.sleep(0.5)
                driver.execute_script("arguments[0].value = arguments[1];", lot_no_input, lot_id)
                time.sleep(0.5)

                switch_to_target_frame()
                time.sleep(0.5)
                year_code_element = driver.find_element(By.ID, "DrpYearCode")
                year_code_element.send_keys(year_code)
                time.sleep(0.3)
                year_code_element.send_keys(Keys.ENTER)

                driver.execute_script("__doPostBack('Button_Query','')")
                time.sleep(3)

                switch_to_target_frame()
                result_div = driver.find_element(By.ID, "QryResult")
                raw_text = result_div.text

                lines = [line.strip() for line in raw_text.strip().split("\n") if line.strip()]
                if len(lines) <= 28: continue

                headers = lines[:28]
                raw_data_lines = lines[28:]
                data_rows = []

                for line in raw_data_lines:
                    tokens = line.split()
                    if not tokens: continue
                    if tokens[0].isdigit() and len(tokens[0]) < 6: tokens = tokens[1:]
                    processed_tokens = []
                    i = 0
                    while i < len(tokens):
                        if i + 1 < len(tokens) and len(tokens[i]) == 8 and tokens[i].isdigit() and len(
                                tokens[i + 1]) == 6 and tokens[i + 1].isdigit():
                            processed_tokens.append(f"{tokens[i]} {tokens[i + 1]}")
                            i += 2
                        else:
                            processed_tokens.append(tokens[i])
                            i += 1
                    if len(processed_tokens) == 26:
                        processed_tokens = processed_tokens[:24] + [processed_tokens[24], "", "", processed_tokens[25]]
                    data_rows.append(processed_tokens)

                output_filename = os.path.join(current_dir, f"{lot_id}.csv")
                with open(output_filename, mode="w", newline="", encoding="utf-8-sig") as f:
                    writer = csv.writer(f)
                    writer.writerow(headers)
                    writer.writerows(data_rows)

                filtered_csv = csv_filtered(output_filename)
                if not filtered_csv: continue

                # ==================== 階段二：第二網頁自動循環填單 ====================
                # ⚠️ 請置換為您第二網頁的真實查詢系統網址
                with open(filtered_csv, mode='r', encoding='utf-8-sig') as infile:
                    reader = csv.reader(infile)
                    for row in reader:
                        if len(row) < 6: continue
                        try:
                            print(row[0],row[1],row[2],row[4],row[5])
                            Get_Alarm_info(row[0],row[1],row[2],row[4],row[5])
                        except Exception as entry_error:
                            print(f"填寫行錯誤: {entry_error}")
                            continue
            except Exception as single_error:
                print(f"單號 {lot_id} 處理時跳出非致命錯誤: {single_error}")
                continue
    finally:
        if driver: driver.quit()
        print("【伺服器通知】當前批次任務已全部結束。")


# 🎯 提供給 Client 呼叫的 API 端點
@app.post("/api/run_task")
async def handle_task(payload: TaskPayload, background_tasks: BackgroundTasks):
    if not payload.lots:
        raise HTTPException(status_code=400, detail="未收到有效的 Lot ID 列表")

    # 將自動化流程塞入 FastAPI 內建的背景任務隊列，達成非同步立即回應
    background_tasks.add_task(server_automation_worker, payload.lots, payload.year_code)

    return {"status": "success", "message": f"成功接收 {len(payload.lots)} 個單號，已排入背景自動化流程。"}


if __name__ == '__main__':
    import uvicorn
    from datetime import datetime, timedelta
    # 啟動 Uvicorn 服務，監聽 5000 埠號
    uvicorn.run(app, host='10.16.220.246', port=5432)

    account = "K07871"
    password = "Zz00000000"
    site = "ASEB6"
    start_dt = (datetime.now() - timedelta(days=7)).strftime("%Y%m%d")
    end_dt = (datetime.now() + timedelta(days=7)).strftime("%Y%m%d")
    print(start_dt, end_dt)

    try:
        Get_Alarm_info(account, password, site, start_dt, end_dt)

    except Exception as e:
        print(f"程序錯誤, 錯誤代碼{e}\n請輸入Enter結束程序")
