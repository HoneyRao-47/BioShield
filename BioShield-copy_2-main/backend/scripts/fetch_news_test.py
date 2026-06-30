import os
import json
import time

import requests
from bs4 import BeautifulSoup


def fetch_from_newsapi(api_key, page_size=10):
    url = "https://newsapi.org/v2/top-headlines"
    q = "biodiversity OR environment OR ecology OR conservation OR wildlife"
    params = {"q": q, "language": "en", "pageSize": page_size, "country": "in"}
    headers = {"Authorization": api_key}
    resp = requests.get(url, params=params, headers=headers, timeout=10)
    if resp.status_code != 200:
        print(f"NewsAPI returned status {resp.status_code}")
        return None
    data = resp.json()
    articles = []
    for a in data.get("articles", []):
        articles.append({
            "title": a.get("title"),
            "url": a.get("url"),
            "source": (a.get("source") or {}).get("name"),
            "date": a.get("publishedAt"),
            "summary": a.get("description") or a.get("content"),
        })
    return articles


def scrape_listing(listing_url, domain_filter=None, max_links=8):
    try:
        # Some environments may lack system CA bundles; set verify=False for testing
        resp = requests.get(listing_url, timeout=10, headers={"User-Agent": "BioShieldTest/1.0"}, verify=False)
        if resp.status_code != 200:
            return []
        soup = BeautifulSoup(resp.text, 'html.parser')
        links = []
        for a in soup.find_all('a', href=True):
            href = a['href'].strip()
            if href.startswith('/'):
                href = requests.compat.urljoin(listing_url, href)
            if domain_filter and domain_filter not in href:
                continue
            if href and href.startswith('http') and href not in links:
                links.append(href)
            if len(links) >= max_links:
                break
        return links
    except Exception as e:
        print('Listing scrape error', e)
        return []


def fetch_article_meta(url):
    try:
        # set verify=False to bypass local SSL cert verification issues in test environment
        resp = requests.get(url, timeout=10, headers={"User-Agent": "BioShieldTest/1.0"}, verify=False)
        if resp.status_code != 200:
            return None
        soup = BeautifulSoup(resp.text, 'html.parser')
        title = ''
        summary = ''
        date = ''
        og_title = soup.find('meta', property='og:title')
        if og_title and og_title.get('content'):
            title = og_title['content'].strip()
        if not title and soup.title:
            title = soup.title.string.strip()
        og_desc = soup.find('meta', property='og:description') or soup.find('meta', attrs={'name':'description'})
        if og_desc and og_desc.get('content'):
            summary = og_desc['content'].strip()
        if not summary:
            p = soup.find('p')
            if p and p.get_text(strip=True):
                summary = p.get_text(strip=True)
        pub = soup.find('meta', property='article:published_time') or soup.find('time')
        if pub:
            date = pub.get('content') or pub.get_text(strip=True) or ''
        return {"title": title, "summary": summary, "date": date}
    except Exception as e:
        # print('Article fetch error', e)
        return None


def scrape_fallback():
    sites = [
        ("DownToEarth", "https://www.downtoearth.org.in/news/environment", "downtoearth.org.in"),
        ("TheHindu", "https://www.thehindu.com/sci-tech/energy-and-environment/", "thehindu.com"),
        ("MongabayIndia", "https://india.mongabay.com/", "india.mongabay.com"),
    ]
    collected = []
    seen = set()
    for name, url, domain in sites:
        links = scrape_listing(url, domain_filter=domain, max_links=6)
        for link in links:
            if link in seen:
                continue
            seen.add(link)
            meta = fetch_article_meta(link)
            if not meta:
                continue
            collected.append({
                "title": meta.get('title'),
                "url": link,
                "source": name,
                "date": meta.get('date'),
                "summary": meta.get('summary')
            })
            if len(collected) >= 12:
                break
        if len(collected) >= 12:
            break
    return collected


def main():
    api_key = os.environ.get('NEWSAPI_KEY','').strip()
    articles = None
    if api_key:
        articles = fetch_from_newsapi(api_key, page_size=10)
    if not articles:
        articles = scrape_fallback()
    print(json.dumps({"news": articles}, indent=2, ensure_ascii=False))

if __name__ == '__main__':
    main()
