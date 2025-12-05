# lyftr-assignment

A FastAPI-based web scraper that handles both static and dynamic (JS-rendered) websites, extracts structured content into JSON, and provides a clean frontend viewer.

## Architecture
<img width="317" height="765" alt="Screenshot 2025-12-06 at 2 07 21 AM" src="https://github.com/user-attachments/assets/5f9dbe63-3102-4e0b-a0a0-530864729d80" />

NOTE: design_notes.md: Documents the technical strategy for the static-vs-dynamic fallback, wait times, noise filtering, and section grouping.

## Project Structure

```text
lyftr-assignment/
├── app/
│   ├── main.py          # FastAPI entry point & routes
│   ├── models.py        # Pydantic models (Strict JSON Schema)
│   ├── scraper.py       # Core logic: Static + Playwright engine
│   └── templates/       
│       └── index.html   # Bootstrap UI for testing
├── run.sh               # One-click setup & execution script
├── requirements.txt     # Python dependencies
├── design_notes.md      # Technical decisions & heuristics
└── capabilities.json    # Feature support flags
```

## Setup & Run

The project includes a `run.sh` script that handles environment setup, dependency installation, and server startup.

```bash
chmod +x run.sh
./run.sh
```

## Note: 
The script will automatically install Playwright browsers (chromium) needed for dynamic scraping.

The server will start at: http://localhost:8000

## Tested URLs
I have tested the scraper against the following primary URLs:

1) https://en.wikipedia.org/wiki/Artificial_intelligence

Type: Static

Result: Successfully extracts sections based on H2/H3 headers. Fast execution via httpx.


2) https://vercel.com/

Type: JS-Heavy / Marketing

Result: Triggers Playwright fallback. Successfully renders the page and extracts content obscured from the initial static HTML.


3) https://news.ycombinator.com/

Type: Pagination

Result: Detects pagination structure. The interactions array reflects visited pages.

## Features
1. Hybrid Engine: 
Automatically switches between Static (speed) and Dynamic (Playwright) based on content density.
2. Interactions: 
Handles infinite scrolling and "Load More" buttons to a depth of 3.
3. Structured Output:
Strictly adheres to the required JSON schema.
4. Frontend: 
Visualizes the JSON hierarchy and allows full downloads.

## Limitations
Authentication: Does not handle pages behind login screens.

## ScreenShots
<img width="1470" height="883" alt="Screenshot 2025-12-06 at 2 14 19 AM" src="https://github.com/user-attachments/assets/cc9bb066-7407-433c-864b-302de7b8295c" />
<img width="835" height="447" alt="Screenshot 2025-12-06 at 2 14 52 AM" src="https://github.com/user-attachments/assets/777ef654-5ee9-4e1a-94ee-3eacc93de370" />
<img width="1470" height="956" alt="Screenshot 2025-12-06 at 2 15 38 AM" src="https://github.com/user-attachments/assets/e2911391-d26f-4562-8078-1ba37f795e50" />
