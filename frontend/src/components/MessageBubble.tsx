import { ChatMessage } from "../hooks/useChat";
import { AudioPlayer } from "./AudioPlayer";

export function MessageBubble({ msg }: { msg: ChatMessage }) {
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
        {/* Show attached files in user messages */}
        {isUser && msg.files && msg.files.length > 0 && (
          <div className="mt-1.5 space-y-1">
            {msg.files.map((f, i) => (
              <div
                key={i}
                className="flex items-center gap-1.5 text-xs bg-white/5 rounded px-2 py-1"
              >
                <span>{f.mode === "read_aloud" ? "🔊" : "📄"}</span>
                <span className="truncate max-w-[140px]">{f.filename}</span>
                {f.mode === "read_aloud" && f.audioUrl && (
                  <AudioPlayer src={f.audioUrl} />
                )}
                {f.mode === "read_aloud" && f.audioPending && (
                  <span className="flex items-center gap-1 text-accent">
                    <span className="w-1.5 h-1.5 rounded-full bg-accent animate-pulse" />
                    audio...
                  </span>
                )}
                {f.mode === "context" && (
                  <span className="text-gray-500">(context)</span>
                )}
              </div>
            ))}
          </div>
        )}
        {!isUser && msg.audioUrl && <AudioPlayer src={msg.audioUrl} autoPlay={msg.autoPlay} />}
        {!isUser && msg.audioPending && (
          <div className="flex items-center gap-2 mt-2 text-accent text-xs">
            <span className="w-2 h-2 rounded-full bg-accent animate-pulse" />
            generating audio...
          </div>
        )}
      </div>
    </div>
  );
}
