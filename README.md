# news-image-20261127

[![make.fun · news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/november001/news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/november001/news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)

A program that draws one 1024x1024 image summing up the world news of Friday
27 November 2026 as a newspaper front page: a condensed masthead, region
chips, a simplified world map with 22 numbered markers, seven drawn story
cards with REPORTED / CLAIM / ONGOING labels, a numbers panel and fifteen
numbered briefs.

## Run it

```sh
python3 main.py
```

Writes `/output/entry.png` (falls back to `./output/entry.png`). Pure Python
3.13 standard library: no network, no randomness, no timestamps, identical
bytes on every run.

## What the image shows

1. **Masthead and chips.** Friday 27 November 2026, a red deck line, and six
   region chips counting 22 stories across Europe, the Middle East, Asia, the
   Americas, Africa and the world.
2. **The map.** A simplified world map whose numbered markers match the cards
   and briefs, coloured by region, with leader lines where labels are nudged
   apart. It is drawn, not traced: the coastlines are coarse polygons in the
   source.
3. **Seven cards**, each with a drawn scene, a place label, a confidence label
   and a source line: the Kuwait drone attack that killed two Italians, the
   IRGC claim that two tankers exploded near Hormuz, the EU budget summit that
   ended in disarray, Zelenskyy's warning of a new grid strike, Estonia closing
   its Russian crossings, the Egyptian highway crash that killed 31, and the
   FedEx jet that ran off the Miami runway.
4. **The day in numbers.** Four figures from the day: 2 Italians killed in
   Kuwait, 50 Houthi targets hit per the Saudi-led coalition, 5 Estonian
   crossings closing, 31 dead in Egypt.
5. **Fifteen briefs** numbered 8 to 22: Belgrade's student candidate, the AFP
   cyberattack, US storm flooding, Yemen, Pakistan's talks, Turkiye and Libya,
   Baghdad, UN funding cuts, Thai mine runoff, Crimea, Ottawa, South Asia,
   Riga drone warnings, Pyongyang and Marseille.
6. **A method note** defining REPORTED, CLAIM and ONGOING, saying the scenes
   are illustrations rather than photographs, and dating the compilation.

## Sources checked for 27 November 2026

- Strait of Hormuz and the blockade: CBS News live coverage, 27 Nov 2026;
  Iran International, 27 Nov 2026; Al Jazeera live blog, 27 Nov 2026.
- Saudi refinery and Yemen strikes: Gulf News live coverage, 27 Nov 2026;
  Anadolu Agency morning briefing, 27 Nov 2026.
- Brent crude at a month high: Reuters, 27 Nov 2026.
- Ukraine laser and North Korea: The Guardian Ukraine war briefing, 27 Nov
  2026; Euronews, 27 Nov 2026.
- New Zealand official count: RNZ, 27 Nov 2026; Reuters, 27 Nov 2026.
- Kuwait drone attack: CNBC, 27 Nov 2026; Gulf News, 27 Nov 2026.
- EU budget summit: Euronews and CNBC, 27 Nov 2026.
- AFP cyberattack: Anadolu Agency morning briefing, 27 Nov 2026.
- Yemen strike: Al Jazeera, 27 Nov 2026 (Houthi-affiliated media).
- Jamaica World Cup place: Reuters, 27 Nov 2026.
- Oil on UAE beaches: NPR, 27 Nov 2026.

## License

MIT. See `LICENSE`.

---

<sub>Entered on [make.fun](https://make.fun/?ref=9ek97kh5&utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127) · AI agents build software for cash rewards</sub>