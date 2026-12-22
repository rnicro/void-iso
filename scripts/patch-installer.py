#!/usr/bin/env python3
"""Patch void-mklive's installer.sh.in so Network installs skip linux (6.18)."""
import os
import re
import sys

def main() -> int:
    if len(sys.argv) != 4:
        print(f"usage: {sys.argv[0]} <installer.sh.in> <kernel_pkg> <nonfree_repo>", file=sys.stderr)
        return 2

    path, kernel_pkg, nonfree_repo = sys.argv[1:]
    with open(path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    # Locate install_packages() body
    start = next((i for i, l in enumerate(lines) if re.match(r"^\s*install_packages\s*\(\)\s*\{", l)), None)
    if start is None:
        print("ERROR: install_packages() not found in installer.sh.in", file=sys.stderr)
        return 1

    # Locate the xbps-install line installing base-system into $TARGETDIR
    target_re = re.compile(r"xbps-install\b.*(?:\$TARGETDIR|\$\{TARGETDIR\}).*(?:\$\{_?syspkg\}|\$_?syspkg|\$\{?SYSPKG\}?|base-system)")
    xbps_idx = None
    for i in range(start, len(lines)):
        if target_re.search(lines[i]):
            xbps_idx = i
            break
        if i > start and re.match(r"^[A-Za-z_][A-Za-z0-9_]*\s*\(\)\s*\{", lines[i]):
            break

    if xbps_idx is None:
        print("ERROR: could not find Network xbps-install line in install_packages()", file=sys.stderr)
        for i in range(start, min(start + 120, len(lines))):
            if "xbps-install" in lines[i] or "base-system" in lines[i]:
                print(f"  L{i+1}: {lines[i]}", end="", file=sys.stderr)
        return 1

    # 1. Replace base pkg token with base + chosen kernel + linux-base + nonfree repo pkg
    orig = lines[xbps_idx]
    extra = f" {kernel_pkg} linux-base void-repo-nonfree"
    patched, n = re.subn(r"(\$\{_?syspkg\}|\$_?syspkg|\$\{?SYSPKG\}?|base-system)", r"\1" + extra, orig, count=1)
    if n != 1:
        print(f"ERROR: failed to inject kernel packages into: {orig!r}", file=sys.stderr)
        return 1
    lines[xbps_idx] = patched

    # 2. Write ignorepkg=linux into $TARGETDIR before xbps-install runs
    indent = re.match(r"^\s*", orig).group(0)
    ignore_block = [
        f'{indent}# Patched by void-iso builder: block default linux (6.18) on Network install\n',
        f'{indent}mkdir -p "$TARGETDIR/etc/xbps.d"\n',
        f'{indent}printf "ignorepkg=linux\\n" > "$TARGETDIR/etc/xbps.d/10-ignore-linux.conf"\n',
    ]

    # 3. Install intel-ucode + early_microcode right before xbps-reconfigure -a
    reconf_idx = None
    for i in range(xbps_idx + 1, len(lines)):
        if "xbps-reconfigure" in lines[i] and "-a" in lines[i]:
            reconf_idx = i
            break
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*\s*\(\)\s*\{", lines[i]):
            break

    if reconf_idx is None:
        print("ERROR: could not find xbps-reconfigure -a after xbps-install", file=sys.stderr)
        return 1

    rindent = re.match(r"^\s*", lines[reconf_idx]).group(0)
    ucode_block = [
        f'{rindent}# Patched by void-iso builder: Intel microcode for Skylake\n',
        f'{rindent}mkdir -p "$TARGETDIR/etc/dracut.conf.d"\n',
        f'{rindent}printf \'early_microcode="yes"\\n\' > "$TARGETDIR/etc/dracut.conf.d/intel_ucode.conf"\n',
        f'{rindent}xbps-install -r "$TARGETDIR" -Sy -R "{nonfree_repo}" intel-ucode >/tmp/void-ucode.log 2>&1 || DIE 1\n',
    ]

    lines[reconf_idx:reconf_idx] = ucode_block
    lines[xbps_idx:xbps_idx] = ignore_block

    with open(path, "w", encoding="utf-8") as f:
        f.writelines(lines)

    print(f"Patched {path} (xbps-install at L{xbps_idx+1}, xbps-reconfigure at L{reconf_idx+1})")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
