import { useState, useEffect, useRef } from "react";
import { useChat, ChatMessage } from "../hooks/useChat";

export function ChatInterface() {
  const [input, setInput] = useState("");
  const [model, setModel] = useState("qwen3.5:0.8b");
  const [voice, setVoice] = useState("alba");
  const [models, setModels] = useState<string[]>(["qwen3.5:0.8b"]);
  const [voices, setVoices] = useState<string[]>(["alba"]);

  const { messages, streaming, audioUrl, send, clear } = useChat();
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
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSend = () => {
    const text = input.trim();
    if (!text || streaming) return;
    setInput("");
    send(text, model, voice);
  };

  return (
    <div className="flex-1 flex flex-col max-w-4xl mx-auto w-full px-4">
      {/* Settings bar */}
      <div className="flex gap-3 py-3 text-sm">
        <select
          className="bg-surface-2 rounded-lg px-3 py-1.5 text-gray-300 border border-white/10"
          value={model}
          onChange={(e) => setModel(e.target.value)}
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
        >
          {voices.map((v) => (
            <option key={v} value={v}>
              {v}
            </option>
          ))}
        </select>
        <button
          className="ml-auto text-xs text-gray-500 hover:text-gray-300 transition"
          onClick={clear}
        >
          Limpar
        </button>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto space-y-4 pr-2 scrollbar-thin">
        {messages.length === 0 && !streaming && (
          <div className="flex items-center justify-center h-full text-gray-600 select-none">
            <div className="text-center">
              <div className="text-5xl mb-3">🎙️</div>
              <p className="text-lg">Pergunte o que quiser</p>
              <p className="text-sm">respostas com voz, 100% local</p>
            </div>
          </div>
        )}
        {messages.map((msg, i) => (
          <MessageBubble key={i} msg={msg} />
        ))}
        {streaming && messages.length > 0 && messages[messages.length - 1].role === "assistant" && (
          <div className="flex items-center gap-2 text-accent text-xs pl-3">
            <span className="w-2 h-2 rounded-full bg-accent animate-pulse" />
            gerando áudio…
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Audio player */}
      {audioUrl && (
        <div className="py-2">
          <audio
            key={audioUrl}
            src={audioUrl}
            controls
            autoPlay
            className="w-full h-10 rounded-lg"
          />
        </div>
      )}

      {/* Input */}
      <div className="py-4">
        <div className="flex gap-2">
          <input
            className="flex-1 bg-surface-2 rounded-xl px-4 py-3 text-sm outline-none border border-white/10 focus:border-accent transition placeholder:text-gray-600"
            placeholder="Digite sua pergunta…"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && handleSend()}
            disabled={streaming}
          />
          <button
            className="bg-accent hover:bg-accent-light disabled:opacity-30 rounded-xl px-5 py-3 text-sm font-medium transition"
            onClick={handleSend}
            disabled={streaming || !input.trim()}
          >
            {streaming ? "…" : "→"}
          </button>
        </div>
      </div>
    </div>
  );
}

function MessageBubble({ msg }: { msg: ChatMessage }) {
  const isUser = msg.role === "user";
  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[80%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${
          isUser
            ? "bg-accent/20 text-gray-100 rounded-br-md"
            : "bg-surface-2 text-gray-200 rounded-bl-md"
        }`}
      >
        {msg.content}
      </div>
    </div>
  );
}
