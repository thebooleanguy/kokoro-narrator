import unittest

from text_processing import ScriptParagraph, split_paragraphs


DEFAULT_SPEED = 0.9
SLOW_SPEED = 0.8


class SplitParagraphsTests(unittest.TestCase):
    def test_normal_paragraph_uses_default_speed(self):
        paragraphs = split_paragraphs(
            "First paragraph.\n\nSecond paragraph.", DEFAULT_SPEED, SLOW_SPEED
        )

        self.assertEqual(
            paragraphs,
            [
                ScriptParagraph("First paragraph.", DEFAULT_SPEED),
                ScriptParagraph("Second paragraph.", DEFAULT_SPEED),
            ],
        )

    def test_slow_marker_changes_speed_and_then_returns_to_default(self):
        paragraphs = split_paragraphs(
            "Normal.\n\n[slow]\nTake your time.\n[/slow]\n\nNormal again.",
            DEFAULT_SPEED,
            SLOW_SPEED,
        )

        self.assertEqual(
            [(paragraph.text, paragraph.speed) for paragraph in paragraphs],
            [
                ("Normal.", DEFAULT_SPEED),
                ("Take your time.", SLOW_SPEED),
                ("Normal again.", DEFAULT_SPEED),
            ],
        )
        spoken_text = " ".join(paragraph.text for paragraph in paragraphs)
        self.assertNotIn("[slow]", spoken_text)
        self.assertNotIn("[/slow]", spoken_text)

    def test_multiple_slow_sections(self):
        paragraphs = split_paragraphs(
            "[slow]\nFirst slow paragraph.\n[/slow]\n\n"
            "Normal paragraph.\n\n[slow]\nSecond slow paragraph.\n[/slow]",
            DEFAULT_SPEED,
            SLOW_SPEED,
        )

        self.assertEqual(
            [paragraph.speed for paragraph in paragraphs],
            [SLOW_SPEED, DEFAULT_SPEED, SLOW_SPEED],
        )

    def test_empty_paragraphs_are_ignored(self):
        paragraphs = split_paragraphs(
            "\n\n[slow]\n\n[/slow]\n", DEFAULT_SPEED, SLOW_SPEED
        )

        self.assertEqual(paragraphs, [])

    def test_unmatched_opening_marker_is_rejected(self):
        with self.assertRaisesRegex(ValueError, r"missing \[/slow\]"):
            split_paragraphs("[slow]\nSlow text.", DEFAULT_SPEED, SLOW_SPEED)

    def test_unmatched_closing_marker_is_rejected(self):
        with self.assertRaisesRegex(ValueError, r"Unmatched \[/slow\]"):
            split_paragraphs("Text.\n[/slow]", DEFAULT_SPEED, SLOW_SPEED)

    def test_nested_or_malformed_markers_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Nested"):
            split_paragraphs("[slow]\n[slow]\nText.\n[/slow]", DEFAULT_SPEED, SLOW_SPEED)
        with self.assertRaisesRegex(ValueError, "Malformed"):
            split_paragraphs("Text [slow] inline.", DEFAULT_SPEED, SLOW_SPEED)


if __name__ == "__main__":
    unittest.main()