import os
import time
import difflib
import requests
import subprocess

def get_subprocess_kwargs():
    """
    Return kwargs for subprocess execution without popping up CMD window on Windows.
    """
    kwargs = {}
    if os.name == 'nt':
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = subprocess.SW_HIDE
        kwargs['startupinfo'] = startupinfo
        kwargs['creationflags'] = subprocess.CREATE_NO_WINDOW
    return kwargs

def send_reset_limit_event(type_val, result, mc, wafer, wafer_act):
    """
    Send Web API event to EventHub regarding reset limits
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
        print(f"API Send Event Response: {response.status_code}")
    except Exception as e:
        print(f"API Send Error: {e}")

def compare_marking(mark1, mark2):
    """
    Compare wafer marking text similarity
    """
    matcher = difflib.SequenceMatcher(None, mark1, mark2)
    ratio = matcher.ratio()
    print(f"Marking Similarity: {ratio:.2%}")
    return ratio >= 0.95

def trigger_log_monitor(log_path):
    """
    Monitor DPE Equipment Log for alarms and trigger automatic reset/action
    """
    if not os.path.exists(log_path):
        print(f"Log file {log_path} not found.")
        return

    reset_codes = ["102003", "102006"]
    
    with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()
        for line in lines[-10:]:  # Check recent entries
            for code in reset_codes:
                if code in line:
                    print(f"Alarm Code {code} detected in log!")
                    # Execute reset command using subprocess quietly without CMD popup
                    cmd = ["echo", f"Resetting Alarm {code}"]
                    subprocess.run(cmd, capture_output=True, text=True, **get_subprocess_kwargs())

if __name__ == "__main__":
    print("Source 3 - DPE Log Monitor & Auto-Reset Controller Loaded.")
