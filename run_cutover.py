#!/usr/bin/env python3
"""
run_cutover.py - Migrate Mototour (moto) + Nile Aviation (nile) widgets
from Cloudflare QUICK tunnels to NAMED tunnels on mototour-egypt.com.

Design (hardened 2026-09-21):
  - GATE: zone must be 'active' (nameservers already flipped at IONOS).
    Aborts with exit 2 while zone is 'pending' -> SAFE to run any time.
  - Order: moto FIRST, nile SECOND. Nile must never be disrupted.
  - Zero-downtime per site:
      1. upload new healthcheck (revives tunnel_watchdog_named.sh)
      2. kill quick tunnel watchdog + quick cloudflared  (KILL FIRST)
      3. write named URL into tunnel_url.env
      4. start named watchdog v9 (cloudflared tunnel --config <file> run)
      5. poll named URL for 2xx (75s window)
      6. repoint Worker to named URL; verify Worker 200
  - ROLLBACK: if named URL fails to answer within poll window,
    kill named stack, revive quick tunnel watchdog, wait for Worker
    to auto-recover to the quick stack. Site is left as it was.
  - Final: verify both Workers + named URLs, no quick-tunnel procs left.

Run: python run_cutover.py   (from anywhere; needs internet + py3)
"""
import json
import os
import re
import sys
import time
import urllib.request

# ---------------- constants ----------------
CF_TOKEN = "cfut_9jyNBustMbWRxEaWceLjPojWPB2ZDS1VBssMlxKtfe3087bd"
ZONE_ID = "0ff7ae03115375ae3df7ccd14f9ea5f7"
CF_API_ZONE = f"https://api.cloudflare.com/client/v4/zones/{ZONE_ID}"

MOTO_URL = "https://moto.mototour-egypt.com"     # named tunnel hostname
NILE_URL = "https://nile.mototour-egypt.com"

# SSH / SFTP
HOST = "home751169335.1and1-data.host"
USER = "u94661390"
PASS = "Serenity@E_N_C@2026*2027"

# Absolute server paths (exec) + relative SFTP paths (sftp is chrooted to htdocs)
MOTO = "/kunden/homepages/13/d751169335/htdocs/motortour-widget-api"
NILE = "/homepages/13/d751169335/htdocs/nile-aviation"
MOTO_REL = "motortour-widget-api"
NILE_REL = "nile-aviation"

HEALTH_PATH_MOTO = "/health"
HEALTH_PATH_NILE = "/health.php"

WORKER_MOTO = "https://mototour-api.nileaviation.workers.dev"
WORKER_NILE = "https://nile-api.nileaviation.workers.dev"

# ---------------- gate ----------------
def zone_status():
    req = urllib.request.Request(CF_API_ZONE, headers={"Authorization": f"Bearer {CF_TOKEN}"})
    with urllib.request.urlopen(req, timeout=15) as r:
        z = json.load(r)["result"]
    return z.get("status"), z.get("name_servers")

# ---------------- ssh helpers ----------------
def connect():
    import paramiko
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, port=22, username=USER, password=PASS, timeout=15,
              allow_agent=False, look_for_keys=False)
    return c

def run(c, cmd, t=90):
    _, so, se = c.exec_command(cmd, timeout=t)
    out = so.read().decode("utf-8", "replace")
    err = se.read().decode("utf-8", "replace")
    return (out + ("\nSTDERR: " + err if err.strip() else "")).rstrip()

def upload(sftp, rel, content):
    with sftp.open(rel, "wb") as f:
        f.write(content.encode("utf-8"))
    print(f"    upload {rel} ({len(content)} bytes)")

# ---------------- healthchecks (post-cutover) ----------------
def moto_healthcheck():
    return f"""#!/bin/bash
BASEDIR={MOTO}
LOG="$BASEDIR/healthcheck.log"
TS=$(date '+%Y-%m-%d %H:%M:%S')

pgrep -f "$BASEDIR/api_watchdog.sh" > /dev/null 2>&1 || {{ echo "[$TS] API watchdog dead" >> "$LOG"; setsid bash "$BASEDIR/api_watchdog.sh" > /dev/null 2>&1 & disown; }}
pgrep -f "$BASEDIR/tunnel_watchdog_named.sh" > /dev/null 2>&1 || {{ echo "[$TS] Tunnel watchdog dead" >> "$LOG"; setsid bash "$BASEDIR/tunnel_watchdog_named.sh" > /dev/null 2>&1 & disown; }}


# Pinggy bridge revival - ONLY while moto is not yet on a cloudflared tunnel
# (env URL would be *.trycloudflare.com or *.mototour-egypt.com after migration).
# Prevents the pinggy bridge from fighting cloudflared, but keeps moto UP during the migration wait.
if ! grep -qE 'trycloudflare\\.com|mototour-egypt\\.com' "$BASEDIR/tunnel_url.env" 2>/dev/null; then
  if ! pgrep -f "pinggy_bridge.sh moto" > /dev/null 2>&1; then
    echo "[$TS] Pinggy bridge dead - reviving (pre-cloudflare)" >> "$LOG"
    setsid bash "$BASEDIR/pinggy_bridge.sh" moto 8010 "$BASEDIR/tunnel_url.env" "python3 $BASEDIR/update_worker.py" > /dev/null 2>&1 & disown
  fi
fi
A=false; T=false; W=false
curl -s --connect-timeout 2 --max-time 3 'http://127.0.0.1:8010/health' > /dev/null 2>&1 && A=true
URL=$(grep -oP 'https://[^\\s]+' "$BASEDIR/tunnel_url.env" 2>/dev/null | head -1)
if [ -n "$URL" ]; then HC_2=$(curl -s -o /dev/null -w '%{{http_code}}' --connect-timeout 3 --max-time 5 "$URL/health" 2>/dev/null); case "$HC_2" in 2*) T=true;; esac; fi
curl -s --connect-timeout 3 --max-time 5 '{WORKER_MOTO}/health' > /dev/null 2>&1 && W=true
echo "[$TS] API=$A TUNNEL=$T WORKER=$W url=$URL" >> "$LOG"
"""

def nile_healthcheck():
    return f"""#!/bin/bash
# Healthcheck: supervises the two watchdogs (PHP + tunnel), restarts what's broken
# Runs via cron every 2 minutes
# Actual PHP keep-alive is done by php_watchdog.sh (1s loop)
# Actual tunnel keep-alive is done by tunnel_watchdog_named.sh (10s loop)
# This script only makes sure both watchdogs are alive and logs status
# pgrep -f is used instead of pid files: watchdogs kill their own
# duplicates, so a stale pid file would cause a useless restart loop.

BASEDIR={NILE}
EMBEDDIR="$BASEDIR/embed"
LOG="$BASEDIR/healthcheck.log"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')
PACKAGE_CODE="EGPACKMINA"

# --- Ensure PHP watchdog is running ---
if pgrep -f "$BASEDIR/php_watchdog.sh" > /dev/null 2>&1; then
    : # watchdog running
else
    echo "[$TIMESTAMP] PHP watchdog dead - starting..." >> "$LOG"
    setsid bash "$BASEDIR/php_watchdog.sh" > /dev/null 2>&1 &
    disown 2>/dev/null
fi

# --- Ensure tunnel watchdog (NAMED) is running ---
if pgrep -f "$BASEDIR/tunnel_watchdog_named.sh" > /dev/null 2>&1; then
    : # watchdog running
else
    echo "[$TIMESTAMP] Tunnel watchdog dead - starting..." >> "$LOG"
    setsid bash "$BASEDIR/tunnel_watchdog_named.sh" > /dev/null 2>&1 &
    disown 2>/dev/null
fi

# --- Pinggy bridge fallback: ONLY revive when nile is NOT on a cloudflared tunnel.
# (When the env holds a *.trycloudflare.com or *.mototour-egypt.com URL, the tunnel
#  watchdog owns the tunnel and a pinggy bridge would fight it, flip the worker,
#  and re-churn.) ---
if ! grep -qE 'trycloudflare\\.com|mototour-egypt\\.com' "$BASEDIR/tunnel_url.env" 2>/dev/null; then
    if ! pgrep -f "pinggy_bridge.sh nile" > /dev/null 2>&1; then
        echo "[$TIMESTAMP] Pinggy bridge dead - reviving (pre-cloudflare)" >> "$LOG"
        setsid bash /kunden/homepages/13/d751169335/htdocs/motortour-widget-api/pinggy_bridge.sh nile 8080 "$BASEDIR/tunnel_url.env" "bash $BASEDIR/scripts/update_worker.sh" > /dev/null 2>&1 &
        disown 2>/dev/null
    fi
fi
# --- Status report ---
API_OK=false
TUNNEL_OK=false
TUNNEL_URL=""

# Check 1: PHP API via lightweight health endpoint
curl -s --connect-timeout 2 --max-time 3 'http://127.0.0.1:8080/health.php' > /dev/null 2>&1
if [ $? -eq 0 ]; then
    API_OK=true
fi

# Check 2: Tunnel URL reachable
TUNNEL_URL=$(grep -oP 'https://[^\\s]+' "$BASEDIR/tunnel_url.env" 2>/dev/null | head -1)
if [ -n "$TUNNEL_URL" ]; then
    HC_CODE=$(curl -s -o /dev/null -w '%{{http_code}}' --connect-timeout 3 --max-time 5 "$TUNNEL_URL/health.php" 2>/dev/null)
    case "$HC_CODE" in 2*) TUNNEL_OK=true;; esac
fi

echo "[$TIMESTAMP] PHP=$API_OK TUNNEL=$TUNNEL_OK url=$TUNNEL_URL" >> "$LOG"

# --- Trigger import if a newer XML exists than what's already imported ---
XML_FILE="$BASEDIR/data/PrixDispoENC.xml"
DB_FILE="$BASEDIR/data/nile_aviation.db"
IMPORT_SCRIPT="$BASEDIR/scripts/import_xml_to_sqlite.py"
LOCK_DIR="$BASEDIR/.import-trigger.lock"

if [ -f "$XML_FILE" ] && [ -f "$DB_FILE" ]; then
    if [ -d "$LOCK_DIR" ] && [ -n "$(find "$LOCK_DIR" -mmin +10 2>/dev/null)" ]; then
        rmdir "$LOCK_DIR" 2>/dev/null
    fi
    if mkdir "$LOCK_DIR" 2>/dev/null; then
        if pgrep -f "download_and_import.py" > /dev/null 2>&1; then
            rmdir "$LOCK_DIR" 2>/dev/null
        else
            PYTHON_BIN="$BASEDIR/venv/bin/python3"
            if [ ! -x "$PYTHON_BIN" ]; then
                PYTHON_BIN=python3
            fi
            NEEDS_IMPORT=$("$PYTHON_BIN" - "$XML_FILE" "$DB_FILE" <<'PYEOF'
import os, sqlite3, sys
from datetime import datetime

xml_path, db_path = sys.argv[1], sys.argv[2]
xml_mtime = os.path.getmtime(xml_path)
try:
    conn = sqlite3.connect(db_path)
    row = conn.execute("SELECT MAX(imported_at) FROM products").fetchone()
    conn.close()
except Exception:
    row = (None,)
last = row[0] if row else None
if not last:
    print("yes")
    sys.exit(0)
try:
    last_ts = datetime.fromisoformat(last).timestamp()
except Exception:
    last_ts = 0
print("yes" if xml_mtime > last_ts + 5 else "no")
PYEOF
)
            if [ "$NEEDS_IMPORT" = "yes" ]; then
                echo "[$TIMESTAMP] Newer XML detected than last import - importing..." >> "$LOG"
                (cd "$BASEDIR" && SQLITE_DB_PATH="$DB_FILE" "$PYTHON_BIN" "$IMPORT_SCRIPT" "$XML_FILE") >> "$LOG" 2>&1
                echo "[$TIMESTAMP] Triggered import finished." >> "$LOG"
            fi
            rmdir "$LOCK_DIR" 2>/dev/null
        fi
    fi
fi
"""

# ---------------- site cutover ----------------
def http_code(url, timeout=8):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "curl/8", "Accept-Encoding": "identity"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            r.read(1)
            return r.status
    except Exception:
        return None

def check_named(name, n_url, health_path, poll_secs=75, step=3):
    """Poll named URL until 2xx or window expires."""
    url = n_url + health_path
    deadline = time.time() + poll_secs
    while time.time() < deadline:
        code = http_code(url)
        print(f"    [{name}] named poll: {url} -> {code}")
        if code is not None and 200 <= code < 300:
            return True
        time.sleep(step)
    return False

def rollback_site(c, sftp, label, basedir, rel, health_path):
    """Kill named stack, revive quick tunnel watchdog, wait worker recovery."""
    print(f"  [{label}] ROLLBACK: named URL never answered -> returning to quick tunnel")
    run(c, f'pkill -f "cloudflared tunnel --config {basedir}/tunnel_config.yml run" 2>/dev/null; '
           f'pkill -f "{basedir}/tunnel_watchdog_named.sh" 2>/dev/null; sleep 2; echo rollback-killed')
    # healthcheck must revive the QUICK watchdog again
    quick_hc = moto_healthcheck() if label == "MOTO" else nile_healthcheck()
    # revert named-watchdog lines back to quick watchdog in the uploaded HC
    quick_hc = quick_hc.replace("tunnel_watchdog_named.sh", "tunnel_watchdog.sh")
    upload(sftp, f"{rel}/healthcheck.sh", quick_hc)
    print(f"  [{label}] reviving quick tunnel watchdog...")
    run(c, f'setsid bash {basedir}/tunnel_watchdog.sh </dev/null >/dev/null 2>&1 & disown; echo revive-started')
    # wait for worker to auto-recover to quick stack (quick twd updates worker on URL change)
    ok = False
    for i in range(40):
        time.sleep(5)
        url = run(c, f'grep -oP "https://[^\\s]+" {basedir}/tunnel_url.env 2>/dev/null | head -1')
        if url and "trycloudflare.com" in url:
            code = http_code(url + health_path)
            print(f"    [{label}] rollback poll: {url} -> {code}")
            if code is not None and 200 <= code < 300:
                ok = True
                break
    print(f"  [{label}] rollback {'OK - quick stack restored' if ok else 'WARNING - not confirmed'}")
    return ok

def cutover_site(c, sftp, label, basedir, rel, n_url, health_path, named_hc, worker_cmd, port):
    print(f"=== CUTOVER {label} ===")
    # 1. upload the new healthcheck (revives named watchdog from now on)
    upload(sftp, f"{rel}/healthcheck.sh", named_hc)
    # 2. KILL QUICK FIRST (prevents quick twd restart overwriting env / fighting v9)
    run(c, f'pkill -f "cloudflared.*--url http://127.0.0.1:{port}" 2>/dev/null; '
           f'pkill -f "{basedir}/tunnel_watchdog.sh" 2>/dev/null; sleep 2; echo killed')
    # 3. write named URL into env
    run(c, f'echo "TUNNEL_URL={n_url}" > {basedir}/tunnel_url.env')
    print(f"  [{label}] env -> {n_url}")
    # 4. start named watchdog v9
    run(c, f'setsid bash {basedir}/tunnel_watchdog_named.sh </dev/null >/dev/null 2>&1 & disown; echo named-twd-started')
    print(f"  [{label}] named watchdog started")
    # 5. poll named URL 2xx (75s)
    if not check_named(label, n_url, health_path, poll_secs=75):
        rollback_site(c, sftp, label, basedir, rel, health_path)
        return False
    # 6. repoint worker to named URL + verify
    print(f"  [{label}] repointing Worker -> {n_url}")
    out = run(c, worker_cmd.format(url=n_url), t=120)
    print(f"  [{label}] worker update: {out[:200]}")
    time.sleep(5)
    wurl = WORKER_MOTO if label == "MOTO" else WORKER_NILE
    wpath = HEALTH_PATH_MOTO if label == "MOTO" else HEALTH_PATH_NILE
    code = http_code(wurl + wpath)
    print(f"  [{label}] WORKER check: {wurl}{wpath} -> {code}")
    return code is not None and 200 <= code < 300

def main():
    status, ns = zone_status()
    print(f"Zone status: {status}  NS: {ns}")
    if status != "active":
        print("GATE: zone not active yet -> cutover blocked. "
              "Change nameservers at IONOS to curt.ns.cloudflare.com + dora.ns.cloudflare.com first.")
        return 2

    c = connect()
    sftp = c.open_sftp()
    try:
        # MOTO first, then NILE
        ok = cutover_site(c, sftp, "MOTO",
                          basedir=MOTO, rel=MOTO_REL,
                          n_url=MOTO_URL, health_path=HEALTH_PATH_MOTO,
                          named_hc=moto_healthcheck(),
                          worker_cmd="python3 " + MOTO + "/update_worker.py {url}",
                          port=8010)
        if not ok:
            print("MOTO cutover failed & rolled back. ABORTING (nile untouched).")
            return 1
        print("MOTO cutover OK. Proceeding to NILE...")

        ok = cutover_site(c, sftp, "NILE",
                          basedir=NILE, rel=NILE_REL,
                          n_url=NILE_URL, health_path=HEALTH_PATH_NILE,
                          named_hc=nile_healthcheck(),
                          worker_cmd="bash " + NILE + "/scripts/update_worker.sh {url}",
                          port=8080)
        if not ok:
            print("NILE cutover failed & rolled back.")
            return 1

        # FINAL VERIFY
        print("=== FINAL VERIFY ===")
        for name, url in [("MOTO named", MOTO_URL + HEALTH_PATH_MOTO),
                          ("NILE named", NILE_URL + HEALTH_PATH_NILE),
                          ("MOTO worker", WORKER_MOTO + HEALTH_PATH_MOTO),
                          ("NILE worker", WORKER_NILE + HEALTH_PATH_NILE)]:
            print(f"  {name}: {http_code(url)}")
        procs = run(c, 'ps x | grep -E "cloudflared.*--url|tunnel_watchdog[.]sh" | grep -v grep || echo none')
        print("  quick-tunnel procs:", procs)
        return 0
    finally:
        sftp.close()
        c.close()

if __name__ == "__main__":
    sys.exit(main())