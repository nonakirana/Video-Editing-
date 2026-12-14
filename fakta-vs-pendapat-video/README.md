# Fakta vs Pendapat: Barakah Homes talking-head edit

Raw clip: `IMG_1583.mp4` (90s, phone, portrait). Output: `barakah-fakta-vs-pendapat.mp4` (1080x1920, 30fps, ~93s with end card, audio at -14 LUFS for Reels/TikTok).

## Look
Barakah Homes palette (same as the recruitment carousel): navy `#1B2A3F`, gold `#A47A3C` / light gold `#D6AC68`, cream `#F6F1E8`.
Serif headlines (brand wordmark feel) with Inter for labels. Brand bug top-left, gold progress bar at the bottom, logo end card.

## Graphics, following his points
| Time | His point | Graphic |
|---|---|---|
| 0–7s | Positif atau negatif, semua pendapat | Hook card: "Semuanya cuma PENDAPAT." |
| 8–14s | Hanya 2 fakta: malam/siang, hidup/mati | Big "2 FAKTA" + moon/sun and heartbeat/flatline tiles |
| 14–23s | Mall di Dubai nyalakan lampu, tapi malam tetap malam | Night skyline with windows lighting up under the moon |
| 24–39s | Gajah besar, semut kecil, mati tetap mati | GAJAH vs tiny "semut", heartbeat goes flat |
| 39–53s | The rest is perspective… all opinions | Opinion chips → "ALL OPINIONS" stamp |
| 54–61s | Decide who to listen to / be mentored by: follow | Filter funnel → "FOLLOW." stamp |
| 63–74s | Opinions cloud your mind → noise → esteem | 4-step downward chain, "NOISE" shakes |
| 74–80s | Move forward, wake up, do what's right | Gold checklist |
| 81–90s | For those who just joined: don't question your life choices | Quote card, then end card |

Effects: colour grade, vignette, slow push-in plus punch-in zooms on key beats, gold flash on section changes, captions with gold keywords.

## Rebuild
```
python3 make_video.py /path/to/IMG_1583.mp4            # full render
python3 make_video.py /path/to/IMG_1583.mp4 OUT_DIR --stills --preview 50 51   # check a moment
```
Captions live in `captions.json` (start, end, text, highlighted keywords). Fix wording there and re-render.
