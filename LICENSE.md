# Licenses

This repository combines projects under different licenses. Each directory
keeps its own license files; this table is the index.

| Path | License | Files |
|---|---|---|
| `windows/` | GPL-2.0 (installer components derived from WubiUEFI) and MIT (deployer initramfs, GRUB configuration) | `windows/LICENSE-GPL-2.0`, `windows/LICENSE-MIT` |
| `macos/` | GPL-3.0 | `macos/LICENSE` |
| `helper/`, `linux/` | Apache-2.0 | `helper/LICENSE`, `linux/LICENSE` |
| `catalog/` | Apache-2.0 | `catalog/LICENSE` |
| `iso-builder/` | Apache-2.0 | `iso-builder/LICENSE` |
| `bootc-migrate/` | MIT OR Apache-2.0 | `bootc-migrate/LICENSE-MIT`, `bootc-migrate/LICENSE-APACHE` |

## Rules for moving code between directories

- **Never copy source from an Apache-2.0 directory into `windows/`.** No
  "or later" grant has been found for wootc, so treat `windows/` as
  GPL-2.0-only, and Apache-2.0 is incompatible with GPL-2.0-only. Read the
  Apache-2.0 code as a reference and write the GPL-2.0 version yourself.
- Apache-2.0 source may be copied into `macos/` (Apache-2.0 is compatible
  with GPL-3.0). Keep the Apache-2.0 notice on every copied file.
- The apps run `tunaos-media-helper`, `tacklebox`, `bootc-rebase` and the
  asahi-installer backend as separate processes. Do not link them into a GPL
  binary. `bootc-migrate/` is dual-licensed, so its code may also be used
  under MIT in a GPL-2.0 tree.
