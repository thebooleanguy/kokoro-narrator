# Kokoro Narrator

Kokoro Narrator turns plain-text scripts into WAV voiceovers using the local Kokoro TTS pipeline. It can process a directory of scripts in one run, generating one output file per script while preserving paragraph breaks and optional slower sections.

## Features

- Batch-process `.txt` files and name each output WAV after its script.
- Skip scripts whose matching WAV already exists.
- Generate paragraph clips individually and stitch them with a configurable pause.
- Use a configurable Kokoro voice and default speed, with `[slow]` sections for reflective passages.
- Run inference locally without sending text to an external TTS API.

## Requirements

- Python 3.11
- `kokoro`, `torch`, and `soundfile`

The project does not currently include a `requirements.txt` or other dependency manifest. The application does not explicitly require a GPU; CPU execution is supported when using a CPU-capable PyTorch installation.

Kokoro may need to download model or voice assets the first time the pipeline is initialized. Those assets are cached locally by the installed Kokoro stack; no external TTS service is used.

## Hardware

One of the nice things about Kokoro is that it doesn't require particularly powerful hardware to produce good-quality narration.

Kokoro Narrator has been tested on an Intel Core i7-8565U laptop with 16 GB RAM and integrated graphics, running entirely on the CPU without a dedicated GPU.

It's quite impressive to be able to generate natural-sounding voiceovers locally on relatively modest hardware.

An SSD and sufficient RAM are recommended for a smoother overall experience, especially when processing multiple scripts.

## Installation

From the repository directory, create and activate a virtual environment, then install the packages imported by the application:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install kokoro torch soundfile
```

On macOS or Linux, create and activate the environment with:

```sh
python3.11 -m venv .venv
source .venv/bin/activate
```

Then run the same `pip install` commands. If you need a specific CPU-only PyTorch build, use the installation command recommended by the official PyTorch selector for your platform.

## Usage

Place one or more `.txt` files in `scripts/`. From the repository directory, run:

```sh
python main.py --scripts-dir scripts
```

The repository includes a `scripts/` directory with example inputs. For a first run, Kokoro may need an internet connection to fetch uncached model or voice assets. Generated files appear in `output/`, for example `scripts/intro.txt` produces `output/intro.wav`.

The output directory defaults to `output/` inside the repository.

Example input, `scripts/intro.txt`:

```text
Some stories take time to understand.

This is the next paragraph of the narration.
```

Useful options include `--voice`, `--speed`, `--pause` (milliseconds), `--language`, `--scripts-dir`, and `--output-dir`. For example:

```sh
python main.py --scripts-dir scripts --voice bm_fable --speed 0.9 --pause 450
```

## Script Formatting

One or more blank lines separate paragraphs. Each paragraph is synthesized separately, then the audio is stitched in order with the configured pause.

Put `[slow]` and `[/slow]` on their own lines around text that should use the slower speed:

```text
This paragraph uses the default speed.

[slow]
This reflective paragraph uses the slow speed.
[/slow]

This paragraph returns to the default speed.
```

Markers are not included in the spoken text. Multiple slow sections are supported. Unmatched, nested, or malformed markers stop processing for that script and produce an error.

## Configuration

Defaults are defined in `config.py`:

| Setting | Default | CLI option |
| --- | --- | --- |
| `DEFAULT_VOICE` | `bm_fable` | `--voice` |
| `DEFAULT_SPEED` | `0.9` | `--speed` |
| `SLOW_SPEED` | `0.8` | Configuration only |
| `DEFAULT_PAUSE_MS` | `450` ms | `--pause` |
| `DEFAULT_LANGUAGE_CODE` | `a` | `--language` |
| `DEFAULT_OUTPUT_DIR` | `output/` in the repository | `--output-dir` |
| `DEFAULT_SCRIPTS_DIR` | `scripts/` next to the repository | `--scripts-dir` |

Change these constants in `config.py` to update the defaults. CLI options override the applicable voice, speed, pause, and directory settings for a run.

## Regenerating Audio

If `output/<script-name>.wav` already exists, that script is skipped. To regenerate it, delete the matching WAV file and run the batch command again.

## Project Structure

```text
kokoro-narrator/
├── scripts/
│   ├── intro.txt
├── tests/
├── output/                 # Generated WAV files; ignored by Git
├── audio.py
├── cache.py
├── config.py
├── main.py
├── text_processing.py
├── tts.py
```