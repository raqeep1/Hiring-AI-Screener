from __future__ import annotations

import unittest

from app.services.resume_parser import ResumeParser, ResumeParserError


class ResumeParserTests(unittest.TestCase):
    def setUp(self) -> None:
        self.parser = ResumeParser(max_upload_size_bytes=1024 * 1024)

    def test_parse_txt_bytes(self) -> None:
        text = (
            "Backend engineer with 4 years experience in Python and SQL, "
            "building APIs with Git and Docker."
        )
        parsed = self.parser.parse_bytes("cv.txt", text.encode("utf-8"))
        self.assertIn("python", parsed.lower())

    def test_rejects_unsupported_extension(self) -> None:
        with self.assertRaises(ResumeParserError):
            self.parser.parse_bytes("cv.jpg", b"dummy content")


if __name__ == "__main__":
    unittest.main()
