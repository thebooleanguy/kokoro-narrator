import unittest

from cache import paragraph_hash
from text_processing import split_paragraphs


class ParagraphHashTests(unittest.TestCase):
    def test_effective_speed_change_invalidates_cache(self):
        slow_hash = paragraph_hash("Same text.", "bm_fable", 0.8, "a")
        default_hash = paragraph_hash("Same text.", "bm_fable", 0.9, "a")

        self.assertNotEqual(slow_hash, default_hash)

    def test_unchanged_effective_slow_speed_keeps_cache(self):
        original_speed = split_paragraphs("[slow]\nSlow text.\n[/slow]", 0.9, 0.8)[0].speed
        changed_default_speed = split_paragraphs(
            "[slow]\nSlow text.\n[/slow]", 1.0, 0.8
        )[0].speed
        original_hash = paragraph_hash("Slow text.", "bm_fable", original_speed, "a")
        changed_default_hash = paragraph_hash(
            "Slow text.", "bm_fable", changed_default_speed, "a"
        )

        self.assertEqual(original_hash, changed_default_hash)

    def test_changed_default_speed_invalidates_default_paragraph(self):
        original_speed = split_paragraphs("Default text.", 0.9, 0.8)[0].speed
        changed_speed = split_paragraphs("Default text.", 1.0, 0.8)[0].speed
        original_hash = paragraph_hash("Default text.", "bm_fable", original_speed, "a")
        changed_hash = paragraph_hash("Default text.", "bm_fable", changed_speed, "a")

        self.assertNotEqual(original_hash, changed_hash)


if __name__ == "__main__":
    unittest.main()