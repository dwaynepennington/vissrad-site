#!/usr/bin/env python3
"""
Project links on the website: vissrad.com/VRSmartPlan/<name>/ runs one chosen VRSmartPlan version,
while vissrad.com/VRSmartPlan moves on to each new release.

A project link is a copy of a built VRSmartPlan (tools/build_vrscheduler.py --brand VRSmartPlan) in
the site's VRSmartPlan/<name>/ folder, with:
  - its own app manifest, so installing it from the browser makes a separate app "VRSmartPlan - <Label>";
  - window.VR_CHANNEL = {name, label, version} at the top of shared/scope.js, which every page loads
    first: the link becomes its own workspace in the browser (its data kept apart from the other
    links'), and each tool's top bar shows the label and version;
  - optionally the Setup zip of the same version at VRSmartPlan/<name>/download/.
The links are listed in VRSmartPlan/channels.json, which --publish-main reads so that publishing a
new release to vissrad.com/VRSmartPlan never removes them.

  # create, or move to another version
  python3 tools/channel.py --site ../vissrad-site --name acme --label "Acme" \\
      --build /path/to/build/VRSmartPlan --version 2026.12.03-d04834d [--setup VRSmartPlan-Setup.zip]
  # the same, from the version vissrad.com/VRSmartPlan runs now (what the GitHub "Project link"
  # workflow on vissrad-site does: Actions > Project link > Run workflow)
  python3 tools/channel.py --site . --from-main --name acme --label "Acme" [--with-download]
  # list / remove
  python3 tools/channel.py --site ../vissrad-site --list
  python3 tools/channel.py --site ../vissrad-site --name acme --remove
  # replace vissrad.com/VRSmartPlan with a new build, keeping the project links
  python3 tools/channel.py --site ../vissrad-site --publish-main /path/to/build/VRSmartPlan

Project data never goes here: the site is public. Data reaches a team through Team updates
(shared/team.js) and the project's SharePoint folder.

A copy of this file lives in vissrad-site/tools/channel.py for that workflow; the release steps copy
it there whenever it changes.
"""
import argparse
import datetime
import hashlib
import html
import json
import os
import re
import shutil
import sys
import tempfile

NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,30}[a-z0-9]$|^[a-z0-9]$")
RESERVED = {"download", "downloads", "app", "assets", "shared", "vendor", "vr4d", "index", "manifest"}
KEEP_MAIN = {".nojekyll", "channels.json", "CNAME"}


def channels_path(site):
    return os.path.join(site, "VRSmartPlan", "channels.json")


def load_channels(site):
    p = channels_path(site)
    if not os.path.exists(p):
        return {"note": "Project links (tools/channel.py). Each is a folder here; --publish-main keeps them.", "channels": {}}
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def save_channels(site, data):
    with open(channels_path(site), "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, sort_keys=True)
        fh.write("\n")


def check_build(build):
    need = ["index.html", "manifest.webmanifest", "shared/standalone.js", "shared/scope.js", "team-signin.html"]
    miss = [n for n in need if not os.path.exists(os.path.join(build, n))]
    if miss:
        raise SystemExit(f"{build} is not a VRSmartPlan build (missing {', '.join(miss)}).")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def noindex(dest):
    """Keep a link's pages out of search engines (a demo build, or --noindex)."""
    tag = '<meta name="robots" content="noindex, nofollow">'
    for root, _, files in os.walk(dest):
        for n in files:
            if not n.endswith(".html"):
                continue
            p = os.path.join(root, n)
            with open(p, encoding="utf-8") as fh:
                h = fh.read()
            if 'name="robots"' in h:
                continue
            m = re.search(r"<head[^>]*>", h, re.I)
            if m:
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write(h[:m.end()] + tag + h[m.end():])


def make_channel(site, name, label, build, version, setup, hide=False):
    check_build(build)
    top = set(os.listdir(build))
    if name in RESERVED or name in top:
        raise SystemExit(f'"{name}" is used by VRSmartPlan itself; choose another name.')
    dest = os.path.join(site, "VRSmartPlan", name)
    if os.path.exists(dest):
        shutil.rmtree(dest)
    shutil.copytree(build, dest)
    # its own installed app
    mp = os.path.join(dest, "manifest.webmanifest")
    with open(mp, encoding="utf-8") as fh:
        man = json.load(fh)
    man["name"] = f"VRSmartPlan – {label}"
    man["short_name"] = label[:12] if len(label) <= 12 else "VRSmartPlan"
    man["description"] = f"VRSmartPlan for {label}, version {version}."
    with open(mp, "w", encoding="utf-8") as fh:
        json.dump(man, fh, indent=2)
    # its own workspace, and the label and version in every tool's top bar
    sp = os.path.join(dest, "shared", "scope.js")
    with open(sp, encoding="utf-8") as fh:
        js = fh.read()
    stamp = json.dumps({"name": name, "label": label, "version": version}, ensure_ascii=True)
    with open(sp, "w", encoding="utf-8") as fh:
        fh.write(f"window.VR_CHANNEL={stamp};\n" + js)
    demo = os.path.exists(os.path.join(dest, "shared", "demo.js"))   # a --demo-client build
    if hide or demo:
        noindex(dest)
    entry = {"label": label, "version": version, "updated": datetime.date.today().isoformat()}
    if hide or demo:
        entry["hidden"] = True
    if setup:
        dl = os.path.join(dest, "download")
        os.makedirs(dl, exist_ok=True)
        zp = os.path.join(dl, "VRSmartPlan-Setup.zip")
        shutil.copy2(setup, zp)
        digest, size = sha256(zp), os.path.getsize(zp)
        e = html.escape
        with open(os.path.join(dl, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>VRSmartPlan – {e(label)}: download</title></head>
<body style="font:15px Segoe UI,Helvetica,Arial,sans-serif;max-width:640px;margin:48px auto;padding:0 20px;color:#222;line-height:1.5">
<h1 style="font-size:22px">VRSmartPlan – {e(label)}</h1>
<p>The desktop version of the same VRSmartPlan the project link runs, version {e(version)}.</p>
<p><a href="VRSmartPlan-Setup.zip" download style="display:inline-block;padding:10px 18px;background:#2f6fd6;color:#fff;border-radius:6px;text-decoration:none">Download VRSmartPlan-Setup.zip</a></p>
<p>Extract the zip, then run <b>Install VRSmartPlan</b> (on a Mac, <b>Install VRSmartPlan (Mac)</b>). Your records are kept when you install over an earlier version.</p>
<p style="color:#666;font-size:13px">{size / 1048576:.1f} MB. SHA-256 {digest}</p>
<p><a href="../">Open VRSmartPlan – {e(label)} in the browser</a></p>
</body></html>
""")
        entry.update({"setup_sha256": digest, "setup_bytes": size})
    data = load_channels(site)
    data["channels"][name] = entry
    save_channels(site, data)
    print(f"Project link vissrad.com/VRSmartPlan/{name}/ -> {version} ({label})" + (" with download" if setup else ""))


def remove_channel(site, name):
    data = load_channels(site)
    dest = os.path.join(site, "VRSmartPlan", name)
    if name not in data["channels"]:
        raise SystemExit(f'There is no project link "{name}".')
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    del data["channels"][name]
    save_channels(site, data)
    print(f"Removed vissrad.com/VRSmartPlan/{name}/")


def publish_main(site, build):
    """Replace the files of vissrad.com/VRSmartPlan with a new build, keeping the project links."""
    check_build(build)
    root = os.path.join(site, "VRSmartPlan")
    keep = KEEP_MAIN | set(load_channels(site)["channels"])
    clash = (keep - KEEP_MAIN) & set(os.listdir(build))
    if clash:
        raise SystemExit(f"The new build has a folder named like a project link: {', '.join(sorted(clash))}. Rename the link first.")
    for n in os.listdir(root):
        if n in keep:
            continue
        p = os.path.join(root, n)
        shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
    for n in os.listdir(build):
        s, d = os.path.join(build, n), os.path.join(root, n)
        shutil.copytree(s, d) if os.path.isdir(s) else shutil.copy2(s, d)
    kept = sorted(keep - KEEP_MAIN)
    print(f"vissrad.com/VRSmartPlan replaced from {build}" + (f"; project links kept: {', '.join(kept)}" if kept else ""))


def from_main(site, name, label, with_download):
    """Pin a link to the version vissrad.com/VRSmartPlan runs now: its files, minus the other links."""
    root = os.path.join(site, "VRSmartPlan")
    if not os.path.exists(os.path.join(root, "team-signin.html")):
        raise SystemExit("vissrad.com/VRSmartPlan does not have Team updates yet: publish a release that includes them first.")
    meta = os.path.join(site, "downloads", "VRSmartPlan-desktop.json")
    version = "unknown"
    if os.path.exists(meta):
        with open(meta, encoding="utf-8") as fh:
            version = json.load(fh).get("version", "unknown")
    skip = KEEP_MAIN | set(load_channels(site)["channels"]) | {name}
    with tempfile.TemporaryDirectory() as tmp:
        build = os.path.join(tmp, "VRSmartPlan")
        os.makedirs(build)
        for n in os.listdir(root):
            if n in skip:
                continue
            s_, d_ = os.path.join(root, n), os.path.join(build, n)
            shutil.copytree(s_, d_) if os.path.isdir(s_) else shutil.copy2(s_, d_)
        setup = os.path.join(site, "downloads", "VRSmartPlan-Setup.zip") if with_download else None
        if setup and not os.path.isfile(setup):
            raise SystemExit("downloads/VRSmartPlan-Setup.zip not found.")
        make_channel(site, name, label, build, version, setup)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--site", required=True, help="the vissrad-site checkout")
    ap.add_argument("--name", help="link name: lower-case letters, digits and dashes")
    ap.add_argument("--label", help="name shown in the app (default: the link name)")
    ap.add_argument("--build", help="a built VRSmartPlan folder")
    ap.add_argument("--version", help="the build's version, e.g. 2026.12.03-d04834d")
    ap.add_argument("--setup", help="the Setup zip of the same version (optional)")
    ap.add_argument("--from-main", action="store_true", help="pin to the version vissrad.com/VRSmartPlan runs now")
    ap.add_argument("--with-download", action="store_true", help="with --from-main: add a download page with its Setup zip")
    ap.add_argument("--noindex", action="store_true", help="keep the link's pages out of search engines (always for a demo build)")
    ap.add_argument("--remove", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--publish-main", metavar="BUILD")
    a = ap.parse_args(argv)
    if not os.path.isdir(os.path.join(a.site, "VRSmartPlan")):
        raise SystemExit(f"{a.site} has no VRSmartPlan folder: is it the vissrad-site checkout?")
    if a.list:
        ch = load_channels(a.site)["channels"]
        for n, e in sorted(ch.items()):
            print(f"{n:20} {e['version']:24} {e['label']}  (updated {e['updated']})")
        if not ch:
            print("No project links.")
        return
    if a.publish_main:
        publish_main(a.site, a.publish_main)
        return
    if not a.name or not NAME.match(a.name):
        raise SystemExit("--name: 1 to 32 lower-case letters, digits and dashes, not starting or ending with a dash.")
    if a.remove:
        remove_channel(a.site, a.name)
        return
    if a.from_main:
        from_main(a.site, a.name, (a.label or a.name).strip(), a.with_download)
        return
    if not a.build or not a.version:
        raise SystemExit("--build and --version are needed to create or move a project link.")
    if a.setup and not os.path.isfile(a.setup):
        raise SystemExit(f"{a.setup} not found.")
    make_channel(a.site, a.name, (a.label or a.name).strip(), a.build, a.version.strip(), a.setup, a.noindex)


if __name__ == "__main__":
    sys.exit(main())
