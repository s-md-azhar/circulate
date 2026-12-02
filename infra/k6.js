import http from "k6/http";
import { check, sleep } from "k6";

const BASE_URL = __ENV.API_URL || "http://localhost:8080";
const MODE = __ENV.MODE || "normal"; // "normal" or "ml_down"

export const options = {
  vus: MODE === "ml_down" ? 15 : 25,
  duration: MODE === "ml_down" ? "15s" : "20s",
  thresholds: {
    http_req_failed: ["rate<0.01"],
    http_req_duration: [MODE === "ml_down" ? "p(95)<600" : "p(95)<500"],
  },
};

const JSON_HEADERS = { "Content-Type": "application/json" };

export default function () {
  const browseRes = http.get(`${BASE_URL}/listings?limit=24`);
  check(browseRes, {
    "browse status 200": (r) => r.status === 200,
    "browse has items": (r) => {
      const body = r.json();
      return Array.isArray(body.items) && body.items.length > 0;
    },
  });

  const searchRes = http.get(`${BASE_URL}/listings?q=Nike&category=men&limit=12`);
  check(searchRes, {
    "search status 200": (r) => r.status === 200,
  });

  const suggestPayload = JSON.stringify({
    name: "Sony WH-1000XM5 Wireless Headphones",
    item_description: "Midnight black ANC headphones with carrying case",
    category_name: "Electronics",
    brand_name: "Sony",
    item_condition_id: 2,
    shipping: 1,
  });
  const suggestRes = http.post(`${BASE_URL}/suggest`, suggestPayload, { headers: JSON_HEADERS });
  check(suggestRes, {
    "suggest status 200": (r) => r.status === 200,
    "suggest matches mode": (r) => {
      const body = r.json();
      return MODE === "ml_down"
        ? body.ml_status === "degraded" && body.suggested_price === null
        : body.ml_status === "ok" && body.suggested_price > 0;
    },
  });

  if (MODE === "ml_down") {
    const createPayload = JSON.stringify({
      title: "K6 Resilience Check Listing",
      description: "Created while ML service is stopped to verify graceful fallback",
      price_cents: 4500,
      condition: 2,
      brand: "Sony",
      category_slug: "electronics",
      shipping_paid_by_seller: true,
    });
    const createRes = http.post(`${BASE_URL}/listings`, createPayload, { headers: JSON_HEADERS });
    check(createRes, {
      "create listing succeeds with ml down (201)": (r) => r.status === 201,
      "create returns degraded ml_status": (r) => r.json().ml_status === "degraded",
    });
  }

  const healthRes = http.get(`${BASE_URL}/healthz`);
  check(healthRes, {
    "healthz status 200": (r) => r.status === 200,
  });

  sleep(0.05);
}
