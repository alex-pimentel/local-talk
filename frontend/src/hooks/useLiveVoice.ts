import { useCallback, useEffect, useRef, useState } from "react";
import { Room, RoomEvent, type RemoteParticipant } from "livekit-client";

export type VoiceConnectionState = "idle" | "connecting" | "connected" | "error";

interface UseLiveVoiceReturn {
  state: VoiceConnectionState;
  start: () => Promise<void>;
  stop: () => void;
  agentSpeaking: boolean;
}

export function useLiveVoice(): UseLiveVoiceReturn {
  const [state, setState] = useState<VoiceConnectionState>("idle");
  const [agentSpeaking, setAgentSpeaking] = useState(false);
  const roomRef = useRef<Room | null>(null);

  const stop = useCallback(() => {
    const room = roomRef.current;
    if (room) {
      room.disconnect();
      roomRef.current = null;
    }
    setState("idle");
    setAgentSpeaking(false);
  }, []);

  const start = useCallback(async () => {
    if (roomRef.current) {
      roomRef.current.disconnect();
      roomRef.current = null;
    }

    setState("connecting");

    try {
      const res = await fetch("/api/livekit/token");
      if (!res.ok) throw new Error("failed to fetch token");
      const { serverUrl: internalUrl, participantToken } = await res.json();
      const serverUrl = internalUrl.includes("livekit-server")
        ? "ws://localhost:7880"
        : internalUrl;

      const room = new Room({
        adaptiveStream: true,
        dynacast: true,
      });

      roomRef.current = room;

      room.on(RoomEvent.Connected, () => {
        setState("connected");
      });

      room.on(RoomEvent.Disconnected, () => {
        setState("idle");
        setAgentSpeaking(false);
        roomRef.current = null;
      });

      room.on(RoomEvent.MediaDevicesError, () => {
        setState("error");
      });

      room.on(
        RoomEvent.ActiveSpeakersChanged,
        (speakers) => {
          const hasAgent = speakers.some(
            (s) => !s.isLocal && (s as RemoteParticipant).isAgent,
          );
          setAgentSpeaking(hasAgent);
        },
      );

      await room.connect(serverUrl, participantToken);
      await room.localParticipant.setMicrophoneEnabled(true);
    } catch (err) {
      console.error("live voice connection failed:", err);
      setState("error");
    }
  }, []);

  useEffect(() => {
    return () => {
      roomRef.current?.disconnect();
    };
  }, []);

  return { state, start, stop, agentSpeaking };
}
