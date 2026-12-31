# Erklärung

## Warum der alte Port ausfiel

| Punkt | Alter Port | Referenz (`rs353`) und dieses Projekt |
|---|---|---|
| lzma-Loader | `0x80a00000` | `0x82000000` (OpenWrt-Standard) |
| Platz für den entpackten Kernel | 10 477 568 Byte | ca. 33,5 MB |
| CRC im BOSS-Header | über Kernel **und** rootfs | nur über den Kernel |
| Header nach dem Flashen | `mtd fixboss` schreibt Block 0 neu | bleibt unverändert |
| Kernel-Argumente | `a0 = 0` | gültige Kommandozeile aus dem Loader |
| Flash-Treiber | `lantiq,nor` mit Zusatzpatch | `cfi-flash` (physmap) |
| Initramfs | uImage | BOSS-Image |

1. **Loader-Überlappung.** Der Kernel wird nach `0x80002000` entpackt. Ist er
   größer als 10 477 568 Byte, überschreibt er den laufenden Loader. Beim
   25.12-Image ist das belegt (11 278 048 Byte). Es konnte nicht starten. Der
   Kernel 6.6 aus diesem Projekt hat samt Device-Tree 11 130 189 Byte. Das alte
   24.10-Image, ebenfalls Kernel 6.6, war damit sehr wahrscheinlich genauso
   betroffen. Gemessen wurde es nicht.
2. **CRC über veränderliche Daten.** Beim ersten Boot schreibt OpenWrt das
   Overlay in denselben Bereich. Danach stimmt die Prüfsumme nicht mehr. Der
   alte Port hat das mit einem Neuschreiben des ersten Flash-Blocks repariert.
   Bricht das ab, startet das Gerät nicht mehr.
3. **Initramfs als uImage.** Der Bootmonitor erwartet einen BOSS-Header.

Welcher Punkt das konkrete Gerät getroffen hat, ist ohne Konsolenmitschnitt
nicht feststellbar. Ein Protokoll des damaligen Flashens gibt es nicht.

Zum Vergleich das ältere, funktionierende Image auf Basis von 22.03: Sein Kernel
5.10 hat 9 673 720 Byte und passte noch unter die alte Loader-Adresse.

## Gerätetest (31.12.2026, RS353jv, Version 0.1.0)

Loader und Kernel starten aus dem Arbeitsspeicher und aus dem Flash. Der
Bootmonitor nimmt den Header an, `kernel`, `rootfs` und `rootfs_data` werden
richtig aufgeteilt, das Overlay liegt dauerhaft auf jffs2. Beim ersten Start
dauert dessen Einrichtung rund 160 Sekunden. `ifx_pcie_wait_phy_link_up timeout`
im Startprotokoll ist bei Geräten ohne WLAN-Karte zu erwarten.

## Entscheidungen

- **Backport statt Reparatur des alten Kits.** Die Referenz stammt vom Autor
  des ursprünglichen Supports und enthält Beobachtungen am Gerät.
- **24.10.8 statt Branch-Spitze.** Fester Stand, Commit im Build-Skript geprüft.
- **Anpassungen an Kernel 6.6.** PHY-LEDs über `lantiq,ledXy`, `gpio-reset`
  statt `reset-gpios` bei PCIe, GPHY-Firmware bleibt im Kernel.
- **`tools/check_image.py`** bricht den Build ab, wenn einer der Fehler 1 bis 3
  wieder auftritt.
- **Installation über `(r)` und `sysupgrade`** statt direkt mit `(u)`: Der Start
  aus dem Arbeitsspeicher ändert nichts am Gerät und erlaubt vorher eine
  Sicherung.
- **`kmod-tun` fest im Image**, weil es sich nicht nachinstallieren lässt.
  Tailscale selbst ist nicht enthalten, es braucht viel Platz und
  Arbeitsspeicher.
- **Nur RS353.** Das Schwestergerät RS123 ist nicht enthalten.
- **Kernel-Module** aus dem offiziellen Paket-Feed passen nicht, weil die
  Kernel-Konfiguration abweicht. Benötigte `kmod-*` gehören in
  `config/rs353.config`.
