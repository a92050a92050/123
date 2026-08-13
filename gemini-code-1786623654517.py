import datetime
import json
import os
import random
import time

NAS_BASE_PATH = r"\\10.11.35.96\BD80-3000$\c2"


class FlipperVisionStandaloneEngine:

    def __init__(self, machine_id: str):
        self.mc_id = machine_id
        self.status_dir = os.path.join(
            NAS_BASE_PATH, "status", self.mc_id
        )
        os.makedirs(self.status_dir, exist_ok=True)

        self.s2_file = os.path.join(self.status_dir, "s2_status.json")
        self.s3_file = os.path.join(self.status_dir, "s3_status.json")

        self.processed_count = 0
        self.pass_count = 0
        self.fail_count = 0
        self.reset_count = 0

    def update_s2_heartbeat(self, status: str):
        """更新 Source 2 (GUI) 檢測心跳至 NAS"""
        data = {
            "processed_count": self.processed_count,
            "pass_count": self.pass_count,
            "fail_count": self.fail_count,
            "last_status": status,
            "last_action_time": datetime.datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
        }
        try:
            with open(self.s2_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️ 寫入 S2 心跳檔失敗: {e}")

    def update_s3_heartbeat(self):
        """更新 Source 3 (Log) Auto-Reset 復歸心跳至 NAS"""
        data = {
            "reset_count": self.reset_count,
            "last_reset_time": datetime.datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
        }
        try:
            with open(self.s3_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️ 寫入 S3 心跳檔失敗: {e}")

    def auto_teach_and_reset(self):
        """Auto-Teach 自動教導與 Auto-Reset 復歸流程"""
        print(f"🔧 [機台 {self.mc_id}] 啟動 Auto-Teach 自動教導與 Auto-Reset 復歸中...")
        time.sleep(1.5)  # 模擬復歸馬達與教導動作
        self.reset_count += 1
        self.update_s3_heartbeat()
        print(f"✅ [機台 {self.mc_id}] Auto-Reset 成功，總復歸次數: {self.reset_count}")

    def inspect_next_wafer(self):
        """執行晶圓瑕疵 AI 檢測主流程"""
        self.processed_count += 1
        # 模擬 90% Pass, 10% 瑕疵率
        is_pass = random.random() > 0.1

        if is_pass:
            self.pass_count += 1
            status = "Pass"
            print(f"✨ [機台 {self.mc_id}] 瑕疵檢測通過 (Pass)")
        else:
            self.fail_count += 1
            status = "Defect Detected"
            print(f"🚨 [機台 {self.mc_id}] 檢測到瑕疵！準備進入 Auto-Teach/Reset...")
            self.update_s2_heartbeat(status)
            self.auto_teach_and_reset()
            status = "Auto-Reset Completed"

        self.update_s2_heartbeat(status)


if __name__ == "__main__":
    import sys

    machine_name = sys.argv[1] if len(sys.argv) > 1 else "A01"
    engine = FlipperVisionStandaloneEngine(machine_name)

    print(f"🚀 Flipper Vision 機台本機檢測服務開啟: {machine_name}")
    try:
        while True:
            engine.inspect_next_wafer()
            time.sleep(5)  # 每 5 秒執行一次檢測循環
    except KeyboardInterrupt:
        print("\n服務已終止。")