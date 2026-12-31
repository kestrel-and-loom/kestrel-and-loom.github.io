"""Run from the project root with python3 _checks/site.py."""
import json
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = []
        self.links = []
        self.fields = set()
        self.types = set()
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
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
        if attrs.get("property") == "og:image":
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
        for name in page.types:
            self.assertIn(f"<option>{name}</option>", self.home)

    def test_domain(self):
        self.assertEqual(Path("CNAME").read_text().strip(), "kestrelandloom.com")
        data = re.search(r'application/ld\+json">(.*?)</script>', self.home, re.S)
        self.assertEqual(json.loads(data.group(1))["url"], "https://kestrelandloom.com/")


if __name__ == "__main__":
    unittest.main()
