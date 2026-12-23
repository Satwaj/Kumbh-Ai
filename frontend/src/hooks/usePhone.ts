import { useEffect } from "react";

/** Keeps the screen on while `on`, where the browser can. A locked phone stops sending updates. */
export function useScreenOn(on: boolean) {
  useEffect(() => {
    if (!on || !("wakeLock" in navigator)) return;
    let lock: WakeLockSentinel | null = null;
    let stopped = false;
    const ask = async () => {
      if (document.visibilityState !== "visible") return;
      try {
        lock = await navigator.wakeLock.request("screen");
        if (stopped) void lock.release();
      } catch {
        // Low battery or an old browser. The page says "keep this page open" anyway.
      }
    };
    void ask();
    document.addEventListener("visibilitychange", ask);
    return () => {
      stopped = true;
      document.removeEventListener("visibilitychange", ask);
      void lock?.release();
    };
  }, [on]);
}

/** Calls `work` now and then every `seconds`, while `on`. */
export function useEvery(on: boolean, seconds: number, work: () => void) {
  useEffect(() => {
    if (!on) return;
    work();
    const timer = setInterval(work, seconds * 1000);
    return () => clearInterval(timer);
  }, [on, seconds, work]);
}
