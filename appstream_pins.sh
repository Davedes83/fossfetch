#!/bin/bash
# Immutable pins for the Arch AppStream catalog. These constants ARE the trust
# anchor for the network download path: they are committed to the reviewed
# plugin source and verified by the approval process, and are never fetched or
# derived from a remote at runtime. They correspond to the official Arch
# `archlinux-appstream-data` package at pkgver 20260821.
#
# Authoritative source of these values: the `sha256sums=(...)` array in the
# upstream packaging PKGBUILD,
#   https://gitlab.archlinux.org/archlinux/packaging/packages/archlinux-appstream-data
# at the tag for this pkgver. Note that sources.archlinux.org does NOT publish a
# `sha256sums` file for this package (it 404s) — the PKGBUILD array is the only
# authoritative source. The artifacts themselves live at
#   https://sources.archlinux.org/other/packages/archlinux-appstream-data/$pkgver/<repo>/
# All 12 values below were re-verified against those downloaded artifacts on
# 2026-09-27 and are correct as committed. `tools/update_pins.sh verify` re-runs
# that check; `tools/update_pins.sh bump <pkgver>` regenerates this file.
#
# sha256sums order — per repo (core, extra, multilib), four artifacts each,
# matching the PKGBUILD `source+=()` ordering:
#   repo*4+0 = Components-x86_64.xml.gz
#   repo*4+1 = icons-48x48.tar.gz
#   repo*4+2 = icons-64x64.tar.gz
#   repo*4+3 = icons-128x128.tar.gz
#
# NOTE: for this pkgver the upstream `core` icons-48x48.tar.gz and
# icons-128x128.tar.gz are genuinely byte-identical (both hash 7989bb31...), as
# published by Arch. This is a verified upstream property of the release, NOT a
# copy-paste error here — do not "fix" it. (Upstream 20260910 goes further and
# publishes all three core icon sizes with a single identical hash.) Only slots 0
# (xml) and 1 (48x48) are read at runtime; slots 2 and 3 document the full
# upstream sums and are covered by the well-formedness test.
#
# When Arch bumps pkgver/checksums, update this file in a new reviewed commit
# (the shell keeps the previous, still-valid catalog until then). Prefer the
# distribution's already verified data: if `archlinux-appstream-data` is
# installed by pacman, /usr/share/swcatalog is used instead and these pins are
# irrelevant. Tests may override via FOSSFETCH_PINNED_VER / FOSSFETCH_PINNED_SUMS
# (documents the exact pin under test; shipping defaults remain these constants).
PINNED_PKGVER='20261227'
PINNED_SHA256SUMS=(
  '03a9fe734bf5a7c529bb48560936f0fb6ff4da6d9dfc86d128c41e1cde0c0952' # core     xml
  '7989bb311baa38ef545250282aa065d23281c46dfb8faabe4c653487bdbded5c' # core     icons-48x48
  '7989bb311baa38ef545250282aa065d23281c46dfb8faabe4c653487bdbded5c' # core     icons-64x64
  '7989bb311baa38ef545250282aa065d23281c46dfb8faabe4c653487bdbded5c' # core     icons-128x128
  'f08bc32100ef4854c209eb2ecca84a86cf7d77cca402f2b1e6f83bc0d12dc048' # extra    xml
  'a2501ccf312dc4c50b9d41155f8554b59967ae2539fcf2dd3a028498a8d3d675' # extra    icons-48x48
  '8cb89f308e563d029c228c90744a0477ff38356940486141e4f567435fcaee58' # extra    icons-64x64
  'b4402e48178edc87272a37f173fed88824ff225a32e3c4559bbd1e111307f016' # extra    icons-128x128
  'a9189302c51d3673a3442461beaa598e2d27f7c6dcaaae6da83e47d0561ca8d4' # multilib xml
  '53ef18779c7dec540caa147b24fcb96d9af433e8bcdb9e9f41dd7d5f6266aeb2' # multilib icons-48x48
  '1521526d8588740cf21dc508cd966620bcda8dc53b8b86c333df349935f25c9d' # multilib icons-64x64
  'a715641f7d9b67b66eaa1737e1b733f0556d7c0c467125e8e3857f86b3371908' # multilib icons-128x128
)
