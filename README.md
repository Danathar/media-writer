# TunaOS Media Writer

One app per operating system with two modes:

- **Move this computer to TunaOS** — migrate the running machine to a TunaOS
  bootc image.
- **Write a USB installer** — fetch the CI-qualified installer image
  (tunaOS ADR 0018) and write it to a USB stick with a read-back check.

| Directory | What | Migrate engine | License |
|---|---|---|---|
| [`windows/`](windows/) | wootc: WinUI shell + Go engine | wootc deployer (`root.disk` beside Windows) | GPL-2.0 + MIT |
| [`macos/`](macos/) | Bootsahi: SwiftUI app + Asahi bootstrap | asahi-installer `--json` + bootsahi-agent | GPL-3.0 |
| [`linux/`](linux/) | GTK4/libadwaita app (Flatpak) | [bootc-migrate](https://github.com/tuna-os/bootc-migrate) `bootc-rebase` | Apache-2.0 |
| [`helper/`](helper/) | `tunaos-media-helper`: catalog, drives, `medium`, `write` (JSON Lines, [`PROTOCOL.md`](helper/PROTOCOL.md)) | — | Apache-2.0 |
| [`catalog/`](catalog/) | Shared Migrate catalog and its offer gate | — | Apache-2.0 |
| [`desktop/`](desktop/) | Former iso-builder macOS and Windows apps, kept until `macos/` and `windows/` carry the write mode | — | Apache-2.0 |

External engines stay in their own repositories and are pinned:
[tacklebox](https://github.com/tuna-os/tacklebox) (`write-medium`, also used by
the browser builder and CI) and
[bootc-migrate](https://github.com/tuna-os/bootc-migrate).

History: `windows/` is tuna-os/wootc, `macos/` is tuna-os/bootsahi, `desktop/`
is tuna-os/iso-builder `desktop/`, imported with `git subtree` so `git log`
of each import's second parent shows the original commits. See
[`LICENSE.md`](LICENSE.md) before moving code between directories.
