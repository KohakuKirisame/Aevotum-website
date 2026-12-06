"""Verify the Pages artifact, language pairs, links and published demo fields."""
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import unquote, urlsplit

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


def check():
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
