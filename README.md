# lyftr-assignment

A FastAPI-based web scraper that handles both static and dynamic (JS-rendered) websites, extracts structured content into JSON, and provides a clean frontend viewer.

## Setup & Run

The project includes a `run.sh` script that handles environment setup, dependency installation, and server startup.

```bash
chmod +x run.sh
./run.sh
```

### Note: 
The script will automatically install Playwright browsers (chromium) needed for dynamic scraping.

The server will start at: http://localhost:8000

### Tested URLs
I have tested the scraper against the following primary URLs:

https://en.wikipedia.org/wiki/Artificial_intelligence
Type: Static
Result: Successfully extracts sections based on H2/H3 headers. Fast execution via httpx.

https://vercel.com/
Type: JS-Heavy / Marketing
Result: Triggers Playwright fallback. Successfully renders the page and extracts content obscured from the initial static HTML.

https://news.ycombinator.com/
Type: Pagination
Result: Detects pagination structure. The interactions array reflects visited pages.

### Features
Hybrid Engine: Automatically switches between Static (speed) and Dynamic (Playwright) based on content density.
Interactions: Handles infinite scrolling and "Load More" buttons to a depth of 3.
Structured Output: Strictly adheres to the required JSON schema.
Frontend: Visualizes the JSON hierarchy and allows full downloads.

### Limitations
Authentication: Does not handle pages behind login screens.