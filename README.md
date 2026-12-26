# Rivendell (Imladris)

A paired **Light & Dark** Antigravity UI theme set in the hidden autumn valley of Rivendell — warm alabaster parchment and burnished leaf-gold by day, moonlit silver-indigo and crystal lantern glow by night, backed by photorealistic matte-painting SVG wallpapers.

| Light Mode | Dark Mode |
| :---: | :---: |
| ![Rivendell — Light](docs/preview-light.jpg) | ![Rivendell — Dark](docs/preview-dark.jpg) |

*Static previews — inside Antigravity, waterfalls mist up from the gorge, autumn leaves drift on the breeze, crystal lanterns glow softly after dark, and every now and then a lone elven rider crosses the high stone bridge.*

## What's Inside

- **Light Mode (`rivendell-light`)** — Warm alabaster parchment (`#f0e9dd`), deep cedar ink (`#211a14`), burnished autumn-bronze primary (`#804914`), river-teal links (`#14596e`), and evergreen sage accents (`#235e3a`).
  - Shimmering animated waterfalls with rising gorge mist across all four cascades.
  - Warm golden autumn leaves drifting lazily down through the valley breeze.
  - Sunlit turquoise river shimmer far below the bridge.
- **Dark Mode (`rivendell-dark`)** — Deep moonlit twilight-indigo (`#0e1019`), pale silver-white text (`#e7eaf2`), elven-gold primary (`#e6b45c`), starlight-cyan links (`#84c2e6`), and asynchronously glowing warm crystal lanterns tucked into the cliffside pavilions, arches, and bridge towers.
  - Cloudless starlit night sky with twinkling stars, a soft silver moon halo, and moonlit river shimmer below the bridge.
- **Bonus (Home, Both Modes):** Every once in a while, a tiny distant elven rider crosses the high curved stone bridge spanning the gorge. Chat surfaces use a calmer profile with reduced particle density for distraction-free reading.

All color pairs pass WCAG 2.1 contrast checks automatically, all four SVGs stay under the `400 KiB` budget (zero JS), and `@media (prefers-reduced-motion: reduce)` pauses every animation cleanly.

## How to Install

### Option 1: From a Release Zip (Easiest)

1. Download `rivendell-theme.zip` from the [Releases](https://github.com/devicenul/rivendell-agy-theme/releases) page — or if you'd like all nine Middle-earth realms together, grab the all-in-one [Middle-earth Theme Bundle (`devicenul/lotr-agy-theme`)](https://github.com/devicenul/lotr-agy-theme).
2. Unzip it into your Antigravity plugins folder so you end up with:
   ```text
   ~/.gemini/config/plugins/rivendell/
     plugin.json
     README.md
     themes/
       rivendell-light.json
       rivendell-dark.json
     assets/
       rivendell-light-home.svg
       rivendell-light-chat.svg
       rivendell-dark-home.svg
       rivendell-dark-chat.svg
   ```

### Option 2: Straight from This Repo

```bash
git clone https://github.com/devicenul/rivendell-agy-theme.git
mkdir -p ~/.gemini/config/plugins/rivendell
cp -r rivendell-agy-theme/{plugin.json,README.md,themes,assets} ~/.gemini/config/plugins/rivendell/
```

## Applying & Reverting

- **Apply:** Open **Plugins** in Antigravity, enable **Rivendell**, and click **Apply** on the theme card (or select **Rivendell** under **Settings > Appearance > Preset**). Open **New chat** (Home) or any conversation to preview both Light and Dark backdrops.
- **Revert:** Switch back to `Default` under **Settings > Appearance > Preset**, or disable/delete `~/.gemini/config/plugins/rivendell/`.

## Tweaking & Rebuilding

Built deterministically with stdlib Python 3:

```bash
python3 -B tools/generate.py
```

Regenerates both theme JSONs and all four animated SVGs while enforcing WCAG contrast, XML well-formedness, and the `<= 400 KiB` SVG budget (identical to [CI](.github/workflows/build.yml)).
