import http from 'k6/http';
import { check, sleep } from 'k6';

const BASE = __ENV.BASE_URL;

export const options = {
  stages: [
    { duration: '1m', target: 50 },
    { duration: '4m', target: 50 },
    { duration: '1m', target: 100 },
    { duration: '3m', target: 100 },
    { duration: '1m', target: 0 },
  ],
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<2000'],
  },
};

export default function () {
  for (const path of ['/', '/api/artworks', '/api/health']) {
    const res = http.get(BASE + path, { headers: { 'Accept-Encoding': 'gzip' } });
    check(res, { 'status 200': (r) => r.status === 200 });
    sleep(1);
  }
}
