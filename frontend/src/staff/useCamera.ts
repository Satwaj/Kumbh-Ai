import { useCallback, useEffect, useRef, useState } from "react";

export type SeenBox = { x: number; y: number; w: number; h: number; score: number; counted: boolean };
export type Seen = {
  people: number;
  in_this_frame: number;
  boxes: SeenBox[];
  per_m2: number | null;
  milliseconds: number;
  frames_per_second: number | null;
  dropped: number;
  used_for: string | null;
};
export type Corner = [number, number];
export type Setup = { zone_id: string | null; area: Corner[]; area_m2: number | null };
/** Saved results of a video, to be shown again on a slow laptop. */
export type Recording = { app: "kumbh-camera"; recorded_at: string; frames: { at: number; seen: Seen }[] };

const EVERY_MS = 500;
const SEND_WIDTH = 640;

/** Sends two small pictures a second from a <video> to our own server and hands back what it saw. */
export function useCounter(video: React.RefObject<HTMLVideoElement | null>, on: boolean, setup: Setup, onSeen: (seen: Seen, at: number) => void) {
  const [error, setError] = useState<string | null>(null);
  const socket = useRef<WebSocket | null>(null);
  const latest = useRef({ setup, onSeen });
  latest.current = { setup, onSeen };

  const sendSetup = useCallback(() => {
    if (socket.current?.readyState === WebSocket.OPEN) socket.current.send(JSON.stringify(latest.current.setup));
  }, []);
  const key = JSON.stringify(setup);
  useEffect(sendSetup, [sendSetup, key]);

  useEffect(() => {
    if (!on) return;
    setError(null);
    const line = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws/camera`);
    socket.current = line;
    let stopped = false;
    let waiting = false;
    let sentAt = 0;
    const paper = document.createElement("canvas");

    line.onopen = sendSetup;
    line.onclose = ({ code }) => {
      if (!stopped) setError(code === 1013 ? "The people-counting model is not installed on the server." : "The connection to the server was lost. Stop and start again.");
    };
    line.onmessage = (event: MessageEvent<string>) => {
      waiting = false;
      const answer = JSON.parse(event.data) as Seen | { error: string };
      if ("error" in answer) setError(answer.error);
      else latest.current.onSeen(answer, sentAt);
    };

    const timer = setInterval(() => {
      const source = video.current;
      if (waiting || line.readyState !== WebSocket.OPEN || !source || source.paused || !source.videoWidth) return;
      const scale = Math.min(1, SEND_WIDTH / source.videoWidth);
      paper.width = Math.round(source.videoWidth * scale);
      paper.height = Math.round(source.videoHeight * scale);
      paper.getContext("2d")!.drawImage(source, 0, 0, paper.width, paper.height);
      waiting = true;
      sentAt = source.currentTime;
      paper.toBlob((picture) => (picture && line.readyState === WebSocket.OPEN ? line.send(picture) : (waiting = false)), "image/jpeg", 0.7);
    }, EVERY_MS);

    return () => {
      stopped = true;
      clearInterval(timer);
      line.close();
      socket.current = null;
    };
  }, [on, video, sendSetup]);
  return error;
}
