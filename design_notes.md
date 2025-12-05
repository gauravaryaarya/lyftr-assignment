# Design Notes

## Static vs JS Fallback
- Strategy: We use a "Quality Heuristic" approach. The scraper initially attempts a fast static fetch using `httpx`.
- Fallback Trigger: If the static fetch results in low text content (< 500 characters) or fails to find meaningful sections, we assume the page is client-side rendered (CSR). We then switch to `Playwright` to execute JavaScript.

## Wait Strategy for JS
- [x] Network idle
- [x] Fixed sleep
- [ ] Wait for selectors
- Details: We use `domcontentloaded` for the initial load. For interactions (scrolls/clicks), we use a hybrid approach: a fixed sleep of 1-2 seconds to allow animations to complete, combined with `page.wait_for_load_state("networkidle")` implicitly during specific actions to ensure data is fetched.

## Click & Scroll Strategy
- Click flows implemented: We target generic "Load More" / "Show More" buttons using CSS text selectors. We also close common cookie consent popups to prevent obscuring content.
- Scroll / pagination approach: We implement a loop that executes 3 times ($Depth \ge 3$). In each iteration, we scroll to the bottom of the document body and attempt to click "Load More" buttons.
- Stop conditions: The loop terminates after 3 iterations or if a timeout occurs.

## Section Grouping & Labels
- How you group DOM into sections: We prioritize semantic HTML5 tags (`<main>`, `<section>`, `<article>`). If these are insufficient, we inspect the hierarchy of Headers (`H1`-`H3`) and group sibling content under them.
- How you derive section `type` and `label`: Types are mapped from HTML tags (e.g., `<nav>` -> "nav"). Labels are derived from the first Header found within the section. If no header exists, we use the first 30 characters of the text content.

## Noise Filtering & Truncation
- What you filter out: `<script>`, `<style>`, `<noscript>`, and `<svg>` tags are removed from the DOM before parsing. We also actively click to close "cookie" and "modal" overlays during the Playwright phase.
- How you truncate `rawHtml` and set `truncated`: `rawHtml` is sliced to `MAX_RAW_HTML_CHARS` (1000). If the string length exceeds this, `truncated` is set to `True`.