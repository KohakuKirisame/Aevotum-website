"""Verify the Pages artifact, language pairs, links and published demo fields."""
from collections import Counter
from html.parser import HTMLParser
import hashlib
import json
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

from build import OUT, PAGES, PROJECT, directory


class HTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = Counter()
        self.references = []
        self.alternates = {}
        self.canonical = None
        self.lang = ""
        self.h1 = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids[a["id"]] += 1
        if tag == "html":
            self.lang = a["lang"]
        if tag == "h1":
            self.h1 += 1
        if tag == "link" and a.get("rel") == "alternate":
            self.alternates[a["hreflang"]] = a["href"]
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a["href"]
        for attr in ("src", "href"):
            if attr in a:
                self.references.append(a[attr])


def check_symbols():
    # Fingerprints of the exact left-hand groups in the public horizontal logo masters.
    expected = {'dark': 'a0f3e07f93fcd193d6fcaf98918448ddc0ff62975fd4f59f90dc0b0dcf134a37', 'light': '6310f267de71c8baa23b7eb4da3d702987e6547369bd0288de71510fbc32a4aa'}
    for surface, fingerprint in expected.items():
        svg = (OUT / "assets" / "brand" / f"symbol-on-{surface}.svg").read_text()
        root = ET.fromstring(svg)
        assert root.get("viewBox") == "0 0 360 360"
        assert [node.tag.split("}")[-1] for node in root] == ["title", "g"]
        group = svg[svg.index("<g "):svg.rindex("</g>") + 4]
        assert hashlib.sha256(group.encode()).hexdigest() == fingerprint, surface
    assert (OUT / "assets/mark.svg").read_bytes() == (OUT / "assets/brand/symbol-on-light.svg").read_bytes()


def check():
    check_symbols()
    html = {}
    base = PROJECT["site_url"]
    for lang in ("en", "zh"):
        for route in PAGES:
            path = OUT / directory(lang, route) / "index.html"
            doc = HTML()
            doc.feed(path.read_text())
            assert doc.lang == ("en" if lang == "en" else "zh-CN"), path
            assert doc.h1 == 1 and all(n == 1 for n in doc.ids.values()), path
            urls = {
                name: base + (directory(code, route) + "/").lstrip("/")
                for name, code in (("en", "en"), ("zh-CN", "zh"), ("x-default", "en"))
            }
            assert doc.alternates == urls and doc.canonical == urls[doc.lang], path
            html[path.resolve()] = doc
    root = OUT.resolve()
    for path, doc in html.items():
        for ref in doc.references:
            u = urlsplit(ref)
            if u.scheme or u.netloc:
                assert u.scheme == "https", ref
                continue
            assert not ref.startswith("/"), (path, ref)
            dest = (path.parent / unquote(u.path)).resolve() if u.path else path
            if dest.is_dir():
                dest /= "index.html"
            assert dest.is_relative_to(root) and dest.is_file(), (path, ref)
            if u.fragment:
                assert dest in html and u.fragment in html[dest].ids, (path, ref)
    common = {"site.css","site.js","mark.svg","continuity.svg","share.png","reports/matched.json","reports/mismatched.json",
              "fonts/dm-sans.woff2","fonts/dm-sans-OFL.txt","fonts/instrument-serif-italic.woff2","fonts/instrument-serif-italic-OFL.txt"}
    common.update({
        "motion/motion.css", "motion/motion.js", "motion/LICENSE-MIT.txt",
        "moments/moments.js", "moments/lib.js", "moments/pinned-chapters/moment.js", "moments/pinned-chapters/moment.css",
        "protocol.css", "aevotum-logo-dark.svg",
        "brand/symbol-on-dark.svg","brand/symbol-on-light.svg","brand/symbol-on-dark.png","brand/symbol-on-light.png",
    })
    expected = {p.relative_to(root).as_posix() for p in html} | {"assets/"+n for n in common} | {"robots.txt","sitemap.xml",".nojekyll"}
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    assert actual == expected, actual.symmetric_difference(expected)
    ok, bad = [json.loads((OUT/"assets"/"reports"/(x+".json")).read_text()) for x in ("matched","mismatched")]
    assert ok["outcome"] == "verified" and ok["as_of_height"] == "31"
    assert bad["outcome"] == "rejected" and bad["error"]["code"] == "ENDPOINT_MISMATCH"
    assert bad["checks"]["endpoint"] == "failed" and ok["checks"]["endpoint"] == "passed"
    for r in (ok, bad):
        assert r["execution_profile"] == "local" and r["latest_state"] == "not_established"
        assert r["distributed_finality"] == "not_applicable"
    print(f"{len(html)} pages, language pairs, routes, fragments, reports and {len(actual)} public files verified.")


if __name__ == "__main__":
    check()
