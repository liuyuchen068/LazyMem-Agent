"""Attach the speaking script to the PPT speaker notes."""
from __future__ import annotations

import sys
from pathlib import Path

from pptx import Presentation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from speech_content import SLIDES

ROOT = Path(__file__).resolve().parents[1]


def main():
    path = ROOT / "docs" / "汇报_LazyMem-SCOUT.pptx"
    prs = Presentation(path)
    assert len(prs.slides) == len(SLIDES), (len(prs.slides), len(SLIDES))
    for slide, item in zip(prs.slides, SLIDES):
        slide.notes_slide.notes_text_frame.text = (
            f"【约 {item['seconds']} 秒】\n{item['text']}\n\n动作提示：{item['action']}"
        )
    prs.save(path)
    print("notes added to", len(prs.slides), "slides")


if __name__ == "__main__":
    main()
