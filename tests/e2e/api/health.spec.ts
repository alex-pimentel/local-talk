import { test, expect } from "@playwright/test";

test.describe("Health & readiness", () => {
  test("GET /health returns ok", async ({ request }) => {
    const res = await request.get("/health");
    expect(res.ok()).toBe(true);
    const body = await res.json();
    expect(body.status).toBe("ok");
    expect(body).toHaveProperty("ollama");
    expect(body).toHaveProperty("minio");
  });

  test("GET /metrics returns prometheus data", async ({ request }) => {
    const res = await request.get("/metrics");
    expect(res.ok()).toBe(true);
    const text = await res.text();
    expect(text).toContain("http_requests_total");
    expect(text).toContain("llm_tokens_total");
    expect(text).toContain("tts_synthesis_seconds");
  });

  test("POST /api/livekit/token returns valid token", async ({ request }) => {
    const res = await request.post("/api/livekit/token");
    expect(res.ok()).toBe(true);
    const body = await res.json();
    expect(body).toHaveProperty("serverUrl");
    expect(body).toHaveProperty("roomName");
    expect(body).toHaveProperty("participantToken");
    expect(body.participantToken).toContain(".");
  });

  test("GET /api/models returns model list", async ({ request }) => {
    const res = await request.get("/api/models");
    expect(res.ok()).toBe(true);
    const body = await res.json();
    expect(body.models).toBeInstanceOf(Array);
  });

  test("GET /api/voices returns voice list", async ({ request }) => {
    const res = await request.get("/api/voices");
    expect(res.ok()).toBe(true);
    const body = await res.json();
    expect(body.voices).toContain("af_nova");
  });

  test("GET /api/languages returns language list", async ({ request }) => {
    const res = await request.get("/api/languages");
    expect(res.ok()).toBe(true);
    const body = await res.json();
    expect(body.languages).toContain("english");
  });
});
