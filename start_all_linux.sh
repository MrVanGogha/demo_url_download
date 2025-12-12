#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"
PY="python3"
command -v python3 >/dev/null 2>&1 || PY="python"
mkdir -p logs pids
nohup "$PY" bilibili_upload_tester.py > logs/bilibili_upload.out 2>&1 &
echo $! > pids/bilibili_upload.pid
nohup "$PY" douyin_link_tester.py > logs/douyin_link.out 2>&1 &
echo $! > pids/douyin_link.pid
nohup "$PY" xhs_download_tester.py > logs/xhs_download.out 2>&1 &
echo $! > pids/xhs_download.pid
echo started