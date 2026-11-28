#!/usr/bin/env bash
# Chạy k6 một mức tải. Dùng: ./tests/run_load.sh <vu> [duration]   (vu: 100 | 500 | 1000)
set -euo pipefail
cd "$(dirname "$0")/.."
VU="${1:?usage: run_load.sh <vu> [duration]}"
DURATION="${2:-60s}"
MODE="${MODE:-atomic}"
TAG=$([ "$MODE" = queue ] && echo kq || echo k6)
TS=$(date +%Y%m%dT%H%M%S)
PREFIX="results/${TAG}-${VU}vu-${TS}"
set -a; . ./.env; set +a   # ADMIN_TOKEN, REDIS_PASSWORD
TOKEN="$ADMIN_TOKEN"
RCLI="docker compose exec -T -e REDISCLI_AUTH=$REDIS_PASSWORD redis redis-cli"

# Tiền điều kiện: nginx phải chia tải tới cả api1 và api2 (nginx giữ IP cũ nếu api bị tạo lại -> docker compose restart nginx)
SEEN=$(for _ in $(seq 1 30); do curl -fsS localhost:8080/health; echo; done | grep -o '"instance":"api[12]"' | sort -u | wc -l | tr -d ' ')
if [ "$SEEN" != "2" ]; then echo "ABORT: nginx chỉ chia tải tới $SEEN instance. Chạy: docker compose restart nginx" >&2; exit 1; fi

$RCLI DEL reg:queue >/dev/null
curl -fsS -X POST -H "X-Admin-Token: $TOKEN" "localhost:8080/admin/reset?course_id=1&capacity=100" >/dev/null

STATS="results/docker-stats-${VU}vu-${TS}.csv"
echo "timestamp_iso,container,cpu_percent,mem_usage" > "$STATS"
( while true; do
    docker stats --no-stream --format '{{.Name}},{{.CPUPerc}},{{.MemUsage}}' | sed "s/^/$(date -u +%FT%TZ),/" >> "$STATS"
    sleep 2
  done ) &
STATS_PID=$!
trap 'kill $STATS_PID 2>/dev/null || true' EXIT

docker run --rm --network dkhp_edge \
  -v "$PWD/results:/results" -v "$PWD/tests/k6:/scripts:ro" \
  -e VU="$VU" -e MODE="$MODE" -e DURATION="$DURATION" -e OUT_PREFIX="/${PREFIX}-summary" \
  grafana/k6:0.54.0 run --quiet --out "csv=/${PREFIX}.csv" /scripts/load.js | tee "${PREFIX}.log"

kill $STATS_PID 2>/dev/null || true
if [ "$MODE" = queue ]; then
  T0=$(date +%s); while [ "$($RCLI LLEN reg:queue | tr -d '\r')" != "0" ]; do sleep 0.5; done
  sleep 1; echo "$(date -u +%FT%TZ) queue drained ${TAG}-${VU}vu-${TS}: $(( $(date +%s) - T0 )) s after load end" | tee "${PREFIX}-drain.txt"
fi
.venv/bin/python tests/consistency_check.py --label "${TAG}-${VU}vu-${TS}"
