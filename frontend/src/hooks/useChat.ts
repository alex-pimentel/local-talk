import { useState, useRef, useCallback } from "react";

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [streaming, setStreaming] = useState(false);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const send = useCallback(
    async (text: string, model: string, voice: string) => {
      abortRef.current?.abort();
      const ctrl = new AbortController();
      abortRef.current = ctrl;

      setStreaming(true);
      setAudioUrl(null);

      const history = messages.map((m) => ({
        role: m.role,
        content: [{ text: m.content, type: "text" }],
      }));

      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: text, history, model, voice }),
          signal: ctrl.signal,
        });

        const reader = res.body?.getReader();
        if (!reader) return;

        const decoder = new TextDecoder();
        let buffer = "";

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });

          const lines = buffer.split("\n");
          buffer = lines.pop() || "";

          for (const line of lines) {
            if (line.startsWith("event: chunk")) {
              // next line has data
            } else if (line.startsWith("data: ")) {
              try {
                const data = JSON.parse(line.slice(6));
                const h = data.history as any[];
                if (h && h.length >= 2) {
                  const last = h[h.length - 1];
                  const text = extractText(last.content);
                  const prev = h.slice(0, -2).map((m: any) => ({
                    role: m.role,
                    content: extractText(m.content),
                  }));
                  setMessages([
                    ...prev,
                    { role: "user", content: extractText(h[h.length - 2]?.content) },
                    { role: "assistant", content: text },
                  ]);
                }
                if (data.audio?.path) {
                  setAudioUrl(
                    `/api/tts?text=${encodeURIComponent(extractText(h?.[h.length - 1]?.content || ""))}&voice=${voice}`,
                  );
                }
              } catch {
                /* skip malformed lines */
              }
            }
          }
        }
      } catch (err: any) {
        if (err.name !== "AbortError") console.error(err);
      } finally {
        setStreaming(false);
      }
    },
    [messages],
  );

  const clear = useCallback(() => {
    setMessages([]);
    setAudioUrl(null);
  }, []);

  return { messages, streaming, audioUrl, send, clear };
}

function extractText(content: any): string {
  if (typeof content === "string") return content;
  if (Array.isArray(content)) return content.map((c: any) => c.text || "").join("");
  return String(content || "");
}
