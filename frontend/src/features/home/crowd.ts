/** Where the streets meet the ghat, as a share of the width. */
const STREETS = [
  0.14,
  0.47,
  0.83,
];
const STEPS = 7;
const GHAT_TOP = 0.3;
const RIVER_TOP = 0.86;
const GATE_RADIUS = 105;

export type Point = { x: number; y: number };
export type Colours = { ink: string; step: string; river: string };

type Person = { street: number; lane: number; spot: number; start: number; pace: number };

/** Same crowd on every visit: a small fixed-seed random generator. */
function seeded(seed: number) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}

export function makeCrowd(count: number): Person[] {
  const random = seeded(27);
  return Array.from({ length: count }, () => {
    const pick = random();
    const street = pick < 0.3 ? 0 : pick < 0.75 ? 1 : 2;
    return {
      street: STREETS[street]!,
      lane: random() - 0.5,
      spot: random(),
      start: random(),
      pace: 0.8 + random() * 0.4,
    };
  });
}

/** One person's place at a time: down a narrow street, then spreading out over the steps. */
function placeOf(person: Person, seconds: number, width: number, height: number): Point & { fade: number } {
  const way = (person.start + (seconds * person.pace) / 46) % 1;
  // Slows down towards the water, which is where a real crowd becomes dense.
  const down = 1 - (1 - way) ** 1.6;
  const y = down * (RIVER_TOP + 0.05);
  const spread = Math.min(1, Math.max(0, (y - GHAT_TOP * 0.8) / (RIVER_TOP - GHAT_TOP * 0.8)));
  const eased = spread * spread * (3 - 2 * spread);
  const inStreet = person.street + (person.lane * 46) / width;
  const onGhat = person.street + (person.spot - 0.5) * 0.52;
  const x = inStreet + (onGhat - inStreet) * eased + Math.sin(seconds * 0.6 + person.start * 40) * 0.0016;
  return { x: x * width, y: y * height, fade: Math.min(1, way * 14, (1 - way) * 14) };
}

/** Moves a person to the edge of the closed area around the pointer. */
function goAround(place: Point, gate: Point | null): Point {
  if (!gate) return place;
  const dx = place.x - gate.x;
  const dy = place.y - gate.y;
  const distance = Math.hypot(dx, dy) || 1;
  if (distance >= GATE_RADIUS * 1.8) return place;
  // Squeezes the crowd into a ring, so it gets denser around the gate instead of vanishing.
  const pushed = GATE_RADIUS + (distance / 1.8) * 0.8;
  return { x: gate.x + (dx / distance) * pushed, y: gate.y + (dy / distance) * pushed };
}

export function drawCrowd(
  pen: CanvasRenderingContext2D,
  crowd: Person[],
  seconds: number,
  size: { width: number; height: number },
  gate: Point | null,
  colours: Colours,
) {
  const { width, height } = size;
  pen.clearRect(0, 0, width, height);

  // Each step is laid over the last, so the ghat gets deeper in colour towards the water.
  pen.fillStyle = colours.step;
  pen.globalAlpha = 0.13;
  for (let step = 0; step < STEPS; step++) {
    const t = 1 - (1 - step / STEPS) ** 1.5;
    const y = Math.round((GHAT_TOP + (RIVER_TOP - GHAT_TOP) * t) * height);
    pen.fillRect(0, y, width, height - y);
  }
  pen.globalAlpha = 1;

  pen.fillStyle = colours.river;
  pen.fillRect(0, RIVER_TOP * height, width, height);

  const radius = width < 640 ? 2.4 : 3.4;
  pen.fillStyle = colours.ink;
  for (const person of crowd) {
    const place = placeOf(person, seconds, width, height);
    const { x, y } = goAround(place, gate);
    if (y > RIVER_TOP * height - radius) continue;
    pen.globalAlpha = place.fade;
    pen.beginPath();
    pen.arc(x, y, radius, 0, Math.PI * 2);
    pen.fill();
  }
  pen.globalAlpha = 1;
}
