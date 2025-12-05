from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from app.models import ScrapeRequest, ScrapeResponse
from app.scraper import Scraper
import os

app = FastAPI(title="Lyftr Universal Scraper")

# Setup Templates
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

@app.get("/healthz")
async def health_check():
    return {"status": "ok"}

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/scrape", response_model=ScrapeResponse)
async def scrape_endpoint(payload: ScrapeRequest):
    if payload.url.scheme not in ['http', 'https']:
        raise HTTPException(status_code=400, detail="Only HTTP/HTTPS URLs are supported")
    
    scraper = Scraper(str(payload.url))
    result = await scraper.scrape()
    return ScrapeResponse(result=result)