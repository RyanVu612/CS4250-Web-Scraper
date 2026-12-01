# CS4250 Web Scraper

A Python web crawler and text-search application for Cal Poly Pomona's International Business and Marketing faculty pages.

The crawler starts at the College of Business Administration's International Business and Marketing page, follows relevant faculty and departmental pages, and stores the downloaded pages in MongoDB. Faculty pages are identified and indexed for search using tokenization, stemming, TF-IDF vectors, and cosine similarity. The command-line interface supports crawling and paginated keyword search.

## Features

- Crawls `.html` and `.shtml` pages on `cpp.edu`
- Stops after collecting 13 target faculty pages
- Stores crawled HTML and extracted faculty documents in MongoDB
- Uses the Porter stemming algorithm and a stopword list
- Ranks search results with TF-IDF cosine similarity
- Displays result snippets and paginates search results

## Requirements

- Python 3
- MongoDB running locally on port `27017`
- Internet access

## Setup

Clone the repository and enter the project directory:

```bash
git clone https://github.com/RyanVu612/CS4250-Web-Scraper.git
cd CS4250-Web-Scraper
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the Python dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Start MongoDB locally. If MongoDB is installed with Homebrew on macOS, it can be started with:

```bash
brew services start mongodb-community
```

Alternatively, start it with the MongoDB service command available in your installation. The application expects MongoDB at `mongodb://localhost:27017`.

## Usage

Activate the virtual environment before running the application:

```bash
source .venv/bin/activate
```

Crawl the seed page and build the search index:

```bash
python crawler.py crawl
```

Start the interactive search interface:

```bash
python crawler.py
```

Enter a keyword or phrase, press Enter to search, and press Enter at the prompt to start a new search. Enter `n` to view the next page of results.

Example:

```text
Search (blank to quit): international marketing
```

Press Enter with an empty search prompt to exit.

## Database

The application uses the `cpp` database and resets these collections on every crawl:

- `pages` - all fetched HTML pages
- `documents` - searchable faculty-page text
- `inverted_index` - positional term postings

Document vector norms are stored in `documents` after crawling to support cosine-similarity searches.

## Project Structure

```text
.
├── crawler.py       # Crawler, indexing, search, and CLI
├── requirements.txt # Python dependencies
└── README.md        # Project documentation
```

## Configuration

Crawler and database settings can be changed near the top of `crawler.py`:

- `SEED_URL` - initial page URL
- `NUM_TARGETS` - number of faculty pages to collect
- `TIMEOUT` - HTTP request timeout
- `DELAY` - delay between requests
- `DB_NAME` - MongoDB database name
- `PAGE_SIZE` - search results per page