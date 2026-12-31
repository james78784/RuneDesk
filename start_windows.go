package main

import (
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"syscall"
	"unsafe"
)

func ptr(s string) *uint16 { return syscall.StringToUTF16Ptr(s) }
func msg(s string) {
	syscall.NewLazyDLL("user32.dll").NewProc("MessageBoxW").Call(0, uintptr(unsafe.Pointer(ptr(s))), uintptr(unsafe.Pointer(ptr("RuneDesk Beta v1.0"))), 64)
}
func main() {
	runtime.LockOSThread()
	h, _, err := syscall.NewLazyDLL("kernel32.dll").NewProc("CreateMutexW").Call(0, 1, uintptr(unsafe.Pointer(ptr("Local\\RuneDeskWorkbench"))))
	if h == 0 || err == syscall.ERROR_ALREADY_EXISTS {
		msg("工作台正在執行，請先關閉舊視窗。")
		return
	}
	defer syscall.CloseHandle(syscall.Handle(h))
	if e := launch(); e != nil {
		msg(e.Error())
	}
}
func run(ready chan<- string) error {
	base, e := os.UserCacheDir()
	if e != nil {
		return e
	}
	dir := filepath.Join(base, "RuneDesk", "Workbench")
	exe, e := os.Executable()
	if e != nil {
		return e
	}
	v, _ := os.ReadFile(filepath.Join(dir, "installed.version"))
	title := "正在安裝工作台"
	if _, err := os.Stat(filepath.Join(dir, "flow.py")); err == nil {
		title = "正在更新工作台"
	}
	if string(v) == "Beta v1.0" {
		title = "正在啟動工作台"
	}
	stage(title, "核對程式檔案與個人設定", 1)
	if e = install(dir, filepath.Dir(exe)); e != nil {
		return e
	}
	logpath := filepath.Join(dir, "Setup.log")
	log, e := os.Create(logpath)
	if e != nil {
		return e
	}
	defer log.Close()
	os.Unsetenv("PYTHONHOME")
	os.Unsetenv("PYTHONPATH")
	os.Unsetenv("VIRTUAL_ENV")
	cmd := func(name string, args ...string) error {
		c := exec.Command(filepath.Join(dir, name), args...)
		c.Dir = dir
		c.Stdout = log
		c.Stderr = log
		c.SysProcAttr = &syscall.SysProcAttr{HideWindow: true, CreationFlags: 0x08000000}
		return c.Run()
	}
	py := "env312\\Scripts\\python.exe"
	check := func() error {
		return cmd(py, "-c", "import tkinter,cv2,numpy,pynput,pyautogui,pyperclip,psutil,win32gui,win32process;from PIL import ImageGrab;from rapidocr_onnxruntime import RapidOCR;import tkinter as t;r=t.Tk();r.withdraw();r.destroy()")
	}
	stage(title, "檢查執行環境與必要套件", 2)
	if check() != nil {
		stage(title, "準備 Python 3.12 環境，首次安裝需要網路", 3)
		if _, e = os.Stat(filepath.Join(dir, py)); os.IsNotExist(e) {
			e = cmd("uv.exe", "venv", "--python", "3.12", "env312")
			if e != nil {
				return fmt.Errorf("無法建立 Python 環境，請確認網路。詳見 %s", logpath)
			}
		}
		stage(title, "下載並安裝辨識套件，可能需要幾分鐘", 3)
		e = cmd("uv.exe", "pip", "install", "--python", py, "Pillow>=10,<13", "numpy", "pynput", "pyautogui", "pyperclip", "psutil", "pywin32", "opencv-python", "rapidocr-onnxruntime==1.4.4")
		stage(title, "驗證安裝結果", 4)
		if e != nil || check() != nil {
			return fmt.Errorf("安裝或驗證失敗，請查看 %s", logpath)
		}
	}
	stage(title, "載入工作台與個人設定", 4)
	signal := filepath.Join(dir, fmt.Sprintf(".ready-%d", os.Getpid()))
	os.Remove(signal)
	os.Setenv("POE_WORKBENCH_READY", signal)
	ready <- signal
	stage("正在開啟工作台", "等候主視窗就緒", 5)
	if e = cmd("env312\\Scripts\\pythonw.exe", "flow.py"); e != nil {
		return fmt.Errorf("啟動失敗 %v，請查看 %s", e, logpath)
	}
	return nil
}
