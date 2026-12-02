// gateway: the arcade's single entry point for /api. It routes each path to its service and
// aggregates their health. Standard library only.
package main

import (
	"context"
	"encoding/json"
	"flag"
	"log"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"runtime"
	"strings"
	"sync"
	"time"
)

func env(name, fallback string) string {
	if v := os.Getenv(name); v != "" {
		return v
	}
	return fallback
}

// Services behind the gateway, and the path prefixes each one serves (after /api is stripped).
var services = []struct {
	name, url string
	prefixes  []string
}{
	{"players", env("PLAYERS_URL", "http://players:8000"), []string{"/players"}},
	{"scores", env("SCORES_URL", "http://scores:8080"), []string{"/scores", "/leaderboard"}},
	{"reviews", env("REVIEWS_URL", "http://reviews:8080"), []string{"/reviews"}},
	{"events", env("EVENTS_URL", "http://events:3000"), []string{"/events"}},
	{"validator", env("VALIDATOR_URL", "http://validator:8080"), []string{"/validate"}},
}

// health asks every service for its /health, in parallel, and reports each one's status and the
// runtime it reports (so a test run shows which image release every service ran on).
func health(w http.ResponseWriter, r *http.Request) {
	ctx, cancel := context.WithTimeout(r.Context(), 3*time.Second)
	defer cancel()
	type result struct {
		Status  string `json:"status"`
		Runtime string `json:"runtime,omitempty"`
	}
	results := map[string]result{"gateway": {"ok", runtime.Version()}}
	var mu sync.Mutex
	var wg sync.WaitGroup
	for _, s := range services {
		wg.Add(1)
		go func() {
			defer wg.Done()
			res := result{Status: "ok"}
			req, _ := http.NewRequestWithContext(ctx, http.MethodGet, s.url+"/health", nil)
			resp, err := http.DefaultClient.Do(req)
			switch {
			case err != nil:
				res.Status = err.Error()
			case resp.StatusCode != http.StatusOK:
				res.Status = resp.Status
			default:
				json.NewDecoder(resp.Body).Decode(&res)
			}
			if resp != nil {
				resp.Body.Close()
			}
			mu.Lock()
			results[s.name] = res
			mu.Unlock()
		}()
	}
	wg.Wait()
	code, overall := http.StatusOK, "ok"
	for _, v := range results {
		if v.Status != "ok" {
			code, overall = http.StatusServiceUnavailable, "degraded"
		}
	}
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(code)
	json.NewEncoder(w).Encode(map[string]any{"status": overall, "services": results})
}

func main() {
	healthcheck := flag.Bool("healthcheck", false, "check the local gateway and exit (for the container healthcheck)")
	flag.Parse()
	addr := env("LISTEN", ":8080")
	if *healthcheck {
		resp, err := http.Get("http://127.0.0.1" + addr + "/healthz")
		if err != nil || resp.StatusCode != http.StatusOK {
			os.Exit(1)
		}
		return
	}

	mux := http.NewServeMux()
	mux.HandleFunc("GET /healthz", func(w http.ResponseWriter, _ *http.Request) { w.Write([]byte("ok\n")) })
	mux.HandleFunc("GET /api/health", health)
	for _, s := range services {
		target, err := url.Parse(s.url)
		if err != nil {
			log.Fatalf("%s: %v", s.name, err)
		}
		proxy := httputil.NewSingleHostReverseProxy(target)
		proxy.FlushInterval = -1 // stream server-sent events as they come
		handler := http.StripPrefix("/api", proxy)
		for _, prefix := range s.prefixes {
			mux.Handle("/api"+prefix, handler)
			mux.Handle("/api"+prefix+"/", handler)
		}
	}
	logged := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if !strings.HasSuffix(r.URL.Path, "health") && r.URL.Path != "/healthz" {
			log.Printf("%s %s", r.Method, r.URL.Path)
		}
		mux.ServeHTTP(w, r)
	})
	log.Printf("gateway listening on %s", addr)
	log.Fatal(http.ListenAndServe(addr, logged))
}
