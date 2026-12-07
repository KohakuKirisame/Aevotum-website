"""Build the versioned download and offline browser example from the checked CI tarball."""
import hashlib
import json
from pathlib import PurePosixPath
import re
import tarfile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def release_files(root, current):
    releases = root / "sdk-releases"
    version_pattern = r"[0-9]+\.[0-9]+\.[0-9]+(?:-[a-zA-Z0-9.-]+)?"
    if not re.fullmatch(version_pattern, current["version"]) or not (releases/current["version"]).is_dir():
        raise ValueError("Current SDK release is missing")
    output = {}
    for folder in sorted(releases.iterdir()):
        version = folder.name
        if not re.fullmatch(version_pattern, version):
            raise ValueError("Invalid SDK release directory")
        filename = f"aevotum-sdk-{version}.tgz"
        manifest_bytes = (folder/"package-manifest.json").read_bytes()
        manifest = json.loads(manifest_bytes)
        archive = folder/filename
        if archive.stat().st_size > 4 * 1024**2:
            raise ValueError("SDK archive exceeds its site build limit")
        packed = archive.read_bytes()
        archive_sha = digest(packed)
        if (manifest["name"] != "@aevotum/sdk" or manifest["version"] != version
                or manifest["file"] != filename or manifest["sha256"] != archive_sha
                or manifest["bytes"] != len(packed)):
            raise ValueError("SDK release and CI file inventory disagree")
        if version == current["version"] and (filename != current["filename"] or archive_sha != current["sha256"]
                                              or digest(manifest_bytes) != current["manifest_sha256"]):
            raise ValueError("Current SDK download differs from its accepted checkpoint")

        browser = {"examples/replay.html", "examples/replay-browser.mjs", "examples/checkpoint.mjs",
                   "dist/api.js", "dist/client.js", "dist/inputs.js", "dist/browser.js", "dist/browser-worker.js", "dist/worker.js",
                   "wasm/views.js", "wasm/loader.mjs", "wasm/aevotum_sdk_wasm.js", "wasm/aevotum_sdk_wasm_bg.wasm",
                   "verification-report-v1.schema.json", "compatibility.json", "LICENSE", "NOTICE", "THIRD-PARTY-NOTICES.txt",
                   "RUST-LIBRARY-COPYRIGHT.html"}
        [host_js] = [name for name in manifest["files"] if re.fullmatch(r"wasm/snippets/aevotum-sdk-wasm-[a-f0-9]+/src/host\.js", name)]
        browser.add(host_js)
        published = {filename: packed, "package-manifest.json": manifest_bytes,
                     "SHA256SUMS.txt": (f"{archive_sha}  {filename}\n{digest(manifest_bytes)}  package-manifest.json\n").encode()}
        seen, size = set(), 0
        with tarfile.open(archive, "r:gz") as tar:
            for member in tar:
                name = member.name.removeprefix("package/")
                size += member.size
                if (not member.isfile() or not member.name.startswith("package/") or
                        PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts or
                        name in seen or len(seen) >= 128 or size > 8 * 1024**2):
                    raise ValueError("Unexpected SDK archive entry")
                contents = tar.extractfile(member).read()
                if digest(contents) != manifest["fileSha256"].get(name):
                    raise ValueError(f"Incorrect SDK file digest: {name}")
                seen.add(name)
                if name in browser:
                    published[name] = contents
        if seen != set(manifest["files"]) or seen != set(manifest["fileSha256"]) or not browser.issubset(seen):
            raise ValueError("Incomplete SDK release")
        output.update({f"sdk/{version}/{name}": data for name, data in published.items()})
    return output
