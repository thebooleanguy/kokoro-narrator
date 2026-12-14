import sys
import tempfile
import types
import unittest
from argparse import Namespace
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

try:
    import kokoro  # noqa: F401
except ModuleNotFoundError:
    kokoro_stub = types.ModuleType("kokoro")
    kokoro_stub.KPipeline = type("KPipeline", (), {})
    sys.modules["kokoro"] = kokoro_stub

import main


class BatchProcessingTests(unittest.TestCase):
    def setUp(self):
        temporary_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_dir.cleanup)
        self.root = Path(temporary_dir.name)
        self.scripts_dir = self.root / "scripts"
        self.output_dir = self.root / "output"
        self.scripts_dir.mkdir()
        self.args = Namespace(
            scripts_dir=self.scripts_dir,
            output_dir=self.output_dir,
            speed=0.9,
            voice="bm_fable",
            language="a",
            pause=300,
        )

    def test_existing_output_is_skipped(self):
        (self.scripts_dir / "already_done.txt").write_text("Script text.", encoding="utf-8")
        self.output_dir.mkdir()
        output_path = self.output_dir / "already_done.wav"
        output_path.write_bytes(b"existing audio")

        with (
            patch.object(main, "create_pipeline") as create_pipeline,
            patch.object(main, "generate_paragraph") as generate_paragraph,
            patch.object(main, "combine_clips") as combine_clips,
        ):
            self.assertEqual(main.run_batch(self.args), 0)

        self.assertEqual(output_path.read_bytes(), b"existing audio")
        create_pipeline.assert_not_called()
        generate_paragraph.assert_not_called()
        combine_clips.assert_not_called()

    def test_failure_does_not_prevent_later_scripts(self):
        (self.scripts_dir / "a_failure.txt").write_text("Fail this script.", encoding="utf-8")
        (self.scripts_dir / "b_success.txt").write_text("Process this script.", encoding="utf-8")

        def generate(_pipeline, text, _path, _voice, _speed):
            if text == "Fail this script.":
                raise RuntimeError("simulated generation failure")

        def combine(_clip_paths, output_path, _pause):
            output_path.write_bytes(b"complete audio")

        with (
            patch.object(main, "create_pipeline", return_value=object()),
            patch.object(main, "generate_paragraph", side_effect=generate),
            patch.object(main, "combine_clips", side_effect=combine),
        ):
            self.assertEqual(main.run_batch(self.args), 1)

        self.assertFalse((self.output_dir / "a_failure.wav").exists())
        self.assertEqual(
            (self.output_dir / "b_success.wav").read_bytes(), b"complete audio"
        )
        self.assertEqual(list(self.output_dir.iterdir()), [self.output_dir / "b_success.wav"])

    def test_marker_speeds_and_pause_are_forwarded(self):
        (self.scripts_dir / "marked.txt").write_text(
            "Normal.\n\n[slow]\nSlow.\n[/slow]\n\nNormal again.",
            encoding="utf-8",
        )

        def combine(_clip_paths, output_path, _pause):
            output_path.write_bytes(b"complete audio")

        with (
            patch.object(main, "create_pipeline", return_value=object()),
            patch.object(main, "generate_paragraph") as generate_paragraph,
            patch.object(main, "combine_clips", side_effect=combine) as combine_clips,
        ):
            self.assertEqual(main.run_batch(self.args), 0)

        self.assertEqual(
            [call.args[4] for call in generate_paragraph.call_args_list],
            [0.9, 0.8, 0.9],
        )
        self.assertEqual(combine_clips.call_args.args[2], 300)

    def test_batch_prints_progress_before_generation(self):
        (self.scripts_dir / "progress.txt").write_text(
            "First paragraph.\n\nSecond paragraph.", encoding="utf-8"
        )

        def combine(_clip_paths, output_path, _pause):
            output_path.write_bytes(b"complete audio")

        output = StringIO()
        with (
            patch.object(main, "create_pipeline", return_value=object()),
            patch.object(main, "generate_paragraph"),
            patch.object(main, "combine_clips", side_effect=combine),
            redirect_stdout(output),
        ):
            self.assertEqual(main.run_batch(self.args), 0)

        messages = output.getvalue()
        self.assertIn("Processing progress.txt: 2 paragraph(s).", messages)
        self.assertIn("Initializing Kokoro pipeline", messages)
        self.assertIn("Generating progress.txt: paragraph 1/2", messages)
        self.assertIn("Generating progress.txt: paragraph 2/2", messages)
        self.assertIn("Stitching progress.txt", messages)

    def test_empty_scripts_directory_exits_cleanly(self):
        self.assertEqual(main.run_batch(self.args), 0)
        self.assertTrue(self.output_dir.is_dir())

    def test_cli_defaults_to_repository_scripts_directory(self):
        with patch.object(sys, "argv", ["main.py"]):
            args = main.parse_args()

        self.assertEqual(args.scripts_dir, Path(main.__file__).resolve().parent / "scripts")


if __name__ == "__main__":
    unittest.main()