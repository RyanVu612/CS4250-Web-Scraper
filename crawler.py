import collections


def fetchHTML(url):

def extractLinks(html):

def target_page(html):

def extractFacultyName(html):

def storePage(url, facultyName, html):

def crawler (seed, num_targets):
    targets_found = 0
    frontier = collections.deque([seed])
    seen = {seed}

    while frontier:
        url = frontier.popleft()
        html = fetchHTML(url)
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
