# Design

**On trial:** black page, white text, one teal accent for buttons and links only. Normal font sizes and
simple layouts. The team will send its own design later; until then screens stay plain and features come first.

**Reference from the team (23 December 2026):** a site with a pale lavender page (about `#F2F1FF`), white
rounded menu bar, indigo accent (about `#5548E0`), near-black text and a clean medium-weight geometric
font. Use the mood, not the layout, drawings or logo. Its indigo replaces teal if the team confirms it.

**Two separate areas:** a public phone app that needs no sign-in, and a police and control-room dashboard
behind a sign-in. One codebase, one backend.

Tried and rejected on 23 December 2026: beige page, violet accent and strip, very heavy headline font,
moving-dots crowd drawing. Do not bring these back.

## Always true, in every design
- Green, yellow, orange and red mean crowd **risk** and nothing else, and the level is also written in words.
- Easy before beautiful: plain dashboards, big buttons, direct words. No 3D or decoration.
- Colours and fonts live only in `frontend/src/styles/tokens.css`.
- Every text comes from `frontend/src/i18n/` in English (default), Hindi and Marathi.
- Text contrast meets WCAG AA, buttons are at least 44 px high, and the keyboard works.
- SIMULATED, REPLAY and "No data" labels are always visible.
