#!/usr/bin/env bash
set -euo pipefail

ISO="$1"
ARCH="$2"
KERNEL_PKG="$3"
OUT_DIR="$4"

WORK="$(mktemp -d)"
MOUNT_DIR="$WORK/rootfs"
mkdir -p "$MOUNT_DIR"

cleanup() {
  umount "$MOUNT_DIR" 2>/dev/null || true
  rm -rf "$WORK"
}
trap cleanup EXIT

xorriso -osirrox on -indev "$ISO" -extract /LiveOS/squashfs.img "$WORK/squashfs.img"
unsquashfs -d "$WORK/sq" "$WORK/squashfs.img"
mount -o loop,ro "$WORK/sq/LiveOS/ext3fs.img" "$MOUNT_DIR"

XBPS_ARCH="$ARCH" xbps-query -r "$MOUNT_DIR" -l > "$OUT_DIR/packages.txt"

# Must have requested kernel + intel-ucode
grep -qE "^ii ${KERNEL_PKG}-[0-9]" "$OUT_DIR/packages.txt" || {
  echo "ERROR: ${KERNEL_PKG} missing from ISO!" >&2
  exit 1
}
grep -qE "^ii intel-ucode-" "$OUT_DIR/packages.txt" || {
  echo "ERROR: intel-ucode missing from ISO!" >&2
  exit 1
}

# Must NOT have default linux (6.18) or any unrequested kernel series
UNWANTED="$(grep -E '^ii linux([0-9]+\.[0-9]+|-(lts|mainline))?-[0-9]' "$OUT_DIR/packages.txt" \
  | grep -vE "^ii ${KERNEL_PKG}-" || true)"
if [ -n "$UNWANTED" ]; then
  echo "ERROR: unwanted kernel package(s) detected in ISO:" >&2
  echo "$UNWANTED" >&2
  exit 1
fi

# Verify patched void-installer is inside the ISO
grep -q "10-ignore-linux.conf" "$MOUNT_DIR/usr/bin/void-installer" || {
  echo "ERROR: /usr/bin/void-installer is missing the ignorepkg patch!" >&2
  exit 1
}

echo "Verified OK: ${KERNEL_PKG} present, intel-ucode present, no unwanted kernels, void-installer patched."
