# TunaOS Media Writer

One app per operating system with two modes:

- **Move this computer to TunaOS** — migrate this machine to a TunaOS bootc
  image.
- **Write a USB installer** — fetch the installer image that CI qualified
  (tunaOS ADR 0018). Then write it to a USB stick and read it back.

| Directory | What | Migrate engine | License |
|---|---|---|---|
| [`windows/`](windows/) | wootc: WinUI shell + Go engine | wootc deployer (`root.disk` beside Windows) | GPL-2.0 + MIT |
| [`macos/`](macos/) | Bootsahi: SwiftUI app + Asahi bootstrap | asahi-installer `--json` + bootsahi-agent | GPL-3.0 |
| [`linux/`](linux/) | GTK4/libadwaita app (Flatpak) | [bootc-migrate](https://github.com/tuna-os/bootc-migrate) `bootc-rebase` | Apache-2.0 |
| [`helper/`](helper/) | `tunaos-media-helper`: catalog, drives, `medium`, `write` (JSON Lines, [`PROTOCOL.md`](helper/PROTOCOL.md)) | — | Apache-2.0 |
| [`catalog/`](catalog/) | Shared Migrate catalog and its offer gate | — | Apache-2.0 |
| [`desktop/`](desktop/) | Former iso-builder macOS and Windows apps; `release.yml` still ships them (see Status) | — | Apache-2.0 |
| [`brand/`](brand/) | Product name, app ID, link scheme, icons and links in one file, and the script that applies them | — | Apache-2.0 |

External engines stay in their own repositories, pinned by version:
[tacklebox](https://github.com/tuna-os/tacklebox) (`write-medium`, also used by
the browser builder and CI) and
[bootc-migrate](https://github.com/tuna-os/bootc-migrate).

## Make your own

Fork this repository, edit `brand/brand.json`, and run
`python3 brand/apply.py`. Then read [`brand/README.md`](brand/README.md). It
lists the parts to replace by hand: the icons, the image catalog and the
secrets that sign the apps.

## Status

- The Linux app has both modes, and its tests run on Linux.
- `macos/` and `windows/` have both modes in source. No macOS or Windows
  runner has built them yet. Until they build and pass there, `release.yml`
  ships the macOS and Windows apps from `desktop/`. Then switch the two
  `uses:` lines and delete `desktop/`.
- "Move this computer" from Windows and macOS still installs with
  `bootc install`. A change to the installer image as the payload must wait
  until tunaOS publishes one (`windows/docs/status.md`, `macos/ROADMAP.md`).

History: `windows/` is tuna-os/wootc, `macos/` is tuna-os/bootsahi, `desktop/`
is tuna-os/iso-builder `desktop/`, imported with `git subtree` so `git log`
of each import's second parent shows the original commits. See
[`LICENSE.md`](LICENSE.md) before moving code between directories.
