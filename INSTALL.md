# OpenWrt 24.10.8 auf dem bintec RS353 installieren

Programmierkenntnisse sind nicht nötig. Der Weg ist am 31.12.2026 mit Version
0.1.0 auf einem RS353jv mit Originalfirmware erfolgreich durchlaufen worden.
Version 0.2.0 läuft auf demselben Gerät und unterscheidet sich nur durch den
zusätzlichen Treiber `tun`.

## So läuft es ab

1. OpenWrt startet testweise **nur aus dem Arbeitsspeicher**. Am Gerät wird
   dabei nichts verändert.
2. Die Originalfirmware wird auf den PC **gesichert**.
3. Erst dann wird OpenWrt **dauerhaft installiert**.

| Schritt | Datei in `z_BUILD/out/` |
|---|---|
| 1 | `openwrt-lantiq-xrx200-bintec_rs353-initramfs-kernel.bin` |
| 3 | `openwrt-lantiq-xrx200-bintec_rs353-squashfs-sysupgrade.bin` |

Benötigt werden: PC mit Linux, USB-Kabel Typ B (Druckerkabel), Netzwerkkabel.
Alle PC-Befehle im Projektordner ausführen. `enp3s0` überall durch den Namen des
eigenen Netzwerkanschlusses ersetzen (`ip -br link` zeigt ihn).

Es gibt zwei Fenster: **Fenster 1** zeigt die Konsole des Geräts, in
**Fenster 2** laufen die Befehle am PC.

## 1. Testweise starten

### 1.1 Konsole öffnen (Fenster 1)

Einmalig die Programme installieren:

```bash
sudo apt install picocom dnsmasq-base
```

USB-Kabel an die Buchse "USB CONSOLE" (Front) stecken, dann:

```bash
picocom -b 115200 --flow n /dev/ttyUSB0
```

Gerät einschalten und bei `Press <sp> for boot monitor` innerhalb von
4 Sekunden die **Leertaste** drücken. Es erscheint ein Menü. Die Punkte (4) und
(5) nicht benutzen.

Bleibt die Konsole stumm: anderes Kabel, andere Baudrate (1200 bis 115200) und
Return probieren. Hilft das nicht, ist vermutlich der Bootmonitor selbst
beschädigt. Dann hilft nur ein Flash-Programmer.

### 1.2 Datei bereitstellen (Fenster 2)

Netzwerkkabel vom PC direkt in **ETH3, ETH4 oder ETH5**. ETH1 und ETH2
funktionieren im Bootmonitor nicht.

Datei prüfen. Nur weitermachen, wenn am Ende `ERGEBNIS: bestanden` steht:

```bash
python3 tools/check_image.py --initramfs z_BUILD/out/openwrt-lantiq-xrx200-bintec_rs353-initramfs-kernel.bin
```

```bash
install -D -m 644 z_BUILD/out/openwrt-lantiq-xrx200-bintec_rs353-initramfs-kernel.bin /tmp/rs353-tftp/rs353.bin
```

Anschluss am PC von Hand einstellen. Die Adressen `192.168.77.x` und
`192.168.1.x` dürfen im eigenen Heimnetz nicht vorkommen:

```bash
sudo nmcli device set enp3s0 managed no
```

```bash
sudo ip link set enp3s0 up
```

```bash
sudo ip addr add 192.168.77.1/24 dev enp3s0
```

Nur bei aktiver Firewall `ufw`:

```bash
sudo ufw allow in on enp3s0 to any port 69 proto udp
```

Übertragung starten und das Fenster offen lassen:

```bash
sudo dnsmasq --conf-file=/dev/null --no-daemon --port=0 --enable-tftp --tftp-root=/tmp/rs353-tftp --listen-address=192.168.77.1 --bind-interfaces
```

### 1.3 Laden und starten (Fenster 1)

1. `2` drücken (`Software Update via TFTP`).
2. `Enter local IP address`: `192.168.77.2`
3. `Enter IP address of TFTP server`: `192.168.77.1`
4. `Enter file name of image`: `rs353.bin`
5. `Are your entries correct`: `y`
6. Es muss `OK` und `Checking new image ... OK` erscheinen.
7. **`r` drücken** (`Write image to RAM and start it`), **nicht `u`**.

Nach etwa einer Minute erscheint `Please press Enter to activate this console`.
Enter drücken, dann steht dort `root@OpenWrt:~#`.

Hängt der Start: Text aufheben, Gerät aus- und einschalten. Am Flash hat sich
nichts geändert.

## 2. Originalfirmware sichern

Gerät eingeschaltet lassen. In Fenster 2 die Übertragung mit Strg+C beenden:

```bash
sudo ip addr add 192.168.1.2/24 dev enp3s0
```

```bash
ping -c 3 192.168.1.1
```

Den ganzen Block auf einmal einfügen. Er liest nur:

```bash
(
mkdir -p ~/rs353-sicherung && cd ~/rs353-sicherung || exit 1
S="ssh -n -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR root@192.168.1.1"
$S 'cat /proc/mtd' > mtd.txt
for n in $(sed -n 's/^mtd\([0-9]*\):.*/\1/p' mtd.txt); do
  $S "cat /dev/mtd$n" > "mtd$n.bin"
  a=$($S "sha256sum /dev/mtd$n" | cut -d' ' -f1)
  b=$(sha256sum "mtd$n.bin" | cut -d' ' -f1)
  [ -n "$a" ] && [ "$a" = "$b" ] && echo "mtd$n OK" || echo "mtd$n FEHLER"
done
)
```

`mtd0` bis `mtd4` müssen `OK` melden. Den Ordner auf einen zweiten Datenträger
kopieren und nicht weitergeben, er kann Zugangsdaten enthalten. 128 KB
(`0x60000` bis `0x80000`) gehören zu keinem Bereich und fehlen. Die Installation
beschreibt sie nicht. Das Zurückspielen ist nicht erprobt.

## 3. Dauerhaft installieren

Ab hier wird die Originalfirmware ersetzt. Datei kopieren (Fenster 2):

```bash
scp -O -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null z_BUILD/out/openwrt-lantiq-xrx200-bintec_rs353-squashfs-sysupgrade.bin root@192.168.1.1:/tmp/sysupgrade.bin
```

Prüfsumme am PC anzeigen (Fenster 2):

```bash
sha256sum z_BUILD/out/openwrt-lantiq-xrx200-bintec_rs353-squashfs-sysupgrade.bin
```

Am Gerät (Fenster 1) muss dieselbe Prüfsumme und danach `PROBE-OK` erscheinen:

```text
sha256sum /tmp/sysupgrade.bin
sysupgrade -T -n /tmp/sysupgrade.bin && echo PROBE-OK
```

Schreiben. **Strom nicht trennen:**

```text
sysupgrade -n /tmp/sysupgrade.bin
```

Das Gerät startet selbst neu. Beim Hinweis auf den Bootmonitor nichts drücken.

**Nach dem ersten Start mindestens 5 Minuten eingeschaltet lassen.** OpenWrt
richtet den Speicher für Einstellungen ein. Fertig ist es, wenn hier
`/dev/mtdblock7` und `jffs2` stehen:

```text
mount | grep overlay
```

Danach mit `passwd` ein Passwort setzen, `sync` eingeben, Gerät aus- und
einschalten und unter `http://192.168.1.1` als `root` anmelden.

## 4. PC zurückstellen

```bash
sudo ufw delete allow in on enp3s0 to any port 69 proto udp
```

```bash
sudo ip addr flush dev enp3s0
```

```bash
sudo nmcli device set enp3s0 managed yes
```

## Als Switch im Heimnetz betreiben

Der RS353 bekommt seine Adresse vom vorhandenen Router und verteilt selbst keine
mehr. **Erst nach dem Neustart** mit dem Heimnetz verbinden, und nur mit einem
Kabel. In Fenster 1:

```text
uci set network.lan.proto='dhcp'
uci -q delete network.lan.ipaddr
uci -q delete network.lan.netmask
uci -q delete network.lan.ip6assign
uci set network.wan.auto='0'
uci -q set network.wan6.auto='0'
uci commit
/etc/init.d/dnsmasq disable
/etc/init.d/odhcpd disable
/etc/init.d/dsl_control disable
reboot
```

Die neue Adresse zeigt `ip -4 addr show br-lan`.

## Tailscale (ab Version 0.2.0)

Am Gerät noch nicht erprobt. Voraussetzungen: Internetzugang und richtige
Uhrzeit (`date`).

1. LuCI, "System", "Software", "opkg konfigurieren": in `/etc/opkg.conf` die
   Zeile `option force_space` ergänzen. `opkg` rechnet mit der ungepackten Größe
   (26 MB) und lehnt sonst ab. Gepackt sind es rund 11 MB.
2. Listen aktualisieren, `tailscale` suchen und installieren. Danach die Zeile
   `option force_space` wieder entfernen.
3. Auf der Konsole den Zugang über Tailscale erlauben:

   ```text
   uci add_list firewall.@zone[0].device='tailscale0'
   uci commit firewall
   /etc/init.d/firewall restart
   ```

4. Schlüssel eingeben (bleibt unsichtbar) und verbinden. Das Netz an das eigene
   Heimnetz anpassen:

   ```text
   read -rs K
   ```

   ```text
   (umask 077; printf '%s' "$K" > /tmp/ts.key); unset K
   tailscale up --auth-key=file:/tmp/ts.key --accept-dns=false --advertise-routes=192.168.0.0/24
   rm /tmp/ts.key
   ```

5. In der Tailscale-Verwaltung die Route freigeben und "Disable key expiry"
   wählen.

## OpenWrt aktualisieren

Neues `...-squashfs-sysupgrade.bin` in LuCI unter "System",
"Backup / Firmware aktualisieren" hochladen. Einstellungen können erhalten
bleiben. Nachinstallierte Programme müssen danach neu installiert werden.

## Gebricktes Gerät

Meldet sich der Bootmonitor auf der Konsole, denselben Weg ab Schritt 1 gehen.
Er liegt in einem eigenen Flash-Bereich (`0x40000`), den die Images nicht
beschreiben. An einem gebrickten Gerät ist das noch nicht erprobt.

## Offen

- **DSL** ist ungetestet. Voreingestellt ist Annex A. Für ADSL in Deutschland
  `uci set network.dsl.annex='b'` oder `'j'`, danach `uci commit network`.
- **WLAN** ist ungetestet, der RS353jv hat keine WLAN-Karte. Bei Varianten mit
  "w" kann nach Benutzung des Bootmonitors ein weiterer Neustart nötig sein.
- **Netzwerkanschlüsse:** `lan3` ist mit Kabel geprüft, alle fünf werden erkannt.
- **Hersteller-Weboberfläche:** laut Vorlage lässt sich dort das
  Initramfs-Image als Software-Update hochladen. Nicht erprobt. Dort nie
  `factory.cev` hochladen.
