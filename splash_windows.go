package main

import (
	"fmt"
	"os"
	"path/filepath"
	"syscall"
	"time"
	"unsafe"
)

var user = syscall.NewLazyDLL("user32.dll")
var gdi = syscall.NewLazyDLL("gdi32.dll")

func u(name string, args ...uintptr) uintptr { v, _, _ := user.NewProc(name).Call(args...); return v }
func g(name string, args ...uintptr) uintptr { v, _, _ := gdi.NewProc(name).Call(args...); return v }
func p[T any](v *T) uintptr                  { return uintptr(unsafe.Pointer(v)) }

type wc struct {
	style                        uint32
	proc                         uintptr
	cls, win                     int32
	inst, icon, cursor, bg, menu uintptr
	name                         *uint16
}
type rect struct{ x, y, r, b int32 }
type status struct {
	title, detail string
	step          int
}

var current = status{"正在啟動", "準備工作台", 1}
var updates = make(chan status, 32)
var began = time.Now()

func stage(title, detail string, n int) { updates <- status{title, detail, n} }
func draw(h uintptr) {
	var paint [96]byte
	dc := u("BeginPaint", h, p(&paint))
	defer u("EndPaint", h, p(&paint))
	fill := func(x, y, w, height int32, color uintptr) {
		r := rect{x, y, x + w, y + height}
		brush := g("CreateSolidBrush", color)
		u("FillRect", dc, p(&r), brush)
		g("DeleteObject", brush)
	}
	fill(0, 0, 540, 226, 0x322b29)
	fill(0, 0, 540, 4, 0xfa7265)
	g("SetBkMode", dc, 1)
	line := func(y, size, weight, color uintptr, text string) {
		font := g("CreateFontW", uintptr(-int(size)), 0, 0, 0, weight, 0, 0, 0, 1, 0, 0, 5, 0, p(ptr("Microsoft JhengHei UI")))
		old := g("SelectObject", dc, font)
		g("SetTextColor", dc, color)
		chars, _ := syscall.UTF16FromString(text)
		g("TextOutW", dc, 30, y, p(&chars[0]), uintptr(len(chars)-1))
		g("SelectObject", dc, old)
		g("DeleteObject", font)
	}
	line(24, 16, 700, 0xffb5a5, "RuneDesk    /    POE2     Beta v1.0")
	line(59, 26, 700, 0xfaf5f4, current.title)
	line(102, 17, 400, 0xe0d0cb, current.detail)
	fill(30, 150, 480, 6, 0x554b48)
	for i := 0; i < 5; i++ {
		col := uintptr(0x554b48)
		if i < current.step {
			col = 0xfa7265
		}
		fill(int32(30+i*97), 150, 92, 6, col)
		if i < 4 {
			fill(int32(122+i*97), 150, 5, 6, 0x322b29)
		}
	}
	line(176, 15, 400, 0xcbbcb8, fmt.Sprintf("階段 %d / 5      已等候 %d 秒", current.step, int(time.Since(began).Seconds())))
}
func proc(h, m, a, b uintptr) uintptr {
	switch m {
	case 15:
		draw(h)
		return 0
	case 16:
		return 0
	case 132:
		return 2
	}
	return u("DefWindowProcW", h, m, a, b)
}
func launch() error {
	inst, _, _ := syscall.NewLazyDLL("kernel32.dll").NewProc("GetModuleHandleW").Call(0)
	cls := wc{inst: inst, name: ptr("RuneDeskStartup"), proc: syscall.NewCallback(proc), cursor: u("LoadCursorW", 0, 32512)}
	if u("RegisterClassW", p(&cls)) == 0 {
		return fmt.Errorf("無法註冊啟動視窗")
	}
	h := u("CreateWindowExW", 0x40000, p(cls.name), p(ptr("RuneDesk")), 0x80000000, (u("GetSystemMetrics", 0)-540)/2, (u("GetSystemMetrics", 1)-226)/2, 540, 226, 0, 0, inst, 0)
	if h == 0 {
		return fmt.Errorf("無法建立啟動視窗")
	}
	u("ShowWindow", h, 5)
	u("UpdateWindow", h)
	done := make(chan error, 1)
	ready := make(chan string, 1)
	go func() { done <- run(ready) }()
	var file string
	var m [64]byte
	last := time.Now()
	for {
		for u("PeekMessageW", p(&m), 0, 0, 0, 1) != 0 {
			u("TranslateMessage", p(&m))
			u("DispatchMessageW", p(&m))
		}
		select {
		case err := <-done:
			u("DestroyWindow", h)
			if file != "" {
				os.Remove(file)
			}
			return err
		case s := <-updates:
			current = s
			last = time.Time{}
		case file = <-ready:
		case <-time.After(45 * time.Millisecond):
		}
		if file != "" {
			if _, e := os.Stat(file); e == nil {
				os.Remove(file)
				os.WriteFile(filepath.Join(filepath.Dir(file), "installed.version"), []byte("Beta v1.0"), 0600)
				u("DestroyWindow", h)
				return <-done
			}
		}
		if time.Since(last) >= time.Second {
			u("InvalidateRect", h, 0, 0)
			u("UpdateWindow", h)
			last = time.Now()
		}
	}
}
