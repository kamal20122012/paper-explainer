"""Fetch a paper into a project folder.

    python -m explainer_kit.fetch <arxiv-id | arxiv-url | path.pdf> <project_dir>

Writes:
  paper/paper.pdf
  paper/meta.json        title, authors, abstract, arxiv id (when known)
  paper/paper.md         full text, page by page (### Page N headers)
  paper/pages/pNN.png    page renders, so figures drawn as vectors are visible
  paper/figures/*.png    embedded raster images
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import pymupdf as fitz

ARXIV_RE = re.compile(r"(\d{4}\.\d{4,5})(v\d+)?|([a-z\-]+(?:\.[A-Z]{2})?/\d{7})")
UA = {"User-Agent": "paper-explainer/0.1"}


def _arxiv_id(src: str) -> str | None:
    if Path(src).exists():
        return None
    m = ARXIV_RE.search(src)
    return m.group(0) if m else None


def _get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def _arxiv_meta(aid: str) -> dict:
    xml = _get(f"https://export.arxiv.org/api/query?id_list={aid}")
    ns = {"a": "http://www.w3.org/2005/Atom"}
    e = ET.fromstring(xml).find("a:entry", ns)
    if e is None:
        return {"arxiv_id": aid}
    clean = lambda s: re.sub(r"\s+", " ", s or "").strip()  # noqa: E731
    return {
        "arxiv_id": aid,
        "title": clean(e.findtext("a:title", namespaces=ns)),
        "authors": [clean(a.findtext("a:name", namespaces=ns)) for a in e.findall("a:author", ns)],
        "abstract": clean(e.findtext("a:summary", namespaces=ns)),
        "published": e.findtext("a:published", namespaces=ns),
    }


def fetch(src: str, project: Path) -> Path:
    out = project / "paper"
    (out / "pages").mkdir(parents=True, exist_ok=True)
    (out / "figures").mkdir(exist_ok=True)
    pdf = out / "paper.pdf"

    aid = _arxiv_id(src)
    meta: dict = {}
    if aid:
        if not pdf.exists():
            pdf.write_bytes(_get(f"https://arxiv.org/pdf/{aid}"))
        try:
            meta = _arxiv_meta(aid)
        except Exception as ex:  # metadata is nice-to-have
            meta = {"arxiv_id": aid, "meta_error": str(ex)}
    else:
        shutil.copyfile(src, pdf)

    doc = fitz.open(pdf)
    meta.setdefault("title", doc.metadata.get("title") or Path(src).stem)
    meta["pages"] = doc.page_count

    md = [f"# {meta.get('title', '')}\n"]
    n_fig = 0
    for i, page in enumerate(doc, 1):
        md.append(f"\n### Page {i}\n\n{page.get_text('text')}")
        page.get_pixmap(dpi=110).save(out / "pages" / f"p{i:02}.png")
        for j, img in enumerate(page.get_images(full=True)):
            try:
                pix = fitz.Pixmap(doc, img[0])
                if pix.width < 120 or pix.height < 120:
                    continue
                if pix.n - pix.alpha >= 4:
                    pix = fitz.Pixmap(fitz.csRGB, pix)
                pix.save(out / "figures" / f"p{i:02}_{j}.png")
                n_fig += 1
            except Exception:
                continue
    (out / "paper.md").write_text("".join(md))
    meta["embedded_figures"] = n_fig
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("project", type=Path)
    a = ap.parse_args()
    out = fetch(a.source, a.project)
    meta = json.loads((out / "meta.json").read_text())
    print(json.dumps({k: meta.get(k) for k in ("title", "pages", "embedded_figures", "arxiv_id")}, indent=2))


if __name__ == "__main__":
    main()
