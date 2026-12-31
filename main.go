package main

import (
	"archive/zip"
	"bytes"
	_ "embed"
	"encoding/json"
	"fmt"
	"hash/crc32"
	"io"
	"os"
	"path/filepath"
)

//go:embed app.zip
var payload []byte

func install(dir, old string) error {
	if e := os.MkdirAll(dir, 0700); e != nil {
		return e
	}
	for _, n := range []string{"catalog.json", "controls.json", "flow.json", "forge_settings.json", "sizes.json"} {
		dst := filepath.Join(dir, n)
		if _, e := os.Stat(dst); !os.IsNotExist(e) {
			continue
		}
		b, e := os.ReadFile(filepath.Join(old, n))
		if os.IsNotExist(e) {
			continue
		}
		if e != nil {
			return e
		}
		if !json.Valid(bytes.TrimPrefix(b, []byte{239, 187, 191})) {
			return fmt.Errorf("舊設定格式錯誤 %s", n)
		}
		if e = os.WriteFile(dst, b, 0600); e != nil {
			return e
		}
	}
	z, e := zip.NewReader(bytes.NewReader(payload), int64(len(payload)))
	if e != nil {
		return e
	}
	for _, f := range z.File {
		dst := filepath.Join(dir, f.Name)
		if b, e := os.ReadFile(dst); e == nil && len(b) == int(f.UncompressedSize64) && crc32.ChecksumIEEE(b) == f.CRC32 {
			continue
		}
		r, e := f.Open()
		if e != nil {
			return e
		}
		t, e := os.CreateTemp(dir, ".install-*")
		if e != nil {
			r.Close()
			return e
		}
		_, e = io.Copy(t, r)
		r.Close()
		ce := t.Close()
		if e == nil {
			e = ce
		}
		if e == nil {
			e = os.Rename(t.Name(), dst)
		}
		if e != nil {
			os.Remove(t.Name())
			return e
		}
	}
	return nil
}
