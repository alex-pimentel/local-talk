import { ChatInterface } from "./components/ChatInterface";

export default function App() {
  return (
    <div className="min-h-screen bg-surface flex flex-col">
      <header className="border-b border-white/5 px-6 py-3 flex items-center gap-3">
        <div className="w-3 h-3 rounded-full bg-accent animate-pulse" />
        <h1 className="text-lg font-semibold tracking-tight">Local Talk</h1>
        <span className="text-xs text-gray-500 ml-auto">100% offline</span>
      </header>
      <main className="flex-1 flex">
        <ChatInterface />
      </main>
    </div>
  );
}
