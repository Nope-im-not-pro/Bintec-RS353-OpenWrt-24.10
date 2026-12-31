# OpenWrt 24.10 (DSA) für den bintec elmeg RS353

Baut OpenWrt **v24.10.8** (Kernel 6.6, DSA) für den bintec elmeg RS353
(Lantiq VR9, `lantiq/xrx200`, 128 MB RAM, 32 MB NOR-Flash).

## Status

Läuft seit dem 31.12.2026 auf einem **RS353jv**, zuerst mit Version 0.1.0,
aktuell mit Version 0.2.0 (zusätzlich mit Treiber `tun`).

| Funktion | Stand |
|---|---|
| Start aus dem Arbeitsspeicher und aus dem Flash | am Gerät geprüft |
| Einstellungen bleiben nach dem Ausschalten erhalten | am Gerät geprüft |
| Netzwerk mit DSA, LuCI, Switch-Betrieb | am Gerät geprüft (Kabel an `lan3`) |
| USB, Uhr | Treiber geladen, nicht weiter geprüft |
| DSL | Treiber geladen, Verbindung ungetestet |
| WLAN (nur Varianten mit "w") | ungetestet |
| Tailscale | Treiber ab 0.2.0 im Image, ungetestet |

**Benutzung auf eigene Gefahr.** Nur mit angeschlossener Konsole installieren und
vorher die Originalfirmware sichern, siehe [INSTALL.md](INSTALL.md).

**Ältere Images nicht verwenden.** Die Stände vor dem 30.12.2026 in diesem Repo
und die Images aus `Bintec-RS353-OpenWrt-25.12` können das Gerät unbrauchbar
machen. Gründe: [ERKLAERUNG.md](ERKLAERUNG.md).

## Installieren

Schritt für Schritt in [INSTALL.md](INSTALL.md). Kurzfassung: per Bootmonitor aus
dem Arbeitsspeicher starten, Flash sichern, dann `sysupgrade`.

## Selbst bauen

```bash
./003_build_rs353.sh
```

Voraussetzung: Docker, ca. 20 GB Platz. Der Build läuft auf einem Kern und dauert
mehrere Stunden. Mehr Kerne: `BUILD_CORES` im Skript erhöhen. Ergebnis in
`z_BUILD/out/`:

| Datei | Zweck |
|---|---|
| `*-initramfs-kernel.bin` | Start aus dem Arbeitsspeicher, erster Schritt der Installation |
| `*-squashfs-sysupgrade.bin` | dauerhafte Installation und Updates |
| `*-squashfs-factory.cev` | direkte Installation über den Bootmonitor, entspricht dem früheren `boss-image.cev`, nicht erprobt |

Kernel-Module (`kmod-*`) aus dem offiziellen Paket-Feed passen nicht zu diesem
Image. Benötigte Module in `config/rs353.config` eintragen und neu bauen. Alle
anderen Pakete lassen sich normal installieren.

## Struktur

| Pfad | Inhalt |
|---|---|
| `patches/` | Backport als ein Patch gegen v24.10.8 |
| `config/rs353.config` | Paketauswahl (LuCI, `tun`, Initramfs) |
| `003_build_rs353.sh` | Build im Container, prüft die Images am Ende |
| `docker/Dockerfile` | Buildhost (Debian 12) |
| `tools/check_image.py` | Image-Prüfung vor dem Flashen |
| `tests/` | Tests des Prüfers: `python3 -m unittest tests/test_check_image.py` |

## Herkunft und Lizenz

Grundlage ist die DSA-Portierung von Sebastien Decourriere und Simon Wunderlich
aus [armSeb/openwrt-RS353](https://github.com/armSeb/openwrt-RS353), Branch
`rs353` (Kernel 6.18), hier auf 24.10 zurückportiert.

GPL-2.0 wie OpenWrt, siehe [LICENSE](LICENSE).
