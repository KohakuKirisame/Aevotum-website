"""Verify the Pages artifact, language pairs, links and published demo fields."""
from base64 import b64decode
from collections import Counter
from html.parser import HTMLParser
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

from sdk_downloads import release_files
from build import DESKTOP, OUT, PAGES, PROJECT, ROOT, directory


class HTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = Counter()
        self.references = []
        self.alternates = {}
        self.canonical = None
        self.lang = ""
        self.h1 = 0
        self.in_header = False
        self.in_brand_link = False
        self.header_symbols = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "header":
            self.in_header = True
        elif tag == "a" and self.in_header:
            self.in_brand_link = "brand" in a.get("class", "").split()
        elif tag == "img" and self.in_brand_link:
            self.header_symbols.append(a["src"])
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
        if tag == "source" and "srcset" in a:
            self.references.extend(item.strip().split()[0] for item in a["srcset"].split(","))
        for attr in ("src", "href"):
            if attr in a:
                self.references.append(a[attr])

    def handle_endtag(self, tag):
        if tag == "a":
            self.in_brand_link = False
        if tag == "header":
            self.in_header = False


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
    approved_symbol = (OUT / "assets/brand/symbol-on-dark.svg").read_bytes()
    html = {}
    base = PROJECT["site_url"]
    for lang in ("en", "zh"):
        for route in PAGES:
            path = OUT / directory(lang, route) / "index.html"
            doc = HTML()
            doc.feed(path.read_text())
            assert doc.lang == ("en" if lang == "en" else "zh-CN"), path
            assert doc.h1 == 1 and all(n == 1 for n in doc.ids.values()), path
            assert len(doc.header_symbols) == 1, (path, "missing or duplicate navigation symbol")
            mime, _, encoded = doc.header_symbols[0].partition(",")
            assert mime == "data:image/svg+xml;base64", (path, "navigation symbol must ship with the page")
            assert b64decode(encoded, validate=True) == approved_symbol, (path, "navigation symbol differs from the official crop")
            urls = {
                name: base + (directory(code, route) + "/").lstrip("/")
                for name, code in (("en", "en"), ("zh-CN", "zh"), ("x-default", "en"))
            }
            assert doc.alternates == urls and doc.canonical == urls[doc.lang], path
            html[path.resolve()] = doc
    root = OUT.resolve()
    navigation_versions = set()
    for path, doc in html.items():
        for ref in doc.references:
            if ref == doc.header_symbols[0]:
                continue
            u = urlsplit(ref)
            if u.scheme or u.netloc:
                assert u.scheme == "https", ref
                continue
            assert not ref.startswith("/"), (path, ref)
            dest = (path.parent / unquote(u.path)).resolve() if u.path else path
            if dest.is_dir():
                dest /= "index.html"
            assert dest.is_relative_to(root) and dest.is_file(), (path, ref)
            if u.path and dest in html:
                assert re.fullmatch(r"v=[0-9a-f]{12}", u.query), (path, "unversioned page link", ref)
                navigation_versions.add(u.query)
            if u.fragment:
                assert dest in html and u.fragment in html[dest].ids, (path, ref)
    assert len(navigation_versions) == 1, ("mixed navigation versions", navigation_versions)
    common = {"site.css","site.js","mark.svg","continuity.svg","share.png","reports/matched.json","reports/mismatched.json","reports/verification-report-v1.json",
              "fonts/dm-sans.woff2","fonts/dm-sans-OFL.txt","fonts/instrument-serif-italic.woff2","fonts/instrument-serif-italic-OFL.txt"}
    for lang in ("en", "zh"):
        doc = html[(OUT / directory(lang, "docs") / "index.html").resolve()]
        assert "desktop" in doc.ids and DESKTOP["previous"]["ci"] in doc.references
        assert "wasm" in doc.ids and PROJECT["ci"] in doc.references
        assert "typescript" in doc.ids and f'{PROJECT["software"]}/blob/{PROJECT["sdk_package"]["source"]}/packages/sdk-js/README.md' in doc.references
        assert f'{PROJECT["software"]}/blob/{PROJECT["checkpoint"]}/crates/sdk-wasm/README.md' in doc.references
        guide = html[(OUT / directory(lang, "sdk") / "index.html").resolve()]
        assert {"start", "rust", "cnsa2", "cbom", "typescript", "jvm", "swift", "php", "cpp", "python",
                "external-checkpoints", "reports"}.issubset(guide.ids)
        agreements=json.loads((ROOT/"content/agreements.json").read_bytes())
        assert re.fullmatch(r"[a-f0-9]{40}", agreements["source"]) and "agreements" in guide.ids
        n1=json.loads((ROOT/"content/n1.json").read_bytes())
        assert re.fullmatch(r"[a-f0-9]{40}", n1["source"])
        assert n1["evidence"] == "local-macos-arm64" and n1["header_height"] == n1["state_height"] + 1
        assert n1["amount"] == 100 and n1["fee"] == 1
        assert DESKTOP["version"] == "0.5.0" and "desktop-archive" in doc.ids
        assert DESKTOP["acceptance"]["windows"] == {"status": "passed", "source": "maintainer-confirmation"}
        assert DESKTOP["acceptance"]["macos"]["status"] == "passed"
        assert f'{PROJECT["software"]}/tree/{DESKTOP["source"]}/apps/vault-desktop' in doc.references
        assert n1["threshold"] == 3 and n1["validators"] == 4 and n1["conflict"] == "REPLAYED_NONCE"
        assert "n1" in doc.ids and "n1" in guide.ids and n1["ci"] in doc.references
        assert f'{PROJECT["software"]}/blob/{n1["source"]}/network/n1/README.md' in doc.references
        assert f'{PROJECT["software"]}/blob/{agreements["source"]}/crates/sdk/AGREEMENTS.md' in guide.references
        assert (agreements["original"]["round"], agreements["amendment"]["round"]) == ("1","2")
        assert agreements["original"]["signing_epoch"]=="0" and agreements["original"]["current_epoch"]=="1"
        assert agreements["static_stale"]=="valid" and agreements["decision"]=="rejected"
        sdk_version = PROJECT["sdk_package"]["version"]
        registry = PROJECT["crates_io_published"]
        rust_install_reference = (f"https://crates.io/crates/aevotum-sdk/{sdk_version}" if registry else
                                  f'{PROJECT["software"]}/tree/sdk-v{sdk_version}/crates/sdk')
        assert rust_install_reference in guide.references
        sdk_release = PROJECT["software"] + "/releases/download/sdk-v" + sdk_version + "/"
        guide_html = (OUT / directory(lang, "sdk") / "index.html").read_text()
        action_ref = f'uses: KohakuKirisame/Aevotum@{PROJECT["cbom_action"]}'
        workflow = next(block for block in re.findall(r"<pre><code>(.*?)</code></pre>", guide_html, re.S) if action_ref in block)
        assert workflow.startswith("<!--email_off-->") and workflow.endswith("<!--/email_off-->")
        assert PROJECT["cbom_ci"] in guide.references
        assert sdk_release + "repository-1.6.cdx.json" in guide.references
        assert f'{PROJECT["software"]}/blob/{PROJECT["cbom_action"]}/crates/scanner/README.md' in guide.references
        assert sdk_release + "aevotum-checkpoint-example.zip" in guide.references
        assert sdk_release + "SHA256SUMS.txt" in guide.references
        for target in ("x86_64-unknown-linux-gnu", "x86_64-pc-windows-msvc", "aarch64-apple-darwin",
                       "aarch64-apple-ios", "aarch64-apple-ios-sim", "aarch64-linux-android"):
            assert f"{sdk_release}aevotum-sdk-{sdk_version}-{target}.zip" in guide.references
        assert "external-checkpoints" in doc.ids
        skin = "desktop/" + ("" if lang == "en" else "zh-")
        for prefix in ("", "request-", "history-", "custody-", "wallet-"):
            for mode in ("light", "dark"):
                filename = skin + prefix + mode + ".png"
                assert any(ref.endswith(filename) for ref in doc.references)
                common.add(filename)
        assert f'{PROJECT["software"]}/blob/{DESKTOP["source"]}/apps/vault-desktop/README.md' in doc.references
        assert re.fullmatch(r"[a-f0-9]{40}", DESKTOP["source"]) and DESKTOP["tag"] == "vault-desktop-v" + DESKTOP["version"]
        release = PROJECT["software"] + "/releases/"
        current_assets = DESKTOP["archives"] + [DESKTOP["checksums"]]
        current_links = {asset["url"] for asset in current_assets}
        base_download = release + "download/" + DESKTOP["tag"] + "/"
        assert DESKTOP["checksums"]["filename"] == "SHA256SUMS.txt"
        assert {asset["platform"] for asset in DESKTOP["archives"]} == {"macOS ARM64", "Windows x86_64"}
        assert len(current_links) == len(current_assets) == 3 and DESKTOP["prerelease"]
        for asset in current_assets:
            assert asset["url"] == base_download + asset["filename"] and asset["bytes"] > 0
            assert re.fullmatch(r"[a-f0-9]{64}", asset["sha256"])
        prior = DESKTOP["previous"]
        prior_base = release + "download/" + prior["tag"] + "/"
        prior_links = {prior_base + asset["filename"] for asset in prior["archives"]} | {prior_base + "SHA256SUMS.txt"}
        assert {link for link in doc.references if "/releases/download/" in link} == current_links | prior_links
        assert DESKTOP["url"] == release + "tag/" + DESKTOP["tag"] and DESKTOP["url"] in doc.references
        body = (OUT / directory(lang, "docs") / "index.html").read_text()
        current_body, archive_body = body.split('id="desktop"', 1)[1].split('id="desktop-archive"', 1)
        assert all(link in current_body for link in current_links) and "0.5.0" in current_body
        assert all(link not in current_body and link in archive_body for link in prior_links)
        assert ("maintainer confirmed Windows manual acceptance" if lang == "en" else "维护者已确认 Windows 人工验收通过") in current_body
        assert ("17 interface languages" if lang == "en" else "17 种界面语言") in current_body
        sdk_package = PROJECT["sdk_package"]
        assert sdk_package["artifact"].startswith(sdk_package["ci"] + "/artifacts/") and sdk_package["artifact"] in doc.references
        assert re.fullmatch(r"[a-f0-9]{64}", sdk_package["sha256"]) and sdk_package["sha256"] in body
        assert sdk_package["filename"] in body and sdk_package["expires"] in body
        doc_dir = OUT / directory(lang, "docs")
        targets = {((doc_dir / unquote(url.path)).resolve(), url.query)
                   for ref in doc.references if not (url := urlsplit(ref)).scheme}
        release_root = OUT / "assets/sdk" / sdk_package["version"]
        for name in (sdk_package["filename"], "SHA256SUMS.txt", "compatibility.json", "package-manifest.json"):
            assert ((release_root/name).resolve(), "") in targets, (lang, name)
        assert ((release_root/"examples/replay.html").resolve(), "lang=" + lang) in targets
        for asset in DESKTOP["archives"]:
            assert asset["bytes"] > 0 and re.fullmatch(r"[a-f0-9]{64}", asset["sha256"]) and asset["sha256"] in body
        home = html[(OUT / directory(lang, "home") / "index.html").resolve()]
        assert any(urlsplit(link).fragment == "desktop" and "docs" in link for link in home.references)
        assert current_links.issubset(home.references)
    common.update({
        "motion/motion.css", "motion/motion.js", "motion/LICENSE-MIT.txt",
        "moments/moments.js", "moments/lib.js", "moments/pinned-chapters/moment.js", "moments/pinned-chapters/moment.css",
        "protocol.css", "aevotum-logo-dark.svg",
        "brand/symbol-on-dark.svg","brand/symbol-on-light.svg","brand/symbol-on-dark.png","brand/symbol-on-light.png",
    })
    for name, content in release_files(ROOT, PROJECT["sdk_package"]).items():
        assert (OUT/"assets"/name).read_bytes() == content, name
        common.add(name)
    expected = {p.relative_to(root).as_posix() for p in html} | {"assets/"+n for n in common} | {"robots.txt","sitemap.xml",".nojekyll"}
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    assert actual == expected, actual.symmetric_difference(expected)
    ok, bad = [json.loads((OUT/"assets"/"reports"/(x+".json")).read_text()) for x in ("matched","mismatched")]
    assert ok["outcome"] == "verified" and ok["as_of_height"] == "31"
    assert bad["outcome"] == "rejected" and bad["error"]["code"] == "ENDPOINT_MISMATCH"
    assert bad["checks"]["endpoint"] == "failed" and ok["checks"]["endpoint"] == "passed"
    context = json.loads((ROOT / "content/demo.json").read_bytes())
    assert context["source"] == PROJECT["checkpoint"]
    assert ok["input_digest"] == bad["input_digest"] == context["input_digest"]
    assert ok["input_bytes"] == bad["input_bytes"] and ok["trusted_genesis"] == bad["trusted_genesis"] == context["trusted_genesis"]
    assert bad["as_of_height"] is None and bad["terminal"] is None and bad["counts"] is None
    for name in ("matched", "mismatched", "verification-report-v1"):
        assert (OUT / "assets/reports" / (name + ".json")).read_bytes() == (ROOT / "content" / (name + ".json")).read_bytes()
    for r, token in [(ok, context["recorded_endpoint"]), (bad, context["different_endpoint"])]:
        endpoint = r["expected_endpoint"]
        assert token == ":".join(endpoint[k] for k in ("event_count", "height", "execution_digest"))
        assert r["report_profile"] == "verification-report-v1"
        assert r["execution_profile"] == "local" and r["freshness"] == "unknown"
        assert r["distributed_finality"] == "not_applicable"
    print(f"{len(html)} pages, language pairs, routes, fragments, reports and {len(actual)} public files verified.")


if __name__ == "__main__":
    check()
