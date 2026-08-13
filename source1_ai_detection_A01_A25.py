import os
import time
import json
import cv2
import threading
from datetime import datetime
from ultralytics import YOLO
from flask import Flask, render_template_string, jsonify

# 全域 GPU 鎖，確保 YOLO 推理時不發生競爭
gpu_lock = threading.Lock()

# 25 台機台清單：修正為 A01 ~ A25
machines_list = [f"A{i:02d}" for i in range(1, 26)]
NAS_BASE_PATH = "//10.11.35.96/BD80-3000$/c2"

# 存放全域機台狀態的記憶體結構
machine_status = {}
for mc in machines_list:
    machine_status[mc] = {
        "source2_alive": False,
        "source2_last_heartbeat": "無紀錄",
        "source3_alive": False,
        "source3_last_heartbeat": "無紀錄",
        "processed_count": 0,
        "pass_count": 0,
        "fail_count": 0,
        "reset_count": 0,
        "last_action_time": "N/A",
        "last_status": "Idle"
    }

# Flask Web Server
app = Flask(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta http-equiv="refresh" content="5">
    <title>C2 Vision & Reset NAS即時監控看板 (A01 - A25)</title>
    <style>
        body { font-family: Arial, sans-serif; background-color: #1e1e2f; color: #fff; margin: 20px; }
        h1 { text-align: center; color: #00d2d3; margin-bottom: 5px; }
        .subtitle { text-align: center; color: #888; margin-bottom: 25px; font-size: 14px; }
        .summary-box { display: flex; justify-content: space-around; margin-bottom: 20px; background: #2d2d44; padding: 15px; border-radius: 8px; }
        .summary-card { text-align: center; }
        .summary-card h2 { margin: 5px 0; color: #ff9ff3; }
        table { width: 100%; border-collapse: collapse; background-color: #2d2d44; border-radius: 8px; overflow: hidden; }
        th, td { padding: 10px 12px; text-align: center; border-bottom: 1px solid #3d3d5c; font-size: 14px; }
        th { background-color: #0abde3; color: #ffffff; }
        .status-online { background-color: #10ac84; color: white; padding: 4px 8px; border-radius: 4px; font-weight: bold; font-size: 12px; }
        .status-offline { background-color: #ee5253; color: white; padding: 4px 8px; border-radius: 4px; font-weight: bold; font-size: 12px; }
        tr:hover { background-color: #3d3d5c; }
    </style>
</head>
<body>
    <h1>C2 設備 (A01 - A25) 程式存活與執行狀態看板</h1>
    <div class="subtitle">（資料來源：NAS 共用資料夾心跳檔巡檢）</div>
    
    <div class="summary-box">
        <div class="summary-card">
            <h3>總機台數</h3>
            <h2>{{ summary.total_machines }}</h2>
        </div>
        <div class="summary-card">
            <h3>Source 2 (GUI) 存活</h3>
            <h2>{{ summary.s2_alive_count }} / 25</h2>
        </div>
        <div class="summary-card">
            <h3>Source 3 (Log) 存活</h3>
            <h2>{{ summary.s3_alive_count }} / 25</h2>
        </div>
        <div class="summary-card">
            <h3>總處理瑕疵筆數</h3>
            <h2>{{ summary.total_processed }}</h2>
        </div>
    </div>

    <table>
        <thead>
            <tr>
                <th>機台編號</th>
                <th>Source 2 狀態</th>
                <th>Source 2 最後更新</th>
                <th>Source 3 狀態</th>
                <th>Source 3 最後更新</th>
                <th>總處理解測筆數</th>
                <th>Pass 筆數</th>
                <th>Fail 筆數</th>
                <th>Reset 筆數</th>
                <th>最新執行狀態</th>
                <th>最後動作時間</th>
            </tr>
        </thead>
        <tbody>
            {% for mc, data in machines.items() %}
            <tr>
                <td><strong>{{ mc }}</strong></td>
                <td>
                    <span class="{{ 'status-online' if data.source2_alive else 'status-offline' }}">
                        {{ 'ONLINE' if data.source2_alive else 'OFFLINE' }}
                    </span>
                </td>
                <td>{{ data.source2_last_heartbeat }}</td>
                <td>
                    <span class="{{ 'status-online' if data.source3_alive else 'status-offline' }}">
                        {{ 'ONLINE' if data.source3_alive else 'OFFLINE' }}
                    </span>
                </td>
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
</body>
</html>
"""

def scan_nas_status_files():
    """
    背景 Thread：定期掃描 NAS 上各機台的心跳與狀態檔
    """
    while True:
        now = time.time()
        for mc in machines_list:
            mc_dir = os.path.join(NAS_BASE_PATH, "status", mc)
            
            # 1. 檢查 Source 2 心跳檔 (s2_status.json)
            s2_file = os.path.join(mc_dir, "s2_status.json")
            if os.path.exists(s2_file):
                try:
                    mtime = os.path.getmtime(s2_file)
                    machine_status[mc]["source2_alive"] = (now - mtime) < 30
                    machine_status[mc]["source2_last_heartbeat"] = datetime.fromtimestamp(mtime).strftime("%m-%d %H:%M:%S")
                    
                    with open(s2_file, "r", encoding="utf-8") as f:
                        s2_data = json.load(f)
                        machine_status[mc]["processed_count"] = s2_data.get("processed_count", machine_status[mc]["processed_count"])
                        machine_status[mc]["pass_count"] = s2_data.get("pass_count", machine_status[mc]["pass_count"])
                        machine_status[mc]["fail_count"] = s2_data.get("fail_count", machine_status[mc]["fail_count"])
                        machine_status[mc]["last_status"] = s2_data.get("last_status", machine_status[mc]["last_status"])
                        machine_status[mc]["last_action_time"] = s2_data.get("last_action_time", machine_status[mc]["last_action_time"])
                except Exception:
                    pass
            else:
                machine_status[mc]["source2_alive"] = False

            # 2. 檢查 Source 3 心跳檔 (s3_status.json)
            s3_file = os.path.join(mc_dir, "s3_status.json")
            if os.path.exists(s3_file):
                try:
                    mtime = os.path.getmtime(s3_file)
                    machine_status[mc]["source3_alive"] = (now - mtime) < 30
                    machine_status[mc]["source3_last_heartbeat"] = datetime.fromtimestamp(mtime).strftime("%m-%d %H:%M:%S")
                    
                    with open(s3_file, "r", encoding="utf-8") as f:
                        s3_data = json.load(f)
                        machine_status[mc]["reset_count"] = s3_data.get("reset_count", machine_status[mc]["reset_count"])
                except Exception:
                    pass
            else:
                machine_status[mc]["source3_alive"] = False

        time.sleep(3)

@app.route('/')
def dashboard():
    s2_alive = sum(1 for data in machine_status.values() if data["source2_alive"])
    s3_alive = sum(1 for data in machine_status.values() if data["source3_alive"])
    total_proc = sum(data["processed_count"] for data in machine_status.values())

    summary = {
        "total_machines": len(machines_list),
        "s2_alive_count": s2_alive,
        "s3_alive_count": s3_alive,
        "total_processed": total_proc
    }

    return render_template_string(HTML_TEMPLATE, machines=machine_status, summary=summary)

def run_web_server():
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)

if __name__ == "__main__":
    nas_thread = threading.Thread(target=scan_nas_status_files, daemon=True)
    nas_thread.start()

    web_thread = threading.Thread(target=run_web_server, daemon=True)
    web_thread.start()
    print("Source 1 NAS-based Web Dashboard started at http://0.0.0.0:5000")
