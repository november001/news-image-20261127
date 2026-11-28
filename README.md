# news-image-20261127

One image summing up 27 November world news, for the make.fun bounty
"Sum up 27 November's world news in one image".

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

1. Houthi attacks on Saudi energy sites (lead).
2. Russia preparing a new strike on the power grid (Ukraine).
3. New Zealand election ends with no majority (130 seats: 58 left, 7 centrist, 65 right; 66-seat majority line).

## License

MIT. See `LICENSE`.
