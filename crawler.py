import math
import re
import sys
import time
from collections import Counter, deque
from urllib.parse import urljoin, urldefrag, urlparse

import requests
from bs4 import BeautifulSoup
from nltk.stem import PorterStemmer
from pymongo import MongoClient

SEED_URL = "https://www.cpp.edu/cba/international-business-marketing/index.shtml"
NUM_TARGETS = 13

HEADERS = {"User-Agent": "CS4250-Crawler"}
TIMEOUT = 10    # seconds
DELAY = 0.5     # seconds between requests

DB_NAME = "cpp"
PAGE_SIZE = 5   # results per page
HEADER_LABELS = {"email", "phone", "office location", "office hours"}
STOPWORDS = set("a an and are as at be by for from has have in is it its of on or that the this to was were will with".split())
stemmer = PorterStemmer()

def getDB():
    return MongoClient("localhost", 27017)[DB_NAME]
    
def fetchHTML(url):
    try: 
        response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    except requests.exceptions.RequestException: 
        return None

    if response.status_code != 200:
        return None

    if "text/html" not in response.headers.get("Content-Type", ""):
        return None

    time.sleep(DELAY)

    return response.text

def extractLinks(html, url):
    soup = BeautifulSoup(html, "html.parser")
    links = []
    department = urlparse(SEED_URL).path.rsplit("/", 1)[0] # "/cba/international-business-marketing"
    host = urlparse(SEED_URL).hostname # "www.cpp.edu"

    anchors = soup.find_all("a", href=True)
    for anchor in anchors:
        absoluteURL = urljoin(url, anchor["href"])
        absoluteURL = urldefrag(absoluteURL)[0]
        link = urlparse(absoluteURL)

        if not link.path.endswith((".shtml", ".html")): continue 
        if link.hostname == host and (link.path.startswith(department + "/") or link.path.startswith("/faculty/")):
            if absoluteURL not in links:
                links.append(absoluteURL)

    return links

def target_page(html):
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True).lower()
    headings = [h.get_text(" ", strip=True).lower() for h in soup.find_all(["h2", "h3"])]

    return (soup.h1 is not None and 
            "international business" in text and
            "college of business administration" in text and
            "email" in headings and "office location" in headings)

def extractFacultyName(html):
    soup = BeautifulSoup(html, "html.parser")
    return soup.h1.get_text(" ", strip=True) if soup.h1 else None

def extractContent(html):
    """Searchable text only: everything except the name and the default header block."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "nav", "header", "footer"]):
        tag.decompose()
    if soup.h1: soup.h1.decompose()
    for h in soup.find_all(["h2", "h3"]):
        box = h.parent
        if h.get_text(" ", strip=True).lower() in HEADER_LABELS and len(box.get_text(" ", strip=True)) < 200:
            box.decompose()
    return soup.get_text(" ", strip=True)

def tokenize(text):
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [stemmer.stem(t) for t in tokens if t not in STOPWORDS]

def indexDocument(db, docId, content):
    positions = {}
    for pos, term in enumerate(tokenize(content)):
        positions.setdefault(term, []).append(pos)
    for term, pos in positions.items():
        db.inverted_index.update_one(
            {"term": term},
            {"$push": {"postings": {"docId": docId, "tf": len(pos), "positions": pos}}},
            upsert=True)

def storePage(url, facultyName, html, db=None):
    db = db if db is not None else getDB()
    db.pages.insert_one({"url": url, "facultyName": facultyName, "html": html})  # every crawled page
    if facultyName is None: return
    docId = db.documents.count_documents({}) + 1
    content = extractContent(html)
    db.documents.insert_one({"_id": docId, "url": url, "facultyName": facultyName, "content": content})
    indexDocument(db, docId, content)

def resetDB(db):
    for name in ("pages", "documents", "inverted_index"):
        db[name].drop()

def computeDocNorms(db):
    """After crawling: store each document's tf-idf vector length so cosine can be computed at query time."""
    N = db.documents.count_documents({})
    sq = Counter()
    for entry in db.inverted_index.find():
        idf = inverseDocumentFrequency(N, len(entry["postings"]))
        for p in entry["postings"]:
            sq[p["docId"]] += ((1 + math.log10(p["tf"])) * idf) ** 2
    for docId, total in sq.items():
        db.documents.update_one({"_id": docId}, {"$set": {"norm": math.sqrt(total)}})
    db.inverted_index.create_index("term")

def inverseDocumentFrequency(documentCount, documentFrequency):
    return math.log10((documentCount + 1) / (documentFrequency + 1)) + 1

def makeSnippet(content, query, length=200):
    lower = content.lower()
    hits = [i for i in (lower.find(w) for w in re.findall(r"[a-z0-9]+", query.lower()) if w not in STOPWORDS) if i != -1]
    start = max(min(hits) - 60, 0) if hits else 0
    return ("..." if start else "") + content[start:start + length] + "..."

def search(query, page=1, db=None):
    """tf-idf / cosine ranking. Returns (results for this page, total number of matches)."""
    db = db if db is not None else getDB()
    N = db.documents.count_documents({})
    qtf = Counter(tokenize(query))
    scores, qnorm = Counter(), 0.0
    for term, tf in qtf.items():
        entry = db.inverted_index.find_one({"term": term})
        if entry is None: continue               # unseen terms are discarded
        idf = inverseDocumentFrequency(N, len(entry["postings"]))
        qw = (1 + math.log10(tf)) * idf
        qnorm += qw ** 2
        for p in entry["postings"]:
            scores[p["docId"]] += qw * (1 + math.log10(p["tf"])) * idf
    ranked = []
    for docId, dot in scores.items():
        doc = db.documents.find_one({"_id": docId})
        if dot > 0 and doc.get("norm"):
            ranked.append((dot / (math.sqrt(qnorm) * doc["norm"]), doc))
    ranked.sort(key=lambda r: r[0], reverse=True)
    start = (page - 1) * PAGE_SIZE
    results = [{"url": d["url"], "facultyName": d["facultyName"], "score": s,
                "snippet": makeSnippet(d["content"], query)} for s, d in ranked[start:start + PAGE_SIZE]]
    return results, len(ranked)

def crawler (seed, num_targets):
    db = getDB()
    resetDB(db)
    targets_found = 0
    frontier = deque([seed])
    seen = {seed}

    while frontier:
        url = frontier.popleft()
        html = fetchHTML(url)
        if html is None: continue
        if target_page(html):
            facultyName = extractFacultyName(html)
            targets_found += 1
        else:
            facultyName = None

        storePage(url, facultyName, html, db)

        if targets_found == num_targets:
            frontier.clear()
        else:
            links = extractLinks(html, url)
            for link in links:
                if link not in seen:
                    seen.add(link)
                    frontier.append(link)
                    
    computeDocNorms(db)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "crawl":
        crawler(SEED_URL, NUM_TARGETS)
        return
    while True:
        query = input("Search (blank to quit): ").strip()
        if not query: break
        page = 1
        while True:
            results, total = search(query, page)
            print(f"\n{total} result(s), page {page}/{max(1, math.ceil(total / PAGE_SIZE))}")
            for r in results:
                print(f"- {r['facultyName']}  ({r['score']:.3f})\n  {r['url']}\n  {r['snippet']}")
            if page * PAGE_SIZE >= total or input("[n] next page, [enter] new search: ").lower() != "n": break
            page += 1

if __name__ == "__main__":
    main()
