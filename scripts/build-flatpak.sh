#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
output=${1:?Informe uma pasta nova para o build}
repo=${2:?Informe a pasta de repositório de saída}
app_id=io.github.ricardo_pompeu.ArtifactGovernancePlatform
flatpak build-init "$output" "$app_id" org.gnome.Sdk org.gnome.Platform 50
flatpak build --filesystem="$root":ro "$output" sh -ec '
 meson setup /tmp/agp-meson "$1" --prefix=/app
 meson test -C /tmp/agp-meson --print-errorlogs
 meson install -C /tmp/agp-meson
 appstreamcli validate --no-net /app/share/metainfo/io.github.ricardo_pompeu.ArtifactGovernancePlatform.metainfo.xml
 python3 "$1/scripts/compose-catalog.py" /app
 /app/bin/agp --check
' sh "$root"
flatpak build-finish --share=network --share=ipc --socket=wayland --socket=fallback-x11 --device=dri --command=agp "$output"
if [ -n "${AGP_SIGNING_KEY:-}" ]; then
 : "${AGP_SIGNING_HOME:?Informe a pasta privada da chave}"
 flatpak build-export --gpg-sign="$AGP_SIGNING_KEY" --gpg-homedir="$AGP_SIGNING_HOME" "$repo" "$output" stable
 mkdir -p "$root/dist"
 gpg --homedir "$AGP_SIGNING_HOME" --batch --export "$AGP_SIGNING_KEY" > "$root/dist/AGP-signing-key.gpg"
 flatpak build-bundle --repo-url=https://ricardo-pompeu.github.io/artifact-governance-platform/repo/ --gpg-keys="$root/dist/AGP-signing-key.gpg" --runtime-repo=https://dl.flathub.org/repo/flathub.flatpakrepo "$repo" "$root/dist/AGP.flatpak" "$app_id" stable
else
 flatpak build-export "$repo" "$output" stable
 mkdir -p "$root/dist"
 flatpak build-bundle "$repo" "$root/dist/AGP.flatpak" "$app_id" stable
fi
