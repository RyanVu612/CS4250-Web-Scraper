import unittest

from crawler import computeDocNorms, search


class FakeCollection:
    def __init__(self, documents):
        self.documents = documents

    def count_documents(self, _query):
        return len(self.documents)

    def find(self):
        return iter(self.documents)

    def find_one(self, query):
        if "term" in query:
            return next((item for item in self.documents if item["term"] == query["term"]), None)
        return next((item for item in self.documents if item["_id"] == query["_id"]), None)

    def update_one(self, query, update):
        document = self.find_one(query)
        document.update(update["$set"])

    def create_index(self, _field):
        pass


class FakeDatabase:
    def __init__(self, documents, entries):
        self.documents = FakeCollection(documents)
        self.inverted_index = FakeCollection(entries)


class SearchTests(unittest.TestCase):
    def test_query_matching_terms_in_every_document_returns_results(self):
        documents = [
            {"_id": 1, "url": "https://example.com/one", "facultyName": "One",
             "content": "International business research."},
            {"_id": 2, "url": "https://example.com/two", "facultyName": "Two",
             "content": "International business research."},
        ]
        entries = [
            {"term": "intern", "postings": [
                {"docId": 1, "tf": 1, "positions": [0]},
                {"docId": 2, "tf": 1, "positions": [0]},
            ]},
            {"term": "busi", "postings": [
                {"docId": 1, "tf": 1, "positions": [1]},
                {"docId": 2, "tf": 1, "positions": [1]},
            ]},
        ]
        db = FakeDatabase(documents, entries)
        computeDocNorms(db)

        results, total = search("international business", db=db)

        self.assertEqual(total, 2)
        self.assertEqual([result["facultyName"] for result in results], ["One", "Two"])


if __name__ == "__main__":
    unittest.main()
