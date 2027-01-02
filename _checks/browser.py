"""Run from the root with Playwright for Python and Chromium. No messages leave the browser."""
import os
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def inquiry(page):
    form = page.locator("#inquiry")
    kind = form.locator("select[name=type]")
    budget = form.locator("select[name=budget]")
    selected = form.locator(".selection")
    feedback = form.get_by_role("status")
    manual = form.locator(".manual textarea")
    copy = form.locator("#copy")
    submit = form.locator("[type=submit]")
    copy.click()
    expect(form.locator("[name=name]")).to_be_focused()
    assert form.locator("[name=name]").evaluate("e => e.validity.valueMissing && !e.validity.customError")
    for selector in [".service", "#sites .plan", "#care .plan"]:
        if "care" in selector:
            page.locator('[aria-controls="care"]').click()
        for link in page.locator(selector).all():
            link.click()
            expect(kind).to_have_value(link.get_attribute("data-type"))
            plan = link.get_attribute("data-plan")
            if plan:
                expect(selected.locator("span")).to_have_text(plan)
            else:
                expect(selected).to_be_hidden()
            expect(budget).to_have_value("Monthly care" if kind.input_value() == "Ongoing support" else "")
    budget.select_option(label="Open to guidance")
    selected.get_by_role("button").click()
    expect(selected).to_be_hidden()
    expect(kind).to_be_focused()
    kind.select_option(label="Website redesign")
    expect(budget).to_have_value("Open to guidance")
    page.locator("#care .plan").first.click()
    expect(budget).to_have_value("Open to guidance")
    form.locator("[name=name]").fill("  ")
    form.locator("[name=email]").fill("qa@example.invalid")
    project = form.locator("[name=project]")
    project.fill("A & B = 50% #1\nCafé ☀")
    submit.click()
    expect(form.locator("[name=name]")).to_be_focused()
    form.locator("[name=name]").fill("Example")
    form.locator("[name=email]").fill("invalid")
    submit.click()
    expect(form.locator("[name=email]")).to_be_focused()
    form.locator("[name=email]").fill("qa@example.invalid")
    submit.click()
    parsed = urlsplit(page.evaluate("window.capturedDraft"))
    assert parsed.scheme == "mailto" and parsed.path == "kestrelandloom@gmail.com"
    fields = parse_qs(parsed.query)
    assert set(fields) == {"subject", "body"} and fields["subject"] == ["Website project inquiry"]
    body = fields["body"][0]
    assert "Interested in: Basic maintenance" in body and "A & B = 50% #1\r\nCafé ☀" in body
    page.evaluate("""Object.defineProperty(navigator, 'clipboard', {
      configurable: true, value: {writeText: async text => {window.copied = text}}
    })""")
    copy.click()
    expect(feedback).to_contain_text("Copied")
    assert page.evaluate("window.copied") == body
    page.evaluate("() => { navigator.clipboard.writeText = async () => {throw Error('denied')}; }")
    copy.click()
    expect(manual).to_be_visible()
    assert manual.input_value() == body.replace("\r\n", "\n")
    project.fill("z" * 3000)
    expect(manual).to_be_hidden()
    expect(manual).to_have_value("")
    page.evaluate("window.capturedDraft = null")
    submit.click()
    expect(feedback).to_contain_text("too long")
    assert manual.input_value().endswith("z" * 3000) and page.evaluate("window.capturedDraft") is None
    kind.select_option(label="New website")
    expect(selected).to_be_hidden()
    expect(manual).to_be_hidden()
    expect(feedback).to_be_empty()
    budget.select_option(value="")
    project.fill("   ")
    copy.click()
    expect(project).to_be_focused()
    assert project.evaluate("e => e.validity.customError")
    project.fill("I need a quote")
    kind.select_option(value="")
    submit.click()
    expect(kind).to_be_focused()
    kind.select_option(label="Not sure yet")
    submit.click()
    fields = parse_qs(urlsplit(page.evaluate("window.capturedDraft")).query)
    assert "Estimated budget: Not specified" in fields["body"][0]
    assert "Interested in:" not in fields["body"][0]


def degraded_resources(browser, base):
    # JS is enabled, but the network never supplies the studio script.
    page = browser.new_page(viewport={"width": 360, "height": 640})
    page.route("**/studio.js", lambda route: route.abort())
    page.goto(base)
    expect(page.locator(".menu")).to_be_hidden()
    expect(page.locator("#nav")).to_be_visible()
    page.locator('#nav a[href="#pricing"]').click()
    expect(page.locator("#care")).to_be_visible()
    expect(page.locator(".email")).to_be_visible()
    page.close()

    page = browser.new_page(viewport={"width": 568, "height": 320}, reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.add_init_script("delete window.IntersectionObserver")
    page.goto(base)
    page.locator(".menu").click()
    page.locator('#nav a[href="#faq"]').click()
    assert page.url.endswith("#faq")
    expect(page.locator("#motion")).to_be_hidden()
    expect(page.locator(".sculpture img")).to_be_visible()
    expect(page.locator("#copy")).to_be_visible()
    assert not errors, errors
    page.close()
    print("Pass unavailable script and observer fallbacks")


def home(page, width):
    if width <= 930:
        menu = page.locator(".menu")
        menu.click()
        expect(page.locator("#nav a").first).to_be_focused()
        page.keyboard.press("Escape")
        expect(menu).to_be_focused()
    for link in page.locator("#nav a").all():
        if width <= 930:
            menu.click()
        link.click()
        assert page.url.endswith(link.get_attribute("href"))
        if width <= 930:
            expect(menu).to_have_attribute("aria-expanded", "false")
    for mode in ("phone", "wide"):
        button = page.locator(f'[data-view="{mode}"]')
        button.click()
        expect(button).to_have_attribute("aria-pressed", "true")
        for img in page.locator(".project img").all():
            img.scroll_into_view_if_needed()
            img.evaluate("img=>img.decode()")
            assert img.get_attribute("src").endswith(f"-{mode}.webp")
    for item in page.locator("#faq summary").all():
        item.click()
        expect(item.locator("+ p")).to_be_visible()
        item.press("Enter")
        expect(item.locator("+ p")).to_be_hidden()
    for target in ("care", "sites"):
        page.locator(f'[aria-controls="{target}"]').click()
        expect(page.locator("#" + target)).to_be_visible()
    inquiry(page)
    page.locator(".to-top").click()
    knot = page.locator("#knot")
    if page.locator(".hero.interactive").count():
        knot.focus()
        page.keyboard.press("ArrowLeft")
        expect(knot).to_have_css("opacity", "1")
        page.keyboard.press("Home")
        page.keyboard.press("Tab")
        button = page.locator("#motion")
        expect(button).to_be_focused()
        expect(button).to_have_accessible_name("Play animation")
        button.press("Enter")
        expect(page.locator(".sculpture")).to_have_css("animation-play-state", "running")
        button.press("Space")
        expect(page.locator(".sculpture")).to_have_css("animation-play-state", "paused")
    else:
        expect(page.locator("#motion")).to_be_hidden()
        expect(page.locator(".sculpture img")).to_be_visible()


def check(browser, base, width):
    page = browser.new_page(viewport={"width": width, "height": 850}, reduced_motion="reduce",
                            has_touch=width < 1000, is_mobile=width < 1000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
    # Exercise real draft construction, replacing only the mail-client launch in this test.
    js = Path("studio.js").read_text()
    assert js.count("window.location.href = url;") == 1
    page.route("**/studio.js", lambda r: r.fulfill(content_type="text/javascript",
               body=js.replace("window.location.href = url;", "window.capturedDraft = url;")))
    for path in sorted(Path(".").glob("*.html")):
        page.goto(base + path.name)
        if path.stem.startswith("indexb") or path.stem == "portfolio":
            page.wait_for_url(base + "index.html" + ("#work" if path.stem == "portfolio" else ""))
            continue
        page.evaluate("document.fonts.ready")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (path, width)
        expect(page.locator("main h1")).to_have_count(1)
        if path.stem == "index":
            home(page, width)
        elif page.locator(".contents").count():
            toc = page.locator(".contents")
            if not toc.evaluate("el=>el.open"):
                toc.locator("summary").click()
            for link in toc.locator("a").all():
                link.click()
                assert page.url.endswith(link.get_attribute("href"))
            toc.locator("summary").click()
            expect(toc.locator("nav")).to_be_hidden()
        else:
            for link in page.locator('a[href^="#"]:visible:not(.skip)').all():
                link.click()
                assert page.url.endswith(link.get_attribute("href"))
    assert not errors, errors
    print(f"Pass {width}px, all pages and inquiry paths")
    page.close()


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(Path.cwd())))
    Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"),
                                     args=["--enable-unsafe-swiftshader"])
        for width in (390, 768, 1440):
            check(browser, base, width)
        page = browser.new_page(java_script_enabled=False, viewport={"width": 360, "height": 740})
        page.goto(base)
        expect(page.locator("#nav")).to_be_visible()
        expect(page.locator("#care")).to_be_visible()
        expect(page.locator("#sites")).to_be_visible()
        expect(page.locator(".email")).to_be_visible()
        expect(page.locator("#motion")).to_be_hidden()
        print("Pass no-script fallback")
        page.close()
        degraded_resources(browser, base)
        browser.close()
    server.shutdown()
