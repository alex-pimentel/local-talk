import { test, expect } from "@playwright/test";

test.describe("Conversations CRUD", () => {
  let convId: string;

  test("POST /api/conversations creates a new conversation", async ({ request }) => {
    const res = await request.post("/api/conversations");
    expect(res.ok()).toBe(true);
    const body = await res.json();
    expect(body).toHaveProperty("id");
    expect(body.title).toBe("New conversation");
    convId = body.id;
  });

  test("GET /api/conversations returns list", async ({ request }) => {
    const res = await request.get("/api/conversations");
    expect(res.ok()).toBe(true);
    const body = await res.json();
    expect(body.conversations).toBeInstanceOf(Array);
    expect(body.conversations.length).toBeGreaterThanOrEqual(1);
  });

  test("GET /api/conversations/:id returns conversation with messages", async ({ request }) => {
    const res = await request.get(`/api/conversations/${convId}`);
    expect(res.ok()).toBe(true);
    const body = await res.json();
    expect(body.id).toBe(convId);
    expect(body).toHaveProperty("messages");
  });

  test("PUT /api/conversations/:id updates title", async ({ request }) => {
    const res = await request.put(`/api/conversations/${convId}`, {
      data: { title: "Renamed" },
    });
    expect(res.ok()).toBe(true);
  });

  test("POST /api/conversations/:cid/messages saves a message", async ({ request }) => {
    const res = await request.post(`/api/conversations/${convId}/messages`, {
      data: { role: "user", content: "Hello" },
    });
    expect(res.ok()).toBe(true);
    const body = await res.json();
    expect(body).toHaveProperty("message_id");
  });

  test("DELETE /api/conversations/:id deletes conversation", async ({ request }) => {
    const res = await request.delete(`/api/conversations/${convId}`);
    expect(res.ok()).toBe(true);

    const getRes = await request.get(`/api/conversations/${convId}`);
    expect(getRes.status()).toBe(404);
  });
});
