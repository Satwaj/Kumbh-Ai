# Design

Bold type on warm beige, one purple accent, and a crowd that moves like a crowd.

## Rules
1. Green, yellow, orange and red mean **risk** and nothing else. Always write the level in words too.
   This is why the accent is purple, and why "Database OK" is not green.
2. One big idea per screen. Large headline, short sentence, then the thing itself.
3. Hierarchy comes from size, space and hairlines. No shadows, no gradients, no grids of equal cards.
4. Sentence case. Plain words. No invented numbers. An illustration says it is an illustration.
5. Easy before beautiful. Only the home page has a showpiece; no 3D. Inside screens are plain dashboards
   with big buttons and direct words, so a first-time visitor finds every feature.
6. Every text comes from `frontend/src/i18n/` in English (default), Hindi and Marathi.
7. Public pages may move. Control-room screens stay still, except for what has just changed.

## Colour (`frontend/src/styles/tokens.css`)
| Token | Value | Use |
| --- | --- | --- |
| `paper` | `#EBDFCB` | page |
| `sand` | `#DFCDB0` | second section colour, ghat steps |
| `raised` | `#F7F0E3` | inputs, map panels |
| `line` | `#C4B08F` | hairlines |
| `ink` | `#17121C` | text, dark sections |
| `soft` | `#4B4352` | secondary text |
| `accent` | `#6A2C91` | main action, focus, the river |
| `on-ink-soft` | `#B9B1C0` | secondary text on ink |

## Type
- **Anek Devanagari** for headlines: English, Hindi and Marathi are drawn as one family,
  so all three languages have the same voice.
- **Hanken Grotesk** for reading, falling back to Anek for Devanagari.
- Both are served from our own site, so a demo without internet still looks right.

## Motion
- Only `transform` and `opacity`, or one canvas. Canvas stops when it is off screen.
- With "reduce motion" on, everything is shown in its final place.
- Buttons are at least 44 px high.
