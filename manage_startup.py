import os
import sys
import winreg
import ctypes

def set_startup(enabled=True):
    # 获取当前脚本所在目录和主程序路径
    app_path = os.path.abspath("curtain_shutdown.py")
    # 使用 pythonw.exe 以隐藏控制台窗口
    pythonw_path = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    
    if not os.path.exists(pythonw_path):
        pythonw_path = sys.executable # 退而求其次使用当前解释器
        
    cmd = f'"{pythonw_path}" "{app_path}"'
    key_name = "CurtainShutdown"
    
    # 注册表路径
    run_key = r"Software\Microsoft\Windows\CurrentVersion\Run"
    
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, run_key, 0, winreg.KEY_SET_VALUE)
        if enabled:
            winreg.SetValueEx(key, key_name, 0, winreg.REG_SZ, cmd)
            print(f"已成功添加开机自启动：{cmd}")
        else:
            try:
                winreg.DeleteValue(key, key_name)
                print("已成功移除开机自启动。")
            except FileNotFoundError:
                print("未找到启动项，无需移除。")
        winreg.CloseKey(key)
    except Exception as e:
        print(f"操作失败: {e}")

if __name__ == "__main__":
    print("1. 开启自启动")
    print("2. 关闭自启动")
    choice = input("请选择 (1/2): ")
    if choice == "1":
        set_startup(True)
    elif choice == "2":
        set_startup(False)
