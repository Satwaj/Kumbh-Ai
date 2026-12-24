# Design

**Agreed with the team on 24 December 2026.** Every screen follows it.

## The idea
A walk to the ghat at Kumbh time: saffron sun, temple niches, marigold petals and real photographs of
Nashik. References from the team: Agrumea Farm (large elegant orange letters on cream), Heron AI (orange,
black and beige), MIA, and Satwaj's portfolio (floating menu, big colour blocks). Mood only, never copied.

## Colour (`frontend/src/styles/tokens.css`)
| Token | Value | Use |
| --- | --- | --- |
| `paper` / `card` / `sand` | `#FCF0DF` / `#FFFAF2` / `#F3DCBC` | page / panels / quiet buttons |
| `orange` | `#EA500F` | headlines and large blocks. Too light for small text |
| `deep` | `#C03A06` | main buttons, small orange text |
| `kumkum` | `#561813` | dark blocks, headings on cream |
| `marigold` | `#F7A51C` | petals, large numbers on kumkum |
| `ink` / `soft` | `#2A1410` / `#6A483B` | text / secondary text |

**Risk colours** (`low`, `moderate`, `high`, `critical`, `no-data`) are used only inside `LevelMark`, which
always adds bars and the word. This keeps "High" apart from the orange of the design.

## Type
**Gotu** for headlines and **Mukta** for text. Both come from Ek Type, are free, and are drawn for Devanagari and
Latin together, so Hindi and Marathi will look at home.

## Shapes and pictures
- Photos stand in an arch, like a temple niche. Blocks have large round corners. Buttons are pills.
- The crowd meter is a flight of ghat steps that fills from the bottom.
- Photos must be free to use, with the credit in `features/home/credits.json`. Prefer Nashik. No close-up
  portraits of private people.

## Motion
Once, when the page opens: the sun comes up and the arches rise. Petals fall behind the words. Nothing else
moves by itself, and nothing moves with "reduce motion" on.

## Two areas
- **Public app:** no sign-in, this look. English, Hindi and Marathi.
- **Police and control room** (`frontend/src/staff`): sign-in, English, the same colours but calm. Dark menu at the
  side, plain panels, small headings in Mukta, no arches or petals except around faces. Charts use one
  colour: a solid line for what was counted, dashes for the forecast.

## Always true
- Easy before beautiful: big buttons (44 px or more), direct words, WCAG AA contrast, keyboard use.
- SIMULATED, REPLAY and "No data" labels are always visible.

## Tried and rejected
Violet accent and strip, very heavy headline font, moving-dots crowd drawing, plain black page.
