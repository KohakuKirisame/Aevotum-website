# Aevotum website

The bilingual public site for Aevotum, an embeddable SDK for post-quantum recovery and verifiable evidence. English is served at the project root and Simplified Chinese at `zh/`. The language control keeps the current page and section.

[Website](https://aevotum.dev/) · [中文](https://aevotum.dev/zh/) · [Protocol source](https://github.com/KohakuKirisame/Aevotum)

## Develop

From the repository root, use Python 3.11 or later:

```sh
python3 scripts/build.py
python3 scripts/check_site.py
python3 -m http.server 8000 --directory dist
```

Open `http://localhost:8000/`. The build uses the Python standard library. The website serves its fonts, scripts, artwork and report data locally.

## Update content

`content/project.json` holds the public software checkpoint, CI evidence, review date and testnet target. Keep the two languages together in `scripts/build.py`. Link shipped features to a published commit. The January 1, 2027 public testnet date is a target.

The demo compares two captured N0 Preview VerificationReport v1 documents on a single public synthetic recovery history. Both bind the same input digest. The downloadable JSON Schema comes from the pinned SDK checkout. Its independently recorded genesis and endpoints, including the capture commit, are in `content/demo.json`. To regenerate the reports, follow the quickstart and the two verification commands on the demo page using that source revision. Alternatively, run <code>python3 scripts/capture_reports.py /path/to/clean/Aevotum</code> after bootstrapping the pinned checkout. The capture utility saves only the two reports and the public synthetic context. The two reports live in `content/matched.json` and `content/mismatched.json`. Generate the journals and evidence bundles locally.

GitHub Actions builds and checks both languages on pushes to `main`, then deploys only `dist/` to GitHub Pages. Enable GitHub Actions as the repository's Pages source.

## Art and licensing

The site and Aevotum brand artwork are distributed under Apache-2.0. The navigation and favicon use the original A-shaped emblem cropped from the left 360 × 360 units of the official 1320 × 360 horizontal logo. Both SVGs retain the complete original emblem group, including transforms, paths and fills. Transparent SVG and 512 px PNG masters for light and dark surfaces live in the brand section of the documentation. The footer retains the original Aevotum wordmark. The mathematical engraving is rendered by `scripts/engraving.py`. DM Sans and Instrument Serif are bundled under the SIL Open Font License. Motion modules from Taste Skill retain their MIT license in <code>assets/motion/LICENSE-MIT.txt</code>. Font licenses are included in `assets/fonts/`.

The [desktop section](https://aevotum.dev/docs/#desktop) links to the Vault Desktop 0.5.0 Apple-silicon disk image, Windows x86_64 installer and combined SHA-256 manifest. The Windows build bundles Chromium and passed maintainer-confirmed manual acceptance. The macOS package comes from an independent ARM64 build and passed installed offline launch and native checks. Both use the same pinned software source. The [0.4.0 archive](https://aevotum.dev/docs/#desktop-archive) provides the previous packages and their installed-app results. `content/desktop-release.json` records both releases.

The [WebAssembly verifier guide](https://aevotum.dev/docs/#wasm) links the source-built module and the native, Node.js and Chromium parity check at the current software checkpoint. The desktop guide links to the source used to build its published installers.

The [TypeScript SDK guide](https://aevotum.dev/docs/#typescript) covers building the local npm tarball, installing it in an external project, selecting the browser or Node.js entry and cancelling background verification. The SDK entry in `content/project.json` pins the workflow artifact, its retention date and the SHA-256 of the extracted tarball.

Versioned TypeScript SDK downloads live under `sdk-releases/<version>/`. Copy the tarball and file inventory from the accepted protocol main CI run. The Pages builder verifies both digests, checks every archived file, and serves the browser example from those exact bytes. Keep published versions at their existing paths when adding another checkpoint.


The [SDK integration guide](https://aevotum.dev/sdk/) and [Chinese edition](https://aevotum.dev/zh/sdk/) cover crates.io installation, language and platform kits, the public recovery fixture, external receipt authentication and verification outcomes. The versioned language packages and synthetic example are distributed in the corresponding protocol GitHub prerelease. The English and Chinese instructions are generated together in `scripts/sdk_guide.py`.


The SDK guide includes the Rust CNSA 2.0 application parameter selection and a copyable workflow for the released CycloneDX Action. `content/project.json` pins the Action tag and its hosted consumer checks. [CNSA parameters](https://aevotum.dev/sdk/#cnsa2) · [Repository CBOM](https://aevotum.dev/sdk/#cbom)

The two-party agreement section in both SDK guides presents two observed record rounds from the accepted M3 run. `content/agreements.json` pins the source and public result fields. Desktop downloads resolve to the two tested installers and their release checksums. The existing published language SDKs and CBOM Action keep their own release provenance.

The N1 section records the settled wallet payment and competing nonce from the local macOS ARM64 four-validator run. `content/n1.json` pins its source and links the separate Linux CI acceptance run. The public testnet keeps its own launch target. [Local N1](https://aevotum.dev/docs/#n1) · [Wallet](https://aevotum.dev/docs/#desktop)
