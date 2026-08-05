import { test, expect } from "@playwright/test";
import { execSync } from "child_process";

test.describe("Docker container health", () => {
  test("all core containers are running", () => {
    const output = execSync("docker compose ps --format json", {
      encoding: "utf-8",
    });

    const lines = output.trim().split("\n").filter(Boolean);
    const services = lines.map((l) => JSON.parse(l));

    const core = ["backend", "frontend", "minio", "ollama", "livekit-server"];
    for (const name of core) {
      const svc = services.find((s: any) => s.Name?.includes?.(name) || s.Service === name);
      expect(svc, `${name} should be running`).toBeDefined();
      expect(svc.State || svc.Status).toBe("running");
    }
  });

  test("backend health endpoint is reachable", async ({ request }) => {
    const res = await request.get("/health");
    expect(res.ok()).toBe(true);
  });
});
