import csv
import datetime
import os
from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse
import uvicorn

app = FastAPI(title="Alert Snooze Server - Custom Time")

HISTORY_CSV = "snooze_history.csv"
snooze_db = {}


def save_to_history_csv(
        mc: str, alert_type: str, user: str, reason: str, duration_mins: int, expire_time: datetime.datetime
):
    """將暫停紀錄與設定時長寫入 CSV 檔案"""
    file_exists = os.path.exists(HISTORY_CSV)

    # 調整：如果檔案不存在，用 w 模式建立並帶入 utf-8-sig；若存在，則用 a 模式追加
    mode = "a" if file_exists else "w"

    with open(HISTORY_CSV, mode=mode, newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)

        if not file_exists:
            writer.writerow(
                ["點擊時間", "機台號碼", "派報類型", "執行同仁", "暫停原因", "暫停時長(分鐘)", "派報恢復時間"])

        writer.writerow(
            [
                datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                f"A{mc}",
                alert_type,
                user,
                reason,
                f"{duration_mins} 分鐘",
                expire_time.strftime("%Y-%m-%d %H:%M:%S"),
            ]
        )
# HTML / JavaScript 範本：依序詢問工號、原因、暫停時間
HTML_PROMPT_TEMPLATE = """
<html>
<head>
    <meta charset="utf-8">
    <title>派報暫停設定</title>
    <script>
        window.onload = function() {
            // 1. 詢問工號或姓名
            var employee_id = prompt("【步驟 1/3】請輸入您的工號/姓名：", "");
            if (employee_id == null || employee_id.trim() === "") {
                document.body.innerHTML = "<h2 style='color:#e74c3c; text-align:center; font-family:Arial; margin-top:50px;'>❌ 操作已取消，未暫停派報。</h2>";
                return;
            }

            // 2. 詢問暫停原因
            var snooze_reason = prompt("【步驟 2/3】請輸入暫停原因：", "");
            if (snooze_reason == null || snooze_reason.trim() === "") {
                document.body.innerHTML = "<h2 style='color:#e74c3c; text-align:center; font-family:Arial; margin-top:50px;'>❌ 未填寫原因，操作已取消。</h2>";
                return;
            }

            // 3. 詢問暫停時間 (分鐘)
            var duration_str = prompt("【步驟 3/3】請輸入欲暫停的時間 (單位：分鐘，請輸入純數字，預設 30)：", "30");
            if (duration_str == null) {
                document.body.innerHTML = "<h2 style='color:#e74c3c; text-align:center; font-family:Arial; margin-top:50px;'>❌ 操作已取消。</h2>";
                return;
            }

            // 防呆驗證：確保輸入的是正整數
            var duration_mins = parseInt(duration_str.trim(), 10);
            if (isNaN(duration_mins) || duration_mins <= 0 || duration_mins > 1440) {
                alert("錯誤：請輸入有效的分鐘數 (1 ~ 1440 分鐘)！");
                window.location.reload(); // 重新整理網頁讓同仁重填
                return;
            }

            // 4. 組合參數並導向後端
            var currentUrl = window.location.href;
            var nextUrl = currentUrl + 
                          "&user=" + encodeURIComponent(employee_id.trim()) + 
                          "&reason=" + encodeURIComponent(snooze_reason.trim()) +
                          "&duration=" + duration_mins;
            window.location.href = nextUrl;
        }
    </script>
</head>
<body style="background-color: #f8f9fa;">
    <h3 style="text-align:center; font-family:Arial; margin-top:50px; color:#7f8c8d;">安全驗證中，請稍候...</h3>
</body>
</html>
"""


@app.get("/snooze", response_class=HTMLResponse)
async def snooze_alert(
        mc: str = Query(..., description="機台號碼"),
        type: str = Query(..., description="派報類型: CSV/SECS/REJECT"),
        user: str = Query(None, description="操作人員工號或姓名"),
        reason: str = Query(None, description="暫停原因"),
        duration: int = Query(None, description="暫停時間(分鐘)"),
):
    """使用者點擊信中連結時觸發"""
    # 只要有任何一個參數沒填，就丟出 3 步驟的 JavaScript 彈出視窗
    if not user or not reason or not duration:
        return HTML_PROMPT_TEMPLATE

    # 根據人員填寫的分鐘數動態計算過期時間
    expire_time = datetime.datetime.now() + datetime.timedelta(minutes=duration)
    snooze_db[(mc, type)] = {"expire_time": expire_time, "user": user, "reason": reason}

    # 儲存到歷史紀錄 CSV 檔案中
    try:
        save_to_history_csv(mc, type, user, reason, duration, expire_time)
    except Exception as e:
        print(f"寫入 CSV 歷史紀錄失敗: {e}")

    # 回傳成功 HTML 畫面
    return f"""
    <html>
        <head><meta charset="utf-8"><title>派報已暫停</title></head>
        <body style="font-family: Arial, sans-serif; text-align: center; margin-top: 50px; background-color: #f8f9fa;">
            <div style="display: inline-block; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); text-align: left; min-width: 350px;">
                <h2 style="color: #2c3e50; text-align: center; margin-bottom: 20px; border-bottom: 2px solid #e67e22; padding-bottom: 10px;">
                    機台 A{mc} [{type}] 派報已暫停
                </h2>
                <p style="font-size: 16px; color: #2c3e50; margin: 8px 0;">
                    👤 <b>執行人員：</b> <span style="color: #2980b9;">{user}</span>
                </p>
                <p style="font-size: 16px; color: #2c3e50; margin: 8px 0;">
                    📝 <b>暫停原因：</b> <span style="color: #27ae60;">{reason}</span>
                </p>
                <p style="font-size: 16px; color: #2c3e50; margin: 8px 0;">
                    ⏳ <b>持續時間：</b> <span style="color: #e67e22; font-weight: bold;">{duration} 分鐘</span>
                </p>
                <p style="font-size: 14px; color: #7f8c8d; margin-top: 20px; border-top: 1px dashed #ccc; padding-top: 10px; text-align: center;">
                    系統將於 <b>{expire_time.strftime('%Y-%m-%d %H:%M:%S')}</b> 自動恢復監控
                </p>
            </div>
        </body>
    </html>
    """


@app.get("/check")
async def check_status(mc: str, type: str):
    """供 Log 監控程式（發送端）呼叫"""
    data = snooze_db.get((mc, type))
    if data and datetime.datetime.now() < data["expire_time"]:
        return {
            "snoozed": True,
            "until": data["expire_time"].strftime("%Y-%m-%d %H:%M:%S"),
            "by_user": data["user"],
            "reason": data["reason"],
        }
    return {"snoozed": False}


if __name__ == "__main__":
    uvicorn.run(app,host='10.16.220.246', port=3698)