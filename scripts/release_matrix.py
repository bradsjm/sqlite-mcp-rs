"""Generate archive and native npm jobs from the package platform list."""

import json
import os

from build_npm_packages import PLATFORMS, selected_platforms

# Match each supported platform to a native host.
RUNNERS = {
    "darwin-arm64": "macos-15",
    "darwin-x64": "macos-15-intel",
    "win32-x64": "windows-2022",
    "linux-x64-gnu": "ubuntu-24.04",
    "linux-arm64-gnu": "ubuntu-24.04-arm",
    "linux-x64-musl": "ubuntu-24.04",
    "linux-arm64-musl": "ubuntu-24.04-arm",
}


def main() -> None:
    """Write one JSON array per workflow matrix before GitHub assigns runners."""
    # Build every selected archive.
    builds = []
    # Alpine has separate smoke jobs for musl.
    smoke = []
    for key, platform in selected_platforms(os.environ["GITHUB_EVENT_NAME"] == "pull_request").items():
        # Preserve the canonical triple in paths even for glibc baseline builds.
        target = platform["target_triple"]
        builds.append({
            "runner": RUNNERS[key],
            "rust_target": target,
            "build_target": target + ".2.28" if platform["libc"] == "glibc" else target,
            "binary_name": "sqlite-mcp-rs.exe" if platform["os"] == "win32" else "sqlite-mcp-rs",
            "use_zigbuild": "true" if platform["os"] == "linux" else "false",
            "cargo_features": "vector" if platform["libc"] == "musl" else "vector local-embeddings",
        })
        if platform["libc"] == "musl":
            continue
        # Install both libc variants on GNU to test runtime selection.
        secondary = PLATFORMS[key.removesuffix("gnu") + "musl"]["alias_name"] if platform["libc"] == "glibc" else ""
        smoke.append({
            "runner": RUNNERS[key],
            "alias_name": platform["alias_name"],
            "secondary_alias_name": secondary,
            "expected_target": target,
        })
    print("builds=" + json.dumps(builds))
    print("smoke=" + json.dumps(smoke))


if __name__ == "__main__":
    main()
