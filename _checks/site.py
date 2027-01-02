"""Run from the project root with python3 _checks/site.py."""
import json
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree


POLICIES = {"privacy.html", "terms.html", "confidentiality.html"}
PROVIDER_NOTICES = {
    "https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement",
    "https://policies.google.com/privacy",
    "https://stripe.com/privacy",
}


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = []
        self.links = []
        self.fields = set()
        self.types = set()
        self.in_footer = False
        self.in_form = False
        self.footer_links = set()
        self.form_links = set()
        self.provider_links = set()
        self.noindex = False
        self.metadata = {}
        self.refresh = None
        self.feed(path.read_text(encoding="utf-8"))

    def handle_endtag(self, tag):
        if tag == "footer":
            self.in_footer = False
        if tag == "form":
            self.in_form = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "footer":
            self.in_footer = True
        if tag == "form":
            self.in_form = True
        if tag == "meta" and attrs.get("name") == "robots":
            self.noindex = "noindex" in attrs["content"]
        if tag == "meta" and "content" in attrs:
            key = attrs.get("name") or attrs.get("property") or attrs.get("http-equiv")
            self.metadata[key] = attrs["content"]
            if key == "refresh":
                self.refresh = attrs["content"].split("url=")[1]
                self.links.append(self.refresh)
        if tag == "a":
            href = attrs.get("href")
            if self.in_footer:
                self.footer_links.add(href)
            if self.in_form:
                self.form_links.add(href)
            # Only ordinary links may point to the providers, never embedded resources.
            if href in PROVIDER_NOTICES:
                self.provider_links.add(attrs.pop("href"))
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag in {"input", "textarea", "select"} and "name" in attrs:
            self.fields.add(attrs["name"])
        if "data-type" in attrs:
            self.types.add(attrs["data-type"])
        for key in ["href", "src", "action"]:
            if key in attrs:
                self.links.append(attrs[key])
        if "srcset" in attrs:
            self.links.extend(item.split()[0] for item in attrs["srcset"].split(","))
        if attrs.get("property") == "og:image" or attrs.get("name") == "twitter:image":
            self.links.append(attrs["content"])


class Site(unittest.TestCase):
    pages = {file.name: Page(file) for file in Path(".").glob("*.html")}
    home = Path("index.html").read_text(encoding="utf-8")

    def test_links(self):
        for file, page in self.pages.items():
            self.assertEqual(len(page.ids), len(set(page.ids)), file)
            for link in page.links:
                url = urlsplit(link)
                if url.scheme == "mailto":
                    self.assertEqual(url.path, "kestrelandloom@gmail.com")
                    continue
                self.assertIn(url.netloc, {"", "kestrelandloom.com"})
                target = url.path.lstrip("/") or ("index.html" if url.netloc else file)
                self.assertTrue(Path(target).is_file(), (file, target))
                if url.fragment:
                    self.assertIn(url.fragment, self.pages[target].ids, (file, link))

    def test_assets(self):
        for css in Path(".").glob("*.css"):
            for name in re.findall(r"url\(['\"]?([^'\")]+)", css.read_text()):
                self.assertTrue(Path(name).is_file(), name)
        for wide in Path("assets/projects").glob("*-wide.webp"):
            self.assertTrue(wide.with_name(wide.name.replace("-wide", "-phone")).is_file())

    def test_inquiry(self):
        page = self.pages["index.html"]
        self.assertEqual(page.fields, {"name", "business", "email", "type", "budget", "project"})
        self.assertIn("mailto:kestrelandloom@gmail.com", page.links)
        self.assertIn("privacy.html", page.form_links)
        for name in page.types:
            self.assertIn(f"<option>{name}</option>", self.home)

    def test_policy_navigation(self):
        for file, page in self.pages.items():
            if "top" in page.ids:
                self.assertTrue(POLICIES <= page.footer_links, file)
            notices = PROVIDER_NOTICES if file == "privacy.html" else set()
            self.assertEqual(page.provider_links, notices, file)

    def test_policy_drafts(self):
        sitemap = Path("sitemap.xml").read_text()
        for file in POLICIES:
            self.assertTrue(self.pages[file].noindex, file)
            self.assertNotIn(file, sitemap)
            self.assertIn("Draft for review", Path(file).read_text(encoding="utf-8"))

    def test_domain(self):
        self.assertEqual(Path("CNAME").read_text().strip(), "kestrelandloom.com")
        data = re.search(r'application/ld\+json">(.*?)</script>', self.home, re.S)
        self.assertEqual(json.loads(data.group(1))["url"], "https://kestrelandloom.com/")

    def test_public_metadata(self):
        locations = ElementTree.parse("sitemap.xml").findall(".//{*}loc")
        self.assertEqual([node.text for node in locations], ["https://kestrelandloom.com/"])
        for file, page in self.pages.items():
            self.assertEqual(page.noindex, file != "index.html", file)
            if page.refresh:
                self.assertIn(page.refresh, {"index.html", "index.html#work"})
                continue
            self.assertTrue(page.metadata.get("description"), file)
            if file not in POLICIES:
                for key in ("og:title", "og:description", "og:image", "og:image:alt", "twitter:card"):
                    self.assertTrue(page.metadata.get(key), (file, key))
                self.assertTrue(page.metadata["og:image"].startswith("https://kestrelandloom.com/"))

    def test_security_policy(self):
        for file, page in self.pages.items():
            policy = page.metadata["Content-Security-Policy"]
            self.assertIn("default-src 'none'", policy)
            self.assertIn("base-uri 'none'", policy)
            self.assertNotIn("unsafe-", policy)
            self.assertIn("form-action mailto:" if file == "index.html" else "form-action 'none'", policy)

    def test_price_points(self):
        prices = re.findall(r'<span class="price"><small>From</small> (\$[\d,]+)(<small>/month</small>)?', self.home)
        self.assertEqual([(price, bool(month)) for price, month in prices],
                         [("$750", False), ("$1,500", False), ("$2,500", False),
                          ("$49", True), ("$199", True)])


if __name__ == "__main__":
    unittest.main()
