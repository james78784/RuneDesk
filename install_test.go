package main

import (
	"os"
	"path/filepath"
	"testing"
)

func TestUpgrade(t *testing.T) {
	old := t.TempDir()
	d := t.TempDir()
	os.WriteFile(filepath.Join(old, "flow.json"), []byte("{}"), 0600)
	if e := install(d, old); e != nil {
		t.Fatal(e)
	}
	for _, n := range []string{"flow.json", "uv.exe", "flow.py", "Mirror.ico", "sizes_default.json"} {
		if _, e := os.Stat(filepath.Join(d, n)); e != nil {
			t.Fatal(e)
		}
	}
	f := filepath.Join(d, "flow.json")
	os.WriteFile(f, []byte("[1]"), 0600)
	os.WriteFile(filepath.Join(d, "flow.py"), []byte("bad"), 0600)
	if e := install(d, old); e != nil {
		t.Fatal(e)
	}
	if b, _ := os.ReadFile(f); string(b) != "[1]" {
		t.Fatal("lost settings")
	}
	if b, _ := os.ReadFile(filepath.Join(d, "flow.py")); len(b) < 1000 {
		t.Fatal("update failed")
	}
}
