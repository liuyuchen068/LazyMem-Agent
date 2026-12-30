"""Render the four BGE formulas with a real LaTeX renderer (CodeCogs) to PNG.

The PNGs are inserted as pictures in the BGE slide, not re-typed as PPT text.
"""
from __future__ import annotations

import urllib.parse
from pathlib import Path

import requests
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

FORMULAS = {
    "bge_formula_encode.png": r"e(x)=\mathrm{Normalize}(\mathrm{CLS}(\mathrm{BERT}(x)))\in\mathbb{R}^{384}",
    "bge_formula_cos.png": r"s_{\mathrm{cos}}(q,d)=\frac{e(q)^{\top}e(d)}{\|e(q)\|_2\,\|e(d)\|_2}",
    "bge_formula_z.png": r"z(s)=\frac{s-\mu_s}{\sigma_s}",
    "bge_formula_fusion.png": r"s(q,d)=(1-w)\,z\big(s_{\mathrm{BM25}}(q,d)\big)+w\,z\big(s_{\mathrm{cos}}(q,d)\big)",
}


def main():
    for name, latex in FORMULAS.items():
        url = "https://latex.codecogs.com/png.latex?\\dpi{300}\\bg{transparent} " + urllib.parse.quote(latex)
        r = requests.get(url, timeout=60)
        r.raise_for_status()
        if not r.content.startswith(b"\x89PNG"):
            raise RuntimeError(f"{name}: unexpected content type {r.headers.get('content-type')}")
        p = OUT / name
        p.write_bytes(r.content)
        with Image.open(p) as im:
            print(name, im.size)


if __name__ == "__main__":
    main()
