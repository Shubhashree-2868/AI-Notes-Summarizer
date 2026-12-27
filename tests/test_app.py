import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import config  # noqa: E402

TEMP = tempfile.TemporaryDirectory()
config.DATABASE_PATH = os.path.join(TEMP.name, "test.db")  # never touch real data

import summarizer  # noqa: E402
from app import app  # noqa: E402


def sample(name):
    with open(os.path.join(ROOT, "samples", name), "rb") as f:
        return f.read()


NOTES = sample("computer_networks.txt").decode()


class AppTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def summarise(self):
        return self.client.post("/api/summarize", json={"text": NOTES, "mode": "offline"})

    def upload(self, data, name):
        return self.client.post("/api/upload", data={"file": (io.BytesIO(data), name)})

    def test_pages_load(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/api/dashboard").status_code, 200)

    def test_upload_pdf_and_txt(self):
        for name in ("computer_networks.pdf", "computer_networks.txt"):
            self.assertIn("OSI model", self.upload(sample(name), name).get_json()["text"])

    def test_bad_uploads(self):
        self.assertEqual(self.upload(b"x", "a.exe").status_code, 400)
        self.assertEqual(self.upload(b"not a pdf", "a.pdf").status_code, 400)
        self.assertEqual(self.upload(b"", "a.txt").status_code, 400)

    def test_all_summary_types(self):
        result = self.summarise().get_json()["result"]
        for key in ("short", "detailed", "bullets", "important", "keywords"):
            self.assertTrue(result[key], key)
        self.assertLess(len(result["short"]), len(result["detailed"]))

    def test_history_download_delete(self):
        item = self.summarise().get_json()
        url = f"/api/history/{item['id']}"
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertIn(b"SHORT SUMMARY", self.client.get(url + "/download").data)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_short_text_rejected(self):
        response = self.client.post("/api/summarize", json={"text": "too short"})
        self.assertEqual(response.status_code, 400)

    def test_gemini_reply_is_read(self):
        """Uses a pretend reply, so no key or internet is needed."""
        answer = {"short": "S", "detailed": "D", "bullets": ["B"], "important": ["I"], "keywords": ["K"]}
        reply = {"candidates": [{"content": {"parts": [{"text": json.dumps(answer)}]}}]}
        with mock.patch("urllib.request.urlopen", return_value=io.BytesIO(json.dumps(reply).encode())):
            self.assertEqual(summarizer.summarize_gemini(NOTES, "test"), answer)


if __name__ == "__main__":
    unittest.main()
