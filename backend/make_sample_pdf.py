"""Generate sample_data/sample_resume.pdf from sample_resume.txt (text-based, ATS-friendly)."""
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent / "sample_data"
lines = (ROOT / "sample_resume.txt").read_text(encoding="utf-8").splitlines()

doc = pymupdf.open()
page = doc.new_page(width=595, height=842)
left, right, y = 48, 547, 54
HEADINGS = {"SUMMARY", "EDUCATION", "EXPERIENCE", "PROJECTS", "SKILLS", "CERTIFICATIONS"}


def wrap(text: str, font: str, size: float, width: float) -> list[str]:
    words, out, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if pymupdf.get_text_length(trial, fontname=font, fontsize=size) <= width:
            cur = trial
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    return out


for i, line in enumerate(lines):
    if not line.strip():
        y += 5
        continue
    if i == 0:
        page.insert_text((left, y), line, fontname="hebo", fontsize=20)
        y += 22
    elif line in HEADINGS:
        y += 6
        page.insert_text((left, y), line, fontname="hebo", fontsize=11)
        page.draw_line((left, y + 3), (right, y + 3), width=0.6)
        y += 15
    elif line.startswith("- "):
        wrapped = wrap(line[2:], "helv", 9.5, right - left - 16)
        page.insert_text((left + 4, y), "\u2022", fontname="helv", fontsize=9.5)
        for w in wrapped:
            page.insert_text((left + 16, y), w, fontname="helv", fontsize=9.5)
            y += 12.2
    else:
        bold = "|" in line and not line.startswith("Languages") and "@" not in line
        font = "hebo" if bold and i > 3 else "helv"
        for w in wrap(line, font, 9.5, right - left):
            page.insert_text((left, y), w, fontname=font, fontsize=9.5)
            y += 12.2
doc.save(ROOT / "sample_resume.pdf")
print("saved", ROOT / "sample_resume.pdf", "y_end=", round(y))
