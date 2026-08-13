import sqlite3
import os
import time
import csv
from datetime import datetime, timedelta
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import uvicorn

app = FastAPI()

# --- 配置設定 ---
DB_BASE_DIR = r"C:\API\DB"
KEYIN_CSV_PATH = rf'\\bump_BE_DATA\設備部門共用槽\Off Line\K07871_陳翌玄\DB\keyin_(Security C).csv'


def get_latest_data_from_subfolder(mc_id):
    """
    從子資料夾結構中取得最新資料
    """
    now = datetime.now()
    # 優先搜尋當月，若無資料才找上月
    check_tags = [
        now.strftime("%Y%m"),
        (now.replace(day=1) - timedelta(days=1)).strftime("%Y%m")
    ]

    for tag in check_tags:
        db_file = os.path.join(DB_BASE_DIR, mc_id, f"{tag}.db")

        if os.path.exists(db_file):
            try:
                # 使用 uri=True 並設定 mode=ro (Read-Only) 避免與寫入程式衝突
                db_uri = f"file:{db_file}?mode=ro"
                with sqlite3.connect(db_uri, timeout=5, uri=True) as conn:
                    conn.row_factory = sqlite3.Row
                    cursor = conn.cursor()

                    # 【核心修復】使用 rowid 排序是 SQLite 最快且最準確抓取最後一筆的方法
                    # 避免因為 DAY/HOUR 欄位是文字格式導致 9 號排在 25 號後面的問題
                    query = "SELECT * FROM SECS ORDER BY rowid DESC LIMIT 1"
                    cursor.execute(query)
                    row = cursor.fetchone()
                    if row:
                        return row
            except Exception as e:
                print(f"⚠️ [Error] 讀取 {mc_id} ({tag}.db) 失敗: {e}")
    return None
def get_latest_data_from_subfolder(mc_id):
    """
    從子資料夾結構中取得最新有效資料。
    若最新一筆 WaferID 或 ReelID 為空或 N/A，則自動找尋上一筆。
    """
    now = datetime.now()
    check_tags = [
        now.strftime("%Y%m"),
        (now.replace(day=1) - timedelta(days=1)).strftime("%Y%m")
    ]

    for tag in check_tags:
        db_file = os.path.join(DB_BASE_DIR, mc_id, f"{tag}.db")

        if os.path.exists(db_file):
            try:
                db_uri = f"file:{db_file}?mode=ro"
                with sqlite3.connect(db_uri, timeout=5, uri=True) as conn:
                    conn.row_factory = sqlite3.Row
                    cursor = conn.cursor()

                    # 【核心邏輯更新】
                    # 1. 過濾掉 WAFER_ID 或 REEL_ID 為空、NULL 或只有空白字元的資料
                    # 2. 依照 rowid 倒序排列，取第 1 筆，即為「最近一筆有內容的資料」
                    query = """
                        SELECT * FROM SECS 
                        WHERE WAFER_ID IS NOT NULL AND WAFER_ID != '' AND WAFER_ID != 'N/A'
                          AND REEL_ID IS NOT NULL AND REEL_ID != '' AND REEL_ID != 'N/A'
                        ORDER BY rowid DESC 
                        LIMIT 1
                    """
                    cursor.execute(query)
                    row = cursor.fetchone()

                    if row:
                        return row
                    else:
                        # 如果該月資料庫全部都是空的，才試著抓取絕對最後一筆(至少顯示 Recipe)
                        cursor.execute("SELECT * FROM SECS ORDER BY rowid DESC LIMIT 1")
                        return cursor.fetchone()

            except Exception as e:
                print(f"⚠️ [Error] 讀取 {mc_id} ({tag}.db) 失敗: {e}")
    return None

def load_all_keyin_data():
    """ 預先讀取 CSV，提升效能 """
    keyin_map = {}
    try:
        if os.path.exists(KEYIN_CSV_PATH):
            with open(KEYIN_CSV_PATH, mode='r', newline='', encoding='utf-8') as csvfile:
                csv_reader = csv.reader(csvfile)
                next(csv_reader, None)  # 跳過表頭
                for row in csv_reader:
                    if len(row) >= 2:
                        mc_num = row[0].strip()
                        # 取出第 2 到 6 欄位有值的內容
                        items = [item.strip() for item in row[1:6] if item and item.strip()]
                        keyin_map[mc_num] = "、".join(items)
    except Exception as e:
        print(f"⚠️ [CSV Error] {e}")
    return keyin_map


@app.get("/", response_class=HTMLResponse)
async def index():
    start_time = time.time()

    # 1. 預載入 CSV 資料 (避免在迴圈內反覆開啟檔案)
    keyin_data_map = load_all_keyin_data()

    # 2. HTML 範本 (加入自動重新整理 meta)
    html_template = """
    <html><head>
    <meta http-equiv="refresh" content="60">
    <title>5050銷單小幫手</title>
    <style>
        body { font-family: 'Segoe UI', Arial, sans-serif; background-color: #f0f2f5; margin: 0; padding: 20px; }
        .container { max-width: 1300px; margin: auto; background: white; padding: 25px; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }
        h2 { text-align: center; color: #1a3a5a; margin-bottom: 20px; }
        table { width: 100%; border-collapse: collapse; }
        th { background-color: #2c3e50; color: white; padding: 12px; position: sticky; top: 0; }
        td { border: 1px solid #e0e0e0; padding: 10px; text-align: center; }
        tr:hover { background-color: #f1f7ff; }
        .stale-row { background-color: #fff0f0; color: #d93025; font-weight: bold; }
        .no-data { color: #999; font-style: italic; }
        .footer { text-align: center; margin-top: 20px; font-size: 13px; color: #666; border-top: 1px solid #eee; padding-top: 10px; }
    </style></head>
    <body>
    <div class='container'>
        <h2>📊 5050 銷單小幫手</h2>
        <table>
            <tr>
                <th>機台</th>
                <th>Recipe</th>
                <th>Wafer ID</th>
                <th>Reel ID</th>
                <th>銷單格式參考</th>
                <th>資料時間</th>
                <th>簽機紀錄</th>
            </tr>
    """

    mc_list = [f"A{i:02}" for i in range(1, 26)] + ["A46", "A49", "A52", "A53"]
    rows_html = ""
    now_dt = datetime.now()

    for mc_id in mc_list:
        data = get_latest_data_from_subfolder(mc_id)
        mc_pure_num = mc_id.replace('A', '').lstrip('0')  # A01 -> 1, A46 -> 46
        keyin = keyin_data_map.get(mc_pure_num, "")

        if data:
            recipe = data['RECIPE']
            wafer = str(data['WAFER_ID']).upper() if data['WAFER_ID'] else "N/A"
            reel = str(data['REEL_ID']).upper() if data['REEL_ID'] else "N/A"

            # --- 修正時間顯示格式 ---
            try:
                # 確保從資料庫抓出來的是數字型態
                u_yr = int(data['YEAR'])
                u_mo = int(data['MONTH'])
                u_dy = int(data['DAY'])
                u_hr = int(data['HOUR'])
                u_mi = int(data['MINUTE'])

                # 正確順序：年/月/日 時:分
                update_time_str = f"{u_yr}/{u_mo:02}/{u_dy:02} {u_hr:02}:{u_mi:02}"

                dt_obj = datetime(u_yr, u_mo, u_dy, u_hr, u_mi)
                is_stale = (now_dt - dt_obj).total_seconds() > 3600
            except Exception as e:
                update_time_str = "時間格式錯誤"
                is_stale = False
            # -----------------------

            row_class = "class='stale-row'" if is_stale else ""
            # ... 後續生成 HTML ...

            rows_html += f"""
            <tr {row_class}>
                <td><b>{mc_id}</b></td>
                <td>{recipe}</td>
                <td>{wafer}</td>
                <td>{reel}</td>
                <td style="color:#2980b9">{wafer} / {reel} / </td>
                <td>{update_time_str}</td>
                <td>{keyin}</td>
            </tr>
            """
        else:
            rows_html += f"<tr><td><b>{mc_id}</b></td><td colspan='6' class='no-data'>無 202603.db 或 202602.db 資料</td></tr>"

    elapsed = round(time.time() - start_time, 2)
    footer = f"<div class='footer'>耗時: {elapsed}s | 伺服器時間: {now_dt.strftime('%Y-%m-%d %H:%M:%S')}</div>"

    return html_template + rows_html + "</table>" + footer + "</div></body></html>"


if __name__ == "__main__":
    # 請確認此 IP 是您電腦的正確區域網路 IP
    print("🚀 5050 銷單小幫手啟動中...")
    uvicorn.run(app, host="10.16.220.246", port=8000)