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

#def extractLinks(html):

#def target_page(html):

#def extractFacultyName(html):

#def storePage(url, facultyName, html):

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
            links = extractLinks(html)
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