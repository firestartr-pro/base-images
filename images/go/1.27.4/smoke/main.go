// Smoke test: a tiny app under production constraints, compiled on the build variant (static,
// CGO_ENABLED=0) and run on the run variant.
//
// scripts/test runs it with --read-only, --tmpfs /tmp, --cap-drop ALL,
// --security-opt no-new-privileges and uid 65532. It serves HTTP on an unprivileged port, calls
// itself, keeps state in a file under /tmp, and uses the image's CA bundle and tzdata.
package main

import (
	"crypto/x509"
	"encoding/json"
	"fmt"
	"net"
	"net/http"
	"os"
	"strings"
	"time"
)

func check(ok bool, format string, args ...any) {
	if !ok {
		fmt.Fprintf(os.Stderr, "smoke FAILED: "+format+"\n", args...)
		os.Exit(1)
	}
}

func main() {
	check(os.Getuid() == 65532 && os.Getgid() == 65532, "must run as nonroot, got %d:%d", os.Getuid(), os.Getgid())

	pool, err := x509.SystemCertPool()
	check(err == nil && len(pool.Subjects()) > 100, "CA bundle: %v", err)
	madrid, err := time.LoadLocation("Europe/Madrid")
	check(err == nil, "tzdata: %v", err)
	check(time.Date(2026, 1, 15, 12, 0, 0, 0, time.UTC).In(madrid).Hour() == 13, "Europe/Madrid offset")

	const log = "/tmp/hits.log"
	check(os.WriteFile(log, nil, 0o600) == nil, "write /tmp")
	ln, err := net.Listen("tcp", "127.0.0.1:8080")
	check(err == nil, "listen: %v", err)
	go http.Serve(ln, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		f, _ := os.OpenFile(log, os.O_APPEND|os.O_WRONLY, 0)
		fmt.Fprintln(f, r.URL.Path)
		f.Close()
		data, _ := os.ReadFile(log)
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(map[string]any{"ok": true, "hits": len(strings.Fields(string(data)))})
	}))

	var got struct {
		OK   bool `json:"ok"`
		Hits int  `json:"hits"`
	}
	for range 3 {
		resp, err := http.Get("http://127.0.0.1:8080/health")
		check(err == nil, "GET: %v", err)
		check(json.NewDecoder(resp.Body).Decode(&got) == nil, "decode")
		resp.Body.Close()
	}
	check(got.OK && got.Hits == 3, "state: %+v", got)

	err = os.WriteFile("/app/should-fail", []byte("x"), 0o600)
	check(err != nil, "writing /app must fail on a read-only root filesystem")

	fmt.Println("smoke ok: static binary, http, CA bundle, tzdata, files on read-only rootfs as uid 65532")
}
