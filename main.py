import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

from audio import combine_clips
from cache import paragraph_hash
from config import (
    DEFAULT_LANGUAGE_CODE,
    DEFAULT_OUTPUT_DIR,
    DEFAULT_PAUSE_MS,
    DEFAULT_SCRIPT,
    DEFAULT_SCRIPTS_DIR,
    DEFAULT_SPEED,
    DEFAULT_VOICE,
    SLOW_SPEED,
)
from text_processing import read_paragraphs
from tts import create_pipeline, generate_paragraph


def load_manifest(manifest_path: Path) -> dict[str, Any]:
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, json.JSONDecodeError):
        print("Warning: cache manifest is unreadable; paragraph clips will be checked as uncached.")
        return {}

    if not isinstance(data, dict) or not isinstance(data.get("paragraphs"), dict):
        return {}
    return {"paragraphs": data["paragraphs"]}


def save_manifest(manifest_path: Path, manifest: dict[str, Any]) -> None:
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def positive_speed(value: str) -> float:
    speed = float(value)
    if speed <= 0:
        raise argparse.ArgumentTypeError("speed must be greater than zero")
    return speed


def non_negative_int(value: str) -> int:
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("value cannot be negative")
    return number


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate local Kokoro narration WAV files.")
    parser.add_argument(
        "--script",
        type=Path,
        default=None,
        help=f"Process one script instead of the scripts directory (default: {DEFAULT_SCRIPT}).",
    )
    parser.add_argument("--scripts-dir", type=Path, default=DEFAULT_SCRIPTS_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--voice", default=DEFAULT_VOICE)
    parser.add_argument("--speed", type=positive_speed, default=DEFAULT_SPEED)
    parser.add_argument("--language", default=DEFAULT_LANGUAGE_CODE)
    parser.add_argument("--pause", type=non_negative_int, default=DEFAULT_PAUSE_MS)
    parser.add_argument("--force", action="store_true", help="Regenerate every paragraph clip.")
    return parser.parse_args()


def run_single_script(args: argparse.Namespace) -> int:

    try:
        paragraphs = read_paragraphs(args.script, args.speed, SLOW_SPEED)
    except OSError as error:
        print(f"Could not read script {args.script}: {error}", file=sys.stderr)
        return 1
    except ValueError as error:
        print(f"Invalid markers in {args.script}: {error}", file=sys.stderr)
        return 1

    if not paragraphs:
        print(f"No paragraphs found in {args.script}.", file=sys.stderr)
        return 1

    output_dir = args.output_dir
    clips_dir = output_dir / "clips"
    manifest_path = output_dir / "manifest.json"
    clips_dir.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest(manifest_path)
    pipeline = None
    clip_paths = []

    for index, paragraph in enumerate(paragraphs, start=1):
        filename = f"paragraph_{index:03d}.wav"
        clip_path = clips_dir / filename
        current_hash = paragraph_hash(
            paragraph.text, args.voice, paragraph.speed, args.language
        )
        cached_hash = manifest.get("paragraphs", {}).get(filename)
        is_cached = clip_path.is_file() and cached_hash == current_hash

        if args.force or not is_cached:
            print(f"Generating paragraph {index}/{len(paragraphs)}...")
            try:
                if pipeline is None:
                    pipeline = create_pipeline(args.language)
                generate_paragraph(
                    pipeline,
                    paragraph.text,
                    clip_path,
                    args.voice,
                    paragraph.speed,
                )
            except Exception as error:
                print(f"Failed to generate paragraph {index}: {error}", file=sys.stderr)
                return 1

            cached_paragraphs = manifest.get("paragraphs")
            if not isinstance(cached_paragraphs, dict):
                cached_paragraphs = {}
            cached_paragraphs[filename] = current_hash
            manifest["paragraphs"] = cached_paragraphs
            try:
                save_manifest(manifest_path, manifest)
            except OSError as error:
                print(f"Could not save cache manifest: {error}", file=sys.stderr)
                return 1
        else:
            print(f"Using cached paragraph {index}/{len(paragraphs)}.")

        clip_paths.append(clip_path)

    try:
        combine_clips(clip_paths, output_dir / "final_narration.wav", args.pause)
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Could not assemble final narration: {error}", file=sys.stderr)
        return 1

    print(f"Saved {output_dir / 'final_narration.wav'}")
    return 0


def process_batch_script(
    script_path: Path,
    output_path: Path,
    args: argparse.Namespace,
    pipeline: Any,
) -> tuple[bool, Any]:
    if output_path.exists():
        print(f"Skipped {script_path.name}: {output_path.name} already exists.", flush=True)
        return True, pipeline

    try:
        paragraphs = read_paragraphs(script_path, args.speed, SLOW_SPEED)
        if not paragraphs:
            raise ValueError("script contains no paragraphs")
        print(
            f"Processing {script_path.name}: {len(paragraphs)} paragraph(s).",
            flush=True,
        )

        # Stage clips and the assembled WAV together so failures leave no final output.
        with tempfile.TemporaryDirectory(
            prefix=f".{script_path.stem}_", dir=output_path.parent
        ) as temporary_dir:
            temporary_dir = Path(temporary_dir)
            clips_dir = temporary_dir / "clips"
            clip_paths = []

            if pipeline is None:
                print(
                    "Initializing Kokoro pipeline; the first load may take a while.",
                    flush=True,
                )
                pipeline = create_pipeline(args.language)

            for index, paragraph in enumerate(paragraphs, start=1):
                clip_path = clips_dir / f"paragraph_{index:03d}.wav"
                print(
                    f"Generating {script_path.name}: paragraph "
                    f"{index}/{len(paragraphs)}...",
                    flush=True,
                )
                generate_paragraph(
                    pipeline,
                    paragraph.text,
                    clip_path,
                    args.voice,
                    paragraph.speed,
                )
                clip_paths.append(clip_path)

            temporary_output = temporary_dir / output_path.name
            print(f"Stitching {script_path.name}...", flush=True)
            combine_clips(clip_paths, temporary_output, args.pause)

            if output_path.exists():
                print(f"Skipped {script_path.name}: {output_path.name} already exists.", flush=True)
                return True, pipeline
            try:
                os.link(temporary_output, output_path)
            except FileExistsError:
                print(f"Skipped {script_path.name}: {output_path.name} already exists.")
                return True, pipeline

        print(f"Processed {script_path.name} -> {output_path.name}", flush=True)
        return True, pipeline
    except Exception as error:
        print(f"Failed {script_path.name}: {error}", file=sys.stderr)
        return False, pipeline


def run_batch(args: argparse.Namespace) -> int:
    try:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        scripts = sorted(args.scripts_dir.glob("*.txt"))
    except OSError as error:
        print(f"Could not access scripts or output directory: {error}", file=sys.stderr)
        return 1

    if not scripts:
        print(f"No .txt scripts found in {args.scripts_dir}.")
        return 0

    pipeline = None
    had_failure = False
    for script_path in scripts:
        output_path = args.output_dir / f"{script_path.stem}.wav"
        succeeded, pipeline = process_batch_script(
            script_path, output_path, args, pipeline
        )
        had_failure = had_failure or not succeeded

    return 1 if had_failure else 0


def main() -> int:
    args = parse_args()
    if args.script is not None:
        return run_single_script(args)
    if args.force:
        print("--force is only available with --script; batch mode skips existing WAV files.", file=sys.stderr)
        return 2
    return run_batch(args)


if __name__ == "__main__":
    raise SystemExit(main())