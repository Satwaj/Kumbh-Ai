import { useEffect, useRef } from "react";
import { drawCrowd, makeCrowd, type Point } from "./crowd";

/** An illustration of people walking down to the river. The pointer acts as a closed gate. */
export function CrowdScene({ label, className }: { label: string; className?: string }) {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current;
    const pen = canvas?.getContext("2d");
    if (!canvas || !pen) return;

    const style = getComputedStyle(document.documentElement);
    const colours = {
      ink: style.getPropertyValue("--color-ink"),
      step: style.getPropertyValue("--color-line"),
      river: style.getPropertyValue("--color-accent"),
    };
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const size = { width: 0, height: 0 };
    let crowd = makeCrowd(0);
    let gate: Point | null = null;
    let frame = 0;
    let visible = false;

    const draw = (time: number) => drawCrowd(pen, crowd, time / 1000, size, gate, colours);
    const loop = (time: number) => {
      draw(time);
      frame = requestAnimationFrame(loop);
    };
    const restart = () => {
      cancelAnimationFrame(frame);
      if (still) draw(20_000);
      else if (visible) frame = requestAnimationFrame(loop);
    };

    const resized = new ResizeObserver(() => {
      const ratio = Math.min(devicePixelRatio, 2);
      size.width = canvas.clientWidth;
      size.height = canvas.clientHeight;
      canvas.width = size.width * ratio;
      canvas.height = size.height * ratio;
      pen.setTransform(ratio, 0, 0, ratio, 0, 0);
      crowd = makeCrowd(Math.round(Math.min(1100, size.width * 1.05)));
      restart();
    });
    const seen = new IntersectionObserver(([entry]) => {
      visible = entry?.isIntersecting ?? false;
      restart();
    });
    const move = (event: PointerEvent) => {
      const box = canvas.getBoundingClientRect();
      gate = { x: event.clientX - box.left, y: event.clientY - box.top };
      if (still) restart();
    };
    const leave = () => {
      gate = null;
      if (still) restart();
    };

    resized.observe(canvas);
    seen.observe(canvas);
    canvas.addEventListener("pointermove", move);
    canvas.addEventListener("pointerleave", leave);
    return () => {
      cancelAnimationFrame(frame);
      resized.disconnect();
      seen.disconnect();
      canvas.removeEventListener("pointermove", move);
      canvas.removeEventListener("pointerleave", leave);
    };
  }, []);

  return (
    <canvas
      ref={ref}
      role="img"
      aria-label={label}
      className={className}
    />
  );
}
