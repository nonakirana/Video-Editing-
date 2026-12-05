# Carousel: "Our Paris story"

6-slide Instagram carousel for Nona Kirana / Barakah Homes Realty: the honeymoon the couple was too broke to take, finally making it to Paris six years into their marriage, finding it dirty, smelly and rusty, and realising the company and the journey were what made it worth it. Nona was six months pregnant with her only daughter and skipped the company's yearly awards to be there for Encik Hisham's birthday.

Same social-card design as the other carousels in Barakah Homes navy, gold and cream: profile row with Instagram glyph and the Barakah Homes logo mark, rounded photo card, headline mixing Inter Display with gold cursive words (Dancing Script), counter pill, Swipe arrow on the cover and the full logo on the last slide. This one adds a short supporting paragraph under each headline (`body=` argument).

- `slides/01.png` … `slides/06.png` — ready to upload, 1080×1350.
- `caption.md` — longer reflective caption, hashtags and posting notes.
- `make_carousel.py` — regenerates the slides from `photos/` (`python3 make_carousel.py`).
- `photos/` — the five Paris photos, the studio portrait used for the avatar, and the Barakah Homes logo.
- `fonts/` — Dancing Script and Great Vibes (SIL Open Font License).
- `storyboard.png` — contact sheet of all six slides.
- `barakah-paris-carousel.zip` — the six slides zipped.

## Slide order

| # | Headline | Accent line | Photo |
|---|----------|-------------|-------|
| 01 | We always dreamed of Paris for our *honeymoon.* | But we were too **broke** to go. | Bench under the Eiffel Tower |
| 02 | Six years into our marriage, we *finally made it.* | Our dream came **true.** | Arc de Triomphe at night |
| 03 | Then we met the real *Paris.* | Dirty, smelly and **rusty.** | Nona on the tower platform |
| 04 | We laughed so *hard.* | It was the **company** and the journey that made it worth it. | Selfie under the tower |
| 05 | I was *six months pregnant* with my only daughter. | And I **missed** my company's yearly awards. | View from the tower |
| 06 | Our dream came *true.* | Paris was definitely not what we expected. *Haha.* Did we tell you we got robbed as well? That's another story for another day. The point is, we kept going for our dreams. To continue to be alongside each other while pursuing what we've always dreamed of. **What's your dream?** | Bench, tight crop, with Barakah Homes logo |

Markup in the headline strings: `*word*` = cursive, `**word**` = bold, `\n` = forced line break.
