"""Check the PR body character limit as the CLI user sees it."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "pr-description" / "scripts" / "check_length.py"


class PrDescriptionLengthTests(unittest.TestCase):
    def check_body(self, maximum: int, body: bytes) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as temporary:
            draft = Path(temporary) / "body.md"
            draft.write_bytes(body)
            return subprocess.run(
                [sys.executable, str(SCRIPT), "--max-characters", str(maximum), str(draft)],
                capture_output=True, text=True,
            )

    def test_exact_reserve_passes_and_one_extra_character_fails(self) -> None:
        accepted = self.check_body(100, b"a" * 50)
        rejected = self.check_body(100, b"a" * 51)
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        self.assertIn("body=50 budget=50 reserve=50", accepted.stdout)
        self.assertEqual(rejected.returncode, 1)
        self.assertIn("exceeds its budget by 1", rejected.stderr)

    def test_emoji_and_crlf_count_conservatively(self) -> None:
        emoji = self.check_body(52, "🙂".encode("utf-8"))
        crlf = self.check_body(52, b"a\r\n")
        self.assertEqual(emoji.returncode, 0, emoji.stderr)
        self.assertIn("body=2 budget=2", emoji.stdout)
        self.assertEqual(crlf.returncode, 1)
        self.assertIn("body=3 budget=2", crlf.stdout)

    def test_maximum_must_exceed_reserve(self) -> None:
        result = self.check_body(50, b"")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("must exceed 50", result.stderr)


if __name__ == "__main__":
    unittest.main()
