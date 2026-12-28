"""Offline tests for scripts/verify.py (stdlib unittest, no network).

Run from the repo root:
    python3 -m unittest discover -s tests -v
"""
import copy
import importlib.util
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "verify", ROOT / "scripts" / "verify.py")
verify = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(verify)

TODAY = date(2026, 12, 27)


def valid_data():
    return {
        "updated": "2026-12-26",
        "categories": [{"id": "chat", "en": "Chat", "zh": "对话"}],
        "tools": [{
            "name": "Example", "category": "chat",
            "quota": "Free", "quota_zh": "免费",
            "claim": "Sign up", "claim_zh": "注册",
            "url": "https://example.com", "no_card": True,
            "expiry": None,
        }],
    }


class ValidateDataTest(unittest.TestCase):
    def test_valid_data_has_no_problems(self):
        problems, warnings = verify.validate_data(valid_data(), TODAY)
        self.assertEqual(problems, [])
        self.assertEqual(warnings, [])

    def test_real_data_file_is_valid(self):
        data = json.loads((ROOT / "data" / "tools.json").read_text("utf-8"))
        problems, _ = verify.validate_data(data, TODAY)
        self.assertEqual(problems, [])

    def test_missing_and_empty_fields(self):
        data = valid_data()
        del data["tools"][0]["quota"]
        data["tools"][0]["claim"] = "  "
        problems, _ = verify.validate_data(data, TODAY)
        self.assertTrue(any("'quota'" in p for p in problems))
        self.assertTrue(any("'claim'" in p for p in problems))

    def test_unknown_category_and_bad_types(self):
        data = valid_data()
        data["tools"][0]["category"] = "nope"
        data["tools"][0]["no_card"] = "yes"
        problems, _ = verify.validate_data(data, TODAY)
        self.assertTrue(any("unknown category" in p for p in problems))
        self.assertTrue(any("'no_card'" in p for p in problems))

    def test_bad_expiry_and_non_https_url(self):
        data = valid_data()
        data["tools"][0]["expiry"] = "31/12/2026"
        data["tools"][0]["url"] = "http://example.com"
        problems, _ = verify.validate_data(data, TODAY)
        self.assertTrue(any("'expiry'" in p for p in problems))
        self.assertTrue(any("https" in p for p in problems))

    def test_duplicate_name_and_url(self):
        data = valid_data()
        twin = copy.deepcopy(data["tools"][0])
        twin["name"] = "example"  # same name, different case
        data["tools"].append(twin)
        problems, _ = verify.validate_data(data, TODAY)
        self.assertTrue(any("duplicate name" in p for p in problems))
        self.assertTrue(any("duplicate url" in p for p in problems))

    def test_stale_data_is_warning_not_problem(self):
        data = valid_data()
        data["updated"] = "2026-01-01"
        problems, warnings = verify.validate_data(data, TODAY)
        self.assertEqual(problems, [])
        self.assertTrue(any("stale" in w for w in warnings))

    def test_unknown_field_is_warning(self):
        data = valid_data()
        data["tools"][0]["qouta"] = "typo"
        problems, warnings = verify.validate_data(data, TODAY)
        self.assertEqual(problems, [])
        self.assertTrue(any("qouta" in w for w in warnings))

    def test_garbage_top_level(self):
        problems, _ = verify.validate_data([], TODAY)
        self.assertTrue(problems)
        problems, _ = verify.validate_data({"tools": []}, TODAY)
        self.assertTrue(any("'tools'" in p for p in problems))


class UrlValidationTest(unittest.TestCase):
    def test_duplicate_url_normalized(self):
        data = valid_data()
        data["tools"][0]["url"] = "https://Example.com"
        twin = copy.deepcopy(data["tools"][0])
        twin["name"] = "Other"
        twin["url"] = "https://example.com:443/"
        data["tools"].append(twin)
        problems, _ = verify.validate_data(data, TODAY)
        self.assertTrue(any("duplicate url" in p for p in problems))

    def test_url_with_credentials_or_whitespace_rejected(self):
        for url in ("https://user:secret@example.com/",
                    "https://exa mple.com/"):
            data = valid_data()
            data["tools"][0]["url"] = url
            problems, _ = verify.validate_data(data, TODAY)
            self.assertTrue(any("'url'" in p for p in problems), url)


class ExpiryNoteTest(unittest.TestCase):
    def test_expired_is_problem(self):
        note, is_problem = verify.expiry_note("2026-12-26", TODAY)
        self.assertIn("EXPIRED", note)
        self.assertTrue(is_problem)

    def test_expiring_soon_is_not_problem(self):
        note, is_problem = verify.expiry_note("2026-12-31", TODAY)
        self.assertIn("expiring in 4d", note)
        self.assertFalse(is_problem)

    def test_no_expiry_and_far_future(self):
        self.assertEqual(verify.expiry_note(None, TODAY), (None, False))
        self.assertEqual(verify.expiry_note("2027-12-31", TODAY), (None, False))


class MainTest(unittest.TestCase):
    def run_main(self, data, *extra_args):
        with tempfile.NamedTemporaryFile(
                "w", suffix=".json", delete=False, encoding="utf-8") as fh:
            json.dump(data, fh)
            path = Path(fh.name)
        try:
            with mock.patch.object(verify, "DATA", path):
                return verify.main(["--skip-links", *extra_args])
        finally:
            path.unlink()

    def test_main_ok_and_expired_exit_codes(self):
        self.assertEqual(self.run_main(valid_data(), "--today", "2026-12-27"), 0)
        data = valid_data()
        data["tools"][0]["expiry"] = "2026-12-31"
        self.assertEqual(self.run_main(data, "--today", "2026-12-27"), 0)
        self.assertEqual(self.run_main(data, "--today", "2027-01-02"), 1)

    def test_main_schema_problem_exit_code(self):
        data = valid_data()
        data["tools"][0]["url"] = "not-a-url"
        self.assertEqual(self.run_main(data, "--today", "2026-12-27"), 1)


if __name__ == "__main__":
    unittest.main()
