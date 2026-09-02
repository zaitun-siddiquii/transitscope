const API_BASE =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

async function request(endpoint) {
  const response = await fetch(`${API_BASE}${endpoint}`);

  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`);
  }

  return response.json();
}

export function getSummary() {
  return request("/api/summary");
}

export function getWards() {
  return request("/api/wards");
}

export function getPriority() {
  return request("/api/priority");
}

export function getMap() {
  return request("/api/map");
}

export function getWard(wardId) {
  return request(`/api/wards/${wardId}`);
}