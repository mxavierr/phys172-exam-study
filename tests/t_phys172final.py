"""Exercise the production browser worker from a static site at a Pages project path."""
import functools
import json
from pathlib import Path
import sys
import threading

from playwright.sync_api import expect, sync_playwright
from _serve import _Quiet, _Server


class ProjectPath(_Quiet):
    def translate_path(self, path):
        return super().translate_path(path.removeprefix("/phys172-exam-study"))


def site_url():
    if len(sys.argv) > 1:
        return sys.argv[1].rstrip("/") + "/"
    handler = functools.partial(ProjectPath, directory=str(Path("dist").resolve()))
    server = _Server(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}/phys172-exam-study/"


with sync_playwright() as playwright:
    root = site_url()
    browser = playwright.chromium.launch()
    context = browser.new_context(viewport={"width": 390, "height": 844})
    page = context.new_page()
    page.set_default_timeout(30_000)
    # WebAssembly startup on a cold runner can exceed Playwright’s 5s assertion default.
    expect.set_options(timeout=30_000)
    page.goto(root + "phys172/")
    expect(page.locator(".hubtile")).to_have_count(3)
    errors = []
    requests = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.on("request", lambda request: requests.append(request.url))
    page.on("response", lambda response: errors.append(response.url) if response.status >= 400 else None)
    page.get_by_role("link", name="Final Exam", exact=False).click()

    welcome = page.get_by_role("dialog", name="How to study for the final")
    expect(welcome).to_be_visible()
    assert welcome.evaluate("d => d.scrollWidth <= d.clientWidth")
    page.locator(".choices").wait_for()
    page.keyboard.press("a")
    page.keyboard.press("n")
    welcome.get_by_role("button", name="Got it").click()
    expect(welcome).to_be_hidden()
    expect(page.locator('[role="radio"][aria-checked="true"]')).to_have_count(0)
    worked = page.get_by_role("button", name="Show worked example")
    worked.wait_for()
    expect(page.get_by_text("Exam pass · practice final 1 · 1 of 30", exact=False)).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    page.get_by_role("button", name="Toggle dark mode").click()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    worked.click()
    expect(page.locator(".fb-title", has_text="Guided practice")).to_be_visible()
    page.get_by_role("button", name="Next question").click()
    expect(page.get_by_text("Exam pass · practice final 2 · 2 of 30", exact=False)).to_be_visible()

    export = page.get_by_role("button", name="Export progress")
    with page.expect_download() as download:
        export.click()
    backup = Path(download.value.path()).read_bytes()
    tables = json.loads(backup)["tables"]
    pair = [q for q in tables["questions"] if q["archetype"] in ("itr.orbit_v", "itr.orbit_r")]
    assert len(pair) == 2 and pair[0]["seed"] == pair[1]["seed"], pair

    page.reload()
    expect(welcome).to_be_hidden()
    expect(page.get_by_text("Exam pass · practice final 2 · 2 of 30", exact=False)).to_be_visible()
    page.locator('input[type="file"]').set_input_files(
        {"name": "backup.json", "mimeType": "application/json", "buffer": backup})
    expect(page.get_by_text("Progress imported")).to_be_visible()
    page.get_by_role("button", name="Module 3", exact=False).click()
    expect(page.get_by_role("button", name="Module 3", exact=False)).to_have_attribute("aria-pressed", "false")
    page.get_by_role("button", name="Module 3", exact=False).click()
    expect(page.get_by_role("button", name="Module 3", exact=False)).to_have_attribute("aria-pressed", "true")

    for order in ("Easiest first", "Weakest first", "Exam review"):
        button = page.get_by_role("button", name=order, exact=True)
        button.click()
        expect(button).to_have_attribute("aria-pressed", "true")
        expect(page.get_by_role("radio").first).to_be_enabled()
    ring = page.locator(".ring-row button").first
    ring.click()
    expect(page.locator(".tc-lv").first).to_be_visible()
    ring.click()
    expect(page.locator(".tc-lv")).to_have_count(0)
    page.get_by_role("link", name="Mock final").click()
    page.get_by_role("button", name="Start mock final").click()
    expect(page.get_by_text("Question 1 of 30")).to_be_visible()
    first = page.get_by_role("radio").first
    first.click()
    page.get_by_role("button", name="Flag", exact=True).click()
    expect(page.get_by_text("Answers saved", exact=True)).to_be_visible()
    page.reload()
    expect(page.get_by_text("Question 1 of 30")).to_be_visible()
    expect(first).to_have_attribute("aria-checked", "true")
    expect(page.get_by_role("button", name="Unflag")).to_be_visible()
    page.get_by_role("button", name="Submit exam").click()
    page.get_by_role("button", name="Submit now").click()
    expect(page.locator(".score-big")).to_contain_text("/30")
    assert not errors, errors
    assert all(url.startswith(root) and "/api/" not in url for url in requests), requests
    page.get_by_role("link", name="PHYS 172", exact=True).click()
    expect(page.get_by_text("Best", exact=False).filter(has_text="/ 30")).to_be_visible()
    for path in ("phys172/exam1/", "phys172/exam2/", "ma261/exam1/", "ma261/exam2/"):
        assert context.request.get(root + path).ok, path
    print("PHYS 172 Final: Pages paths, browser engine, paired questions, storage, mock and hub score OK")
