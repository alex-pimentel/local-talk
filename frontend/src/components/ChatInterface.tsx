import { useState, useEffect, useRef } from "react";
import { useChat } from "../hooks/useChat";
import { MessageBubble } from "./MessageBubble";
import { EmptyState } from "./EmptyState";

export function ChatInterface() {
  const [input, setInput] = useState("");
  const [model, setModel] = useState("qwen3.5:0.8b");
  const [voice, setVoice] = useState("alba");
  const [language, setLanguage] = useState("english");
  const [models, setModels] = useState<string[]>(["qwen3.5:0.8b"]);
  const [voices, setVoices] = useState<string[]>(["alba"]);
  const [languages, setLanguages] = useState<string[]>(["english"]);

  const { messages, streaming, send, clear } = useChat();
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetch("/api/models")
      .then((r) => r.json())
      .then((d) => {
        if (d.models?.length) setModels(d.models);
      })
      .catch(() => {});
    fetch("/api/voices")
      .then((r) => r.json())
      .then((d) => {
        if (d.voices?.length) {
          setVoices(d.voices);
          setVoice(d.voices[0]);
        }
      })
      .catch(() => {});
    fetch("/api/languages")
      .then((r) => r.json())
      .then((d) => {
        if (d.languages?.length) {
          setLanguages(d.languages);
        }
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSend = () => {
    const text = input.trim();
    if (!text || streaming) return;
    setInput("");
    send(text, model, voice, language);
  };

  return (
    <div className="flex-1 flex flex-col max-w-4xl mx-auto w-full px-4">
      {/* Settings bar */}
      <div className="flex gap-3 py-3 text-sm flex-wrap">
        <select
          className="bg-surface-2 rounded-lg px-3 py-1.5 text-gray-300 border border-white/10"
          value={model}
          onChange={(e) => setModel(e.target.value)}
          aria-label="Select LLM model"
        >
          {models.map((m) => (
            <option key={m} value={m}>
              {m}
            </option>
          ))}
        </select>
        <select
          className="bg-surface-2 rounded-lg px-3 py-1.5 text-gray-300 border border-white/10"
          value={voice}
          onChange={(e) => setVoice(e.target.value)}
          aria-label="Select TTS voice"
        >
          {voices.map((v) => (
            <option key={v} value={v}>
              {v}
            </option>
          ))}
        </select>
        <select
          className="bg-surface-2 rounded-lg px-3 py-1.5 text-gray-300 border border-white/10"
          value={language}
          onChange={(e) => setLanguage(e.target.value)}
          aria-label="Select response language"
        >
          {languages.map((l) => (
            <option key={l} value={l}>
              {l.charAt(0).toUpperCase() + l.slice(1)}
            </option>
          ))}
        </select>
        <button
          className="ml-auto text-xs text-gray-500 hover:text-gray-300 transition"
          onClick={clear}
          aria-label="Clear conversation"
        >
          Clear
        </button>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto space-y-4 pr-2 scrollbar-thin">
        {messages.length === 0 && !streaming && <EmptyState />}
        {messages.map((msg, i) => (
          <MessageBubble key={i} msg={msg} />
        ))}
        {streaming && messages.length > 0 && messages[messages.length - 1].role === "assistant" && (
          <div className="flex items-center gap-2 text-accent text-xs pl-3">
            <span className="w-2 h-2 rounded-full bg-accent animate-pulse" />
            generating audio...
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="py-4">
        <div className="flex gap-2">
          <input
            className="flex-1 bg-surface-2 rounded-xl px-4 py-3 text-sm outline-none border border-white/10 focus:border-accent transition placeholder:text-gray-600"
            placeholder="Type your message..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && handleSend()}
            disabled={streaming}
            aria-label="Message input"
          />
          <button
            className="bg-accent hover:bg-accent-light disabled:opacity-30 rounded-xl px-5 py-3 text-sm font-medium transition"
            onClick={handleSend}
            disabled={streaming || !input.trim()}
            aria-label="Send message"
          >
            {streaming ? "…" : "→"}
          </button>
        </div>
      </div>
    </div>
  );
}
