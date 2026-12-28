#!/bin/bash
# Kiểm thử nhanh trên Linux, không tốn phút GitHub. Thoát mã 0 là đạt. Bấm thử trên máy ảo Android chạy trên GitHub khi mở pull request.
set -uo pipefail; cd "$(dirname "$0")/.."
HONG=0; N=$(mktemp -d)
bai() { local t=$1; shift; if "$@" >"$N/$t" 2>&1; then echo "ĐẠT   $t"; else echo "HỎNG  $t"; tail -20 "$N/$t"; HONG=1; fi; }
can() { for c in "$@"; do command -v "$c" >/dev/null || { echo "Máy này thiếu $c"; exit 1; }; done; }
can node python3 google-chrome
bai cu-phap bash -c 'for f in web/*.js ios-app/*.js; do node --check "$f" || exit 1; done'
bai xac-thuc-trung-khop cmp web/xacthuc.js docs/xacthuc.js
bai tu-xoa-bao-loi node tools/thu_log.js
bai web python3 tools/thu_web.py
exit $HONG
