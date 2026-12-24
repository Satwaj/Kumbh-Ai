import { useCallback, useEffect, useRef, useState, type MouseEvent } from "react";
import { Choice } from "../../components/ui/Form";
import { Badge, Card, PageTitle, Small } from "../ui";
import { useLive } from "../useStaffData";
import { useCounter, type Corner, type Recording, type Seen } from "../useCamera";

type Mode = "camera" | "video" | "replay";
const GRID = 24;
const LABEL: Record<Mode, string> = { camera: "LIVE", video: "VIDEO FILE", replay: "REPLAY" };

const colour = (name: string) => getComputedStyle(document.documentElement).getPropertyValue(`--color-${name}`);

/** Where the picture really is inside the player. A tall phone film has empty bars beside it. */
function pictureIn(player: HTMLVideoElement) {
  const { clientWidth, clientHeight, videoWidth, videoHeight } = player;
  if (!videoWidth || !videoHeight) return { left: 0, top: 0, width: clientWidth, height: clientHeight };
  const scale = Math.min(clientWidth / videoWidth, clientHeight / videoHeight);
  const width = videoWidth * scale;
  const height = videoHeight * scale;
  return { left: (clientWidth - width) / 2, top: (clientHeight - height) / 2, width, height };
}

/** Boxes, counting area and, if wanted, where people have stood, drawn over the picture. */
function draw(canvas: HTMLCanvasElement, player: HTMLVideoElement, seen: Seen | null, area: Corner[], heat: number[] | null) {
  canvas.width = canvas.clientWidth;
  canvas.height = canvas.clientHeight;
  const { left, top, width, height } = pictureIn(player);
  const pen = canvas.getContext("2d")!;
  pen.translate(left, top);
  if (heat) {
    const most = Math.max(1, ...heat);
    pen.fillStyle = colour("orange");
    heat.forEach((times, i) => {
      if (!times) return;
      pen.globalAlpha = 0.12 + 0.6 * (times / most);
      pen.fillRect(((i % GRID) * width) / GRID, (Math.floor(i / GRID) * height) / GRID, width / GRID + 1, height / GRID + 1);
    });
    pen.globalAlpha = 1;
  }
  if (area.length) {
    pen.beginPath();
    area.forEach(([x, y], i) => (i ? pen.lineTo(x * width, y * height) : pen.moveTo(x * width, y * height)));
    if (area.length > 2) pen.closePath();
    pen.strokeStyle = colour("marigold");
    pen.lineWidth = 3;
    pen.setLineDash([10, 7]);
    pen.stroke();
    pen.setLineDash([]);
    pen.fillStyle = colour("marigold");
    for (const [x, y] of area) pen.fillRect(x * width - 5, y * height - 5, 10, 10);
  }
  for (const box of seen?.boxes ?? []) {
    pen.strokeStyle = box.counted ? colour("orange") : "#ffffffaa";
    pen.lineWidth = box.counted ? 3 : 1.5;
    pen.strokeRect(box.x * width, box.y * height, box.w * width, box.h * height);
  }
}

function download(recording: Recording) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([JSON.stringify(recording)], { type: "application/json" }));
  link.download = "camera-results.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

const FilePick = ({ label, accept, onPick }: { label: string; accept: string; onPick: (file: File) => void }) => (
  <label className="inline-flex min-h-11 cursor-pointer items-center rounded-full bg-sand px-4 font-semibold text-kumkum focus-within:outline-3 hover:bg-line">
    {label}
    <input type="file" accept={accept} className="sr-only" onChange={(event) => event.target.files?.[0] && onPick(event.target.files[0])} />
  </label>
);

export function CameraPage() {
  const video = useRef<HTMLVideoElement>(null);
  const overlay = useRef<HTMLCanvasElement>(null);
  const stream = useRef<MediaStream | null>(null);
  const heat = useRef<number[]>(Array<number>(GRID * GRID).fill(0));
  const saved = useRef<Recording["frames"]>([]);

  const [mode, setMode] = useState<Mode>("camera");
  const [running, setRunning] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const [cameras, setCameras] = useState<MediaDeviceInfo[]>([]);
  const [cameraId, setCameraId] = useState("");
  const [fileUrl, setFileUrl] = useState<string | null>(null);
  const [recording, setRecording] = useState<Recording | null>(null);
  const [seen, setSeen] = useState<Seen | null>(null);
  const [area, setArea] = useState<Corner[]>([]);
  const [drawing, setDrawing] = useState(false);
  const [areaSize, setAreaSize] = useState("");
  const [useForZone, setUseForZone] = useState(true);
  const [showHeat, setShowHeat] = useState(false);
  const demo = useLive().data?.zones.find((zone) => zone.zone_id === "demo");

  const metres = Number(areaSize);
  const setup = {
    // A film was made at another time, so it must never count as people who are here now.
    zone_id: mode === "camera" && useForZone ? "demo" : null,
    area: area.length > 2 && !drawing ? area : [],
    area_m2: metres > 0 ? metres : null,
  };

  const take = useCallback((next: Seen, at: number) => {
    setSeen(next);
    saved.current.push({ at, seen: next });
    for (const { x, y, w, h } of next.boxes) {
      const column = Math.min(GRID - 1, Math.floor((x + w / 2) * GRID));
      const row = Math.min(GRID - 1, Math.floor((y + h) * GRID));
      heat.current[row * GRID + column]! += 1;
    }
  }, []);
  const lost = useCounter(video, running && mode !== "replay", setup, take);

  useEffect(() => {
    const [canvas, player] = [overlay.current!, video.current!];
    const redraw = () => draw(canvas, player, seen, area, showHeat ? heat.current : null);
    redraw();
    const resized = new ResizeObserver(redraw);
    resized.observe(player);
    player.addEventListener("resize", redraw); // the film itself changed size
    return () => {
      resized.disconnect();
      player.removeEventListener("resize", redraw);
    };
  }, [seen, area, showHeat, running]);

  // Replay: show the saved result that belongs to this moment of the film.
  useEffect(() => {
    if (!running || mode !== "replay" || !recording) return;
    const timer = setInterval(() => {
      const now = video.current?.currentTime ?? 0;
      const frame = recording.frames.findLast(({ at }) => at <= now) ?? recording.frames[0];
      if (frame) setSeen(frame.seen);
    }, 200);
    return () => clearInterval(timer);
  }, [running, mode, recording]);

  const stop = useCallback(() => {
    setRunning(false);
    video.current?.pause();
    stream.current?.getTracks().forEach((track) => track.stop());
    stream.current = null;
    if (video.current) video.current.srcObject = null;
  }, []);
  useEffect(() => stop, [stop]);
  useEffect(() => () => void (fileUrl && URL.revokeObjectURL(fileUrl)), [fileUrl]);

  const start = async () => {
    setProblem(null);
    setSeen(null);
    heat.current.fill(0);
    saved.current = [];
    const player = video.current!;
    try {
      if (mode === "camera") {
        if (!navigator.mediaDevices) throw new DOMException("", "NotSupportedError");
        stream.current = await navigator.mediaDevices.getUserMedia({
          audio: false,
          video: { width: { ideal: 1280 }, ...(cameraId ? { deviceId: { exact: cameraId } } : { facingMode: "environment" }) },
        });
        player.srcObject = stream.current;
        // Names of cameras are only known once the person has said yes.
        setCameras((await navigator.mediaDevices.enumerateDevices()).filter(({ kind }) => kind === "videoinput"));
      } else {
        player.currentTime = 0;
      }
      await player.play();
      setRunning(true);
    } catch (error) {
      stop();
      const name = error instanceof DOMException ? error.name : "";
      setProblem(
        name === "NotAllowedError" ? "The browser may not use the camera. Allow it in the address bar and start again."
          : name === "NotFoundError" || name === "OverconstrainedError" ? "No camera was found on this device."
            : name === "NotReadableError" ? "Another program is using the camera. Close it and start again."
              : name === "NotSupportedError" ? "The camera needs a secure address (https or localhost)."
                : "This could not be played. Try another file.",
      );
    }
  };

  const change = (next: Mode) => {
    stop();
    setMode(next);
    setSeen(null);
    setProblem(null);
  };
  const pickFilm = (file: File) => {
    stop();
    setFileUrl(URL.createObjectURL(file));
  };
  const pickResults = async (file: File) => {
    try {
      const data = JSON.parse(await file.text()) as Recording;
      if (data.app !== "kumbh-camera" || !Array.isArray(data.frames)) throw new Error("other file");
      setRecording(data);
      setProblem(null);
    } catch {
      setProblem("This is not a results file from this page.");
    }
  };
  const addCorner = (event: MouseEvent<HTMLCanvasElement>) => {
    if (!drawing) return;
    const box = event.currentTarget.getBoundingClientRect();
    const picture = pictureIn(video.current!);
    const share = (value: number) => Math.min(1, Math.max(0, value));
    const corner: Corner = [
      share((event.clientX - box.left - picture.left) / picture.width),
      share((event.clientY - box.top - picture.top) / picture.height),
    ];
    setArea((old) => [...old, corner].slice(0, 12));
  };
  const ready = mode === "camera" || (fileUrl && (mode === "video" || recording));

  return (
    <>
      <PageTitle title="Camera" lead="Counts people in the picture. Pictures are never saved, and nobody is recognised.">
        <Badge dark>{running ? LABEL[mode] : "STOPPED"}</Badge>
      </PageTitle>
      <Card className="mb-4">
        <div className="flex flex-wrap items-center gap-3">
          <Choice label="What to count in" value={mode} onChange={change} options={[["camera", "Camera"], ["video", "Video file"], ["replay", "Replay"]]} />
          {mode === "camera" && cameras.length > 1 && (
            <select
              aria-label="Which camera"
              value={cameraId}
              onChange={(event) => {
                stop();
                setCameraId(event.target.value);
              }}
              className="min-h-11 max-w-64 rounded-full bg-sand px-4 font-semibold"
            >
              <option value="">Main camera</option>
              {cameras.map((camera, i) => (
                <option key={camera.deviceId} value={camera.deviceId}>
                  {camera.label || `Camera ${i + 1}`}
                </option>
              ))}
            </select>
          )}
          {mode !== "camera" && <FilePick label={fileUrl ? "Choose another video" : "Choose a video"} accept="video/*" onPick={pickFilm} />}
          {mode === "replay" && <FilePick label={recording ? "Choose other results" : "Choose its results file"} accept="application/json" onPick={(file) => void pickResults(file)} />}
          <Small tone="main" disabled={!ready} onClick={() => (running ? stop() : void start())}>
            {running ? "Stop" : "Start"}
          </Small>
        </div>
        {(problem ?? lost) && (
          <p role="alert" className="mt-4 rounded-2xl border-l-4 border-critical bg-paper px-4 py-3 font-semibold">
            {problem ?? lost}
          </p>
        )}
      </Card>
      <div className="grid gap-4 xl:grid-cols-[1.8fr_1fr]">
        <div className="relative self-start overflow-hidden rounded-3xl bg-ink">
          <video
            ref={video}
            src={mode === "camera" ? undefined : (fileUrl ?? undefined)}
            muted
            playsInline
            loop={mode === "replay"}
            onEnded={stop}
            className="block max-h-[78svh] min-h-72 w-full object-contain"
          />
          <canvas ref={overlay} onClick={addCorner} className={`absolute inset-0 size-full ${drawing ? "cursor-crosshair" : ""}`} />
          {running && (
            <span className="pointer-events-none absolute left-4 top-4">
              <Badge>{LABEL[mode]}</Badge>
            </span>
          )}
        </div>
        <div className="space-y-4">
          <Card>
            <p className="text-soft">People in {setup.area.length ? "the counting area" : "the picture"}</p>
            <p aria-live="polite" className="text-8xl font-semibold leading-none tabular-nums text-kumkum">
              {seen ? seen.people : "0"}
            </p>
            {seen?.per_m2 != null && <p className="mt-2 text-xl font-semibold">{seen.per_m2} people per m²</p>}
            <p className="mt-3 text-soft">
              {seen
                ? mode === "replay"
                  ? "Saved results. Nothing is being counted now."
                  : `${seen.milliseconds} ms for each picture, ${seen.frames_per_second ?? "?"} pictures a second`
                : "Press Start."}
            </p>
            <p className="mt-3">An estimate. In a dense crowd people hide behind each other, so the real number is higher.</p>
          </Card>
          <Card title="Counting area">
            <div className="flex flex-wrap gap-2">
              <Small
                pressed={drawing}
                onClick={() => {
                  if (!drawing) setArea([]);
                  setDrawing(!drawing);
                }}
              >
                {drawing ? "Finish the area" : "Draw an area"}
              </Small>
              <Small disabled={!area.length} onClick={() => { setArea([]); setDrawing(false); }}>
                Whole picture
              </Small>
              <Small pressed={showHeat} onClick={() => setShowHeat(!showHeat)}>
                Where people stand
              </Small>
            </div>
            {drawing && <p className="mt-3 font-semibold">Click at least 3 corners on the picture, then press "Finish the area".</p>}
            <label className="mt-4 block">
              Size of the ground in m², if you know it
              <input type="number" min={1} max={100000} inputMode="decimal" value={areaSize} onChange={(event) => setAreaSize(event.target.value)} className="mt-1 block min-h-11 w-40 rounded-2xl border border-line bg-card px-4" />
            </label>
          </Card>
          <Card title="Demo Zone">
            {mode === "camera" ? (
              <>
                <label className="flex cursor-pointer items-center gap-3">
                  <input type="checkbox" checked={useForZone} onChange={(event) => setUseForZone(event.target.checked)} className="size-6 accent-deep" />
                  Use this count for the Demo Zone
                </label>
                {demo && (
                  <p className="mt-3">
                    Crowd Fusion says <strong className="text-xl">{demo.people ?? 0}</strong> people
                    {demo.confidence && `, ${demo.confidence} confidence`}.
                    <span className="block text-soft">{demo.sources.map(({ source, value }) => `${source === "phone" ? "Phones" : source === "camera" ? "Camera" : "Volunteer"} ${value}`).join(", ")}</span>
                  </p>
                )}
              </>
            ) : (
              <p>A film shows another time, so its count is never used for a zone.</p>
            )}
            {mode === "video" && !running && saved.current.length > 0 && (
              <div className="mt-4">
                <Small onClick={() => download({ app: "kumbh-camera", recorded_at: new Date().toISOString(), frames: saved.current })}>Save the results for Replay</Small>
              </div>
            )}
          </Card>
        </div>
      </div>
    </>
  );
}
