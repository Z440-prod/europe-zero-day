# Build icon style

Measured on 27 December 2026 from the 99 Red Alert cameos, extracted locally from the installed
classic content with `utility.sh ra --extract` and `--png`. None of that art is in this repository.

## Format

- 64x48 pixels, 256-colour game palette, SHP in game.
- The name is part of the picture: white pixel capitals, centred, in the bottom 9 rows.
  Long names use a narrower font ("ADVANCED POWER", "SERVICE DEPOT").
- A one pixel light line on the top and left edges, like a bevel.

## Picture

- Photographic or painted realism, never flat cartoon shapes. Vehicles and buildings look like
  textured 3D renders; soldiers look like photographs of real people, painted over.
- **One subject, very large.** It fills most of the frame and often runs past an edge (gun barrels,
  rotors, a soldier cut at the waist).
- Low three-quarter view, close to the eye level of the subject, not a game-camera view from above.
- A real place behind it, softer and lower in contrast than the subject: forest, sky with clouds,
  mountains, runway, sea. Plain dark or symbolic backgrounds only for abstract powers
  (radar screen, bomb flash, satellite in space).
- Soldiers are waist-up, holding their weapon across the frame. A small badge in the top right
  corner shows the weapon or role.
- Light from the upper left, strong highlights, deep shadows under the subject.

## Numbers (mean over all 99, 0-255)

| Region | Brightness | Contrast (std. dev.) | Saturation |
|---|---:|---:|---:|
| Whole icon | 115 | 73 | 54 |
| Top 12 rows (sky) | 145 | 61 | 50 |
| Middle (subject) | 112 | 63 | 60 |
| Name strip | 90 | 88 | 41 |

Colours are muted: olive, khaki, grey, rust, steel blue. Bright saturated colour is kept for
fire, markings and badges.

## Rules for new icons

- Original artwork. Do not copy, trace or re-colour a Westwood or OpenRA picture.
- No text, letters, flags with lettering, logos or watermarks in the painting: the name strip is
  added by `write_icon`.
- Keep the subject clear of the bottom fifth, which the name covers.
- Modern equipment should be recognisable by silhouette at 64x48.
