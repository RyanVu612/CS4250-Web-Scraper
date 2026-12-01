import unittest
from unittest.mock import patch

import crawler


FACULTY_HTML = """
<html>
  <head><title>Faculty page title</title></head>
  <body>
    <a href="#main">Skip to content</a>
    <header>University navigation</header>
    <div>Search</div>
    <main id="main">
      <div class="fac-info">
        <h1>Example Faculty</h1>
        <p>Associate Professor</p>
        <p>International Business &amp; Marketing, College of Business Administration</p>
        <div>
          <h2>Email</h2><p>example@cpp.edu</p>
          <h2>Phone number</h2><p>909-123-4567</p>
          <h2>Office location</h2><p>164-1234</p>
          <h2>Office hours</h2><p>Monday afternoon</p>
        </div>
      </div>
      <nav>About Me navigation</nav>
      <div class="fac-staff">
        <h2>About Me</h2>
        <p>Example Faculty studies consumer behavior.</p>
      </div>
      <aside class="rightcol">
        <h2>Research Interests</h2><p>Sales analytics</p>
        <h2>IBM Courses Taught</h2><p>Marketing research</p>
        <h2>Education</h2><p>PhD in Marketing</p>
      </aside>
    </main>
    <footer>University copyright</footer>
  </body>
</html>
"""


class ContentExtractionTests(unittest.TestCase):
    def test_only_designated_content_is_indexed(self):
        self.assertEqual(
            crawler.extractContent(FACULTY_HTML),
            "About Me Example Faculty studies consumer behavior. "
            "Research Interests Sales analytics IBM Courses Taught "
            "Marketing research Education PhD in Marketing",
        )

    def test_long_contact_header_is_excluded(self):
        html = FACULTY_HTML.replace("Monday afternoon", "Monday afternoon " * 30)
        self.assertEqual(crawler.extractContent(html), crawler.extractContent(FACULTY_HTML))

    def test_scripts_and_styles_inside_content_are_excluded(self):
        html = FACULTY_HTML.replace(
            "<h2>About Me</h2>",
            "<script>tracking_code()</script><style>.hidden { color: red; }</style>"
            "<noscript>Tracking fallback</noscript><h2>About Me</h2>",
        )
        self.assertEqual(crawler.extractContent(html), crawler.extractContent(FACULTY_HTML))

    def test_missing_content_regions_do_not_index_whole_page(self):
        self.assertEqual(crawler.extractContent("<h1>Faculty</h1><p>Search</p>"), "")


class CrawlCompletionTests(unittest.TestCase):
    def run_crawl(self, pages, num_targets):
        fetched = []
        db = object()

        def fetch(url):
            fetched.append(url)
            return pages.get(url)

        with patch.object(crawler, "getDB", return_value=db), \
                patch.object(crawler, "resetDB"), \
                patch.object(crawler, "fetchHTML", side_effect=fetch), \
                patch.object(crawler, "storePage") as store, \
                patch.object(crawler, "computeDocNorms") as norms:
            try:
                crawler.crawler(crawler.SEED_URL, num_targets)
            except RuntimeError:
                norms.assert_not_called()
                raise
            norms.assert_called_once_with(db)
        return fetched, store

    def test_stops_at_13_targets_and_skips_broken_link(self):
        seed = crawler.SEED_URL
        base = "https://www.cpp.edu/faculty/"
        urls = [f"{base}person{i}/index.shtml" for i in range(14)]
        broken = f"{base}broken/index.shtml"
        seed_html = '<a href="/faculty/broken/index.shtml">Broken</a>'
        seed_html += "".join(
            f'<a href="{url if i % 2 else url.replace("https://www.cpp.edu", "")}">Faculty</a>'
            for i, url in enumerate(urls)
        )
        pages = {seed: seed_html, **{url: FACULTY_HTML for url in urls}}

        fetched, store = self.run_crawl(pages, 13)

        self.assertEqual(fetched, [seed, broken] + urls[:13])
        self.assertEqual(store.call_count, 14)  # Seed plus 13 faculty pages.
        self.assertIsNone(store.call_args_list[0].args[1])
        self.assertTrue(all(call.args[1] == "Example Faculty" for call in store.call_args_list[1:]))

    def test_exhausted_frontier_reports_incomplete_crawl(self):
        url = "https://www.cpp.edu/faculty/person/index.shtml"
        pages = {
            crawler.SEED_URL: f'<a href="{url}">Faculty</a>',
            url: FACULTY_HTML,
        }
        with self.assertRaisesRegex(RuntimeError, "found 1 of 13"):
            self.run_crawl(pages, 13)

    def test_failed_seed_reports_zero_targets(self):
        with self.assertRaisesRegex(RuntimeError, "found 0 of 13"):
            self.run_crawl({}, 13)


if __name__ == "__main__":
    unittest.main()
