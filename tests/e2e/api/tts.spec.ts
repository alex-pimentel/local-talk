import { test, expect } from "@playwright/test";

test.describe("TTS endpoint", () => {
  test("POST /api/tts returns audio for valid text", async ({ request }) => {
    const res = await request.post("/api/tts", {
      params: { text: "Hello world", voice: "af_nova" },
    });
    expect(res.ok()).toBe(true);
    const contentType = res.headers()["content-type"] || "";
    expect(contentType).toContain("audio");
  });

  test("POST /api/tts returns 500 for empty text", async ({ request }) => {
    const res = await request.post("/api/tts", { params: { text: "" } });
    expect(res.status()).toBe(500);
  });
});
