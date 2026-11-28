# news-image-20261127

One image summing up the world news of Friday 27 November 2026, for the
make.fun bounty "Sum up 27 November's world news in one image".

## Run

    python3 main.py

Writes one 1024x1024 PNG to `/output/entry.png`. If `/output` cannot be
created or written, it falls back to `./output/entry.png`.

## Design

- Pure Python 3.13 standard library (`zlib`, `struct`, `math`, `os`).
- The PNG is drawn pixel by pixel in code; no randomness, no timestamps, no
  network access. Repeated runs produce identical bytes.
- All news content is static data in `main.py`.
- Text uses a 5x7 bitmap font defined in the code.

## Stories shown

1. **Lead - the Strait of Hormuz stays shut.** Iran says the waterway remains
   closed while the US naval blockade of Iranian ports holds; a tanker is
   shown hit by a mine. Supporting line in the panel: a Saudi refinery is hit
   and the Saudi-led coalition strikes 50 Houthi targets in Yemen.
2. **Ukraine.** Kyiv tests a laser weapon against drones while North Korea
   halts arms shipments to Russia; Russia prepares a new strike on the power
   grid.
3. **New Zealand.** The official election count leaves a hung parliament:
   65 seats for the right bloc, 58 for the left, 7 centrist seats deciding,
   66 needed to govern.
4. **Footer.** A Kuwait drone attack kills two Italians, the EU budget summit
   ends in disarray, and Agence France-Presse is hit by a cyberattack.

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

## License

MIT. See `LICENSE`.