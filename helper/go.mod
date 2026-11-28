module github.com/tuna-os/media-writer/helper

go 1.27.0

// The tacklebox pin MUST equal tuna-os/iso-builder native/go.mod's
// (TestTackleboxPinMatchesNative reads it from $ISO_BUILDER_DIR; helper.yml
// checks iso-builder out for it). The engine shipped beside the helper is
// built from this exact pin by `go run ./cmd/build-engine` (see README.md).
// safedrives is owned by iso-builder and shared with its native/ app; it is
// pinned here by commit, never copied.
require (
	github.com/tuna-os/iso-builder/safedrives v0.0.0-20261124153751-ac498c3fe74a
	github.com/tuna-os/tacklebox v0.1.2-0.20261126161532-29414d553222
	golang.org/x/sys v0.50.0
	howett.net/plist v1.0.1
)
