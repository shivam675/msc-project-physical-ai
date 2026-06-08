const API_BASE = "";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || response.statusText);
  }
  return data;
}

export const api = {
  world: () => request("/api/world"),
  plan: (command) => request("/api/command/plan", { method: "POST", body: JSON.stringify({ command }) }),
  execute: (taskId) => request("/api/command/execute", { method: "POST", body: JSON.stringify({ task_id: taskId }) }),
  reset: () => request("/api/sim/reset", { method: "POST" }),
  randomize: () => request("/api/sim/randomize", { method: "POST" }),
};

