# Changelog

## [0.2.0] - 2026-12-31

### Hinzugefügt
- Treiber `tun` (`kmod-tun`) im Image, Voraussetzung für Tailscale und andere
  VPN-Programme.

### Geändert
- `INSTALL.md` beschreibt den am Gerät erprobten Weg: Start nur aus dem
  Arbeitsspeicher, Sicherung der Originalfirmware, dann `sysupgrade`.
- `README.md` und `ERKLAERUNG.md` auf den Stand nach dem Gerätetest gebracht.

### Verifiziert
- Version 0.1.0 am 31.12.2026 auf einem RS353jv installiert: Start aus RAM und
  Flash, Anmeldung nach Stromunterbrechung, Switch-Betrieb.
- Version 0.2.0 ohne Fehler gebaut, Prüfer für alle drei Images bestanden,
  `kmod-tun` im Manifest.
- Version 0.2.0 läuft auf dem RS353jv.
- Offen: Tailscale, DSL, WLAN.

## [0.1.0] - 2026-12-30

Neuaufbau des Projekts. Die früheren Port-Kits für 24.10 und 25.12 sind
verworfen.

### Hinzugefügt
- Backport der DSA-Unterstützung für den bintec elmeg RS353 aus
  armSeb/openwrt-RS353 (Branch `rs353`) auf OpenWrt v24.10.8, Kernel 6.6.
- `003_build_rs353.sh`: Build im Docker-Container, lokal gedrosselt, auf dem
  externen Build-PC mit allen Kernen. Bricht ab, wenn eine Option aus
  `config/rs353.config` nicht übernommen wird.
- `tools/check_image.py` mit Tests: prüft BOSS-Header, CRC, Loader-Adresse,
  Kernelgröße und Lage des Dateisystems.
- `INSTALL.md`: Installation und Wiederherstellung über den Bootmonitor.

### Verifiziert
- Build auf PC2 ohne Fehler, Prüfer für alle drei Images bestanden.
- Kernel samt Device-Tree 11 130 189 Byte, endet bei `0x80a9f54d`, Loader ab
  `0x82000000`.
- Offen: Start auf einem echten Gerät, DSL, WLAN.
