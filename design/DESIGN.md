# Design

**On trial:** black page, white text, one teal accent for buttons and links only. Normal font sizes and
simple layouts. The team will send its own design later; until then screens stay plain and features come first.

Tried and rejected on 23 December 2026: beige page, violet accent and strip, very heavy headline font,
moving-dots crowd drawing. Do not bring these back.

## Always true, in every design
- Green, yellow, orange and red mean crowd **risk** and nothing else, and the level is also written in words.
- Easy before beautiful: plain dashboards, big buttons, direct words. No 3D or decoration.
- Colours and fonts live only in `frontend/src/styles/tokens.css`.
- Every text comes from `frontend/src/i18n/` in English (default), Hindi and Marathi.
- Text contrast meets WCAG AA, buttons are at least 44 px high, and the keyboard works.
- SIMULATED, REPLAY and "No data" labels are always visible.
