import { describe, it, expect } from "vitest";

function extractText(content: any): string {
  if (typeof content === "string") return content;
  if (Array.isArray(content))
    return content.map((c: any) => c.text || "").join("");
  return String(content || "");
}

describe("extractText", () => {
  it("handles plain strings", () => {
    expect(extractText("hello")).toBe("hello");
  });

  it("handles array format", () => {
    expect(extractText([{ text: "hello", type: "text" }])).toBe("hello");
  });

  it("handles multiple array items", () => {
    expect(
      extractText([
        { text: "hello ", type: "text" },
        { text: "world", type: "text" },
      ]),
    ).toBe("hello world");
  });

  it("handles empty content", () => {
    expect(extractText("")).toBe("");
    expect(extractText([])).toBe("");
    expect(extractText(null)).toBe("");
    expect(extractText(undefined)).toBe("");
  });
});
