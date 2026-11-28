# media-writer-core

Shared contract for the TunaOS media writer: **one catalog, one gate, two native apps.**

| Platform | App | Repo |
|---|---|---|
| `windows-x86_64` | wootc (WinUI shell + Go engine) | [tuna-os/wootc](https://github.com/tuna-os/wootc) |
| `macos-arm64` | Bootsahi (SwiftUI + Asahi bootstrap) | [tuna-os/bootsahi](https://github.com/tuna-os/bootsahi) |

The apps stay separate programs. Their platform engines (Windows BCD/ESP/BitLocker,
macOS `diskutil`/recoveryOS) share nothing, each has its own hardware release gate,
and wootc is GPL-2.0 while Bootsahi is GPL-3.0. This repo holds only what both must
agree on, under Apache-2.0 so both can consume it.

## Contents

- `schema/catalog.schema.json` — catalog shape. One logical image, offered per platform.
- `catalog/catalog.json` — the catalog, merged from wootc's `app/data/images.json` and
  Bootsahi's `catalog.json` + `docs/harness-results.json`.
- `scripts/validate-catalog.py` — schema plus the rules a schema cannot express.

```bash
pip install -r requirements.txt
just check        # validate + tests
```

## The offer gate

An image is offered only when its platform block carries evidence:

- **Windows:** `status: green` requires `evidence.ref`. `experimental` is the fail-safe default.
- **macOS:** `verified: true` requires `evidence.ref`, `passRate` and `date`, and `passRate`
  must be a clean `N/N` with N > 0. `cosign` must name a signer in `trustedSigners`, because
  the bootstrap agent refuses any other at first boot, after the disk is repartitioned.
- Refs must carry an explicit tag or digest, never `:latest`.

Never set `green` or `verified` from tag enumeration or a green build. Link the run.

## Status

- The catalog and validator exist and are tested.
- **wootc and Bootsahi do not consume this catalog yet.** Each still reads its own file.
  Migrating them, and deleting `validate-catalog.sh` from Bootsahi, is the next step.
- wootc's `images.json` marks `yellowfin-gnome` and `bonito-gnome` `green` with no linked
  run, and wootc's `docs/status.md` calls ✅ marks before 2026-07-27 unverified. They are
  `experimental` here until someone links a run. `dakota` keeps its `green` mark on run
  `30710282014`, but wootc [#209](https://github.com/tuna-os/wootc/issues/209) (Phase-2 hang) is open.
- `grouper-gnome` lists `backend: ostree` and `family: debian` from the tunaOS README
  (Ubuntu base); neither is stated by Bootsahi. Confirm before relying on them.
