"""Bilingual integration guide backed by the same release kit and recovery fixture."""
from html import escape


def render(page, project, agreements):
    t = page.t
    code = page.code
    version = project["sdk_package"]["version"]
    repo = project["software"]
    tag = "sdk-v" + version
    base = f"{repo}/releases/download/{tag}/"
    release = f"{repo}/releases/tag/{tag}"
    example = base + "aevotum-checkpoint-example.zip"
    crate = f"https://crates.io/crates/aevotum-sdk/{version}"
    api = f"https://docs.rs/aevotum-sdk/{version}/aevotum_sdk/"
    raw_example = f"https://raw.githubusercontent.com/KohakuKirisame/Aevotum/{tag}/crates/sdk/examples/verify_checkpoint.rs"
    archive = f"aevotum-sdk-{version}.tgz"

    def link(url, label):
        return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'

    def links(*entries):
        return '<div class="desktop-links">' + "".join(link(*entry) for entry in entries) + "</div>"

    def section(key, title, body):
        return f'<section id="{key}"><h2>{title}</h2>{body}</section>'

    def paragraph(en, zh):
        return "<p>" + t(en, zh) + "</p>"

    topics = [
        ("start", t("Run the example", "运行样例")), ("rust", "Rust"), ("n1", t("N1 test assets","N1 测试资产")), ("agreements", t("Two-party agreements","两方电子协议")),
        ("cnsa2", t("CNSA 2.0 parameters", "CNSA 2.0 参数")), ("cbom", t("Scan a repository", "生成仓库 CBOM")),
        ("typescript", "TypeScript / JavaScript"),
        ("python", "Python"), ("jvm", "Java / Kotlin"), ("swift", "Swift"), ("php", "PHP"), ("cpp", "C++ / C"),
        ("external-checkpoints", t("External checkpoints", "外部检查点")), ("reports", t("Read the report", "解读报告")),
    ]
    title = dict(topics)
    menu = "".join(link("#" + key, label) for key, label in topics)
    head = page.page_head(t("SDK guide", "SDK 使用文档"), t("Verify a recovery in your app.", "在你的应用里核验一次恢复。"),
        t(f"Install Aevotum {version}, replay the public recovery example and use the same verifier with your own trusted checkpoint.",
          f"安装 Aevotum {version}，重放公开的恢复样例，再接入自己信任的检查点。"))
    targets = [
        ("x86_64-unknown-linux-gnu", "Linux x86_64"), ("x86_64-pc-windows-msvc", "Windows x64"),
        ("aarch64-apple-darwin", "macOS Apple silicon"), ("aarch64-apple-ios", t("iOS device ARM64", "iOS 真机 ARM64")),
        ("aarch64-apple-ios-sim", t("iOS Simulator ARM64", "iOS 模拟器 ARM64")), ("aarch64-linux-android", "Android arm64-v8a"),
    ]
    kits = links(*[(base + f"aevotum-sdk-{version}-{triple}.zip", label) for triple, label in targets])
    sections = [section("start", title["start"], paragraph(
        "Extract the example into <code>example/</code>. It contains a release manifest, recovery evidence, a checkpoint descriptor and a saved 48-byte test pin. Every language should return <code>verified</code> at height <code>31</code>.",
        "将样例解压到 <code>example/</code>。里面有发布清单、恢复证据、检查点描述符和预先记录的 48 字节测试承诺值。各语言都应得到 <code>verified</code>，核验截至高度 <code>31</code>。") +
        links((example, t("Download recovery example (.zip)", "下载恢复样例 (.zip)")), (release, t("Download a platform kit", "下载对应平台 SDK")), (base+"SHA256SUMS.txt", "SHA-256")) +
        paragraph("For Python, JVM, Swift, PHP and C++, extract a native kit into <code>kit/</code>. Desktop kits target Linux x86_64, Windows x64 and Apple silicon. The iOS device, iOS Simulator and Android arm64 kits are cross-compiled. For Python, JVM and PHP, set <code>AEVOTUM_LIBRARY</code> to the absolute path of the library in <code>kit/lib</code>.",
                  "Python、JVM、Swift、PHP 和 C++ 使用原生 SDK。将对应平台的压缩包解压到 <code>kit/</code>。桌面包支持 Linux x86_64、Windows x64 和 Apple 芯片 Mac。iOS 真机、iOS 模拟器和 Android arm64 提供交叉编译包。使用 Python、JVM 或 PHP 时，将 <code>AEVOTUM_LIBRARY</code> 设为 <code>kit/lib</code> 中动态库的绝对路径。") +
        kits + code("export AEVOTUM_LIBRARY=\"$PWD/kit/lib/libaevotum_sdk_native.dylib\"\n# Linux: libaevotum_sdk_native.so\n# PowerShell: $env:AEVOTUM_LIBRARY = (Resolve-Path kit/lib/aevotum_sdk_native.dll).Path"))]
    if project["crates_io_published"]:
        install = f"cargo add aevotum-sdk@={version} --features client"
        rust_source = paragraph(
            "Use Rust 1.100 or later. This example installs the crate from crates.io in a new project, reads the saved pin and prints the full verification report.",
            "使用 Rust 1.100 或以上版本。下面的命令在新项目中从 crates.io 安装 SDK，读取样例的测试承诺值并输出完整报告。")
        rust_links = links((crate, "crates.io"), (api, t("Rust API reference", "Rust API 参考")))
    else:
        install = f"cargo add --git {repo} --tag {tag} aevotum-sdk --features client"
        rust_source = paragraph(
            "The Rust package is awaiting its first crates.io publication. Use Rust 1.100 or later to install the tagged GitHub preview directly in a new application. This example prints the complete recovery report.",
            "Rust 包正在等待首次发布至 crates.io。使用 Rust 1.100 或以上版本，可按 GitHub 标签直接安装到新应用。下面的示例会输出完整的恢复报告。")
        rust_links = links((f"{repo}/tree/{tag}/crates/sdk", t("Tagged Rust SDK", "固定标签的 Rust SDK")))
    sections.append(section("rust", title["rust"], rust_source + paragraph(
        "The default profile verifies offline. The <code>client</code> feature adds external checkpoint operations.",
        "默认配置支持离线核验，<code>client</code> 启用外部检查点接口。") +
        code(f"cargo new verify-release\ncd verify-release\n{install}\ncurl -fsSL {raw_example} -o src/main.rs\ncargo run --release -- ../example") +
        paragraph("Use <code>signing</code> for Rust signing operations with caller-supplied entropy. Before a wallet installs a recovered authority, its host must enforce the verified recovery state. The wallet or chain contract enforces the account's spending rules.",
                  "Rust 签署操作通过 <code>signing</code> 启用，随机源由调用方提供。钱包要切换到恢复后的权限，宿主还须执行已核验的恢复状态。外部链上的检查点只记录承诺，账户支出仍由原钱包或合约控制。") + rust_links))
    sections.append(section("n1", t("Verify N1 test assets", "核验 N1 测试资产"), paragraph(
        "The source Rust SDK verifies N1 account balances, absences and operation receipts with client::n1::verify. Supply the precise query, state height and AppHash from an independently authenticated header. Vault Desktop can import the resulting wallet proof.",
        "源码版 Rust SDK 的 client::n1::verify 可核验 N1 账户余额、不存在证明与交易回执。请传入具体查询、状态高度和经独立认证的区块头 AppHash。Vault Desktop 可以导入这些钱包证明。") +
        links((page.href("docs")+"#n1", t("Run the network and verify a payment", "运行开发网并核验付款")))))
    cases = (agreements["original"], agreements["amendment"])
    columns = [t("Round","轮次"), t("Confirmed height","登记高度"), t("First party’s signing epoch","第一方签署代际"), t("Epoch at replay","核验终点代际")]
    rows = "".join("<tr>" + "".join(f"<td>{escape(row[k])}</td>" for k in ("round","confirmed_height","signing_epoch","current_epoch")) + "</tr>" for row in cases)
    table = '<table class="m3-records"><thead><tr>' + "".join(f'<th scope="col">{c}</th>' for c in columns) + '</tr></thead><tbody>' + rows + '</tbody></table>'
    source = f'{repo}/blob/{agreements["source"]}/crates/sdk/AGREEMENTS.md'
    image_prefix = "desktop/" + ("" if page.lang == "en" else "zh-") + "custody-"
    preview = (f'<picture class="desktop-preview m3-screen"><source media="(prefers-color-scheme: dark)" srcset="{page.asset(image_prefix+"dark.png")}">'
               f'<img loading="lazy" decoding="async" width="1050" height="770" src="{page.asset(image_prefix+"light.png")}" '
               f'alt="{t("Vault Desktop reviewing the first party’s synthetic agreement, its files and exact fee.","Vault 桌面端核对第一方的合成协议、附件和固定费用。")}"></picture>')
    sections.append(section("agreements", title["agreements"], paragraph(
        "Both parties sign the same document commitment. The fee payer signs separately. An amendment includes the digest of the previous confirmed round.",
        "双方签署同一份文档承诺，费用由指定付款方另行授权。修订轮引用上一轮已确认记录的摘要。") +
        preview + table + paragraph("These results come from the public two-party example. The first party changed keys after round one. Its earlier record still verifies at the later checkpoint. A signature collected under the retired policy is rejected on submission.",
                          "表中结果取自公开的两方示例。第一方在首轮登记后换钥，原记录仍能在后来的检查点通过核验。若此时再提交旧策略下收集的签名，登记会被拒绝。") +
        code(f"git clone {repo}.git\ncd Aevotum\ngit checkout --detach {agreements['source']}\npython3 scripts/bootstrap.py\npython3 scripts/check_agreements.py --output .local/agreements") +
        paragraph("Run this from the source checkout. The Rust agreements feature verifies the historical policy offline. Vault Desktop 0.4.0 can sign each role, register the result and save its checkpoint.",
                  "从固定版本源码运行此命令。Rust 的 agreements 功能在本机核验历史权限；Vault Desktop 0.4.0 可按角色签署、登记协议并保存检查点。") +
        links((source,t("Reproduce the agreement","复现两方协议")), (page.href("docs")+"#desktop",t("Install Vault Desktop","安装 Vault 桌面端")))))
    parameters = paragraph(
        "Select the Rust application profile cnsa2-parameters-v1 for ML-DSA-87 signatures, ML-KEM-1024 key establishment and SHA-384. Enable signing to create ML-DSA-87 signatures. The N0 recovery verifier uses the registry recorded in its historical evidence.",
        "Rust 应用参数组 cnsa2-parameters-v1 提供 ML-DSA-87 签名核验、ML-KEM-1024 密钥建立与 SHA-384 摘要。启用 signing 即可创建 ML-DSA-87 签名。已有 N0 恢复证据继续按其历史注册表重放。")
    sections.append(section("cnsa2", title["cnsa2"], parameters +
        code(f"cargo add aevotum-sdk@={version} --features cnsa2,signing") +
        paragraph("Call cnsa2::verify_signature with the application message and its context. For a KEM exchange, authenticate the recipient's encapsulation key and perform key confirmation in the host protocol. The sample exercises both primitives with fresh caller-supplied entropy.",
                  "调用 cnsa2::verify_signature 时传入应用消息与签名上下文。使用 KEM 时，宿主协议负责认证接收方的封装公钥并完成密钥确认。示例用调用方提供的新鲜随机数演示两项操作。") +
        paragraph("NSA specifies SHA-384 or SHA-512 for general-purpose hashing and lists AES-256 separately. Its allowance for SHA3-384 and SHA3-512 is specific to internal hardware integrity. This release implements the asymmetric and hash parameters. Module validation and deployment approval require separate evidence.",
                  "NSA 的通用哈希要求是 SHA-384 或 SHA-512，另列对称算法 AES-256。SHA3-384 与 SHA3-512 的额外许可限于内部硬件完整性。此版本实现非对称算法和摘要参数，模块验证与部署批准需另行取得。") +
        links((f"{repo}/blob/{tag}/crates/sdk/examples/cnsa2.rs", t("Runnable Rust example","可运行的 Rust 示例")),
              ("https://media.defense.gov/2022/Sep/07/2003071836/-1/-1/0/CSI_CNSA_2.0_FAQ_.PDF#page=7", t("NSA parameter table","NSA 参数表")))))
    action = project["cbom_action"]
    workflow = ("name: Cryptography inventory\non: [push, pull_request]\npermissions:\n  contents: read\njobs:\n"
                "  cbom:\n    runs-on: ubuntu-latest\n    steps:\n"
                "      - uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd\n"
                "        with:\n          persist-credentials: false\n"
                f"      - uses: KohakuKirisame/Aevotum@{action}\n"
                '        with:\n          spec-version: "1.6"')
    sections.append(section("cbom", title["cbom"], paragraph(
        "Add this workflow to a GitHub repository. The Action runs a checksum-pinned native scanner and attaches the CycloneDX JSON to the workflow run. Source and dependency manifests are read as data. The scan requires no service account or project build.",
        "将以下工作流加入 GitHub 仓库，即可在运行记录下载 CycloneDX JSON。Action 使用经过 SHA-256 校验的原生扫描器，直接读取源码和依赖锁文件，无需构建目标项目或创建服务账号。") +
        code(workflow,".github/workflows/cbom.yml") +
        paragraph("Select 1.6 or 1.7. The report links algorithms to source files and line numbers, and records transitive Cargo and npm dependencies. A package-name match identifies a provider family. Literal source identifiers may also occur in comments or examples.",
                  "可选择 1.6 或 1.7。报告记录算法所在的文件和行号，并解析 Cargo、npm 的传递依赖。包名命中表示发现该算法家族的提供者；源码标识也可能来自注释或示例。") +
        code("aevotum scan repository . --spec-version 1.7 > repository.cdx.json\naevotum scan cbom inventory.json --spec-version 1.6 > policies.cdx.json") +
        links((f"{repo}/blob/{action}/crates/scanner/README.md",t("Action inputs and scan coverage","Action 参数与扫描范围")),
              (base+"repository-1.6.cdx.json",t("Download a real CBOM","下载实际仓库 CBOM")),
              (project["cbom_ci"],t("Hosted Action tests","托管运行器实测")),
              ("https://cyclonedx.org/docs/1.7/json/","CycloneDX 1.7"))))
    sections.append(section("typescript", title["typescript"], paragraph(
        "Install the tarball from the site. Save the module below as <code>verify.mjs</code> next to <code>example/</code> and run <code>node verify.mjs</code> with Node.js 24. Browser applications import <code>@aevotum/sdk/browser</code> and pass Uint8Array inputs to the same worker API.",
        "从官网安装 tarball。在 <code>example/</code> 旁保存下面的 <code>verify.mjs</code>，用 Node.js 24 运行 <code>node verify.mjs</code>。浏览器应用从 <code>@aevotum/sdk/browser</code> 导入，向相同的 Worker 接口传入 Uint8Array。") +
        code(f"curl -fLO https://aevotum.dev/assets/sdk/{version}/{archive}\nnpm install --offline ./{archive}") +
        code('''import { readFile } from "node:fs/promises";
import { initialize } from "@aevotum/sdk/node";
const sdk = await initialize();
try {
    const report = await sdk.verifyAnchoredEvidence(
        await readFile("example/recovery.evidence"),
        await readFile("example/checkpoint.txt", "utf8"),
        await readFile("example/pin.bin"));
    console.log(report.outcome, report.as_of_height);
} finally {
    sdk.close();
}''', "verify.mjs")))
    sections.append(section("python", title["python"], paragraph(
        "Install the binding from the extracted kit. This example also checks that the descriptor identifies the manifest bytes supplied by the release.",
        "从平台包安装 Python 绑定。这个例子还会对发布清单重新计算 SHA-256，确认描述符绑定了手里的这份文件。") +
        code("python -m pip install ./kit/bindings/python") +
        code('''from hashlib import sha256
from pathlib import Path
import os
from aevotum_sdk import Verifier

root = Path("example")
sdk = Verifier(os.environ["AEVOTUM_LIBRARY"])
checkpoint = (root / "checkpoint.txt").read_text("ascii")
subject = sha256((root / "release.json").read_bytes()).hexdigest()
if checkpoint.rsplit(":", 1)[-1] != subject:
    raise ValueError("unexpected release manifest")
report = sdk.verify_anchored_evidence((root / "recovery.evidence").read_bytes(),
                                      checkpoint, (root / "pin.bin").read_bytes())
print(report["outcome"], report["as_of_height"])''', "Python")))
    sections.append(section("jvm", title["jvm"], paragraph(
        "Install the binding in your local Maven repository. Add the dependency below to a JVM project. Java and Kotlin share the same JNA-backed verifier and receive the report as a UTF-8 JSON string.",
        "先把绑定安装到本机 Maven 仓库，然后在 JVM 项目中声明依赖。Java 和 Kotlin 共用同一个基于 JNA 的核验器，返回 UTF-8 JSON 报告。") +
        code("mvn -f kit/bindings/jvm/pom.xml install") +
        code('repositories { mavenLocal(); mavenCentral() }\ndependencies { implementation("dev.aevotum:aevotum-sdk:'+version+'") }', "build.gradle.kts") +
        code('''import dev.aevotum.Verifier
import java.io.File

fun main() {
    val sdk = Verifier(System.getenv("AEVOTUM_LIBRARY"))
    val report = sdk.verifyAnchoredEvidence(
        File("example/recovery.evidence").readBytes(),
        File("example/checkpoint.txt").readText(Charsets.US_ASCII),
        File("example/pin.bin").readBytes())
    println(report)
}''', "Kotlin") +
        links((f"{repo}/blob/{tag}/crates/sdk-native/tests/consumers/Probe.java", t("Complete Java example", "完整 Java 示例")))))
    sections.append(section("swift", title["swift"], paragraph(
        "Add the local SwiftPM package <code>kit/bindings/swift</code> and its <code>Aevotum</code> product. Point pkg-config at <code>kit/lib/pkgconfig</code>. On iOS, link the static library for the selected device or simulator target.",
        "通过 SwiftPM 添加本地包 <code>kit/bindings/swift</code>，选择 <code>Aevotum</code> 产品。将 pkg-config 指向 <code>kit/lib/pkgconfig</code>。在 iOS 上，按真机或模拟器目标链接对应的静态库。") +
        code('''import Aevotum
import Foundation

let dir = URL(fileURLWithPath: "example", isDirectory: true)
let text = try String(contentsOf: dir.appendingPathComponent("checkpoint.txt"), encoding: .ascii)
let report = try Verifier.verifyAnchoredEvidence(
    Data(contentsOf: dir.appendingPathComponent("recovery.evidence")), checkpoint: text,
    pin: Data(contentsOf: dir.appendingPathComponent("pin.bin")))
print(String(decoding: report, as: UTF8.self))''', "Swift")))
    sections.append(section("php", title["php"], paragraph(
        "Use PHP 8.1 or later with FFI enabled. Load the verifier directly or add <code>kit/bindings/php</code> as a Composer path repository. The binding returns an associative array.",
        "使用 PHP 8.1 或以上版本并启用 FFI。可以直接加载核验器，也可以将 <code>kit/bindings/php</code> 配置为 Composer 路径仓库。返回值是 PHP 关联数组。") +
        code('''<?php
require "kit/bindings/php/src/Verifier.php";
$sdk = new Aevotum\\Verifier(getenv("AEVOTUM_LIBRARY"));
$report = $sdk->verifyAnchoredEvidence(
    file_get_contents("example/recovery.evidence"),
    file_get_contents("example/checkpoint.txt"),
    file_get_contents("example/pin.bin"));
echo $report["outcome"], " ", $report["as_of_height"], PHP_EOL;''', "PHP")))
    sections.append(section("cpp", title["cpp"], paragraph(
        "Include <code>aevotum.hpp</code> for C++17 or <code>aevotum.h</code> for the C ABI. Set CMake's prefix path to the kit directory and add the binding to your project.",
        "C++17 使用 <code>aevotum.hpp</code>，C ABI 使用 <code>aevotum.h</code>。将 CMake 的前缀路径设为平台包目录，然后在项目中链接绑定。") +
        code('''list(APPEND CMAKE_PREFIX_PATH "${CMAKE_CURRENT_SOURCE_DIR}/kit")
add_subdirectory(kit/bindings/cpp)
target_link_libraries(my_app PRIVATE Aevotum::SDK)''', "CMakeLists.txt") +
        code('''// bundle: std::vector<uint8_t>, descriptor: std::string
// pin: aevotum::Commitment loaded from the authenticated receipt
std::string report = aevotum::verify_anchored_evidence(bundle, descriptor, pin);''', "C++17") +
        links((f"{repo}/blob/{tag}/crates/sdk-native/tests/consumers/probe.cpp", t("Complete C++ example", "完整 C++ 示例")))))
    integration = [
        ("Wallet", "已有钱包", "Hash the canonical account descriptor, including its network. The wallet enforces the recovered authority after replay.", "对包含网络标识的规范账户描述符计算摘要。重放通过后，由钱包执行新的控制权限。"),
        ("Sigstore", "Sigstore 制品链", "Bind the artifact SHA-256 to a signed attestation predicate containing the commitment. Verify the expected signer, issuer and transparency evidence before reading the pin.", "把制品的 SHA-256 和检查点承诺写入签名证明。先验证预期签名者、签发方及透明日志证据，再取出承诺值。"),
        ("Model registry", "AI 模型平台", "Hash an immutable manifest covering weights, tokenizer and configuration. Pin the publisher and release identity before accepting the platform's checkpoint.", "对覆盖权重、分词器和配置的不可变清单计算摘要。验证发布者和版本身份后，再接收平台记录的检查点。"),
        ("Public blockchain", "主流公链", "Record the commitment in transaction data or a dedicated contract event. Check the expected network, publisher or contract, transaction inclusion and confirmation policy.", "将承诺写入交易数据或专用合约事件。读取时核对网络、发布者或合约、交易收录证明以及确认策略。"),
    ]
    rows = "".join(f"<div><dt>{t(a,b)}</dt><dd>{t(c,d)}</dd></div>" for a,b,c,d in integration)
    sections.append(section("external-checkpoints", title["external-checkpoints"], paragraph(
        "The descriptor binds a trusted genesis, an execution endpoint and the SHA-256 of the intended application subject. Hex is lowercase, numbers are canonical unsigned decimal. The publisher computes the 48-byte commitment and anchors it externally. At verification the host obtains the pin from an independently authenticated receipt.",
        "描述符把可信创世锚、执行终点和业务对象的 SHA-256 绑定在一起。摘要使用小写十六进制，整数使用无前导零的无符号十进制。发布方计算 48 字节承诺值并写入外部系统。核验方从独立认证的回执取得承诺值。") +
        code("aev1:<genesis>:<event_count>:<height>:<execution_digest>:<subject_sha256>", t("Descriptor v1", "描述符 v1")) +
        f'<dl class="guide-dl">{rows}</dl>' +
        links((f"{repo}/blob/{tag}/packages/README.md", t("Wire format and anchor contract", "字节格式与锚定契约")), ("https://docs.sigstore.dev/cosign/verifying/attestation/", t("Sigstore attestation verification", "Sigstore 证明核验")))))
    sections.append(section("reports", title["reports"], paragraph(
        "A verified report identifies the local height reached and the operations replayed. A rejected report gives the failure stage and code. Check <code>outcome</code> before acting. Offline replay records <code>freshness = unknown</code>. The host supplies its freshness and chain finality policy.",
        "核验成功时，报告列出本地截至高度和已重放操作。核验失败时，报告给出失败阶段和错误码。执行后续动作前先检查 <code>outcome</code>。离线重放的 <code>freshness = unknown</code>，时效与外部链最终性由宿主策略判定。") +
        paragraph("An invalid descriptor raises <code>INVALID_CHECKPOINT</code> (native code −2). An incorrect pin raises <code>ANCHOR_MISMATCH</code> (−3). To reproduce the difference, change one byte in a copy of the test pin, then try the original pin with a truncated evidence bundle. The first call raises an anchor error. The second returns a rejected report.",
                  "描述符无效会触发 <code>INVALID_CHECKPOINT</code>（原生错误码 −2），承诺不匹配会触发 <code>ANCHOR_MISMATCH</code>（−3）。可以复制测试承诺并改动一个字节，再用原承诺核验截断的证据包。第一次得到锚定错误，第二次得到被拒绝的重放报告。") +
        links((page.href("demo"), t("Inspect the sample reports", "查看示例报告")))))
    return head + f'<div class="wrap docs-layout"><aside><nav aria-label="{t("On this page","本页目录")}"><span class="micro">{t("On this page","本页目录")}</span>{menu}</nav></aside><div class="guide">{"".join(sections)}</div></div>'
