# Carousel: "I was hungry" (first full year in real estate)

7-slide Instagram carousel for Nona Kirana / Barakah Homes Realty: the hungry first full year in real estate, giving up a childhood dream of being a DJ, 18-hour days with the kids at the playground, and the leap of faith that turned out to be the best decision in 12 years.

Same social-card design as `humble-carousel/` and `purpose-carousel/` in Barakah Homes navy, gold and cream: profile row with Instagram glyph and the Barakah Homes logo mark, rounded photo card, headline mixing Inter Display with gold cursive words (Dancing Script), counter pill, Swipe arrow on the cover and the full logo on the last slide.

- `slides/01.png` … `slides/07.png` — ready to upload, 1080×1350.
- `caption.md` — caption, hashtags and posting notes.
- `make_carousel.py` — regenerates the slides from `photos/` (`python3 make_carousel.py`).
- `photos/` — source photos, the studio portrait used for the avatar, and the Barakah Homes logo.
- `fonts/` — Dancing Script and Great Vibes (SIL Open Font License).
- `storyboard.png` — contact sheet of all seven slides.
- `barakah-hungry-carousel.zip` — the seven slides zipped.

The previous agency's logos on the award photos are pixelated, blurred and feathered before cropping (`BLUR_AUG`, `BLUR_JUNE`, `BLUR_TOP50` boxes, `blur=` argument).

## Slide order

| # | Headline | Accent line | Photo |
|---|----------|-------------|-------|
| 01 | My first full year in real estate, I was *hungry.* | Here's what it took. | August 2015 award, logos blurred |
| 02 | I gave up my childhood dream of being a *DJ.* | To enter something **foreign and scary.** | Radio studio |
| 03 | I was winning *awards.* | I was **determined** to change our lives. | June 2015 award, logos blurred |
| 04 | I worked *18 hours* a day. | My kids were always **at the playground** while I ran viewings. | Playground, kids on the plane ride |
| 05 | I wanted out of the *rat race.* | I was **hungry.** | Playground, the boys in green |
| 06 | Sometimes in life we need to take that *leap of faith* | to make things **happen.** | Top 50 award stage, logo blurred |
| 07 | 12 years on, this is the *best decision* ever. | What's your **leap of faith?** | Top Producer stage photo, with Barakah Homes logo |

Markup in the headline strings: `*word*` = cursive, `**word**` = bold, `\n` = forced line break.
