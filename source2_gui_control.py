import os
import cv2
import time
import shutil
import pyautogui
from PIL import Image

# Prevent PyAutoGUI fail-safe triggers if mouse hits screen corner unexpectedly
pyautogui.FAILSAFE = False

def save_image(mc_id):
    """
    Automate UI capture for equipment inspection
    """
    print(f"[{mc_id}] Capturing screen image...")
    screenshot = pyautogui.screenshot()
    save_dir = f"C:\C2_Vision_Images\{mc_id}"
    os.makedirs(save_dir, exist_ok=True)
    file_path = os.path.join(save_dir, f"capture_{int(time.time())}.png")
    screenshot.save(file_path)
    return file_path

def teach(x, y, offset_x=0, offset_y=0):
    """
    Execute teaching box drag on GUI with specific coordinates
    """
    target_x = x + offset_x
    target_y = y + offset_y
    print(f"Executing teach drag to ({target_x}, {target_y})")
    pyautogui.moveTo(target_x, target_y, duration=0.3)
    pyautogui.click()

def move_image(source_path, target_dir):
    """
    Move failed inspection images to NAS / backup location
    """
    if os.path.exists(source_path):
        os.makedirs(target_dir, exist_ok=True)
        shutil.move(source_path, target_dir)
        print(f"Moved {source_path} -> {target_dir}")

def png2jpg(png_path, jpg_path):
    """
    Convert PNG screenshot to JPG format
    """
    if os.path.exists(png_path):
        try:
            with Image.open(png_path) as img:
                rgb_img = img.convert('RGB')
                rgb_img.save(jpg_path, 'JPEG')
            print(f"Converted {png_path} to {jpg_path}")
        except Exception as e:
            print(f"Image conversion failed: {e}")

if __name__ == "__main__":
    print("Source 2 - GUI Automation & Vision Control Module Loaded.")
