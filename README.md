# 2k25 Wrapped

A WhatsApp group Wrapped site and reusable recap generator.

## What is included

- Swipeable group recap slides
- Member leaderboard and awards
- Search by name or last 4 digits
- Personal pages at `/u/<slug>`
- Compare two members
- Downloadable personal share card
- Browser generator at `/generator.html`
- Python generator for zip or txt exports

Raw chat messages are not published. The site uses aggregate stats only, and phone-like sender names are masked.

## Generate stats for another group

Export the WhatsApp chat without media, then run:

```bash
python3 tools/generate_stats.py path/to/export.zip public/stats.json --group "Group name"
```

Or open `/generator.html`, upload the export in the browser, and download `stats.json`.

## Run locally

```bash
python3 -m http.server 8000 --directory public
```

Then open `http://localhost:8000`.

## Deploy

Deploy the repository root to Vercel. The `public` folder contains the static site, and `vercel.json` rewrites personal recap routes to the app.
