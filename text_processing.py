import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ScriptParagraph:
    text: str
    speed: float


MARKER_LIKE = re.compile(r"\[\s*/?\s*slow\b|\bslow\s*\]", re.IGNORECASE)


def split_paragraphs(
    text: str,
    default_speed: float,
    slow_speed: float,
) -> list[ScriptParagraph]:
    """Split script text into paragraphs and assign each its effective speed."""
    paragraphs = []
    current_lines = []
    in_slow_section = False
    current_speed = default_speed

    def finish_paragraph() -> None:
        if current_lines:
            paragraph_text = " ".join(current_lines).strip()
            if paragraph_text:
                paragraphs.append(ScriptParagraph(paragraph_text, current_speed))
            current_lines.clear()

    for line_number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()

        if stripped == "[slow]":
            if in_slow_section:
                raise ValueError(f"Nested [slow] marker on line {line_number}.")
            finish_paragraph()
            in_slow_section = True
            current_speed = slow_speed
            continue

        if stripped == "[/slow]":
            if not in_slow_section:
                raise ValueError(f"Unmatched [/slow] marker on line {line_number}.")
            finish_paragraph()
            in_slow_section = False
            current_speed = default_speed
            continue

        if MARKER_LIKE.search(stripped):
            raise ValueError(
                f"Malformed slow marker on line {line_number}; "
                "put [slow] or [/slow] on its own line."
            )

        if stripped:
            current_lines.append(stripped)
        else:
            finish_paragraph()

    finish_paragraph()
    if in_slow_section:
        raise ValueError("Unmatched [slow] marker: missing [/slow].")

    return paragraphs


def read_paragraphs(
    script_path: Path,
    default_speed: float,
    slow_speed: float,
) -> list[ScriptParagraph]:
    return split_paragraphs(
        script_path.read_text(encoding="utf-8"), default_speed, slow_speed
    )