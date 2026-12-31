#!/usr/bin/env bash
# Baut OpenWrt v24.10.8 (DSA) fuer den bintec elmeg RS353 im Docker-Container.
# Aufruf: ./003_build_rs353.sh [--ignore-load]     Ergebnis: z_BUILD/out/
set -euo pipefail

TAG=v24.10.8
COMMIT=0b795ce79e23b553aa184080c390f9ce92a2b6d4
IMG=rs353-buildhost:24.10
# PC2 (ExternalBuilds) ersetzt diese Zeile durch seine Kernzahl.
BUILD_CORES='1'
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK="$ROOT/z_BUILD"
SRC="$WORK/openwrt"
OUT="$WORK/out"
IGNORE_LOAD="${BUILD_IGNORE_LOAD:-0}"
[ "${1:-}" = "--ignore-load" ] && IGNORE_LOAD=1

cpu_pct() {
	local u1 t1 u2 t2
	read -r u1 t1 < <(awk '/^cpu /{print $2+$3+$4+$7+$8, $2+$3+$4+$5+$6+$7+$8}' /proc/stat)
	sleep 3
	read -r u2 t2 < <(awk '/^cpu /{print $2+$3+$4+$7+$8, $2+$3+$4+$5+$6+$7+$8}' /proc/stat)
	echo $(( 100 * (u2 - u1) / (t2 - t1) ))
}
ram_pct() { awk '/^MemTotal/{t=$2} /^MemAvailable/{a=$2} END{print int(100*(t-a)/t)}' /proc/meminfo; }

while [ "$IGNORE_LOAD" != 1 ]; do
	c=$(cpu_pct); r=$(ram_pct)
	echo "Systemlast: CPU $c %, RAM $r %"
	[ "$c" -le 60 ] && [ "$r" -le 75 ] && break
	echo "Zu hoch (Grenze CPU 60 %, RAM 75 %), neue Messung in 60 s"
	sleep 60
done

mkdir -p "$WORK" "$OUT"
docker build -t "$IMG" "$ROOT/docker"

[ -d "$SRC/.git" ] || git clone --depth 1 -b "$TAG" https://github.com/openwrt/openwrt.git "$SRC"
[ "$(git -C "$SRC" rev-parse HEAD)" = "$COMMIT" ] || { echo "Falscher Quellstand in $SRC" >&2; exit 1; }
for p in "$ROOT"/patches/*.patch; do
	if git -C "$SRC" apply --reverse --check "$p" 2>/dev/null; then
		echo "Bereits angewendet: ${p##*/}"
	else
		git -C "$SRC" apply "$p"
	fi
done
cp "$ROOT/config/rs353.config" "$SRC/rs353.config"

# Lokal gedrosselt: ein Kern, niedrige Prioritaet. Auf PC2 (BUILD_CORES > 1) ungedrosselt.
LIMIT=() NICE=()
if [ "$BUILD_CORES" = 1 ]; then
	LIMIT=(--cpus=1 --cpu-shares=128 --memory=6g)
	NICE=(nice -n 19)
fi
# Rest eines abgebrochenen Laufs beenden, sonst arbeiten zwei Container im selben Baum.
if [ -n "$(docker ps -q --filter name='^rs353-build$')" ]; then docker stop rs353-build; fi
docker run --rm --init --name rs353-build "${LIMIT[@]}" \
	-e JOBS="$BUILD_CORES" -u "$(id -u):$(id -g)" -v "$SRC:/build" "$IMG" "${NICE[@]}" bash -euc '
	./scripts/feeds update -a
	./scripts/feeds install -a
	# Erst nach den Feeds: "feeds install" streicht sonst noch unbekannte Pakete.
	cp rs353.config .config
	make defconfig
	while read -r opt; do
		grep -qxF "$opt" .config || { echo "Option fehlt nach defconfig: $opt" >&2; exit 1; }
	done < rs353.config
	make -j"$JOBS" download
	make -j"$JOBS" || make -j1 V=s'

BIN="$SRC/bin/targets/lantiq/xrx200"
python3 "$ROOT/tools/check_image.py" "$BIN"/*bintec_rs353-squashfs-factory.cev
python3 "$ROOT/tools/check_image.py" --initramfs "$BIN"/*bintec_rs353-initramfs-kernel.bin
cp "$BIN"/*bintec_rs353* "$OUT/"
( cd "$OUT" && sha256sum -- *bintec_rs353* > sha256sums )
echo "Fertig: $OUT"
