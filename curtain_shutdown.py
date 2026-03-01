import tkinter as tk
from PIL import Image, ImageTk
import json
import os
import sys
import threading
import time
import ctypes
import win32gui
import win32con
import win32api

# 修复自启动时的路径问题：将工作目录切换到脚本所在目录
if getattr(sys, 'frozen', False):
    # 如果是打包后的 exe
    os.chdir(os.path.dirname(sys.executable))
else:
    # 如果是 python 脚本
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

# 默认配置
DEFAULT_CONFIG = {
    "image_path": "curtain.png",
    "shutdown_command": "shutdown /s /t 1",
    "animation_speed": 10,
    "dry_run": True,
    "trigger_threshold": 0.9
}

class CurtainApp:
    def __init__(self, root):
        self.root = root
        self.load_config()
        
        # 获取屏幕尺寸
        self.screen_width = self.root.winfo_screenwidth()
        self.screen_height = self.root.winfo_screenheight()
        
        # 设置窗口属性：全屏、无边框、置顶
        self.root.overrideredirect(True)
        self.root.geometry(f"{self.screen_width}x{self.screen_height}+0+0")
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", "white") # 白色部分透明
        self.root.config(bg="white")
        
        # 加载帷幕图片
        self.load_image()
        
        # 初始位置：完全隐藏在屏幕上方（只露出一丁点作为拉手，或者不露）
        # 为了方便鼠标拉动，我们露出 10 像素
        self.handle_height = 20
        self.cur_y = -self.screen_height + self.handle_height
        
        # 创建画布
        self.canvas = tk.Canvas(self.root, width=self.screen_width, height=self.screen_height, 
                               bg="white", highlightthickness=0)
        self.canvas.pack()
        
        # 绘制帷幕图片
        self.curtain_id = self.canvas.create_image(0, self.cur_y, image=self.tk_image, anchor="nw")
        
        # 绑定鼠标事件
        self.canvas.tag_bind(self.curtain_id, "<Button-1>", self.on_press)
        self.canvas.tag_bind(self.curtain_id, "<B1-Motion>", self.on_drag)
        self.canvas.tag_bind(self.curtain_id, "<ButtonRelease-1>", self.on_release)
        
        self.dragging = False
        self.animating = False
        self.shutting_down = False
        
        # 绑定退出键 (Esc) 方便调试
        self.root.bind("<Escape>", lambda e: self.root.destroy())
        
        # 注册关机钩子
        self.setup_shutdown_hook()

    def load_config(self):
        if os.path.exists("config.json"):
            with open("config.json", "r", encoding="utf-8") as f:
                self.config = json.load(f)
        else:
            self.config = DEFAULT_CONFIG

    def load_image(self):
        img_path = self.config.get("image_path", "curtain.png")
        if not os.path.exists(img_path):
            # 如果配置的图片不存在，尝试使用默认生成的
            img_path = "curtain.png"
            
        try:
            pil_img = Image.open(img_path)
            # 缩放图片以适应屏幕宽度
            pil_img = pil_img.resize((self.screen_width, self.screen_height), Image.Resampling.LANCZOS)
            self.tk_image = ImageTk.PhotoImage(pil_img)
        except Exception as e:
            print(f"Error loading image: {e}")
            # 创建一个简单的红色图片
            pil_img = Image.new("RGB", (self.screen_width, self.screen_height), (128, 0, 0))
            self.tk_image = ImageTk.PhotoImage(pil_img)

    def on_press(self, event):
        self.dragging = True
        self.last_y = event.y_root

    def on_drag(self, event):
        if not self.dragging or self.animating:
            return
            
        delta_y = event.y_root - self.last_y
        self.last_y = event.y_root
        
        # 更新位置，但不允许拉过头（底部）
        new_y = self.cur_y + delta_y
        if new_y > 0:
            new_y = 0
        if new_y < -self.screen_height + self.handle_height:
            new_y = -self.screen_height + self.handle_height
            
        self.cur_y = new_y
        self.canvas.coords(self.curtain_id, 0, self.cur_y)
        
        # 检查是否触发关机
        threshold = self.config.get("trigger_threshold", 0.9)
        if self.cur_y > -self.screen_height * (1 - threshold):
             # 如果拉到一定程度，自动吸附到底部并触发关机
             self.trigger_shutdown_animation()

    def on_release(self, event):
        self.dragging = False
        # 如果没有触发关机，且没在动画中，则弹回顶部（或者留在原位，这里选择弹回）
        if not self.shutting_down and self.cur_y < 0:
            self.animate_back()

    def animate_back(self):
        if self.cur_y > -self.screen_height + self.handle_height:
            self.cur_y -= 10
            if self.cur_y < -self.screen_height + self.handle_height:
                self.cur_y = -self.screen_height + self.handle_height
            self.canvas.coords(self.curtain_id, 0, self.cur_y)
            self.root.after(10, self.animate_back)

    def trigger_shutdown_animation(self):
        if self.shutting_down:
            return
        self.shutting_down = True
        self.animating = True
        self.animate_to_bottom()

    def animate_to_bottom(self):
        speed = self.config.get("animation_speed", 10)
        if self.cur_y < 0:
            self.cur_y += speed
            if self.cur_y > 0:
                self.cur_y = 0
            self.canvas.coords(self.curtain_id, 0, self.cur_y)
            self.root.after(10, self.animate_to_bottom)
        else:
            self.animating = False
            self.perform_shutdown()

    def perform_shutdown(self):
        print("Triggering shutdown...")
        if self.config.get("dry_run", True):
            print("[DRY RUN] System would shut down now.")
            # 3秒后重置，方便演示
            time.sleep(2)
            self.reset_ui()
        else:
            os.system(self.config.get("shutdown_command", "shutdown /s /t 1"))

    def reset_ui(self):
        self.shutting_down = False
        self.cur_y = -self.screen_height + self.handle_height
        self.canvas.coords(self.curtain_id, 0, self.cur_y)

    def setup_shutdown_hook(self):
        # 尝试拦截 tkinter 窗口的关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.trigger_shutdown_animation)
        
        # 对于系统关机，我们尝试在主线程中轮询一个变量，
        # 而在另一个线程中监听系统消息。
        # 这种方式最稳妥，不会导致 GIL 崩溃。
        self.shutdown_triggered = False
        def listen_loop():
            def wnd_proc(hwnd, msg, wparam, lparam):
                if msg == win32con.WM_QUERYENDSESSION:
                    print("WM_QUERYENDSESSION detected!")
                    self.shutdown_triggered = True
                    return True
                return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)

            wc = win32gui.WNDCLASS()
            wc.lpfnWndProc = wnd_proc
            wc.lpszClassName = "CurtainHookWindow"
            class_atom = win32gui.RegisterClass(wc)
            hwnd = win32gui.CreateWindow(class_atom, "CurtainHook", 0, 0, 0, 0, 0, 0, 0, 0, None)
            win32gui.PumpMessages()

        threading.Thread(target=listen_loop, daemon=True).start()
        
        # 在主线程中定期检查
        def check_shutdown():
            if self.shutdown_triggered:
                self.trigger_shutdown_animation()
                self.shutdown_triggered = False # 防止重复触发
            self.root.after(500, check_shutdown)
            
        self.root.after(500, check_shutdown)

if __name__ == "__main__":
    root = tk.Tk()
    app = CurtainApp(root)
    root.mainloop()
