"""
Public newspaper article endpoints. No authentication required.
"""

from fastapi import APIRouter, HTTPException

from utils.articles_data import ARTICLES

router = APIRouter(prefix="/api/v1/articles", tags=["articles"])


@router.get("")
async def list_articles():
    """Return all newspaper articles (public facade)."""
    # Return summaries without full content for the listing page
    return [
        {
            "id": a["id"],
            "title": a["title"],
            "subtitle": a["subtitle"],
            "author": a["author"],
            "date": a["date"],
            "category": a["category"],
            "summary": a["summary"],
        }
        for a in ARTICLES
    ]


@router.get("/{article_id}")
async def get_article(article_id: str):
    """Return a single article with full content."""
    for article in ARTICLES:
        if article["id"] == article_id:
            return article

    raise HTTPException(status_code=404, detail="Article not found")
