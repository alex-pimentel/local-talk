import { useState, useRef, useEffect } from "react";

export function AudioPlayer({ src, autoPlay }: { src: string; autoPlay?: boolean }) {
  const [playing, setPlaying] = useState(false);
  const audioRef = useRef<HTMLAudioElement>(null);
  const autoPlayedRef = useRef(false);

  useEffect(() => {
    if (autoPlay && !autoPlayedRef.current && audioRef.current) {
      autoPlayedRef.current = true;
      audioRef.current.play().catch(() => {});
      setPlaying(true);
    }
  }, [autoPlay, src]);

  const togglePlay = () => {
    if (audioRef.current) {
      if (playing) {
        audioRef.current.pause();
      } else {
        audioRef.current.play();
      }
      setPlaying(!playing);
    }
  };

  const handleDownload = () => {
    const a = document.createElement("a");
    a.href = src;
    a.download = "response.wav";
    a.click();
  };

  return (
    <div className="flex items-center gap-2 mt-2 pt-2 border-t border-white/10">
      <audio ref={audioRef} src={src} onEnded={() => setPlaying(false)} />
      <button
        onClick={togglePlay}
        className="text-xs bg-accent/30 hover:bg-accent/50 rounded px-2 py-1 transition"
        aria-label={playing ? "Pause" : "Play"}
      >
        {playing ? "⏸" : "▶"}
      </button>
      <button
        onClick={handleDownload}
        className="text-xs bg-surface-2 hover:bg-white/10 rounded px-2 py-1 transition"
        aria-label="Download audio"
      >
        ⬇
      </button>
    </div>
  );
}
