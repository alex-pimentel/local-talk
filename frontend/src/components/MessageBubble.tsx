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
        {msg.audioUrl && <AudioPlayer src={msg.audioUrl} />}
      </div>
    </div>
  );
}
