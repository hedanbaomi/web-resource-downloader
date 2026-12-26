"""Offline UI regression. Run with Python, Playwright and local Chrome: python tests/test_selection.py."""
import unittest
from pathlib import Path

try:
    from playwright.sync_api import expect, sync_playwright
except ModuleNotFoundError:
    sync_playwright = None

ROOT = Path(__file__).resolve().parents[1]


def check_selection(page, screenshot=None):
    unexpected = []
    page.on("pageerror", lambda error: unexpected.append(str(error)))
    page.route("**/*", lambda route: (unexpected.append(route.request.url), route.abort()))
    html = (ROOT / "templates/index.html").read_text(encoding="utf8")
    page.set_content("\n".join(line for line in html.splitlines() if "url_for(" not in line))
    page.add_style_tag(path=ROOT / "static/css/style.css")
    page.add_script_tag(path=ROOT / "static/js/app.js")
    page.evaluate("""() => {
        window.calls = [];
        window.fetch = async path => {
            calls.push(path);
            return {json: async () => window.fixture};
        };
    }""")
    item = {"name": "示例", "url": "https://fixture.invalid/sample"}
    rows = [dict(item, category="video"), dict(item, category="audio"),
            dict(item, category="video", headers={"X-Fixture": "third"})]

    def replace_results(resources):
        page.evaluate("resources => { window.fixture = {resources}; }", resources)
        page.fill("#urlInput", "https://fixture.invalid/")
        page.click("#analyzeBtn")
        expect(page.locator("#analyzeBtn")).to_be_enabled()
        page.evaluate("document.getElementById('toastContainer').replaceChildren()")

    def tab(category):
        page.click(f'.tab[data-category="{category}"]')

    replace_results(rows)
    boxes = page.locator(".resource-checkbox")
    select_all = page.locator("#selectAll")
    clear = page.locator("#clearSelection")
    count = page.locator("#selectedCount")
    download = page.locator("#downloadBtn")
    tab("video")
    boxes.nth(1).press("Space")
    expect(select_all).to_have_js_property("indeterminate", True)
    tab("audio")
    expect(boxes).not_to_be_checked()
    select_all.check()
    tab("video")
    expect(boxes.first).not_to_be_checked()
    expect(boxes.last).to_be_checked()
    expect(count).to_have_text("共选 2 项（其他分类 1 项）")
    assert page.evaluate("getSelectedResources()") == [item, dict(item, headers=rows[2]["headers"])]
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if screenshot:
        page.locator("#resultSection").screenshot(path=screenshot)
    page.evaluate("""() => {
        window.streams = [];
        window.EventSource = class {
            constructor(path) { streams.push(path); }
            close() { this.closed = true; }
        };
        showProgressSection(2);
        setDownloadBusy(true);
        listenProgress('fixture');
        window.oldStream = eventSource;
        oldStream.onerror();
    }""")
    tab("audio")
    expect(count).to_have_text("共选 2 项（其他分类 1 项）")
    expect(download).to_be_enabled()
    recovery = page.locator("#progressRecovery")
    expect(recovery).to_contain_text("原任务可能仍在运行")
    assert page.evaluate("oldStream.closed")
    if screenshot:
        page.locator("#progressSection").screenshot(path=screenshot.with_name("recovery-" + screenshot.name))
    page.evaluate("""() => {
        window.confirm = message => { window.warning = message; return false; };
        startDownload();
    }""")
    assert "重复下载" in page.evaluate("warning")
    assert page.evaluate("calls") == ["/api/analyze"]
    page.click("#reconnectBtn")
    assert page.evaluate("streams") == ["/api/download/progress?task_id=fixture"] * 2
    page.evaluate("""() => {
        oldStream.onerror();
        eventSource.onmessage({data: JSON.stringify({current: 1, total: 2})});
    }""")
    expect(recovery).to_be_hidden()
    tab("video")
    expect(download).to_be_disabled()
    page.evaluate("""() => {
        eventSource.onmessage({data: JSON.stringify({status: 'done', completed_count: 2, total: 2})});
        document.getElementById('toastContainer').replaceChildren();
    }""")
    expect(download).to_be_enabled()
    expect(boxes.last).to_be_checked()
    select_all.check()
    expect(count).to_have_text("共选 3 项（其他分类 1 项）")
    select_all.uncheck()
    tab("image")
    expect(boxes).to_have_count(0)
    expect(select_all).to_be_disabled()
    expect(count).to_have_text("共选 1 项（其他分类 1 项）")
    expect(download).to_be_enabled()
    assert page.evaluate("getSelectedResources()") == [item]
    clear.press("Enter")
    expect(clear).to_be_disabled()
    expect(download).to_be_disabled()
    tab("audio")
    expect(boxes).not_to_be_checked()
    boxes.check()
    replace_results(rows[:2])
    expect(boxes).to_have_count(2)
    expect(count).to_have_text("共选 0 项")
    expect(download).to_be_disabled()
    assert page.evaluate("getSelectedResources()") == []
    assert page.evaluate("calls") == ["/api/analyze"] * 2
    boxes.first.check()
    check_cancel(page, screenshot)
    assert not unexpected, unexpected


def check_cancel(page, screenshot):
    download = page.locator("#downloadBtn")
    cancel = page.locator("#cancelDownloadBtn")
    page.evaluate("""() => {
        window.fetch = async (path, options) => {
            if (path === '/api/download') return {json: async () => ({task_id: window.nextId})};
            if (path !== '/api/download/cancel') throw new Error(path);
            window.cancelledId = JSON.parse(options.body).task_id;
            return new Promise(resolve => { window.reply = ok => resolve({ok, status: 503}); });
        };
    }""")
    for task in ("original", "reconnect"):
        page.evaluate("id => { window.nextId = id; }", task)
        download.click()
        expect(cancel).to_be_enabled()
        if task == "reconnect":
            page.evaluate("reply(true)")
            expect(cancel).to_be_enabled()
            page.evaluate("document.getElementById('toastContainer').replaceChildren()")
            cancel.click()
            page.evaluate("reply(false)")
            expect(cancel).to_be_enabled()
        cancel.press("Enter")
        assert page.evaluate("cancelledId") == task
        expect(cancel).to_be_disabled()
        expect(download).to_be_disabled()
        if task == "reconnect":
            page.evaluate("reply(true); window.lost = eventSource; lost.onerror()")
            page.click("#reconnectBtn")
            assert page.evaluate("streams.at(-1)") == "/api/download/progress?task_id=reconnect"
            page.evaluate("lost.onmessage({data: JSON.stringify({status: 'done'})})")
            assert page.evaluate("currentTaskId") == task
        page.evaluate("""() => {
            window.lastStream = eventSource;
            lastStream.onmessage({data: JSON.stringify({
                status: 'cancelled', completed_count: 1, failed_count: 1, total: 4,
                message: '下载已取消，1个文件失败'
            })});
            lastStream.onerror();
        }""")
        assert page.evaluate("lastStream.closed && eventSource === null && currentTaskId === null")
        expect(page.locator("#progressRecovery")).to_be_hidden()
        expect(page.locator("#currentFile")).to_have_text("下载已取消，1个文件失败")
        expect(page.locator("#progressText")).to_have_text("2 / 4")
        expect(page.locator("#progressPercent")).to_have_text("50%")
        expect(page.locator("#successCount")).to_have_text("1")
        expect(page.locator("#failedCount")).to_have_text("1")
        expect(cancel).to_be_hidden()
        expect(download).to_be_enabled()
        expect(download).to_have_attribute("aria-busy", "false")
        expect(page.locator(".toast").last).to_have_text("下载已取消，1个文件失败")
        page.evaluate("document.getElementById('toastContainer').replaceChildren()")
    if screenshot:
        page.locator("#progressSection").screenshot(
            path=screenshot.with_name("cancel-" + screenshot.name), animations="disabled")


@unittest.skipUnless(sync_playwright, "Install Playwright and Chrome for offline browser tests")
class SelectionTest(unittest.TestCase):
    def test_selection(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome")
            for width, height in [(1440, 900), (900, 1200), (360, 800), (320, 680)]:
                with self.subTest(width=width):
                    page = browser.new_page(viewport={"width": width, "height": height}, offline=True)
                    check_selection(page)
                    page.close()
            browser.close()


if __name__ == "__main__":
    unittest.main()
