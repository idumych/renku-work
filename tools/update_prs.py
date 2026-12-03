#!/usr/bin/env python3
# Copyright 2026, Ian Dumych, idumych@gmail.com.
# SPDX-License-Identifier: MIT
"""Writes the list of my RenkuOS/Source pull requests into index.html,
between the PRS:BEGIN and PRS:END markers, grouped by area.

Usage: tools/update_prs.py [prs.json]
Without an argument it asks the gh tool for the list.
"""

import html
import json
import subprocess
import sys
from collections import OrderedDict
from datetime import date

REPO = "RenkuOS/Source"
AUTHOR = "idumych"
PAGE = "index.html"

# Area of a PR from the prefix of its title ("app_server: ..."); first match.
GROUPS = OrderedDict([
	("Window server, compositor and desktop", [
		"app_server", "interface", "appearance", "deskbar", "tracker",
		"terminal", "btextview", "bwindowscreen", "flat", "decorator",
		"controllook", "launch_daemon", "input_server", "screen",
		"decorators", "headers", "notification_server", "bnotification"]),
	("Graphics drivers", ["radeon_hd", "intel_extreme", "virtio_gpu"]),
	("Kernel", ["kernel", "vm", "slab", "device_manager", "network/stack",
		"libroot", "runtime_loader", "system_sleep", "tests"]),
	("arm64 and PinePhone", ["efi/arm64", "arm64", "pinephone",
		"goodix_touch", "sunxi_mmc", "axp803"]),
	("Wireless and networking", ["atheros10kwifi", "realtekwifi", "wlan",
		"network", "net", "freebsd_wlan", "freebsd compat"]),
	("Input and other drivers", ["i2c_elan", "hid_shared", "usb", "xhci",
		"acpi", "power", "audio", "hda", "amd_acp", "pch_i2c"]),
	("Packages and build", ["pkgman", "package_daemon", "build", "jam",
		"packagefs", "ci", "package kit", "libpackage"]),
])
OTHER = "Other"

STATE_CHIP = {
	"MERGED": ("merged", "Merged"),
	"OPEN": ("pushed", "Open"),
	"DRAFT": ("local", "Draft"),
	"CLOSED": ("closed", "Closed"),
}


def area(title):
	# "Screen, screenmode: ..." and "libpackage, pkgman: ..." go by their
	# first part.
	prefix = title.split(":", 1)[0].split(",")[0].strip().lower()
	for group, prefixes in GROUPS.items():
		for p in prefixes:
			if prefix == p or prefix.startswith(p + "/") \
					or prefix.startswith(p + " "):
				return group
	return OTHER


def load(argv):
	if len(argv) > 1:
		with open(argv[1]) as f:
			return json.load(f)
	out = subprocess.run(["gh", "pr", "list", "--repo", REPO, "--author",
		AUTHOR, "--state", "all", "--limit", "1000", "--json",
		"number,title,state,isDraft,createdAt,mergedAt,url"],
		check=True, capture_output=True, text=True).stdout
	return json.loads(out)


def render(prs):
	groups = OrderedDict((g, []) for g in list(GROUPS) + [OTHER])
	for pr in prs:
		groups[area(pr["title"])].append(pr)

	merged = sum(1 for p in prs if p["state"] == "MERGED")
	opened = sum(1 for p in prs if p["state"] == "OPEN")
	lines = [
		'<p>All %d of my pull requests to <a href="https://github.com/%s">'
		'%s</a>: %d merged, %d open. Updated %s.</p>' % (len(prs), REPO,
			REPO, merged, opened, date.today().strftime("%-d %B %Y")),
	]
	for group, items in groups.items():
		if not items:
			continue
		items.sort(key=lambda p: p["number"], reverse=True)
		m = sum(1 for p in items if p["state"] == "MERGED")
		lines.append('<details><summary><strong>%s</strong> '
			'<span class="meta">%d PRs, %d merged</span></summary><ul class="prlist">'
			% (html.escape(group), len(items), m))
		for p in items:
			state = "DRAFT" if p["state"] == "OPEN" and p.get("isDraft") \
				else p["state"]
			cls, label = STATE_CHIP[state]
			when = (p.get("mergedAt") or p["createdAt"])[:10]
			lines.append('<li><a href="%s">#%d %s</a> <span class="chip %s">%s</span>'
				' <span class="meta">%s</span></li>' % (p["url"], p["number"],
					html.escape(p["title"]), cls, label, when))
		lines.append("</ul></details>")
	return "\n".join(lines)


def main():
	prs = load(sys.argv)
	with open(PAGE) as f:
		page = f.read()
	begin = page.index("<!-- PRS:BEGIN -->") + len("<!-- PRS:BEGIN -->")
	end = page.index("<!-- PRS:END -->")
	page = page[:begin] + "\n" + render(prs) + "\n" + page[end:]
	with open(PAGE, "w") as f:
		f.write(page)


if __name__ == "__main__":
	main()
