"""Capture and annotate the Streamlit screenshots used as Figures 1 and 2 of the final report.

Start the application first, then run this script with a Python that has Playwright
(``pip install playwright`` and ``playwright install chromium``) and Pillow:

    .venv/bin/python -m streamlit run starter/app.py --server.port 8501
    python report/make_screenshots.py --url http://localhost:8501

It types each query into the running app, takes a screenshot at twice the CSS pixel density,
crops the part the report discusses and draws the numbered markers that the figure captions
explain. It writes report/figures/fig_answer.png, fig_refusal.png, fig_inspector_explain.png
and fig_dashboard.png, the files report/build_final_report.py embeds.
"""
from __future__ import annotations

import argparse
import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import Page, sync_playwright

OUT = Path(__file__).resolve().parent / "figures"
SCALE = 2                        # device pixels per CSS pixel
VIEWPORT = {"width": 1120, "height": 2000}
MARGIN = 44                      # CSS px kept left of a column, where the markers go
MARKER = (198, 40, 40)           # dark red, still dark in a greyscale print
FONT = "C:/Windows/Fonts/arialbd.ttf"


# ----------------------------------------------------------------------------- browser helpers
def settle(page: Page, text: str | None = None) -> None:
    """Wait until ``text`` is shown and Streamlit has finished the current script run."""
    if text:
        page.get_by_text(text, exact=False).first.wait_for(state="visible", timeout=30000)
    page.wait_for_timeout(600)
    page.wait_for_function(
        "() => ![...document.querySelectorAll('[data-testid=\"stStatusWidget\"]')]"
        ".some(el => el.innerText.includes('Running'))", timeout=30000)
    page.wait_for_timeout(400)


def ask(page: Page, query: str, expect: str) -> None:
    box = page.get_by_label("Ask a question about university regulations")
    box.fill(query)
    box.press("Enter")
    settle(page, expect)
    page.evaluate("document.fonts.ready")


def bbox(page: Page, selector: str | None = None, text: str | None = None, nth: int = 0) -> dict:
    loc = page.locator(selector) if selector else page.get_by_text(text, exact=False)
    box = loc.nth(nth).bounding_box()
    if box is None:
        raise RuntimeError(f"not visible: {selector or text}")
    return box


def shot(page: Page) -> Image.Image:
    return Image.open(io.BytesIO(page.screenshot())).convert("RGB")


# ----------------------------------------------------------------------------- drawing helpers
def crop(image: Image.Image, left: float, top: float, right: float, bottom: float) -> Image.Image:
    return image.crop(tuple(round(v * SCALE) for v in (left, top, right, bottom)))


def annotate(image: Image.Image, origin: tuple[float, float], x: float, marks: list[tuple[int, dict]]) -> Image.Image:
    """Draw numbered discs at page x-coordinate ``x``, each level with the middle of its element box."""
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(FONT, 17 * SCALE)
    r = 13 * SCALE
    for number, box in marks:
        cx = (x - origin[0]) * SCALE
        cy = (box["y"] + min(box["height"], 24) / 2 - origin[1]) * SCALE
        draw.ellipse((cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3), fill="white")
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=MARKER)
        draw.text((cx, cy + SCALE), str(number), fill="white", font=font, anchor="mm")
    return image


def save(image: Image.Image, name: str) -> None:
    path = OUT / name
    image.save(path, optimize=True)
    print(path.relative_to(OUT.parent.parent).as_posix(), image.size)


def column(page: Page) -> tuple[float, float]:
    """Left and right page x of the main column (the tab bar spans it)."""
    tabs = bbox(page, '[data-baseweb="tab-list"]')
    return tabs["x"], tabs["x"] + tabs["width"]


# ----------------------------------------------------------------------------- figures
def figure_answer(page: Page) -> None:
    ask(page, "How do I reset my Student Portal password?", "matching documents")
    col_left, col_right = column(page)
    query = bbox(page, text="Ask a question about university regulations")
    card = bbox(page, ".orca-card-featured")
    left, top = col_left - MARGIN, query["y"] - 10
    image = crop(shot(page), left, top, col_right + 12, card["y"] + card["height"] + 10)
    save(annotate(image, (left, top), col_left - 22, [
        (1, bbox(page, text="Intent: technical_support")),
        (2, bbox(page, text="Passed both gates")),
        (3, bbox(page, ".orca-card-featured .orca-meta-row")),
        (4, bbox(page, ".orca-card-featured .orca-meter-container")),
        (5, bbox(page, ".orca-card-featured .orca-answer")),
    ]), "fig_answer.png")


def figure_refusal(page: Page) -> None:
    ask(page, "Can I rent a kayak from the campus recreation center?", "Information not found")
    col_left, col_right = column(page)
    # Starts at the refusal banner: the query box is already in Figure 1(a), and the
    # two buttons above it can wrap at twice the pixel density.
    banner = bbox(page, '[data-testid="stAlertContainer"]', nth=0)
    panel = bbox(page, '[data-testid="stAlertContainer"]', nth=1)
    left, top = col_left - MARGIN, banner["y"] - 10
    image = crop(shot(page), left, top, col_right + 12, panel["y"] + panel["height"] + 10)
    save(annotate(image, (left, top), col_left - 22, [
        (6, bbox(page, text="Information not found")),
        (7, bbox(page, text="Why it was rejected")),
        (8, bbox(page, text="Topics it covers")),
        (9, bbox(page, text="Tips:")),
    ]), "fig_refusal.png")


def figure_inspector(page: Page) -> None:
    page.get_by_text("Research & Inspector Mode").first.click()
    settle(page, "Intent Confidence Gate")
    ask(page, "Two of my finals overlap on the same day - who do I tell?", "matching documents")
    page.get_by_text("Feature Attribution").first.click()
    settle(page, "Top Overlapping Features")
    image = shot(page)
    # Left: the sidebar from the cosine slider to the top-k slider, with a margin for the markers.
    sidebar = bbox(page, '[data-testid="stSidebar"]')
    cosine = bbox(page, '[data-testid="stSlider"]', nth=0)
    top_k = bbox(page, '[data-testid="stSlider"]', nth=2)
    s_top = cosine["y"] - 10
    raw = crop(image, 0, s_top, sidebar["width"] - 12, top_k["y"] + top_k["height"] + 10)
    strip = Image.new("RGB", (raw.width + MARGIN * SCALE, raw.height), raw.getpixel((4, 4)))
    strip.paste(raw, (MARGIN * SCALE, 0))
    annotate(strip, (-MARGIN, s_top), cosine["x"] - 22, [
        (1, bbox(page, text="Intent Confidence Gate")),
        (2, bbox(page, text="Top-K Cards")),
    ])
    # Right: the first card, its explain() table and the head of the second card.
    col_left, col_right = column(page)
    heading = bbox(page, text="matching documents")
    m_left, m_top = col_left - MARGIN, heading["y"] - 8
    second_meter = bbox(page, ".orca-card .orca-meter-container", nth=0)
    main = crop(image, m_left, m_top, col_right + 12, second_meter["y"] + second_meter["height"] + 14)
    annotate(main, (m_left, m_top), col_left - 22, [
        (3, bbox(page, ".orca-card-featured .orca-meter-container")),
        (4, bbox(page, text="Top Overlapping Features")),
        (5, bbox(page, ".orca-card .orca-question", nth=0)),
    ])
    gap = 12 * SCALE
    canvas = Image.new("RGB", (strip.width + gap + main.width, max(strip.height, main.height)), "white")
    # The sidebar colour runs down the whole left column, as in the app.
    canvas.paste(Image.new("RGB", (strip.width, canvas.height), raw.getpixel((4, 4))), (0, 0))
    canvas.paste(strip, (0, 0))
    canvas.paste(main, (strip.width + gap, 0))
    save(canvas, "fig_inspector_explain.png")


def figure_dashboard(page: Page) -> None:
    page.get_by_role("tab", name="Dashboard").click()
    settle(page, "Held-out dev split")
    col_left, col_right = column(page)
    title = bbox(page, text="Benchmark Evaluation")
    dev = page.get_by_text("Held-out dev split").first
    paragraph = dev.locator("xpath=ancestor-or-self::p[1]").bounding_box()
    left, top = col_left - MARGIN, title["y"] - 10
    image = crop(shot(page), left, top, col_right + 12, paragraph["y"] + paragraph["height"] + 10)
    save(annotate(image, (left, top), col_left - 22, [
        (6, bbox(page, text="Overall Full MRR")),
        (7, bbox(page, text="OOC Rejection")),
        (8, dev.bounding_box()),
    ]), "fig_dashboard.png")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8501")
    args = parser.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for build in (figure_answer, figure_refusal, figure_inspector, figure_dashboard):
            page = browser.new_page(viewport=VIEWPORT, device_scale_factor=SCALE)
            page.goto(args.url)
            settle(page, "HANU Student Knowledge Assistant")
            build(page)
            page.close()
        browser.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
