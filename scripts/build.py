"""Build the English and Chinese project site with Python's standard library."""
from base64 import b64encode
from datetime import date
from html import escape
import hashlib
import json
from pathlib import Path
import posixpath
import shutil
from urllib.parse import urljoin

from engraving import render, traces
from sdk_downloads import release_files
from sdk_guide import render as render_sdk_guide

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist"
NAV_VERSION_TOKEN = "__aevotum_site_version__"
NAV_SYMBOL = "data:image/svg+xml;base64," + b64encode(
    (ROOT / "assets/brand/symbol-on-dark.svg").read_bytes()
).decode("ascii")
STYLE_VERSIONS = {
    name: hashlib.sha256((ROOT / "assets" / name).read_bytes()).hexdigest()[:12]
    for name in ("site.css", "protocol.css")
}


def read_data(name):
    return json.loads((ROOT / "content" / (name + ".json")).read_text())

PROJECT = read_data("project")
DESKTOP = read_data("desktop-release")
DESKTOP_ARCHIVE = DESKTOP["previous"]
AGREEMENTS = read_data("agreements")
N1 = read_data("n1")
DEMO = read_data("demo")
REPORTS = [read_data("matched"), read_data("mismatched")]
TARGET = date.fromisoformat(PROJECT["testnet_target"])
CORE = PROJECT["software"]
PIN = PROJECT["checkpoint"]
TREE = CORE + "/tree/" + PIN
BLOB = CORE + "/blob/" + PIN + "/"
REFERENCE = BLOB + "crates/sdk/README.md"
PAGES = ("home", "progress", "demo", "docs", "sdk")
LABELS = {
    "home": ("Overview", "概览"), "progress": ("Progress", "进度"),
    "demo": ("Demo", "演示"), "docs": ("Docs", "文档"), "sdk": ("SDK guide", "SDK 指南"),
}
ICONS = {
    "arrow": '<path d="M4 12h15m-6-6 6 6-6 6"/>',
    "external": '<path d="M6 18 18 6M7 6h11v11"/>',
    "download": '<path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/>',
    "play": '<path d="m8 5 11 7-11 7Z"/>',
    "pause": '<path d="M8 5v14m8-14v14"/>',
    "copy": '<rect x="8" y="8" width="12" height="13" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h3"/>',
    "check": '<path d="m4 12 5 5L20 6"/>',
    "book": '<path d="M3 5.5c4.5-1.6 6.5-1.1 9 1 2.5-2.1 4.5-2.6 9-1v13c-4-1.3-6.5-.7-9 1.5-2.5-2.2-5-2.8-9-1.5Zm9 1v13"/>',
    "github": '<path fill="currentColor" stroke="none" d="M12 .8a11.2 11.2 0 0 0-3.54 21.83c.56.1.77-.24.77-.54v-2.1c-3.13.68-3.79-1.33-3.79-1.33-.51-1.3-1.25-1.64-1.25-1.64-1.02-.7.08-.69.08-.69 1.13.08 1.72 1.16 1.72 1.16 1 1.72 2.63 1.22 3.28.94.1-.73.39-1.22.71-1.5-2.5-.28-5.12-1.25-5.12-5.56 0-1.23.44-2.23 1.16-3.01-.12-.29-.5-1.43.11-2.98 0 0 .95-.3 3.08 1.16a10.7 10.7 0 0 1 5.59 0c2.13-1.46 3.07-1.16 3.07-1.16.61 1.55.23 2.69.12 2.98.72.78 1.15 1.78 1.15 3.01 0 4.32-2.63 5.27-5.14 5.55.4.35.76 1.03.76 2.08v3.09c0 .3.2.65.78.54A11.2 11.2 0 0 0 12 .8Z"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',
    "clock": '<circle cx="12" cy="12" r="8"/><path d="M12 7v5l3 2"/>',
}


def icon(name):
    return f'<svg class="icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>'


def directory(lang, page):
    return "/".join(x for x in ("zh" if lang == "zh" else "", page if page != "home" else "") if x)


def action(url, label, glyph="arrow", kind="primary"):
    return f'<a class="button {kind}" href="{url}">{label}{icon(glyph)}</a>'


def eyebrow(text):
    return f'<p class="eyebrow"><span class="rule"></span>{text}</p>'


def paint_orbits():
    return '''<svg class="orbit-map" viewBox="0 0 760 600" aria-hidden="true">
<g transform="translate(383 303) rotate(-25) scale(1 .60)" fill="none">
<circle r="321" stroke="#887454" stroke-opacity=".5" stroke-dasharray="2 6"/>
<circle r="332" stroke="#b09a77" stroke-opacity=".33"/>
<g class="orb-spin"><circle cx="332" r="5" fill="#edce95"/><path d="M305 0h18" stroke="#edce95"/></g></g>
<g transform="translate(384 302) rotate(37) scale(1 .64)" fill="none"><circle r="312" stroke="#a27988" stroke-opacity=".29" stroke-dasharray="18 3 2 4"/><g class="orb-spin reverse"><circle cx="312" r="3.6" fill="#dda3b3"/></g></g>
<g fill="none" stroke="#e9cdaa" opacity=".72"><path d="M102 164h11m-5.5-5.5v11m540 260h13m-6.5-6.5v13"/></g></svg>'''


class Page:
    def __init__(self, lang, name):
        self.lang = lang
        self.name = name
        self.dir = directory(lang, name)

    def t(self, en, zh):
        return zh if self.lang == "zh" else en

    def target_date(self, short=False):
        if self.lang == "zh":
            return f"{TARGET.year} 年 {TARGET.month} 月 {TARGET.day} 日"
        month = TARGET.strftime("%b" if short else "%B")
        return f"{TARGET.day:02} {month} {TARGET.year}" if short else f"{month} {TARGET.day}, {TARGET.year}"

    def href(self, page, lang=None):
        target = directory(lang or self.lang, page) or "."
        route = posixpath.relpath(target, self.dir or ".")
        return f"{route}/?v={NAV_VERSION_TOKEN}"

    def asset(self, path):
        return posixpath.relpath("assets/" + path, self.dir or ".")

    def stylesheet(self, name):
        return f"{self.asset(name)}?v={STYLE_VERSIONS[name]}"

    def label(self, name):
        return self.t(*LABELS[name])

    def brand(self, symbol=False):
        if symbol:
            return f'<a class="brand symbol-brand" href="{self.href("home")}" aria-label="{self.t("Aevotum home","Aevotum 首页")}"><img width="50" height="50" src="{NAV_SYMBOL}" alt="Aevotum"></a>'
        return f'<a class="brand" href="{self.href("home")}" aria-label="{self.t("Aevotum home","Aevotum 首页")}"><img class="brand-lockup" width="180" height="49" src="{self.asset("aevotum-logo-dark.svg")}" alt="Aevotum"></a>'

    def header(self):
        t = self.t
        items=[]
        for key in PAGES:
            current=' aria-current="page"' if key==self.name else ""
            items.append(f'<a href="{self.href(key)}"{current}>{self.label(key)}</a>')
        counterpart = "en" if self.lang == "zh" else "zh"
        return f'''<header class="nav mast"><div class="wrap bar">
<a class="skip" href="#main">{t("Skip to content","跳到正文")}</a>{self.brand(symbol=True)}
<nav id="site-nav" class="nav-links" aria-label="{t("Main navigation","主导航")}">{"".join(items)}</nav>
<div class="tools"><a class="language" data-language href="{self.href(self.name,counterpart)}" lang="{t("zh-CN","en")}" hreflang="{t("zh-CN","en")}" aria-label="{t("切换到简体中文","Switch to English")}">{icon("globe")}<span>{t("中文","EN")}</span></a>
<a class="git-link" href="{CORE}" aria-label="{t("Aevotum on GitHub","在 GitHub 上查看 Aevotum")}">{icon("github")}<span>GitHub</span>{icon("external")}</a>
<button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav" aria-label="{t("Navigation menu","导航菜单")}"><span></span><span></span></button></div>
</div></header>'''

    def footer(self):
        t=self.t
        closing = " closing" if self.name == "home" else ""
        milestone = self.home_target() if self.name == "home" else ""
        return f'''<footer class="footer{closing}"><div class="wrap footer-layout">{milestone}<div class="foot"><div>{self.brand()}<p>{t("Post-quantum recovery and verifiable evidence.","可嵌入应用的后量子恢复与证据核验内核。")}</p></div>
<nav aria-label="{t("Project links","项目链接")}"><a href="{self.href("docs")}#desktop">Vault Desktop</a><a href="{self.href("progress")}">{t("Development progress","开发进度")}</a><a href="{self.href("docs")}">{t("Documentation","使用文档")}</a><a href="{self.href("sdk")}#cbom">{t("Scan a repository","扫描代码仓库")}</a><a href="{CORE}/issues">{t("Give feedback","提交反馈")}{icon("external")}</a></nav>
<div class="legal"><span>© 2026 Aevotum</span><a href="{BLOB}LICENSE">Apache-2.0</a><a href="{PROJECT["website_repo"]}">{t("Website source","官网源码")}{icon("external")}</a></div></div></div></footer>'''

    def page_head(self, label, title, lead):
        return f'<div class="wrap inner-head">{eyebrow(label)}<h1>{title}</h1><p class="lead">{lead}</p></div>'

    def code(self, command, title="shell"):
        t=self.t
        return f'''<div class="codebox"><div class="codebar"><span>{title}</span><button type="button" class="copy" data-copy data-copied="{t("Copied","已复制")}" data-error="{t("Select code to copy","请选中命令复制")}">{icon("copy")}<span>{t("Copy","复制")}</span></button></div><pre><code><!--email_off-->{escape(command)}<!--/email_off--></code></pre></div>'''

    def home(self):
        t=self.t
        installers = "".join(
            f'<a href="{escape(asset["url"])}">{escape(asset["platform"])}</a>'
            for asset in DESKTOP["archives"]
        )
        hero=f'''<section class="hero" id="overview" data-enter><div class="wrap hero-wrap"><div class="hero-main hero-text">
<div class="hero-copy"><h1><span class="signal"><i></i>{t("Aevotum · Crypto-agile, post-quantum SDK","Aevotum 时誓 · 后量子签名与密码学敏捷性")}</span><span class="hero-first">{t("Keys come and&nbsp;go.","密钥终会换代。")}</span><em>{t("Own it for good.","为永久持有而生。")}</em></h1>
<p class="hero-lead">{t("Recover an account with new keys. Give wallets, Sigstore pipelines and AI model registries a history they can verify offline.","换一代密钥，还是你的账户。钱包、Sigstore 制品链和 AI 模型平台都能用同一内核，离线核验每次交接。")}</p>
<div class="actions">{action(self.href("demo"),t("Explore the demo","体验恢复演示"))}{action(self.href("sdk"),t("Build with the SDK","接入可信 SDK"),"book","secondary")}<a class="text-link" href="{self.href("docs")}#desktop">{t("Download Vault Desktop","下载 Vault 桌面端")}{icon("download")}</a></div>
<div class="desktop-links" aria-label="{t("Vault Desktop installers","Vault 桌面端安装包")}">{installers}<a href="{escape(DESKTOP["checksums"]["url"])}">SHA-256</a></div></div>
<div class="sculpture"><div class="art-layer orbit-layer">{paint_orbits()}</div><div class="art-layer knot-layer"><div class="engraving"><img class="knot" width="760" height="600" src="{self.asset("continuity.svg")}" alt="" fetchpriority="high">{traces()}</div></div>
<button type="button" data-motion-toggle class="motion-button" aria-pressed="false" data-pause="{t("Pause animation","暂停动画")}" data-play="{t("Resume animation","继续动画")}" aria-label="{t("Pause animation","暂停动画")}">{icon("pause")}{icon("play")}</button></div></div>
<div class="hero-facts"><div><span class="micro">{t("Research network","研究网络")}</span><strong><i class="state-dot"></i>{t("N1 research devnet","N1 研究开发网")}</strong></div><div><span class="micro">{t("Recovery policy","恢复策略")}</span><strong>{t("2 of 3 members","三名成员，两名授权")}</strong></div><div class="fact-link"><a href="{self.href("progress")}#testnet"><span class="micro">{t("Testnet target","测试网目标日期")}</span><strong><time datetime="{PROJECT["testnet_target"]}">{self.target_date(short=True)}</time>{icon("arrow")}</strong></a></div></div></div></section>'''
        stages=[
            (t("Crypto agility","密码学敏捷性"),t("Two post-quantum signatures.","双重后量子签名。"),t("Each intent pins a registry version for future algorithm migrations. Each recovery member must pass both ML-DSA-65 and SLH-DSA-SHA2-192s signature checks.","每次授权都绑定算法注册表版本，为日后迁移保留依据。恢复成员的 ML-DSA-65 与 SLH-DSA-SHA2-192s 签名都通过，才计一票。")),
            (t("Recover","恢复"),t("New keys for the same account.","换密钥，保留原账户。"),t("Two of three members authorize the recovery. Once accepted, the next authority is fixed through a 20-height waiting period.","三名成员中的两名授权发起恢复。请求获准后，下一代权限被锁定，经过 20 个本地高度即可完成交接。")),
            (t("Aevotum SDK","通用可信 SDK"),t("Anchor a checkpoint. Verify offline.","外部锚定，离线核验。"),t("Bind a wallet or release manifest to its recovery history. Store the 48-byte commitment in an existing service or public chain. The SDK verifies that history inside your application.","将钱包或发布清单与恢复历史绑定。已有服务或公链只保存 48 字节的检查点承诺，应用在本地核验完整历史。")),
        ]
        rep = REPORTS[0]
        views = [
            ("signatures", "passed", [("suite", "ML-DSA-65"), ("suite", "SLH-DSA-SHA2-192s"), ("successful_signature_checks", rep["counts"]["successful_signature_checks"])]),
            ("authorization", "passed", [("recovery_threshold", "2 / 3"), ("accepted_operations", rep["counts"]["accepted_operations"]), ("rejected_operations", rep["counts"]["rejected_operations"])]),
            ("outcome", rep["outcome"], [("execution_profile", "local"), ("as_of_height", rep["as_of_height"]), ("freshness", rep["freshness"])]),
        ]
        steps = []
        for (label, title, body), (field, value, facts) in zip(stages, views):
            data = ''.join(f'<div><dt>{a}</dt><dd>{b}</dd></div>' for a, b in facts)
            figure = f'''<figure class="mo-pc__visual"><div class="report-shell app-frame"><div class="report-head"><span class="micro">AEVOTUM / CLI</span><span class="file-tab">{rep["report_profile"]}</span></div><div class="report-body"><div class="stamp">{icon("check")}</div><span class="micro">{field}</span><strong class="result-title">{value}</strong><dl>{data}</dl></div></div></figure>'''
            steps.append(f'<li class="mo-pc__step"><h3>{label} · {title}</h3><p>{body}</p>{figure}</li>')
        protocol = f'''<section class="protocol" id="protocol" data-moment="pinned-chapters"><div class="wrap mo-pc__grid"><div class="mo-pc__text">{eyebrow(t("The protocol","协议机制"))}<h2>{t("Aevotum’s recovery protocol","时誓的恢复协议")}</h2><ol class="mo-pc__steps">{"".join(steps)}</ol><a class="text-link" href="{self.href("demo")}">{t("Inspect the evidence","查看证据报告")}{icon("arrow")}</a></div><div class="mo-pc__visuals"></div></div></section>'''
        return hero + protocol

    def home_target(self):
        t = self.t
        steps = [(t("Research devnet","研究开发网"),t("Run locally","可在本机运行")), (t("Public testnet","公开测试网"),t("Target launch","目标上线"))]
        timeline = ''.join(f'<div><span class="target-node"></span><strong>{name}</strong><small>{state}</small></div>' for name,state in steps)
        return f'''<div class="target-wrap">{eyebrow(t("Public testnet target","公开测试网目标"))}<div class="target-grid"><div><h2><time datetime="{PROJECT["testnet_target"]}">{TARGET.year}<span>.</span>{TARGET.month:02}<span>.</span>{TARGET.day:02}</time></h2><p>{t("The road to a public network starts with a ledger you can replay today. Follow the engineering checkpoints and the work ahead.","公开网络的起点，是一段今天就能亲自重放的账本历史。查看已交付的能力，跟进上线前的任务。")}</p>{action(self.href("progress"),t("See the roadmap","查看开发路线"))}</div><div class="target-track">{timeline}</div></div></div>'''

    def progress(self):
        t=self.t
        head=self.page_head(t("Development progress","开发进度"),t("The road to testnet.","通往测试网。"),t("See what you can run today and what the team is building toward the public testnet.","查看今天可以运行的功能，跟踪公开测试网的筹备工作。"))
        current=f'''<div class="milestone-panel" id="testnet"><div>{eyebrow(t("Target launch date","目标上线日期"))}<strong><time datetime="{PROJECT["testnet_target"]}">{self.target_date()}</time></strong><p>{t("The N1 research devnet runs locally today. This date is the public testnet target.","N1 研究开发网已可在本机运行。此处日期为公开测试网的上线目标。")}</p></div><span class="status planned">{t("Planned","计划中")}</span></div>'''
        completed=[
            (t("N1 four-validator research devnet","N1 四节点研究开发网"), t("Confirm payments with a quorum, verify state and receipt proofs, or restore a node from an authenticated snapshot.", "通过法定票数确认支付，核验账户与回执证明，从经认证的快照恢复节点。"), self.href("docs")+"#n1"),
            (t("CycloneDX repository scanner", "CycloneDX 仓库扫描"), t("Generate a CBOM from source and Cargo/npm dependencies on a GitHub runner. Download the inventory as CycloneDX 1.6 or 1.7 JSON.", "在 GitHub 运行器扫描源码和 Cargo/npm 依赖树，可下载 CycloneDX 1.6 或 1.7 格式的密码资产清单。"), self.href("sdk")+"#cbom"),
            (t("CNSA 2.0 application parameters", "CNSA 2.0 应用参数"), t("The Rust SDK supports ML-DSA-87, ML-KEM-1024 and SHA-384 in an opt-in application profile.", "Rust SDK 的可选应用参数组已支持 ML-DSA-87、ML-KEM-1024 与 SHA-384。"), self.href("sdk")+"#cnsa2"),
            (t("Embeddable recovery SDK", "可嵌入的恢复 SDK"), t("Embed the Rust kernel directly or through TypeScript, Java/Kotlin, Python, Swift, PHP or C++. An external log or public chain anchors a 48-byte checkpoint commitment.", "直接嵌入 Rust 内核，或使用 TypeScript、Java/Kotlin、Python、Swift、PHP 和 C++ 绑定接入。已有日志服务或公链只需锚定 48 字节的检查点承诺。"), self.href("sdk")),
            (t("TypeScript SDK · verification checkpoint", "TypeScript SDK · 核验交付版本"), t("Download the versioned preview or run its verifier in your browser. The installed package matches native Rust across 25 encodings, 30 signature cases and 43 full reports.", "下载固定版本预览包，或直接在浏览器核验本地证据。已安装的包与原生 Rust 对照了 25 组编码、30 组签名和 43 份完整报告。"), self.href("docs")+"#typescript"),
            (t("Offline WebAssembly verifier", "离线 WebAssembly 核验器"), t("Node.js and Chromium run the shared Rust verifier for both signature families and local history replay.", "Node.js 和 Chromium 使用共享 Rust 核验器验证两种后量子签名并重放本地历史。"), self.href("docs")+"#wasm"),
            (t("Two-party agreements","两方电子协议"), t("Both parties approve the same document. Replay the first round after a key change, then follow the amendment back to the original record.", "双方批准同一份文档。换钥后可重放首轮，并从修订轮追溯原记录。"), self.href("sdk")+"#agreements"),
            (t("Vault Desktop 0.5.0","Vault Desktop 0.5.0"), t("Inspect a proved balance and its payment policy, prepare a transfer and export the signed test payment.", "查看经证明的余额及支付策略，准备转账并导出已签署的测试交易。"), self.href("docs")+"#desktop"),
            (t("N0 Preview · VerificationReport v1","N0 Preview · 核验报告 v1"),t("Reproduce six frozen reports, including the same history checked against two different endpoints. The default Rust SDK and CLI share the report schema.","重建六份固定报告，其中两份用不同终点核验同一段历史。默认 Rust SDK 与 CLI 使用同一份报告 Schema。"),TREE+"#n0-preview-reports"),
            (t("Canonical encoding and signatures","规范编码与后量子签名"),t("Inspect canonical intents and verify both signature families with the Rust SDK.","使用 Rust SDK 检查规范意图，核验两种后量子签名。"),REFERENCE+"#signatures-and-key-material"),
            (t("Authorization and journal replay","权限核验与日志重放"),t("Run payments and frozen-target recovery. Replay a journal from a trusted genesis in a fresh process.","在本地执行支付与目标冻结的恢复流程，在新进程中从可信创世锚重放日志。"),TREE+"#execute-and-replay-locally"),
            (t("Offline evidence","离线证据"),t("Export the local history and compare it with a checkpoint saved by the recipient.","导出本地历史，并与接收方独立保存的终点比对。"),self.href("demo")),
            (t("Security Scanner","安全扫描器"),t("Compare deterministic inventories and inspect four classes of local risk findings.","对比确定性清单，检查四类本地风险观察结果。"),TREE+"#inspect-local-security-observations"),
            (t("Offline Vault CLI","离线 Vault CLI"),t("Review recovery requests, keep encrypted key backups and exchange signatures between members.","核对恢复请求、加密备份密钥，并在成员之间传递签名。"),BLOB+"crates/vault/README.md"),
            (t("Integrated recovery walkthrough","四组件恢复演练"),t("Carry a Scanner finding through SDK preparation, two Vault signers, local execution and an offline evidence check.","从 Scanner 的发现出发，经 SDK 准备、两名 Vault 成员签署和本地执行，将恢复结果交给离线核验器。"), TREE+"#run-the-integrated-recovery"),
        ]
        pending=[
            (t("Public testnet opening","公开测试网开放"),t("Publish network parameters, node setup instructions and a verifiable starting point when the network is ready.","网络就绪时发布网络参数、节点接入说明与可核验的起点。")),
        ]
        done=''.join(f'<li><span class="list-icon">{icon("check")}</span><div><h3>{a}</h3><p>{b}</p></div><a class="icon-link" href="{url}" aria-label="{a}">{icon("arrow")}</a></li>' for a,b,url in completed)
        todo=''.join(f'<li><span class="list-icon open">{icon("clock")}</span><div><h3>{a}</h3><p>{b}</p></div></li>' for a,b in pending)
        return head+f'''<div class="wrap reading">{current}<section class="reading-section"><div class="reading-title"><h2>{t("Available now","现已交付")}</h2><span class="micro">{PROJECT["checked"]} · <a href="{CORE}/commit/{DESKTOP["source"]}">{DESKTOP["source"][:7]}</a></span></div><ul class="ledger-list">{done}</ul><a class="text-link" href="{PROJECT["ci"]}">{t("View the N0 and SDK CI run","查看 N0 与 SDK 的 CI 记录")}{icon("external")}</a></section><section class="reading-section" id="todo"><div class="reading-title"><h2>{t("To do","待办事项")}</h2></div><ul class="ledger-list">{todo}</ul></section></div>'''

    def demo(self):
        t=self.t
        head=self.page_head(t("Evidence demo","证据演示"),t("One height changes the verdict.","差一个高度，结论就变。"),t("Explore two real CLI reports from the same synthetic recovery. The journal and the trusted genesis stay fixed. Only the expected height changes.","用同一段合成恢复历史对照两份真实 CLI 报告。账本日志与可信创世锚相同，唯一的变量是预期高度。"))
        names=[t("Matching endpoint","终点匹配"),t("Different height","高度不符")]
        chips=[f'<a class="case-tab" href="#{key}" data-case="{key}"><span class="case-dot"></span>{names[i]}</a>' for i,key in enumerate(("matched","mismatched"))]
        panels=[]
        for i,key in enumerate(("matched","mismatched")):
            r=REPORTS[i]
            rows=''.join(f'<li><span>{escape(k)}</span><strong class="{v}">{escape(v)}</strong></li>' for k,v in r["checks"].items())
            label=t("History verified","历史核验通过") if i==0 else t("Endpoint rejected","终点比对失败")
            detail=t("The receiver’s endpoint matches the replayed history through height 31.","重放至高度 31，接收方保存的终点与历史一致。") if i==0 else t("Replay completes, then the expected height of 32 fails the endpoint check.","历史重放完成，预期高度 32 在终点检查时被拒绝。")
            status=r["error"]["code"] if i else r["outcome"]
            ep=DEMO["recorded_endpoint"] if i==0 else DEMO["different_endpoint"]
            argv="./target/release/aevotum evidence report \\"+"\n  .local/n0-preview/histories/recovery.evidence \\"+"\n  "+DEMO["trusted_genesis"]+" \\"+"\n  "+ep
            panels.append(f'''<article class="demo-panel" id="{key}" data-report="{key}"><div class="panel-top"><span class="micro">{r["report_profile"]}</span><span class="status {"bad" if i else "ok"}">{r["outcome"]}</span></div><div class="verdict-grid"><div><h2>{label}</h2><p>{detail}</p><code class="verdict-code">{status}</code><dl class="small-dl"><div><dt>{t("Expected height","预期高度")}</dt><dd>{ep.split(":")[1]}</dd></div><div><dt>{t("Events","事件数")}</dt><dd>{ep.split(":")[0]}</dd></div><div><dt>{t("CLI exit code","CLI 退出码")}</dt><dd>{2 if i else 0}</dd></div></dl></div><ul class="checks">{rows}</ul></div><details class="run-command"><summary>{t("Show the verification command","展开核验命令")}</summary>{self.code(argv)}</details><a class="text-link" download href="{self.asset("reports/"+key+".json")}">{t("Download CLI report","下载 CLI 报告")}{icon("arrow")}</a></article>''')
        return head+f'''<div class="wrap reading"><div class="case-choose">{"".join(chips)}</div>{"".join(panels)}<section class="reading-section narrow"><h2>{t("Reproduce the result","亲自重现结果")}</h2><p>{t("The switch displays captured CLI output. Run the same verifier on your machine with the public fixtures and the producer’s separately recorded endpoint.","切换选项可查看已记录的 CLI 输出。用公开样例和生成方另行保存的终点，在本机运行同一核验器。")}</p>{self.code("python3 scripts/preview_reports.py --output .local/n0-preview")}<a class="text-link" download href="{self.asset("reports/verification-report-v1.json")}">{t("Download the report schema","下载核验报告 Schema")}{icon("arrow")}</a><p>{t("Start in the pinned source checkout with the toolchain installed. Use a new output directory for each run. Each report describes historical local execution. Network finality and the latest network state are outside this recording.","请在已安装工具链的固定版本源码目录中运行，每次指定新的输出目录。报告描述指定终点的本地历史。网络状态和最终性由网络另行确认。")}</p>{action(self.href("docs")+"#quickstart",t("Open the quickstart","打开快速入门"))}<p class="reference"><a href="{CORE}/commit/{DEMO["source"]}">{t("Capture source","演示源码")} · {DEMO["source"][:7]}</a></p></section></div>'''

    def research_network(self):
        t = self.t
        command = f"git checkout --detach {N1['source']}\npython3 scripts/bootstrap.py\npython3 scripts/check_n1.py --output .local/n1-check"
        return f'''<section id="n1"><h2>{t("N1 research devnet", "N1 研究开发网")}</h2>
<p>{t("Run four CometBFT validators on your own machine. Three votes can finalize a block. During a two-against-two partition both sides wait. Once reconnected, the validators settle conflicting transfers in a single order.", "在本机运行四个 CometBFT 验证者，三票可最终确认区块。分成两组各两个节点时，双方都会等待。连接恢复后，冲突转账按同一顺序结算。")}</p>
<p>{t("In the local macOS ARM64 run, a wallet payment of", "在 macOS ARM64 本地实测中，钱包转出的")} <strong>{N1["amount"]}</strong> {t(f"test units settled with a fee of {N1['fee']}. A competing payment using the same account nonce received", f"个测试单位成功结算，费用为 {N1['fee']}。同一账户序号的另一笔转账得到")} <code>{N1["conflict"]}</code>{t(".", "。")}</p>
<p>{t("The application proof opens state at height", "应用证明覆盖的状态高度为")} <strong>{N1["state_height"]}</strong>{t(". Its root is authenticated by the signed header at height", "，认证该根的签名区块头高度为")} <strong>{N1["header_height"]}</strong>{t(". Start from an independently obtained genesis or checkpoint.", "。请从独立途径取得创世配置或可信检查点。")}</p>
<p>{t("Use Go 1.27.4 and the pinned Rust toolchain from the protocol checkout. Each run creates a fresh network with synthetic accounts. The public testnet is a separate deployment.", "在协议仓库使用 Go 1.27.4 和固定 Rust 工具链。每次验收创建新的本地网络和合成账户。公开测试网另行部署。")}</p>
{self.code(command)}<div class="desktop-links"><a href="{CORE}/blob/{N1["source"]}/network/n1/README.md">{t("Run a persistent devnet and verify a receipt", "启动本地网络并核验回执")}</a><a href="{N1["ci"]}">{t("Separate Linux CI acceptance run", "独立的 Linux CI 验收记录")}</a></div></section>'''

    def desktop(self):
        t = self.t
        version = DESKTOP["version"]
        current_source = CORE + "/tree/" + DESKTOP["source"] + "/apps/vault-desktop"
        archived = DESKTOP_ARCHIVE["version"]
        archived_release = CORE + "/releases/tag/" + DESKTOP_ARCHIVE["tag"]
        archived_downloads = CORE + "/releases/download/" + DESKTOP_ARCHIVE["tag"] + "/"

        def release_files(manifest, link_for):
            buttons, digests = [], []
            for asset in manifest["archives"]:
                platform = escape(asset["platform"])
                size = f'{asset["bytes"] / 1048576:.1f} MiB'
                file_type = "DMG" if asset["filename"].endswith(".dmg") else t("Setup", "安装程序")
                buttons.append(action(escape(link_for(asset)), f'{platform} · {file_type} · {size}', "download", "secondary"))
                digests.append(f'<div><dt>{platform}</dt><dd><code>{asset["sha256"]}</code></dd></div>')
            return "".join(buttons), "".join(digests)

        installers, digests = release_files(DESKTOP, lambda asset: asset["url"])
        old_installers, old_digests = release_files(DESKTOP_ARCHIVE, lambda asset: archived_downloads + asset["filename"])
        def view(kind, alt):
            prefix = "desktop/" + ("" if self.lang == "en" else "zh-") + ("" if kind == "evidence" else kind + "-")
            return f'<picture class="desktop-preview"><source media="(prefers-color-scheme: dark)" srcset="{self.asset(prefix+"dark.png")}"><img width="1050" height="770" loading="lazy" src="{self.asset(prefix+"light.png")}" alt="{alt}"></picture>'
        screens = [
            (t("Signing and recovery window","签署与恢复窗口"), view("custody", t("Review of the synthetic agreement before a key is unlocked.", "解锁签署钥包前的合成协议核对页面。"))),
            (t("Request review","请求审阅"), view("request", t("Recovery request showing its fee, target digest and proposed next authority epoch.", "恢复请求中列出的费用、目标摘要和拟用的下一授权代际。"))),
            (t("History timeline","历史时间线"), view("history", t("Local ledger events with height, acceptance and authority epoch after each operation.", "本地账本时间线，逐项显示高度、接纳状态和授权代际。"))),
        ]
        gallery = "".join(f'<details><summary>{title}</summary>{picture}</details>' for title, picture in screens)
        return f'''<section id="desktop"><h2>Vault Desktop <span class="desktop-version">{version}</span></h2>
<div class="desktop-downloads">{installers}</div>
<div class="desktop-links"><a href="{escape(DESKTOP["url"])}">{t("Release notes", "发行说明")}</a><a href="{escape(DESKTOP["checksums"]["url"])}">{t("Download SHA-256 checksums", "下载 SHA-256 校验清单")}</a><a href="{current_source}">{t("View Vault Desktop source", "查看 Vault Desktop 源码")}</a></div>
<details><summary>{t("Compare 0.5.0 installer checksums", "查看 0.5.0 安装包校验值")}</summary><dl class="guide-dl desktop-digests">{digests}</dl></details>
<p>{t("Wallet shows test assets and their spending policy at the checkpoint you choose. Verify both accounts before preparing a transfer. Signing and recovery opens the protected window to approve it with an encrypted key. Verification holds request review, evidence reports and history.", "在“钱包”中查看所选检查点认证的测试资产及支付策略。核验付款与收款账户后即可准备转账。在独立的“签署与恢复”窗口用加密钥包批准交易。“核验”汇集请求审阅、证据报告和历史。")}</p>
<p class="desktop-install">{t("On Apple silicon, open the disk image and move Vault Desktop to Applications. On x64 Windows, run the current-user installer. It includes a sandboxed Chromium runtime. The maintainer confirmed Windows manual acceptance.", "在 Apple 芯片 Mac 上，打开磁盘映像并将 Vault Desktop 拖到“应用程序”。在 Windows x86_64 上，运行当前用户安装程序。安装包自带沙箱化 Chromium。维护者已确认 Windows 人工验收通过。")}</p>
{view("wallet", t("The watch wallet shows a proved 1,000-unit test balance and its state height.", "观察钱包显示经证明的 1,000 个测试单位及其状态高度。"))}
<p>{t("Import the checkpoint through a trusted channel, then select the account proof. Save a public address with a label for later. Reopen its checkpoint and proof to see the balance. Spending requires the corresponding keys and policy approvals.", "先从可信渠道导入检查点，再选择账户证明。可保存公开地址并添加备注，重开后核验检查点和账户证明即可查看余额。支付需要对应私钥和策略授权。")}</p>
<p>{t("The verification workspace replays local history against an independently saved genesis and endpoint. Review the authority epoch and height, or export the Rust VerificationReport v1 as JSON.", "核验工作区使用独立保存的创世锚和期望终点重放本地历史，可查看授权代际和高度，也可导出 Rust 生成的 VerificationReport v1 JSON。")}</p>
<p>{t("Choose from 17 interface languages and system, light or dark appearance. Arabic uses a right-to-left layout.", "客户端提供 17 种界面语言。阿拉伯语从右向左显示，外观可选跟随系统、浅色或深色。")}</p>
<div class="desktop-links"><a href="{CORE}/blob/{DESKTOP["source"]}/apps/vault-desktop/README.md">{t("Desktop guide","桌面使用指南")}</a></div>
<section id="desktop-archive"><h3>{t("Previous release", "历史版本")} · {archived}</h3>
<p>{t("The 0.4.0 installers cover local evidence verification, request reviews, history, agreements and frozen-target recovery. They require the original platform runtimes, including Edge WebView2 on Windows.", "0.4.0 安装包支持本地证据核验、请求审阅、历史、协议和目标冻结后的恢复。该版本使用原有平台运行时，Windows 需要 Edge WebView2。")}</p>
<div class="desktop-downloads">{old_installers}</div>
<div class="desktop-links"><a href="{archived_release}">{t("0.4.0 release notes", "0.4.0 发行说明")}</a><a href="{archived_downloads}SHA256SUMS.txt">{t("Download SHA-256 checksums", "下载 SHA-256 校验清单")}</a></div>
<details><summary>{t("Compare 0.4.0 installer checksums", "查看 0.4.0 安装包校验值")}</summary><dl class="guide-dl desktop-digests">{old_digests}</dl></details>
<details><summary>{t("0.4.0 review screens", "0.4.0 审阅界面")}</summary>
{view("evidence", t("Version 0.4.0 verified a recovery history through height 31.", "0.4.0 版本核验恢复历史至高度 31。"))}
{gallery}</details>
<div class="desktop-links"><a href="{CORE}/blob/{DESKTOP_ARCHIVE["source"]}/apps/vault-desktop/README.md">{t("0.4.0 desktop guide", "0.4.0 桌面使用指南")}</a><a href="{DESKTOP_ARCHIVE["ci"]}">{t("0.4.0 installed-app results", "0.4.0 双平台安装包验收记录")}</a></div></section></section>'''

    def docs(self):
        t=self.t
        head=self.page_head(t("Developer documentation","开发者文档"),t("Run your first recovery.","跑通你的第一次恢复。"),t("Build the pinned Rust tools, replay a public fixture and carry the verifier into your own application.","构建固定版本的 Rust 工具，重放公开样例，再把核验器接入自己的应用。"))
        pages=[("quickstart",t("Quickstart","快速入门")),("trust",t("Trust inputs","信任输入")),("sdk",t("Rust SDK","Rust SDK")),("tools",t("Scanner and Vault","Scanner 与 Vault")),("walkthrough",t("Integrated recovery","四组件演练")),("brand",t("Brand assets","品牌标识")),("desktop",t("Vault Desktop","Vault 桌面端")),("wasm",t("WebAssembly verifier","WebAssembly 核验器")),("typescript",t("TypeScript SDK","TypeScript SDK"))]
        menu=''.join(f'<a href="#{key}">{label}</a>' for key,label in [*pages[:2],("n1",t("N1 research devnet","N1 研究开发网")),pages[2],pages[8],pages[7],pages[3],pages[6],*pages[4:6]])
        checkout=f"git clone {CORE}.git\ncd Aevotum\ngit checkout --detach {PIN}\npython3 scripts/bootstrap.py"
        quick=f'''<section id="quickstart"><h2>{pages[0][1]}</h2><p>{t("Use Python 3.11 or later, Git and a native linker on macOS or glibc Linux (ARM64 or x86-64). The bootstrap downloads the pinned Rust toolchain into the checkout.","准备 Python 3.11 或以上、Git 和原生链接器。启动脚本支持 macOS 及 glibc Linux 的 ARM64 和 x86-64，将固定版本的 Rust 工具链下载到当前检出目录。")}</p>{self.code(checkout)}<p>{t("Generate the recovery and pre-freeze histories in a new directory, then inspect the first verification report.","在新目录中生成正常恢复与冻结前支出两段历史，再打开第一份核验报告。")}</p>{self.code("python3 scripts/preview_reports.py --output .local/n0-preview\npython3 -m json.tool .local/n0-preview/matched.json")}<p>{t("Look for outcome = verified and as_of_height = 31 in the recovery report.","在正常恢复报告中查找 outcome = verified 和 as_of_height = 31。")}</p><a class="text-link" href="{self.href("demo")}">{t("Compare the recorded reports","对照记录的两份报告")}{icon("arrow")}</a></section>'''
        trust=f'''<section id="trust"><h2>{pages[1][1]}</h2><dl class="guide-dl"><div><dt>{t("Trusted genesis","可信创世锚")}</dt><dd>{t("The genesis digest identifies the starting state you intend to trust. Obtain it from your trusted record.","创世摘要标识你认可的起始状态，从可信记录中取得。")}</dd></div><div><dt>{t("Expected endpoint","期望终点")}</dt><dd>{t("Save the event count, height and execution digest independently of the received bundle. Together they identify the history you expect.","独立于收到的证据包保存事件数、高度和执行摘要，三者共同标识预期历史。")}</dd></div><div><dt>{t("Local report","本地报告")}</dt><dd>{t("VerificationReport records the complete input digest, the caller’s checkpoint and the stage results. Offline freshness is unknown. A verified height is present only on success.","VerificationReport 记录整份输入的摘要、调用方的检查点及各阶段结果。离线新鲜度为 unknown，成功后才给出核验截至高度。")}</dd></div></dl></section>'''
        version = PROJECT["sdk_package"]["version"]
        registry = PROJECT["crates_io_published"]
        rust_install = (f"cargo add aevotum-sdk@={version} --features client" if registry else
                        f"cargo add --git {CORE} --tag sdk-v{version} aevotum-sdk --features client")
        rust_dist = f'<a href="https://crates.io/crates/aevotum-sdk/{version}">crates.io</a>' if registry else ""
        sdk=f'''<section id="sdk"><h2>{pages[2][1]}</h2><p>{t("Install the versioned Rust crate in your existing application. The default verifier replays recovery evidence offline. Enable the client feature to bind a wallet or release subject to an external checkpoint.", "在现有应用中直接安装固定版本的 Rust 包。默认配置支持离线重放恢复证据，启用 client 后可将钱包或发布对象绑定到外部检查点。")}</p>{self.code(rust_install)}<h3 id="external-checkpoints">{t("External checkpoints and language bindings","外部检查点与语言绑定")}</h3><p>{t("Use the SDK guide to install a binding, verify the sample recovery and connect a trusted receipt from your own log or chain.", "跟随 SDK 指南安装对应语言绑定，核验恢复样例，再接入自己信任的日志或公链回执。")}</p><div class="desktop-links"><a href="{self.href("sdk")}">{t("Open the SDK guide","打开 SDK 使用文档")}</a><a href="{self.href("sdk")}#external-checkpoints">{t("Integrate an anchor","接入锚定层")}</a>{rust_dist}<a href="{REFERENCE}">{t("Rust reference","Rust 参考手册")}</a></div></section>'''
        package = PROJECT["sdk_package"]
        path = "sdk/" + package["version"] + "/"
        install = "npm install --offline ./" + package["filename"]
        typescript=f'''<section id="typescript"><h2>TypeScript SDK</h2><p>{t("Install the verify-only preview or open the same package in your browser. It checks signatures and replays local evidence against a genesis and endpoint you supply independently.", "可离线安装核验预览包，也可在浏览器打开同一版本。它核验签名，并根据你独立提供的创世锚和期望终点重放本地证据。")}</p><div class="desktop-links"><a download href="{self.asset(path+package["filename"])}">{t("Download SDK", "下载 SDK")} {package["version"]} (.tgz)</a><a href="{self.asset(path+"examples/replay.html")}?lang={self.lang}">{t("Open the browser verifier", "打开浏览器核验器")}</a><a href="{self.asset(path+"SHA256SUMS.txt")}">SHA-256</a></div>{self.code(install)}<p>{t("Use @aevotum/sdk/node or @aevotum/sdk/browser. Both support intent inspection, signature and evidence verification, checkpoint commitments and externally anchored evidence. Export a VerificationReport v1 as JSON, then compare the saved bytes against a fresh replay. Heights and event counts retain all 64 bits. The checkpoint covers Node.js 24.17.0 and Chromium 158.0.8127.107 on macOS ARM64 and Linux x86_64.", "在 Node 或浏览器中使用 @aevotum/sdk/node 或 @aevotum/sdk/browser，两端均支持意图解析、签名与证据核验、检查点承诺计算和外部锚定核验。可以导出 VerificationReport v1 JSON，再与重新核验的字节逐一比对。高度和事件数完整保留 64 位精度。验收覆盖 macOS ARM64 与 Linux x86_64 上的 Node.js 24.17.0 和 Chromium 158.0.8127.107。")}</p><div class="desktop-links"><a href="{self.asset(path+"compatibility.json")}">{t("Compatibility contract","兼容性契约")}</a><a href="{self.asset(path+"package-manifest.json")}">{t("Package file hashes","包内文件校验值")}</a><a href="{CORE}/blob/{package["source"]}/packages/sdk-js/README.md">{t("Install, reproduce and upgrade", "安装、复现与升级")}</a></div><p>{t("For the public example, use the synthetic recovery bundle from CI and the checkpoint recorded in the source. You can also regenerate the bundle locally. The CI archive is retained until", "试用公开样例时，可从 CI 取得合成恢复证据，使用源码中独立记录的检查点。证据也可从固定版本源码在本机重新生成。CI 归档保留至")} <time datetime="{package["expires"]}">{package["expires"]}</time>.</p><div class="desktop-links"><a href="{CORE}/blob/{package["source"]}/crates/evidence/tests/fixtures/reports/cases.json">{t("Synthetic checkpoints","合成样例检查点")}</a><a href="{package["artifact"]}">{t("Sample inputs and comparison matrix (GitHub sign-in)", "样例输入与逐案矩阵（登录 GitHub）")}</a><a href="{package["ci"]}">{t("Acceptance results","验收记录")}</a></div>{self.code(package["sha256"] + "  " + package["filename"])}</section>'''
        wasm=f'''<section id="wasm"><h2>{pages[7][1]}</h2><p>{t("Build the verify-only module from the pinned checkout. Node.js and Chromium can inspect canonical intents, derive IDs and verify ML-DSA-65 and SLH-DSA-SHA2-192s signatures in memory.", "从固定版本源码构建只读核验模块。Node.js 和 Chromium 可在内存中解析规范意图、派生标识，并核验 ML-DSA-65 和 SLH-DSA-SHA2-192s 签名。")}</p>{self.code("python3 scripts/dev.py rustup target add wasm32-unknown-unknown\npython3 scripts/dev.py cargo install --locked --version 0.2.130 wasm-bindgen-cli --root .tools/wasm-bindgen\npython3 scripts/check_wasm.py --build-only --output .local/wasm-build")}<p>{t("Pass bytes as Uint8Array and checkpoint counts and heights as bigint. Supply your trusted genesis and expected endpoint to replay local evidence. The returned VerificationReport v1 JSON includes the verified height or the rejection stage.", "字节使用 Uint8Array，检查点的事件数和高度使用 bigint。传入独立保存的可信创世锚和期望终点，即可重放本地证据。返回的 VerificationReport v1 JSON 给出核验截至高度或拒绝阶段。")}</p><div class="desktop-links"><a href="{BLOB}crates/sdk-wasm/README.md">{t("Module API and runnable example", "模块接口与可运行示例")}</a><a href="{PROJECT["ci"]}">{t("Native and WebAssembly comparison", "原生与 WebAssembly 对照记录")}</a></div></section>'''
        extra=f'''<section id="tools"><h2>{pages[3][1]}</h2><p>{t("Compare local security inventories with Scanner. Then use Vault to review a synthetic request, exchange offline signatures and submit a recovery.","用 Scanner 对照本地安全清单，再用 Vault 审阅合成请求、交换离线签名并提交恢复。")}</p>{self.code("python3 scripts/scanner_demo.py --output .local/scanner-demo\npython3 scripts/vault_demo.py --output .local/vault-demo")}<p>{t("Both scripts write to new directories. The Vault walkthrough uses public synthetic keys and simulates separate signers on one machine.","两个脚本都写入新目录。Vault 演练使用公开合成密钥，在同一台机器上模拟不同签署人。")}</p><a class="text-link" href="{BLOB}crates/vault/README.md">{t("Read the Vault CLI guide (English)","查看 Vault CLI 指南（英文）")}{icon("external")}</a></section>'''
        workflow=f'''<section id="walkthrough"><h2>{pages[4][1]}</h2><p>{t("On macOS or Linux, take a synthetic account from a Scanner finding through two-member Vault authorization to a replayed ledger and an offline evidence report.","在 macOS 或 Linux 上，从 Scanner 对合成账户的发现出发，经过两名 Vault 成员授权，最终得到可重放的账本和离线证据报告。")}</p>{self.code("python3 scripts/demo_recovery.py --output .local/integrated-recovery")}<a class="text-link" href="{TREE}#run-the-integrated-recovery">{t("Inspect the integration walkthrough (English)","查看集成演练说明（英文）")}{icon("external")}</a></section>'''
        desktop = self.desktop()
        symbols=[]
        for surface, label in (("dark",t("Dark backgrounds","深色背景")),("light",t("Light backgrounds","浅色背景"))):
            base=self.asset("brand/symbol-on-"+surface)
            symbols.append(f'<div class="symbol-tile"><div class="symbol-swatch {surface}"><img width="108" height="108" src="{base}.svg?v=original-a" alt="{label}"></div><strong>{label}</strong><div><a download href="{base}.svg?v=original-a">SVG</a><a download href="{base}.png?v=original-a">PNG · 512 px</a></div></div>')
        brand=f'''<section id="brand"><h2>{pages[5][1]}</h2><p>{t("The A-shaped emblem comes directly from the left side of the official Aevotum logo. Download the transparent symbol for either background.","从 Aevotum 官方横版 Logo 左侧直接提取 A 形徽记。下载适用于深色或浅色背景的透明图案。")}</p><div class="symbol-tiles">{"".join(symbols)}</div><a class="text-link" href="{TREE}/assets/brand">{t("Open the original brand assets","查看原版品牌素材")}{icon("external")}</a></section>'''
        return head+f'<div class="wrap docs-layout"><aside><nav aria-label="{t("On this page","本页目录")}"><span class="micro">{t("On this page","本页目录")}</span>{menu}</nav></aside><div class="guide">{quick}{trust}{self.research_network()}{sdk}{typescript}{wasm}{extra}{desktop}{workflow}{brand}</div></div>'

    def sdk(self):
        return render_sdk_guide(self, PROJECT, AGREEMENTS)

    def html(self):
        t=self.t
        title={"home":t("Aevotum — A post-quantum SDK for permanent ownership","Aevotum 时誓 · 为永久持有而建的后量子可信 SDK"),
               "progress":t("Development progress | Aevotum","开发进度 | Aevotum 时誓"),
               "demo":t("Offline evidence demo | Aevotum","离线证据演示 | Aevotum 时誓"),
               "docs":t("Developer documentation | Aevotum","开发者文档 | Aevotum 时誓"),
               "sdk":t("SDK integration guide | Aevotum","SDK 使用文档 | Aevotum 时誓")}[self.name]
        desc={"home":t("Embed post-quantum recovery and offline evidence verification in a wallet, Sigstore pipeline or AI model registry. Anchor checkpoints in an existing service or public blockchain.","把后量子恢复与离线证据核验嵌入钱包、Sigstore 制品链和 AI 模型平台。已有服务或主流公链承担外部检查点锚定。"),
              "progress":t(f"Follow shipped software, open engineering work and the {self.target_date()} public testnet target.",f"跟进已交付的软件、开发待办以及 {self.target_date()}的公开测试网目标。"),
              "demo":t("Compare two real local verification reports and reproduce the endpoint decision with the Rust CLI.","对照两份真实本地核验报告，用 Rust CLI 复现终点核验结果。"),
              "docs":t("Build Aevotum, replay recovery evidence and embed the SDK.","构建 Aevotum、重放恢复证据，接入多语言 SDK。"),
              "sdk":t("Install Aevotum, verify a recovered wallet history in your language and authenticate external checkpoint receipts.","安装 Aevotum SDK，用你的应用语言重放恢复历史，并接入外部检查点回执。")}[self.name]
        url=lambda lang:urljoin(PROJECT["site_url"],(directory(lang,self.name)+"/").lstrip("/"))
        main=getattr(self,self.name)()
        moments = (f'<link rel="stylesheet" href="{self.asset("moments/pinned-chapters/moment.css")}">'
                   f'<script type="module" src="{self.asset("moments/moments.js")}"></script>') if self.name == "home" else ""
        return f'''<!doctype html>
<html lang="{t("en","zh-CN")}" data-type="software" data-radius="sharp" data-motion="on"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title><meta name="description" content="{desc}"><meta name="page-type" content="software"><meta name="site-kind" content="software"><meta name="theme-color" content="#101110">
<link rel="canonical" href="{url(self.lang)}"><link rel="alternate" hreflang="en" href="{url("en")}"><link rel="alternate" hreflang="zh-CN" href="{url("zh")}"><link rel="alternate" hreflang="x-default" href="{url("en")}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Aevotum"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{url(self.lang)}"><meta property="og:image" content="{PROJECT["site_url"]}assets/share.png"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{self.asset("mark.svg")}?v=original-a" type="image/svg+xml"><link rel="icon" media="(prefers-color-scheme: dark)" href="{self.asset("brand/symbol-on-dark.svg")}?v=original-a" type="image/svg+xml"><link rel="preload" href="{self.asset("fonts/dm-sans.woff2")}" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="{self.stylesheet("site.css")}"><link rel="stylesheet" href="{self.asset("motion/motion.css")}"><link rel="stylesheet" href="{self.stylesheet("protocol.css")}"><script type="module" src="{self.asset("motion/motion.js")}"></script><script>document.documentElement.classList.add('js','m-enter')</script><script defer src="{self.asset("site.js")}"></script>{moments}</head>
<body data-page="{self.name}">{self.header()}<main id="main" tabindex="-1">{main}</main>{self.footer()}</body></html>'''


def build():
    OUT.mkdir(exist_ok=True)
    shutil.copytree(ROOT/"assets", OUT/"assets", dirs_exist_ok=True)
    for name, data in release_files(ROOT, PROJECT["sdk_package"]).items():
        target = OUT / "assets" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    reports=OUT/"assets"/"reports"
    reports.mkdir(exist_ok=True)
    for name in ("matched","mismatched","verification-report-v1"):
        shutil.copyfile(ROOT/"content"/(name+".json"),reports/(name+".json"))
    (OUT/"assets"/"continuity.svg").write_text(render())
    pages = {}
    for lang in ("en","zh"):
        for name in PAGES:
            page=Page(lang,name)
            pages[page.dir] = page.html()
    # Navigation from any freshly loaded page should select this release in the Pages cache.
    version = hashlib.sha256("\0".join(pages.values()).encode()).hexdigest()[:12]
    urls = []
    for route, html in pages.items():
        folder = OUT / route
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "index.html").write_text(html.replace(NAV_VERSION_TOKEN, version))
        urls.append(urljoin(PROJECT["site_url"], (route + "/").lstrip("/")))
    (OUT/"sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join("<url><loc>"+u+"</loc></url>" for u in urls)+"</urlset>")
    (OUT/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+PROJECT["site_url"]+"sitemap.xml\n")
    (OUT/".nojekyll").touch()
    print(f"Built {len(pages)} localized pages and two CLI reports.")


if __name__ == "__main__":
    build()
