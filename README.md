# Custom Void Linux (`x86_64-musl`, `linux7.3`) ISO Builder

Builds a Void `base` live ISO with `void-installer` patched so **both `Local` and `Network` installs** skip `linux` (`6.18`) and install `linux7.3` + `linux-base` + `void-repo-nonfree` + `intel-ucode`.

## Build
**Actions → Build Void musl ISO → Run workflow** (keep defaults `linux7.3` and `x86_64-musl`). Download from **Releases**.

## Connect Wi-Fi in the live ISO before `Network` install
`base` ships `wpa_supplicant` + `wifi-firmware` (no NetworkManager):
```sh
wpa_passphrase "YOUR_SSID" "YOUR_PASSWORD" > /tmp/wpa.conf
wpa_supplicant -B -i wlp2s0 -c /tmp/wpa.conf
dhcpcd wlp2s0
void-installer   # Source: Network
```

## Undo `ignorepkg=linux` later (once Void bumps `linux` to `7.3`+)
```sh
sudo rm -f /etc/xbps.d/10-ignore-linux.conf /etc/xbps.d/mklive-ignore.conf
sudo xbps-install -S linux
sudo xbps-pkgdb -m auto linux7.3
```
