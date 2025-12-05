import httpx
from bs4 import BeautifulSoup, Tag, Comment
from playwright.async_api import async_playwright, Page
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse
from app.models import (
    ScrapeResult, MetaData, Section, SectionContent, 
    Interactions, ErrorLog, Link, Image
)
import uuid

# Configuration
MAX_RAW_HTML_CHARS = 1000
SCROLL_DEPTH_TARGET = 3
TIMEOUT_SECONDS = 30

class Scraper:
    def __init__(self, url: str):
        self.url = url
        self.errors = []
        self.interactions = Interactions(clicks=[], scrolls=0, pages=[url])
        self.visited_urls = set([url])

    async def scrape(self) -> ScrapeResult:
        # 1. Try Static Scrape
        try:
            static_data = await self._scrape_static()
            if self._is_sufficient(static_data):
                return static_data
        except Exception as e:
            self.errors.append(ErrorLog(message=str(e), phase="static_fetch"))

        # 2. Fallback to Dynamic Scrape
        return await self._scrape_dynamic()

    def _is_sufficient(self, result: ScrapeResult) -> bool:
        # 1. Check text density (Original check)
        total_text = sum(len(s.content.text) for s in result.sections)
        if total_text < 500:
            return False

        # 2. NEW: Check for "Pagination Triggers" in static links.
        # If we see "More" or "Load More" links, we force Dynamic Scraping
        # so we can actually click them.
        pagination_triggers = ["more", "load more", "show more", "next page", "next"]
        
        for section in result.sections:
            for link in section.content.links:
                if link.text.lower().strip() in pagination_triggers:
                    # Found a "More" button -> Static is NOT sufficient, we need Playwright!
                    return False
        
        return True

    async def _scrape_static(self) -> ScrapeResult:
        async with httpx.AsyncClient(follow_redirects=True, timeout=TIMEOUT_SECONDS) as client:
            resp = await client.get(self.url)
            resp.raise_for_status()
            
        soup = BeautifulSoup(resp.text, "html.parser")
        return self._parse_soup(soup, "static")

    async def _scrape_dynamic(self) -> ScrapeResult:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)")
            page = await context.new_page()

            try:
                # Navigate
                await page.goto(self.url, timeout=TIMEOUT_SECONDS * 1000, wait_until="domcontentloaded")
                
                # Interaction: Handle Cookie Banners (Noise Filtering)
                await self._handle_overlays(page)

                # Interaction: Scrolls & Pagination (Depth >= 3)
                await self._perform_interactions(page)

                # Extraction
                content = await page.content()
                soup = BeautifulSoup(content, "html.parser")
                return self._parse_soup(soup, "dynamic")
            
            except Exception as e:
                self.errors.append(ErrorLog(message=str(e), phase="dynamic_render"))
                # Return partial if possible, else re-raise
                raise e
            finally:
                await browser.close()

    async def _handle_overlays(self, page: Page):
        # Common selectors for cookie/modal close buttons
        selectors = [
            "button[id*='cookie']", "button[class*='cookie']", 
            "div[class*='cookie'] button", "[aria-label*='close']",
            ".modal-close", ".popup-close"
        ]
        for sel in selectors:
            try:
                if await page.is_visible(sel):
                    await page.click(sel, timeout=2000)
            except:
                pass

    async def _perform_interactions(self, page: Page):
        # Expanded selectors to catch <a> tags (like Hacker News) and buttons
        load_more_selectors = [
            "a.morelink",                # Specific for Hacker News
            "button:has-text('Load more')",
            "button:has-text('Show more')",
            "a:has-text('More')",        # Generic "More" link
            "a:has-text('Load more')",
            "[data-testid='load-more']",
            ".load-more"
        ]
        
        for i in range(SCROLL_DEPTH_TARGET):
            # 1. Scroll to bottom
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await page.wait_for_timeout(1000)
            self.interactions.scrolls += 1
            
            # 2. Try to Click "Load More" / "Next"
            clicked = False
            for sel in load_more_selectors:
                if await page.is_visible(sel):
                    try:
                        # scroll into view first
                        await page.locator(sel).first.scroll_into_view_if_needed()
                        await page.click(sel, timeout=2000)
                        
                        self.interactions.clicks.append(sel)
                        # Wait for navigation or network idle
                        await page.wait_for_load_state("domcontentloaded")
                        await page.wait_for_timeout(2000) 
                        clicked = True
                        break # Stop checking selectors if we clicked one
                    except:
                        pass
            
            # 3. Record new URL (Pagination)
            # We strip the trailing slash to avoid duplicate detection issues
            current_url = page.url.rstrip('/')
            if current_url not in self.visited_urls:
                self.visited_urls.add(current_url)
                self.interactions.pages.append(page.url)

    def _parse_soup(self, soup: BeautifulSoup, source_type: str) -> ScrapeResult:
        # Cleanup
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.decompose()

        # Meta extraction
        title = soup.title.string if soup.title else ""
        desc_tag = soup.find("meta", attrs={"name": "description"})
        desc = desc_tag["content"] if desc_tag else ""
        lang = soup.html.get("lang", "en")
        canon_tag = soup.find("link", attrs={"rel": "canonical"})
        canonical = canon_tag["href"] if canon_tag else None

        # Sectioning Logic
        sections = []
        # Priority 1: Semantic Sections
        elements = soup.find_all(['header', 'nav', 'main', 'section', 'footer', 'article'])
        
        # Priority 2: If few semantic tags, slice by Headings (H1-H3)
        if len(elements) < 3:
            # Flatten structure logic could go here, but for MVP we stick to standard block elements
            elements = soup.find_all(['div', 'section', 'article'])

        # Filter small elements to reduce noise
        valid_elements = [el for el in elements if len(el.get_text(strip=True)) > 50]

        for idx, el in enumerate(valid_elements):
            sec = self._extract_section_data(el, idx)
            sections.append(sec)

        # Fallback if no sections found
        if not sections:
            sections.append(self._extract_section_data(soup.body, 0))

        return ScrapeResult(
            url=self.url,
            scrapedAt=datetime.now(timezone.utc).isoformat(),
            meta=MetaData(title=title or "", description=desc or "", language=lang or "en", canonical=canonical),
            sections=sections,
            interactions=self.interactions,
            errors=self.errors
        )

    def _extract_section_data(self, element: Tag, idx: int) -> Section:
        # Determine Label & Type
        tag_name = element.name
        sec_type = "section"
        if tag_name in ['nav', 'footer', 'header']:
            sec_type = tag_name
        
        # Content Extraction
        headings = [h.get_text(strip=True) for h in element.find_all(['h1', 'h2', 'h3', 'h4'])]
        text = element.get_text(" ", strip=True)
        
        # Label derivation
        label = headings[0] if headings else (text[:30] + "..." if len(text) > 30 else "Section")
        
        # Links
        links = []
        for a in element.find_all('a', href=True):
            links.append(Link(
                text=a.get_text(strip=True), 
                href=urljoin(self.url, a['href'])
            ))

        # Images
        images = []
        for img in element.find_all('img', src=True):
            images.append(Image(
                src=urljoin(self.url, img['src']),
                alt=img.get('alt', '')
            ))

        # Raw HTML
        raw_html = str(element)
        truncated = len(raw_html) > MAX_RAW_HTML_CHARS
        if truncated:
            raw_html = raw_html[:MAX_RAW_HTML_CHARS] + "..."

        return Section(
            id=f"{sec_type}-{idx}-{uuid.uuid4().hex[:4]}",
            type=sec_type,
            label=label,
            sourceUrl=self.url,
            content=SectionContent(
                headings=headings,
                text=text,
                links=links,
                images=images,
                lists=[], # Could expand list parsing
                tables=[] 
            ),
            rawHtml=raw_html,
            truncated=truncated
        )