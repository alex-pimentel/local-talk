import { useState, useEffect, useRef } from "react";
import { useChat } from "../hooks/useChat";
import { useLiveVoice } from "../hooks/useLiveVoice";
import { ConversationSidebar } from "./ConversationSidebar";
import { MessageBubble } from "./MessageBubble";
import { EmptyState } from "./EmptyState";

interface FileAttachment {
  filename: string;
  content: string;
  content_type: string;
  mode: "context" | "read_aloud";
}

export function ChatInterface() {
  const [input, setInput] = useState("");
  const [model, setModel] = useState("qwen2.5:0.5b");
  const [voice, setVoice] = useState("af_nova");
  const [language, setLanguage] = useState("english");
  const [models, setModels] = useState<string[]>(["qwen2.5:0.5b"]);
  const [voices, setVoices] = useState<string[]>(["af_nova"]);
  const [languages, setLanguages] = useState<string[]>(["english"]);
  const [attachedFiles, setAttachedFiles] = useState<FileAttachment[]>([]);
  const [uploading, setUploading] = useState(false);
  const [autoPlay, setAutoPlay] = useState(true);
  const [recording, setRecording] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);

  const {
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
    setAutoPlay: setHookAutoPlay,
  } = useChat();

  const {
    state: voiceState,
    start: startVoice,
    stop: stopVoice,
    agentSpeaking,
  } = useLiveVoice();
  const isVoiceActive = voiceState === "connected" || voiceState === "connecting";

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

  const toggleFileMode = (index: number) => {
    setAttachedFiles((prev) =>
      prev.map((f, i) =>
        i === index
          ? { ...f, mode: f.mode === "context" ? "read_aloud" : "context" }
          : f,
      ),
    );
  };

  const removeFile = (index: number) => {
    setAttachedFiles((prev) => prev.filter((_, j) => j !== index));
  };

  const toggleRecording = async () => {
    if (recording) {
      mediaRecorderRef.current?.stop();
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mediaRecorder = new MediaRecorder(stream, { mimeType: "audio/webm" });
      mediaRecorderRef.current = mediaRecorder;
      const chunks: Blob[] = [];
      mediaRecorder.ondataavailable = (e) => chunks.push(e.data);
      mediaRecorder.onstop = async () => {
        for (const track of stream.getTracks()) track.stop();
        setRecording(false);
        setTranscribing(true);
        const blob = new Blob(chunks, { type: "audio/webm" });
        const formData = new FormData();
        formData.append("file", blob, "recording.webm");
        try {
          const res = await fetch("/api/stt", { method: "POST", body: formData });
          const data = await res.json();
          if (data.text) setInput((prev) => (prev ? prev + " " + data.text : data.text));
        } catch {
          /* ignore */
        } finally {
          setTranscribing(false);
        }
      };
      mediaRecorder.start();
      setRecording(true);
    } catch {
      alert("Microphone access denied or not available");
    }
  };

  const handleSend = async () => {
    const text = input.trim();
    if ((!text && attachedFiles.length === 0) || streaming) return;
    setInput("");

    const files = [...attachedFiles];
    setAttachedFiles([]);

    send(text, model, voice, language, files);
  };

  const handleFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    await uploadFile(file);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const handleDrop = async (e: React.DragEvent) => {
    e.preventDefault();
    const file = e.dataTransfer.files?.[0];
    if (!file) return;
    await uploadFile(file);
  };

  const uploadFile = async (file: File) => {
    const supported = [
      ".txt", ".pdf", ".md", ".csv", ".json", ".yaml", ".yml", ".xml",
    ];
    const ext = "." + file.name.split(".").pop()?.toLowerCase();
    if (!supported.includes(ext)) {
      alert(`Unsupported file type: ${ext}. Supported: ${supported.join(", ")}`);
      return;
    }

    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await fetch("/api/upload", { method: "POST", body: formData });
      if (!res.ok) {
        const err = await res.json();
        alert(err.error || "Upload failed");
        return;
      }
      const data = await res.json();
      setAttachedFiles((prev) => [
        ...prev,
        {
          filename: data.filename,
          content: data.content,
          content_type: data.content_type,
          mode: "context",
        },
      ]);
    } catch {
      alert("Upload failed");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="flex flex-1">
      <ConversationSidebar
        conversations={conversations}
        conversationId={conversationId}
        onNewChat={newConversation}
        onSelect={loadConversation}
        onDelete={deleteConversation}
        onRename={renameConversation}
      />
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
          <label className="flex items-center gap-1.5 text-gray-400 cursor-pointer select-none ml-2">
            <input
              type="checkbox"
              className="accent-accent"
              checked={autoPlay}
              onChange={(e) => {
                setAutoPlay(e.target.checked);
                setHookAutoPlay(e.target.checked);
              }}
            />
            <span className="text-xs">Autoplay</span>
          </label>
          <button
            className="ml-auto text-xs text-gray-500 hover:text-gray-300 transition"
            onClick={clear}
            aria-label="Clear conversation"
          >
            Clear
          </button>
        </div>

        {/* Messages */}
        <div
          className="flex-1 overflow-y-auto space-y-4 pr-2 scrollbar-thin"
          onDragOver={(e) => e.preventDefault()}
          onDrop={handleDrop}
        >
          {messages.length === 0 && !streaming && <EmptyState />}
          {messages.map((msg, i) => (
            <MessageBubble key={`msg-${i}`} msg={msg} />
          ))}
          {streaming && messages.length > 0 && messages[messages.length - 1].role === "assistant" && (
            <div className="flex items-center gap-2 text-accent text-xs pl-3">
              <span className="w-2 h-2 rounded-full bg-accent animate-pulse" />
              generating response...
            </div>
          )}
          {/* Agent speaking indicator */}
          {agentSpeaking && (
            <div className="flex items-center gap-2 text-accent text-xs pl-3">
              <span className="w-2 h-2 rounded-full bg-accent animate-pulse" />
              agent speaking...
            </div>
          )}
          {/* Drop zone hint */}
          {!streaming && messages.length === 0 && (
            <div className="text-center text-gray-700 text-xs py-2 select-none">
              Drag & drop files here (txt, pdf, md, csv, json)
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Attached files */}
        {attachedFiles.length > 0 && (
          <div className="flex gap-2 py-1 flex-wrap">
            {attachedFiles.map((f, i) => (
              <span
                key={i}
                className="text-xs bg-surface-2 text-gray-300 rounded-full px-2 py-1 flex items-center gap-1 border border-white/10"
              >
                <span className="truncate max-w-[120px]">{f.filename}</span>
                <button
                  className={`rounded-lg px-2.5 py-1 text-xs font-medium transition ${
                    f.mode === "read_aloud"
                      ? "bg-accent/20 text-accent-light border border-accent/30"
                      : "bg-white/10 text-gray-400 border border-white/10"
                  }`}
                  onClick={() => toggleFileMode(i)}
                  title={
                    f.mode === "read_aloud" ? "Read aloud mode" : "Add to context"
                  }
                  aria-label={
                    f.mode === "read_aloud"
                      ? "Switch to context mode"
                      : "Switch to read aloud mode"
                  }
                >
                  {f.mode === "read_aloud" ? "🔊 Read aloud" : "📄 Context"}
                </button>
                <button
                  className="hover:text-white"
                  onClick={() => removeFile(i)}
                  aria-label={`Remove ${f.filename}`}
                >
                  ×
                </button>
              </span>
            ))}
          </div>
        )}

        {/* Input */}
        <div className="py-4">
          {isVoiceActive ? (
            /* Live voice mode */
            <div className="flex gap-2 items-center">
              <div className="flex-1 bg-surface-2 rounded-xl px-4 py-3 text-sm flex items-center gap-2">
                <span className={`w-2 h-2 rounded-full ${voiceState === "connected" ? "bg-green-500" : "bg-yellow-500 animate-pulse"}`} />
                <span className="text-gray-300">
                  {voiceState === "connecting" ? "Connecting..." : "Live voice active"}
                </span>
                {agentSpeaking && (
                  <>
                    <span className="w-1.5 h-1.5 rounded-full bg-accent animate-pulse" />
                    <span className="text-accent text-xs">agent speaking...</span>
                  </>
                )}
              </div>
              <button
                className="bg-red-600 hover:bg-red-700 rounded-xl px-5 py-3 text-sm font-medium transition"
                onClick={stopVoice}
                aria-label="End voice call"
              >
                🔴 End Call
              </button>
            </div>
          ) : (
            /* Text input mode */
            <div className="flex gap-2 items-center">
              <input
                type="file"
                ref={fileInputRef}
                onChange={handleFileSelect}
                className="hidden"
                aria-label="Upload file"
              />
              <button
                className="bg-surface-2 hover:bg-white/10 disabled:opacity-30 rounded-xl px-3 py-3 text-sm transition"
                onClick={() => fileInputRef.current?.click()}
                disabled={streaming || uploading || recording}
                aria-label="Attach file"
                title="Attach file"
              >
                📎
              </button>
              <button
                className={`rounded-xl px-3 py-3 text-sm transition ${
                  recording
                    ? "bg-red-600 text-white animate-pulse"
                    : "bg-surface-2 hover:bg-white/10 text-gray-300"
                }`}
                onClick={toggleRecording}
                disabled={streaming || uploading || transcribing}
                aria-label={recording ? "Stop recording" : "Start recording"}
                title={recording ? "Stop recording" : "Record voice message"}
              >
                {transcribing ? (
                  <span className="inline-block w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                ) : recording ? (
                  "🔴"
                ) : (
                  "🎤"
                )}
              </button>
              <button
                className={`rounded-xl px-3 py-3 text-sm transition ${
                  voiceState === "error"
                    ? "bg-red-600 text-white"
                    : "bg-surface-2 hover:bg-white/10 text-gray-300"
                }`}
                onClick={startVoice}
                disabled={streaming || recording}
                aria-label="Start live voice chat"
                title="Live voice chat"
              >
                🎧
              </button>
              <input
                className="flex-1 bg-surface-2 rounded-xl px-4 py-3 text-sm outline-none border border-white/10 focus:border-accent transition placeholder:text-gray-600"
                placeholder="Type your message... (or drop a file)"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && handleSend()}
                disabled={streaming}
                aria-label="Message input"
              />
              <button
                className="bg-accent hover:bg-accent-light disabled:opacity-30 rounded-xl px-5 py-3 text-sm font-medium transition"
                onClick={handleSend}
                disabled={streaming || (!input.trim() && attachedFiles.length === 0)}
                aria-label="Send message"
              >
                {streaming ? (
                <span className="inline-block w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              ) : (
                "→"
              )}
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
