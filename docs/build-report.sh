#!/usr/bin/env bash
# Sinh docs/bao-cao.md (thân + phụ lục), docx và pdf; in số trang thân báo cáo. Cần pandoc và soffice (LibreOffice).
set -euo pipefail
cd "$(dirname "$0")"
OUT=build; mkdir -p "$OUT"
pages() { python3 - "$1" <<'PY'
import re, sys
print(len(re.findall(rb"/Type\s*/Page[^s]", open(sys.argv[1], "rb").read())))
PY
}
pandoc bao-cao-main.md --resource-path=. -o "$OUT/main.docx"
soffice --headless --convert-to pdf --outdir "$OUT" "$OUT/main.docx" >/dev/null 2>&1
echo "Số trang thân báo cáo (yêu cầu 12-18): $(pages "$OUT/main.pdf")"

{
  cat bao-cao-main.md
  printf '\n\\newpage\n\n# Phụ lục: cấu hình và mã chính (không tính vào giới hạn trang)\n\n'
  for f in ../docker-compose.yml ../nginx/nginx.conf ../db/schema.sql ../db/seed.sql ../app/registration_repo.py ../tests/run_load.sh; do
    ext="${f##*.}"; case "$ext" in yml) lang=yaml;; conf) lang=nginx;; sql) lang=sql;; py) lang=python;; sh) lang=bash;; esac
    printf '\n## %s\n\n```%s\n' "${f#../}" "$lang"; cat "$f"; printf '\n```\n'
  done
  printf '\n## Bảng tài nguyên, IP và quyền\n\n'; sed '1d' bang-ip-quyen.md
} > bao-cao.md
pandoc bao-cao.md --resource-path=. -o "$OUT/bao-cao.docx"
soffice --headless --convert-to pdf --outdir "$OUT" "$OUT/bao-cao.docx" >/dev/null 2>&1
cp "$OUT/bao-cao.pdf" bao-cao.pdf
echo "Tổng số trang gồm phụ lục: $(pages bao-cao.pdf)"
