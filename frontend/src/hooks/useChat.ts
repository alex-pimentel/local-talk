import { useState, useRef, useCallback, useEffect } from "react";

export interface FileInfo {
  filename: string;
  content: string;
  content_type: string;
  mode: "context" | "read_aloud";
  audioUrl?: string | null;
  audioToken?: string | null;
  audioPending?: boolean;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  audioUrl?: string | null;
  audioToken?: string | null;
  audioPending?: boolean;
  autoPlay?: boolean;
  files?: FileInfo[];
}

interface Conversation {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [streaming, setStreaming] = useState(false);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const pollTimers = useRef<Map<string, number>>(new Map());
  const messagesRef = useRef<ChatMessage[]>([]);
  const convIdRef = useRef<string | null>(null);
  const autoPlayRef = useRef(true);

  useEffect(() => {
    messagesRef.current = messages;
    convIdRef.current = conversationId;
  });

  const fetchConversations = async () => {
    try {
      const res = await fetch("/api/conversations");
      const data = await res.json();
      setConversations(data.conversations || []);
    } catch {
      /* ignore */
    }
  };

  const newConversation = useCallback(async () => {
    try {
      setMessages([]);
      setConversationId(null);
      localStorage.removeItem("lt_conv");
      const res = await fetch("/api/conversations", { method: "POST" });
      const data = await res.json();
      setConversations((prev) => [data, ...prev]);
      setConversationId(data.id);
      convIdRef.current = data.id;
      localStorage.setItem("lt_conv", data.id);
    } catch {
      /* ignore */
    }
  }, []);

  const loadConversation = useCallback(async (cid: string) => {
    try {
      const res = await fetch(`/api/conversations/${cid}`);
      if (!res.ok) return;
      const data = await res.json();
      setConversationId(data.id);
      convIdRef.current = data.id;
      localStorage.setItem("lt_conv", data.id);
      const msgs: ChatMessage[] = (data.messages || []).map((m: any) => ({
        role: m.role,
        content: m.content || "",
        audioUrl: m.audio_url || null,
        audioToken: m.audio_token || null,
        audioPending: !!m.audio_pending,
        files: (m.files || []).map((f: any) => ({
          filename: f.filename,
          content: f.content,
          content_type: f.content_type,
          mode: f.mode,
          audioUrl: f.audio_url || null,
          audioToken: f.audio_token || null,
          audioPending: !!f.audio_pending,
        })),
      }));
      setMessages(msgs);
    } catch {
      /* ignore */
    }
  }, []);

  // Load conversations on mount, restore last active
  useEffect(() => {
    void (async () => {
      await fetchConversations();
      const saved = localStorage.getItem("lt_conv");
      if (saved) {
        await loadConversation(saved);
      }
    })();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const deleteConversation = useCallback(
    async (cid: string) => {
      try {
        await fetch(`/api/conversations/${cid}`, { method: "DELETE" });
        setConversations((prev) => prev.filter((c) => c.id !== cid));
        if (conversationId === cid) {
          setConversationId(null);
          convIdRef.current = null;
          localStorage.removeItem("lt_conv");
          setMessages([]);
        }
      } catch {
        /* ignore */
      }
    },
    [conversationId],
  );

  const renameConversation = useCallback(
    async (cid: string, title: string) => {
      try {
        await fetch(`/api/conversations/${cid}`, {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ title }),
        });
        setConversations((prev) =>
          prev.map((c) => (c.id === cid ? { ...c, title } : c)),
        );
      } catch {
        /* ignore */
      }
    },
    [],
  );

  const saveAudioToBackend = useCallback(
    async (audioToken: string, url: string, fileIndex?: number) => {
      const cid = convIdRef.current;
      if (!cid) return;
      try {
        // Find the message_id from the SSE audio response
        // We stored it in localStorage when we got the SSE event
        const mid = localStorage.getItem(`lt_audio_${audioToken}`);
        if (mid) {
          if (fileIndex !== undefined) {
            // It's a file audio - find the filename from messages
            const msgs = messagesRef.current;
            const target = msgs[fileIndex];
            if (target?.files) {
              const f = target.files.find((ff) => ff.audioToken === audioToken);
              if (f) {
                await fetch(
                  `/api/conversations/${cid}/messages/${mid}/files/${encodeURIComponent(f.filename)}/audio`,
                  {
                    method: "PUT",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ audio_url: url }),
                  },
                );
              }
            }
          } else {
            await fetch(`/api/conversations/${cid}/messages/${mid}/audio`, {
              method: "PUT",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ audio_url: url }),
            });
          }
        }
      } catch {
        /* ignore */
      }
    },
    [],
  );

  const pollAudio = useCallback(
    (token: string, fileIndex?: number, assistantMsgId?: number) => {
      if (pollTimers.current.has(token)) return;
      if (assistantMsgId) {
        localStorage.setItem(`lt_audio_${token}`, String(assistantMsgId));
      }
      const poll = async () => {
        try {
          const res = await fetch(`/api/audio/pending/${token}`);
          const data = await res.json();
          if (data.ready && data.audio_id) {
            const url = `/api/audio/${data.audio_id}`;
            setMessages((prev) => {
              const updated = [...prev];
              if (fileIndex !== undefined) {
                const target = updated[fileIndex];
                if (target?.files) {
                  const idx = target.files.findIndex(
                    (f) => f.audioToken === token,
                  );
                  if (idx !== -1) {
                    const newFiles = [...target.files];
                    newFiles[idx] = {
                      ...newFiles[idx],
                      audioPending: false,
                      audioUrl: url,
                      audioToken: null,
                    };
                    updated[fileIndex] = { ...target, files: newFiles };
                  }
                }
              } else {
                const lastMsg = updated[updated.length - 1];
                if (lastMsg && lastMsg.audioToken === token) {
                  updated[updated.length - 1] = {
                    ...lastMsg,
                    audioPending: false,
                    audioUrl: url,
                    audioToken: null,
                    autoPlay: autoPlayRef.current,
                  };
                }
              }
              return updated;
            });
            pollTimers.current.delete(token);
            saveAudioToBackend(token, url, fileIndex);
            return;
          }
          const id = window.setTimeout(poll, 1000);
          pollTimers.current.set(token, id);
        } catch {
          const id = window.setTimeout(poll, 2000);
          pollTimers.current.set(token, id);
        }
      };
      poll();
    },
    [saveAudioToBackend],
  );

  const send = useCallback(
    async (
      text: string,
      model: string,
      voice: string,
      language: string = "english",
      files?: FileInfo[],
    ) => {
      abortRef.current?.abort();
      const ctrl = new AbortController();
      abortRef.current = ctrl;

      setStreaming(true);

      const history = messages.map((m) => ({
        role: m.role,
        content: [{ text: m.content, type: "text" }],
      }));

      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            message: text,
            history,
            model,
            voice,
            language,
            files: files || [],
            conversation_id: convIdRef.current || "",
          }),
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
            if (line.startsWith("event: ")) {
              continue;
            } else if (line.startsWith("data: ")) {
              try {
                const data = JSON.parse(line.slice(6));
                const h = data.history as any[];
                const currentMessages = messagesRef.current;

                if (data.conversation_id) {
                  setConversationId(data.conversation_id);
                  convIdRef.current = data.conversation_id;
                  localStorage.setItem("lt_conv", data.conversation_id);
                  if (!localStorage.getItem("lt_conv_refreshed")) {
                    localStorage.setItem("lt_conv_refreshed", "1");
                    fetchConversations();
                  }
                }

                // Always try to update messages — whether from history or from read_aloud
                let nextMessages: ChatMessage[] | null = null;

                if (h && h.length >= 2) {
                  const last = h[h.length - 1];
                  const textContent = extractText(last.content);

                  const prev = h.slice(0, -2).map((m: any, i: number) => {
                    const existing = currentMessages[i];
                    const base = {
                      role: m.role,
                      content: extractText(m.content),
                    };
                    if (existing && existing.role === m.role) {
                      return {
                        ...base,
                        audioUrl: existing.audioUrl,
                        audioToken: existing.audioToken,
                        audioPending: existing.audioPending,
                        files: existing.files,
                      };
                    }
                    return {
                      ...base,
                      audioUrl: null,
                      audioToken: null,
                      audioPending: false,
                    };
                  });

                  const audio = data.audio || {};
                  const assistantMsgId = audio.assistant_msg_id || undefined;
                  const msg: ChatMessage = {
                    role: "assistant",
                    content: textContent,
                    audioUrl: null,
                    audioToken: null,
                    audioPending: false,
                  };
                  if (audio.pending && audio.token) {
                    msg.audioToken = audio.token;
                    msg.audioPending = true;
                    setTimeout(
                      () => pollAudio(audio.token, undefined, assistantMsgId),
                      500,
                    );
                  } else if (audio.path) {
                    msg.audioUrl = `/api/audio/${audio.path}`;
                  }

                  nextMessages = [
                    ...prev,
                    {
                      role: "user",
                      content: extractText(h[h.length - 2]?.content),
                      files: undefined,
                    },
                    msg,
                  ];
                }

                // Handle read_aloud tokens — attach to the last user message
                const readAloud: { filename: string; token: string }[] =
                  data.read_aloud;
                if (readAloud?.length) {
                  const userMsgIndex = nextMessages ? nextMessages.length - 2 : currentMessages.length;
                  const userFiles = files
                    ?.filter((f) => f.mode === "read_aloud")
                    .map((f, idx) => {
                      const ra = readAloud[idx];
                      if (ra) {
                        setTimeout(() => pollAudio(ra.token, userMsgIndex), 500);
                        return {
                          ...f,
                          audioToken: ra.token,
                          audioPending: true,
                        };
                      }
                      return f;
                    });
                  if (userFiles?.length && nextMessages) {
                    const copy = [...nextMessages];
                    const userEntry = { ...copy[copy.length - 2], files: userFiles };
                    copy[copy.length - 2] = userEntry;
                    nextMessages = copy;
                  } else if (userFiles?.length) {
                    // Read_aloud-only (no LLM history) — build messages from scratch
                    nextMessages = [
                      ...currentMessages,
                      {
                        role: "user",
                        content: text || "",
                        files: userFiles,
                      },
                      {
                        role: "assistant",
                        content: "",
                        audioUrl: null,
                        audioToken: null,
                        audioPending: false,
                      },
                    ];
                  }
                }

                if (nextMessages) {
                  setMessages(nextMessages);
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
        localStorage.removeItem("lt_conv_refreshed");
        // Refresh conversations list to update message counts
        fetchConversations();
      }
    },
    [messages, pollAudio],
  );

  const clear = useCallback(() => {
    pollTimers.current.forEach((id) => clearTimeout(id));
    pollTimers.current.clear();
    setMessages([]);
    setConversationId(null);
    convIdRef.current = null;
    localStorage.removeItem("lt_conv");
  }, []);

  const setAutoPlay = useCallback((enabled: boolean) => {
    autoPlayRef.current = enabled;
  }, []);

  return {
    messages,
    streaming,
    conversations,
    conversationId,
    send,
    clear,
    newConversation,
    loadConversation,
    deleteConversation,
    renameConversation,
    setAutoPlay,
  };
}

function extractText(content: any): string {
  if (typeof content === "string") return content;
  if (Array.isArray(content))
    return content.map((c: any) => c.text || "").join("");
  return String(content || "");
}
