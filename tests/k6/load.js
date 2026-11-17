import http from 'k6/http';
import { sleep } from 'k6';
import { Counter } from 'k6/metrics';

const VU = Number(__ENV.VU || 100);
const DURATION = __ENV.DURATION || '60s';
const BASE = __ENV.BASE_URL || 'http://nginx';
const MODE = __ENV.MODE || 'atomic';
const OUT = __ENV.OUT_PREFIX || '/results/k6-summary';

export const options = {
  scenarios: {
    registration_peak: { executor: 'constant-vus', vus: VU, duration: DURATION },
  },
  // Ngưỡng chỉ để ghi nhận, không dừng run: mục tiêu là thu số liệu
  thresholds: {
    http_req_failed: [{ threshold: 'rate<1', abortOnFail: false }],
    http_req_duration: [{ threshold: 'p(95)<500', abortOnFail: false }],
  },
  summaryTrendStats: ['avg', 'min', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
};

const created = new Counter('reg_created_201');
const duplicate = new Counter('reg_duplicate_200');
const full = new Counter('reg_full_409');
const limited = new Counter('reg_ratelimited_429');
const queued = new Counter('reg_queued_202');
const serverErr = new Counter('reg_5xx');

export default function () {
  const student = 1 + Math.floor(Math.random() * 3000);
  const r = http.post(`${BASE}/register?mode=${MODE}`, JSON.stringify({ student_id: student, course_id: 1 }),
    { headers: { 'Content-Type': 'application/json' } });
  if (r.status === 202) queued.add(1);
  else if (r.status === 201) created.add(1);
  else if (r.status === 200) duplicate.add(1);
  else if (r.status === 409) full.add(1);
  else if (r.status === 429) limited.add(1);
  else if (r.status >= 500) serverErr.add(1);
  http.get(`${BASE}/courses/1`);
  sleep(0.5);
}

export function handleSummary(data) {
  return { [`${OUT}.json`]: JSON.stringify(data, null, 2) };
}
