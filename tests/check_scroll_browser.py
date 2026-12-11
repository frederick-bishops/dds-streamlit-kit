"""Exercise the gallery in Chromium. Start demo_app.py before running this check."""
import argparse
from pathlib import Path
import shutil

from playwright.sync_api import expect, sync_playwright


def check(browser, url, width, height, screenshots):
    page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
    problems = []
    page.on("pageerror", lambda error: problems.append(str(error)))
    page.on("console", lambda m: problems.append(m.text) if m.type in ("warning", "error") else None)
    page.goto(url)
    page.get_by_role("heading", name="Geoeconomic toolkit gallery").wait_for()
    page.get_by_text("1 · Choose", exact=True).click()
    main = page.get_by_test_id("stMain")
    for index, stage in enumerate(("Choose", "Understand", "Try", "Compare"), 1):
        expect(page.get_by_text(f"Stage {index} of 4.", exact=False)).to_be_visible()
        if index > 1:
            # Wait for the client-side command. Keeping the stage body identical catches
            # bugs masked by the browser clamping the scroll offset on short pages.
            page.wait_for_function("""() => document.querySelector('[data-testid="stMain"]').scrollTop === 0""",
                                   timeout=5000)
            assert page.evaluate("window.scrollY") == 0
        assert not page.get_by_test_id("stException").count()
        assert main.evaluate("el => el.scrollWidth <= el.clientWidth")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator(".js-plotly-plot").first.wait_for()
        if screenshots:
            page.screenshot(path=str(screenshots / f"kit-{width}-{index}.png"))
        if index < 4:
            main.evaluate("el => el.scrollTo(0, el.scrollHeight)")
            before = main.evaluate("el => el.scrollTop")
            assert before > 0, "The test needs a page that scrolls."
            next_button = page.get_by_role("button", name="Next:", exact=False)
            next_button.click()
            print(f"{width}x{height} · {stage} · Next from {before:g}px", flush=True)
    assert not problems, problems
    page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        try:
            for w, h in ((1440, 1000), (390, 844)):
                check(browser, args.url, w, h, args.screenshots)
        finally:
            browser.close()
