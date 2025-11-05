import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

// Custom metrics
const errorRate = new Rate('errors');
const jobCreationLatency = new Trend('job_creation_latency');
const jobStatusLatency = new Trend('job_status_latency');

export const options = {
  stages: [
    { duration: '1m', target: 50 },  // Ramp up to 50 VUs
    { duration: '2m', target: 50 },  // Stay at 50 VUs
    { duration: '1m', target: 0 },   // Ramp down
  ],
  thresholds: {
    http_req_duration: ['p(95)<500'],  // 95% of requests must be below 500ms
    errors: ['rate<0.1'],              // Error rate must be below 10%
  },
};

const API_BASE_URL = __ENV.API_BASE_URL || 'http://localhost:8000';
const API_KEY = __ENV.API_KEY || 'devapikey';

export default function () {
  // Create job with 50% idempotency
  const useIdempotency = Math.random() < 0.5;
  const idempotencyKey = useIdempotency ? `idempotency-${__VU}-${__ITER}` : undefined;
  
  const headers = {
    'X-API-Key': API_KEY,
    'Content-Type': 'application/json',
  };
  
  if (idempotencyKey) {
    headers['Idempotency-Key'] = idempotencyKey;
  }

  // Create job
  const createPayload = {
    type: 'custom',
    payload: { message: `Load test job ${__VU}-${__ITER}` },
    priority: Math.floor(Math.random() * 10),
    max_retries: 3,
  };

  const createStart = Date.now();
  const createResponse = http.post(
    `${API_BASE_URL}/api/v1/jobs`,
    JSON.stringify(createPayload),
    { headers: headers }
  );
  
  const createDuration = Date.now() - createStart;
  jobCreationLatency.add(createDuration);

  const createSuccess = check(createResponse, {
    'job created': (r) => r.status === 201,
    'has job id': (r) => r.json('id') !== undefined,
  });

  if (!createSuccess) {
    errorRate.add(1);
  } else {
    errorRate.add(0);
  }

  // Poll job status (for a subset of jobs)
  if (Math.random() < 0.3) {  // 30% of jobs
    const jobId = createResponse.json('id');
    let attempts = 0;
    const maxAttempts = 10;

    while (attempts < maxAttempts) {
      const statusStart = Date.now();
      const statusResponse = http.get(
        `${API_BASE_URL}/api/v1/jobs/${jobId}`,
        { headers: { 'X-API-Key': API_KEY } }
      );
      
      const statusDuration = Date.now() - statusStart;
      jobStatusLatency.add(statusDuration);

      const status = statusResponse.json('status');
      
      if (status === 'SUCCEEDED' || status === 'FAILED' || status === 'CANCELED') {
        check(statusResponse, {
          'job completed': (r) => r.status === 200,
        });
        break;
      }

      sleep(1);
      attempts++;
    }
  }

  sleep(1);
}

export function handleSummary(data) {
  return {
    'stdout': textSummary(data, { indent: ' ', enableColors: true }),
    'summary.json': JSON.stringify(data),
  };
}

function textSummary(data, options) {
  const { indent = '', enableColors = false } = options || {};
  let summary = '';

  summary += `${indent}Summary:\n`;
  summary += `${indent}  Duration: ${data.state.testRunDurationMs}ms\n`;
  summary += `${indent}  VUs: ${data.metrics.vus.values.count}\n`;
  summary += `${indent}  Iterations: ${data.metrics.iterations.values.count}\n`;
  summary += `${indent}  HTTP Requests: ${data.metrics.http_reqs.values.count}\n`;
  summary += `${indent}  Errors: ${data.metrics.errors.values.rate}\n`;
  summary += `${indent}  Job Creation P95: ${data.metrics.job_creation_latency.values.p95}ms\n`;
  summary += `${indent}  Job Status P95: ${data.metrics.job_status_latency.values.p95}ms\n`;

  return summary;
}

