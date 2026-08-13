import csv
import datetime
import json
import os
import sqlite3
import threading
import time
from fastapi import BackgroundTasks, FastAPI, Query
from fastapi.responses import HTMLResponse
from jinja2 import Template
import uvicorn

app = FastAPI(title="ASE Flipper Vision & 管理整合系統")

# ==================== 全局路徑與設定 ====================
DB_BASE_DIR = r"C:\API\DB"
KEYIN_CSV_PATH = (
    r"\\bump_BE_DATA\設備部門共用槽\Off Line\K07871_陳翌玄\DB\keyin_(Security C).csv"
)
NAS_BASE_PATH = r"\\10.11.35.96\BD80-3000$\c2"
HISTORY_CSV = "snooze_history.csv"

MACHINES_LIST = [f"A{i:02d}" for i in range(1, 26)]

# ==================== 共享記憶體狀態 ====================
c2_machine_status = {
    mc: {
        "source2_alive": False,
        "source2_last_heartbeat": "無紀錄",
        "source3_alive": False,
        "source3_last_heartbeat": "無紀錄",
        "processed_count": 0,
        "pass_count": 0,
        "fail_count": 0,
        "reset_count": 0,
        "last_action_time": "N/A",
        "last_status": "Idle",
    }
    for mc in MACHINES_LIST
}

snooze_db = {}


# ==================== 1. Flipper Vision 核心邏輯引擎 ====================
class FlipperVisionEngine:

    def __init__(self, nas_path):
        self.nas_path = nas_path

    def run_defect_detection(self, mc_id: str, image_data: dict = None):
        """Flipper Vision AI 瑕疵檢測流程"""
        status_dir = os.path.join(self.nas_path, "status", mc_id)
        os.makedirs(status_dir, exist_ok=True)
        s2_file = os.path.join(status_dir, "s2_status.json")

        # 模擬 AI 檢測判斷 logic
        is_pass = image_data.get("is_pass", True) if image_data else True
        c2_machine_status[mc_id]["processed_count"] += 1

        if is_pass:
            c2_machine_status[mc_id]["pass_count"] += 1
            c2_machine_status[mc_id]["last_status"] = "Pass"
        else:
            c2_machine_status[mc_id]["fail_count"] += 1
            c2_machine_status[mc_id]["last_status"] = "Defect Detected"
            # 觸發 Auto-Teach / Auto-Reset
            self.auto_teach_and_reset(mc_id)

        c2_machine_status[mc_id]["last_action_time"] = datetime.datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        # 更新 Source 2 (GUI) 心跳檔至 NAS
        s2_content = {
            "processed_count": c2_machine_status[mc_id]["processed_count"],
            "pass_count": c2_machine_status[mc_id]["pass_count"],
            "fail_count": c2_machine_status[mc_id]["fail_count"],
            "last_status": c2_machine_status[mc_id]["last_status"],
            "last_action_time": c2_machine_status[mc_id]["last_action_time"],
        }
        try:
            with open(s2_file, "w", encoding="utf-8") as f:
                json.dump(s2_content, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️ 寫入 S2 心跳檔失敗 ({mc_id}): {e}")

    def auto_teach_and_reset(self, mc_id: str):
        """Flipper Vision 自動教導與復歸流程 (Auto-Teach & Auto-Reset)"""
        status_dir = os.path.join(self.nas_path, "status", mc_id)
        s3_file = os.path.join(status_dir, "s3_status.json")

        c2_machine_status[mc_id]["reset_count"] += 1
        c2_machine_status[mc_id]["last_status"] = "Auto-Reset Success"

        # 更新 Source 3 (Log) 心跳檔至 NAS
        s3_content = {
            "reset_count": c2_machine_status[mc_id]["reset_count"],
            "last_reset_time": datetime.datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
        }
        try:
            with open(s3_file, "w", encoding="utf-8") as f:
                json.dump(s3_content, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️ 寫入 S3 心跳檔失敗 ({mc_id}): {e}")


flipper_engine = FlipperVisionEngine(NAS_BASE_PATH)


# ==================== 2. Source 1 NAS 巡檢線程 ====================
def scan_nas_status_files():
    while True:
        now = time.time()
        for mc in MACHINES_LIST:
            mc_dir = os.path.join(NAS_BASE_PATH, "status", mc)

            s2_file = os.path.join(mc_dir, "s2_status.json")
            if os.path.exists(s2_file):
                try:
                    mtime = os.path.getmtime(s2_file)
                    c2_machine_status[mc]["source2_alive"] = (now - mtime) < 30
                    c2_machine_status[mc]["source2_last_heartbeat"] = (
                        datetime.datetime.fromtimestamp(mtime).strftime(
                            "%m-%d %H:%M:%S"
                        )
                    )
                    with open(s2_file, "r", encoding="utf-8") as f:
                        s2_data = json.load(f)
                        c2_machine_status[mc]["processed_count"] = s2_data.get(
                            "processed_count",
                            c2_machine_status[mc]["processed_count"],
                        )
                        c2_machine_status[mc]["pass_count"] = s2_data.get(
                            "pass_count", c2_machine_status[mc]["pass_count"]
                        )
                        c2_machine_status[mc]["fail_count"] = s2_data.get(
                            "fail_count", c2_machine_status[mc]["fail_count"]
                        )
                        c2_machine_status[mc]["last_status"] = s2_data.get(
                            "last_status", c2_machine_status[mc]["last_status"]
                        )
                        c2_machine_status[mc]["last_action_time"] = (
                            s2_data.get(
                                "last_action_time",
                                c2_machine_status[mc]["last_action_time"],
                            )
                        )
                except Exception:
                    pass
            else:
                c2_machine_status[mc]["source2_alive"] = False

            s3_file = os.path.join(mc_dir, "s3_status.json")
            if os.path.exists(s3_file):
                try:
                    mtime = os.path.getmtime(s3_file)
                    c2_machine_status[mc]["source3_alive"] = (now - mtime) < 30
                    c2_machine_status[mc]["source3_last_heartbeat"] = (
                        datetime.datetime.fromtimestamp(mtime).strftime(
                            "%m-%d %H:%M:%S"
                        )
                    )
                    with open(s3_file, "r", encoding="utf-8") as f:
                        s3_data = json.load(f)
                        c2_machine_status[mc]["reset_count"] = s3_data.get(
                            "reset_count", c2_machine_status[mc]["reset_count"]
                        )
                except Exception:
                    pass
            else:
                c2_machine_status[mc]["source3_alive"] = False

        time.sleep(3)


@app.on_event("startup")
def startup_event():
    threading.Thread(target=scan_nas_status_files, daemon=True).start()


# ==================== 3. Source 2 銷單讀取函式 ====================
def get_latest_data_from_subfolder(mc_id):
    now = datetime.datetime.now()
    check_tags = [
        now.strftime("%Y%m"),
        (now.replace(day=1) - datetime.timedelta(days=1)).strftime("%Y%m"),
    ]
    for tag in check_tags:
        db_file = os.path.join(DB_BASE_DIR, mc_id, f"{tag}.db")
        if os.path.exists(db_file):
            try:
                db_uri = f"file:{db_file}?mode=ro"
                with sqlite3.connect(db_uri, timeout=5, uri=True) as conn:
                    conn.row_factory = sqlite3.Row
                    cursor = conn.cursor()
                    cursor.execute("""
                        SELECT * FROM SECS 
                        WHERE WAFER_ID IS NOT NULL AND WAFER_ID != '' AND WAFER_ID != 'N/A'
                          AND REEL_ID IS NOT NULL AND REEL_ID != '' AND REEL_ID != 'N/A'
                        ORDER BY rowid DESC LIMIT 1
                    """)
                    row = cursor.fetchone()
                    return (
                        row
                        if row
                        else cursor.execute(
                            "SELECT * FROM SECS ORDER BY rowid DESC LIMIT 1"
                        ).fetchone()
                    )
            except Exception:
                pass
    return None


def load_all_keyin_data():
    keyin_map = {}
    try:
        if os.path.exists(KEYIN_CSV_PATH):
            with open(
                KEYIN_CSV_PATH, mode="r", newline="", encoding="utf-8"
            ) as csvfile:
                csv_reader = csv.reader(csvfile)
                next(csv_reader, None)
                for row in csv_reader:
                    if len(row) >= 2:
                        keyin_map[row[0].strip()] = "、".join(
                            [
                                item.strip()
                                for item in row[1:6]
                                if item and item.strip()
                            ]
                        )
    except Exception:
        pass
    return keyin_map


# ==================== 4. Source 3 歷史寫入 ====================
def save_to_history_csv(
    mc: str,
    alert_type: str,
    user: str,
    reason: str,
    duration_mins: int,
    expire_time: datetime.datetime,
):
    file_exists = os.path.exists(HISTORY_CSV)
    mode = "a" if file_exists else "w"
    with open(HISTORY_CSV, mode=mode, newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow([
                "點擊時間",
                "機台號碼",
                "派報類型",
                "執行同仁",
                "暫停原因",
                "暫停時長(分鐘)",
                "派報恢復時間",
            ])
        writer.writerow([
            datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            f"A{mc}",
            alert_type,
            user,
            reason,
            f"{duration_mins} 分鐘",
            expire_time.strftime("%Y-%m-%d %H:%M:%S"),
        ])


# ==================== 5. 系統 API 端點 (Endpoints) ====================


# [Source 2] 5050 銷單小幫手
@app.get("/", response_class=HTMLResponse)
async def source2_page():
    start_time = time.time()
    keyin_data_map = load_all_keyin_data()
    html_template = """
    <html><head><meta http-equiv="refresh" content="60"><title>5050銷單小幫手</title>
    <style>
        body { font-family: Arial, sans-serif; background-color: #f0f2f5; margin: 0; padding: 20px; }
        .container { max-width: 1300px; margin: auto; background: white; padding: 25px; border-radius: 12px; }
        h2 { text-align: center; color: #1a3a5a; }
        table { width: 100%; border-collapse: collapse; }
        th { background-color: #2c3e50; color: white; padding: 12px; }
        td { border: 1px solid #e0e0e0; padding: 10px; text-align: center; }
        tr:hover { background-color: #f1f7ff; }
        .stale-row { background-color: #fff0f0; color: #d93025; font-weight: bold; }
    </style></head><body><div class='container'><h2>📊 Source 2 - 5050 銷單小幫手</h2>
    <table><tr><th>機台</th><th>Recipe</th><th>Wafer ID</th><th>Reel ID</th><th>銷單格式參考</th><th>資料時間</th><th>簽機紀錄</th></tr>
    """
    mc_list = [f"A{i:02}" for i in range(1, 26)] + ["A46", "A49", "A52", "A53"]
    rows_html = ""
    now_dt = datetime.datetime.now()

    for mc_id in mc_list:
        data = get_latest_data_from_subfolder(mc_id)
        mc_pure_num = mc_id.replace("A", "").lstrip("0")
        keyin = keyin_data_map.get(mc_pure_num, "")
        if data:
            recipe = data["RECIPE"]
            wafer = str(data["WAFER_ID"]).upper() if data["WAFER_ID"] else "N/A"
            reel = str(data["REEL_ID"]).upper() if data["REEL_ID"] else "N/A"
            try:
                u_yr, u_mo, u_dy = (
                    int(data["YEAR"]),
                    int(data["MONTH"]),
                    int(data["DAY"]),
                )
                u_hr, u_mi = int(data["HOUR"]), int(data["MINUTE"])
                update_time_str = f"{u_yr}/{u_mo:02}/{u_dy:02} {u_hr:02}:{u_mi:02}"
                dt_obj = datetime.datetime(u_yr, u_mo, u_dy, u_hr, u_mi)
                is_stale = (now_dt - dt_obj).total_seconds() > 3600
            except Exception:
                update_time_str = "時間格式錯誤"
                is_stale = False

            row_class = "class='stale-row'" if is_stale else ""
            rows_html += f"<tr {row_class}><td><b>{mc_id}</b></td><td>{recipe}</td><td>{wafer}</td><td>{reel}</td><td style='color:#2980b9'>{wafer} / {reel} / </td><td>{update_time_str}</td><td>{keyin}</td></tr>"
        else:
            rows_html += f"<tr><td><b>{mc_id}</b></td><td colspan='6' style='color:#999;'>無資料</td></tr>"

    elapsed = round(time.time() - start_time, 2)
    footer = f"<div style='text-align:center; margin-top:15px; color:#666;'>耗時: {elapsed}s | 伺服器時間: {now_dt.strftime('%Y-%m-%d %H:%M:%S')}</div>"
    return (
        html_template + rows_html + "</table>" + footer + "</div></body></html>"
    )


# [Source 1] C2 Vision & Reset NAS 監控看板
C2_TEMPLATE = """
<!DOCTYPE html>
<html><head><meta charset="UTF-8"><meta http-equiv="refresh" content="5">
<title>Source 1 - C2 Vision 看板</title>
<style>
    body { font-family: Arial, sans-serif; background: #1e1e2f; color: #fff; margin: 20px; }
    h1 { text-align: center; color: #00d2d3; }
    .summary-box { display: flex; justify-content: space-around; margin-bottom: 20px; background: #2d2d44; padding: 15px; border-radius: 8px; }
    .summary-card { text-align: center; }
    .summary-card h2 { margin: 5px 0; color: #ff9ff3; }
    table { width: 100%; border-collapse: collapse; background: #2d2d44; border-radius: 8px; }
    th, td { padding: 10px; text-align: center; border-bottom: 1px solid #3d3d5c; font-size: 14px; }
    th { background: #0abde3; }
    .status-online { background: #10ac84; color: white; padding: 4px 8px; border-radius: 4px; font-weight: bold; }
    .status-offline { background: #ee5253; color: white; padding: 4px 8px; border-radius: 4px; font-weight: bold; }
</style></head>
<body>
    <h1>Source 1 - C2 設備 Flipper Vision 執行與復歸狀態</h1>
    <div class="summary-box">
        <div class="summary-card"><h3>總機台數</h3><h2>{{ summary.total_machines }}</h2></div>
        <div class="summary-card"><h3>Source 2 (GUI) 存活</h3><h2>{{ summary.s2_alive_count }} / 25</h2></div>
        <div class="summary-card"><h3>Source 3 (Log) 存活</h3><h2>{{ summary.s3_alive_count }} / 25</h2></div>
        <div class="summary-card"><h3>總處理解測筆數</h3><h2>{{ summary.total_processed }}</h2></div>
    </div>
    <table>
        <thead>
            <tr><th>機台</th><th>Source 2 狀態</th><th>S2 心跳</th><th>Source 3 狀態</th><th>S3 心跳</th><th>總處理解測筆數</th><th>Pass</th><th>Fail</th><th>Reset</th><th>最新狀態</th><th>最後時間</th></tr>
        </thead>
        <tbody>
            {% for mc, data in machines.items() %}
            <tr>
                <td><strong>{{ mc }}</strong></td>
                <td><span class="{{ 'status-online' if data.source2_alive else 'status-offline' }}">{{ 'ONLINE' if data.source2_alive else 'OFFLINE' }}</span></td>
                <td>{{ data.source2_last_heartbeat }}</td>
                <td><span class="{{ 'status-online' if data.source3_alive else 'status-offline' }}">{{ 'ONLINE' if data.source3_alive else 'OFFLINE' }}</span></td>
                <td>{{ data.source3_last_heartbeat }}</td>
                <td>{{ data.processed_count }}</td>
                <td style="color:#10ac84;">{{ data.pass_count }}</td>
                <td style="color:#ee5253;">{{ data.fail_count }}</td>
                <td style="color:#feca57;">{{ data.reset_count }}</td>
                <td>{{ data.last_status }}</td>
                <td>{{ data.last_action_time }}</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</body></html>
"""


@app.get("/c2", response_class=HTMLResponse)
async def source1_c2_dashboard():
    s2_alive = sum(
        1 for data in c2_machine_status.values() if data["source2_alive"]
    )
    s3_alive = sum(
        1 for data in c2_machine_status.values() if data["source3_alive"]
    )
    total_proc = sum(
        data["processed_count"] for data in c2_machine_status.values()
    )
    summary = {
        "total_machines": len(MACHINES_LIST),
        "s2_alive_count": s2_alive,
        "s3_alive_count": s3_alive,
        "total_processed": total_proc,
    }
    rendered_html = Template(C2_TEMPLATE).render(
        machines=c2_machine_status, summary=summary
    )
    return HTMLResponse(content=rendered_html)


# [Source 3] 派報暫停服務
SNOOZE_PROMPT_HTML = """
<html><head><meta charset="utf-8"><title>派報暫停設定</title>
<script>
    window.onload = function() {
        var user = prompt("【步驟 1/3】請輸入您的工號/姓名：", "");
        if (!user || !user.trim()) return document.body.innerHTML = "<h2>❌ 操作已取消</h2>";
        var reason = prompt("【步驟 2/3】請輸入暫停原因：", "");
        if (!reason || !reason.trim()) return document.body.innerHTML = "<h2>❌ 未填寫原因，操作取消</h2>";
        var duration = prompt("【步驟 3/3】請輸入暫停時間 (分鐘)：", "30");
        if (!duration) return document.body.innerHTML = "<h2>❌ 操作已取消</h2>";
        
        var mins = parseInt(duration.trim(), 10);
        if (isNaN(mins) || mins <= 0) return alert("請輸入有效數字");
        
        window.location.href = window.location.href + "&user=" + encodeURIComponent(user.trim()) + 
                              "&reason=" + encodeURIComponent(reason.trim()) + "&duration=" + mins;
    }
</script></head>
<body style="background:#f8f9fa;"><h3 style="text-align:center;margin-top:50px;">安全驗證中...</h3></body></html>
"""


@app.get("/snooze", response_class=HTMLResponse)
async def source3_snooze(
    mc: str = Query(...),
    type: str = Query(...),
    user: str = Query(None),
    reason: str = Query(None),
    duration: int = Query(None),
):
    if not user or not reason or not duration:
        return SNOOZE_PROMPT_HTML

    expire_time = datetime.datetime.now() + datetime.timedelta(minutes=duration)
    snooze_db[(mc, type)] = {
        "expire_time": expire_time,
        "user": user,
        "reason": reason,
    }

    try:
        save_to_history_csv(mc, type, user, reason, duration, expire_time)
    except Exception as e:
        print(f"寫入 CSV 歷史紀錄失敗: {e}")

    return f"""
    <html><body style="font-family:Arial; text-align:center; margin-top:50px; background:#f8f9fa;">
        <div style="display:inline-block; background:white; padding:30px; border-radius:8px; box-shadow:0 4px 6px rgba(0,0,0,0.1); text-align:left;">
            <h2 style="color:#2c3e50; border-bottom:2px solid #e67e22; padding-bottom:10px;">Source 3 - 機台 A{mc} [{type}] 派報已暫停</h2>
            <p>👤 <b>執行人員：</b> {user}</p>
            <p>📝 <b>暫停原因：</b> {reason}</p>
            <p>⏳ <b>持續時間：</b> {duration} 分鐘</p>
            <p style="color:#7f8c8d; text-align:center; margin-top:15px;">恢復時間：<b>{expire_time.strftime('%Y-%m-%d %H:%M:%S')}</b></p>
        </div>
    </body></html>
    """


@app.get("/check")
async def source3_check(mc: str, type: str):
    data = snooze_db.get((mc, type))
    if data and datetime.datetime.now() < data["expire_time"]:
        return {
            "snoozed": True,
            "until": data["expire_time"].strftime("%Y-%m-%d %H:%M:%S"),
            "by_user": data["user"],
            "reason": data["reason"],
        }
    return {"snoozed": False}


# [Flipper Vision] 觸發 AI 解測與 Auto-Teach/Reset 觸發介面
@app.post("/flipper/detect")
async def trigger_flipper_detect(
    mc_id: str, is_pass: bool, background_tasks: BackgroundTasks
):
    background_tasks.add_task(
        flipper_engine.run_defect_detection, mc_id, {"is_pass": is_pass}
    )
    return {
        "status": "success",
        "message": f"機台 {mc_id} Flipper Vision 檢測觸發成功",
    }


if __name__ == "__main__":
    uvicorn.run(app, host="10.16.220.246", port=8000)