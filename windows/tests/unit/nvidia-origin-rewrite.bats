#!/usr/bin/env bats

setup() {
    REPO_ROOT="$(cd "$BATS_TEST_DIRNAME/../.." && pwd)"
    DEPLOY="$REPO_ROOT/payload/deployer/deploy.sh"
    log() { :; }
    eval "$(sed -n '/^has_nvidia_gpu() {/,/^}/p' "$DEPLOY")"
    eval "$(sed -n '/^non_nvidia_reference() {/,/^}/p' "$DEPLOY")"
    eval "$(sed -n '/^rewrite_non_nvidia_origins() {/,/^}/p' "$DEPLOY")"
}

@test "non_nvidia_reference strips -nvidia and -nvidia-open from repo name" {
    run non_nvidia_reference "ghcr.io/projectbluefin/dakota-nvidia:stable"
    [ "$status" -eq 0 ]
    [ "$output" = "ghcr.io/projectbluefin/dakota:stable" ]

    run non_nvidia_reference "ghcr.io/projectbluefin/dakota-nvidia-gaming:stable"
    [ "$status" -eq 0 ]
    [ "$output" = "ghcr.io/projectbluefin/dakota-gaming:stable" ]

    run non_nvidia_reference "ostree-image-signed:docker://ghcr.io/projectbluefin/dakota-nvidia-open:testing"
    [ "$status" -eq 0 ]
    [ "$output" = "ostree-image-signed:docker://ghcr.io/projectbluefin/dakota:testing" ]

    run non_nvidia_reference "ghcr.io/projectbluefin/dakota:stable"
    [ "$status" -eq 0 ]
    [ "$output" = "ghcr.io/projectbluefin/dakota:stable" ]
}

@test "has_nvidia_gpu detects display class 0x03 with vendor 0x10de and ignores audio 0x04" {
    pci="$(mktemp -d)"
    mkdir -p "$pci/0000:00:02.0" "$pci/0000:01:00.1"
    printf '0x030000\n' > "$pci/0000:00:02.0/class"
    printf '0x8086\n'   > "$pci/0000:00:02.0/vendor"
    printf '0x040300\n' > "$pci/0000:01:00.1/class"
    printf '0x10de\n'   > "$pci/0000:01:00.1/vendor"

    run has_nvidia_gpu "$pci"
    [ "$status" -eq 1 ]

    mkdir -p "$pci/0000:01:00.0"
    printf '0x030000\n' > "$pci/0000:01:00.0/class"
    printf '0x10de\n'   > "$pci/0000:01:00.0/vendor"

    run has_nvidia_gpu "$pci"
    [ "$status" -eq 0 ]
    rm -rf "$pci"
}

@test "rewrite_non_nvidia_origins rewrites composefs .origin on non-NVIDIA hardware" {
    root="$(mktemp -d)"
    pci="$(mktemp -d)"
    mkdir -p "$root/state/deploy/abc123" "$pci/0000:00:02.0"
    printf '0x030000\n' > "$pci/0000:00:02.0/class"
    printf '0x8086\n'   > "$pci/0000:00:02.0/vendor"
    cat > "$root/state/deploy/abc123/default.origin" << 'EOF'
[origin]
container-image-reference = ostree-unverified-registry:ghcr.io/projectbluefin/dakota-nvidia:stable
EOF

    run rewrite_non_nvidia_origins "$root" "$pci"
    [ "$status" -eq 0 ]
    grep -Fxq 'container-image-reference = ostree-unverified-registry:ghcr.io/projectbluefin/dakota:stable' "$root/state/deploy/abc123/default.origin"
    rm -rf "$root" "$pci"
}

@test "rewrite_non_nvidia_origins preserves .origin when NVIDIA GPU is present" {
    root="$(mktemp -d)"
    pci="$(mktemp -d)"
    mkdir -p "$root/state/deploy/abc123" "$pci/0000:01:00.0"
    printf '0x030200\n' > "$pci/0000:01:00.0/class"
    printf '0x10de\n'   > "$pci/0000:01:00.0/vendor"
    cat > "$root/state/deploy/abc123/default.origin" << 'EOF'
[origin]
container-image-reference = ostree-unverified-registry:ghcr.io/projectbluefin/dakota-nvidia:stable
EOF

    run rewrite_non_nvidia_origins "$root" "$pci"
    [ "$status" -eq 0 ]
    grep -Fxq 'container-image-reference = ostree-unverified-registry:ghcr.io/projectbluefin/dakota-nvidia:stable' "$root/state/deploy/abc123/default.origin"
    rm -rf "$root" "$pci"
}
