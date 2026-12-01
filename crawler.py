import time
from collections import deque
from urllib.parse import urljoin, urldefrag, urlparse

import requests
from bs4 import BeautifulSoup
from pymongo import MongoClient

SEED_URL = "https://www.cpp.edu/cba/international-business-marketing/index.shtml"
NUM_TARGETS = 13

HEADERS = {"User-Agent": "CS4250-Crawler"}
TIMEOUT = 10    # seconds
DELAY = 0.5     # seconds between requests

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

def storePage(url, facultyName, html):
    client = MongoClient(host="localhost", port=27017)
    db = client["cpp"]
    collection = db["faculty"]

    page = {
        "url": url,
        "facultyName": facultyName,
        "html": html
    }
    collection.insert_one(page)
    client.close()

def crawler (seed, num_targets):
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

        storePage(url, facultyName, html)

        if targets_found == num_targets:
            frontier.clear()
        else:
            links = extractLinks(html, url)
            for link in links:
                if link not in seen:
                    seen.add(link)
                    frontier.append(link)

def main():
    print(fetchHTML(SEED_URL))
    print(fetchHTML("https://www.cpp.edu/cba/international-business-marketing/fake.shtml"))
    print(fetchHTML("https://notarealsite.cpp.edu"))

if __name__ == "__main__":
    main()
