"""Package a rendered episode and push it to a publish/<channel>/<slug> branch, which starts the upload.

    python3 publisher/stage.py channels/whatis/episodes/<slug> [--publish-at 2026-12-22T13:00:00Z] [--private]

The branch is main plus one commit that adds outbox/<channel>/<slug>/ (video, thumbnail, captions, meta).
GitHub Actions uploads it, records the result on main and deletes the branch, so the video never stays
in the repository's history on main.

Privacy: channel.json default_status, forced to private when episode.json qa.forced_private_reason is set
or --private is passed (the runbook's privacy rule: only the Kokoro fallback voice forces private;
a gate revision round or a fixed render no longer does).
"""
import argparse, json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REMOTE = "https://github.com/precisebusiness/youtube-automation"


def sh(*cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, check=True, text=True, capture_output=True).stdout.strip()


def srt_time(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def make_srt(timing_path, out):
    t = json.load(open(timing_path))
    n, lines = 0, []
    for sc in t["scenes"]:
        for c in sc["captions"]:          # caption times are relative to their scene
            n += 1
            lines += [str(n), f"{srt_time(sc['start'] + c['start'])} --> {srt_time(sc['start'] + c['end'])}",
                      c["text"].strip(), ""]
    open(out, "w").write("\n".join(lines))
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode_dir")
    ap.add_argument("--publish-at", help="RFC 3339 UTC time to go public (schedules the video)")
    ap.add_argument("--private", action="store_true")
    ap.add_argument("--override-forced-private", metavar="REASON",
                    help="publish per channel default even though qa forced private (Richard approved; say why)")
    ap.add_argument("--no-push", action="store_true", help="build the package only (for testing)")
    ap.add_argument("--target", choices=["mcp", "actions"], default="mcp",
                    help="mcp (default): push an orphan upload/<channel>/<slug> branch and print the public URLs "
                         "for the Precise MCP upload_video tool. actions: legacy GitHub Actions upload.")
    a = ap.parse_args()

    ep_dir = os.path.abspath(a.episode_dir)
    ch = ep_dir.split(os.sep + "channels" + os.sep)[1].split(os.sep)[0]
    ep = json.load(open(os.path.join(ep_dir, "episode.json")))
    chan = json.load(open(os.path.join(ROOT, "channels", ch, "channel.json")))
    slug, seo = ep["slug"], ep["seo"]
    build = os.path.join(ep_dir, "build")

    video = os.path.join(build, "video.mp4")
    if not os.path.exists(video):
        sys.exit("No build/video.mp4")
    if os.path.getsize(video) > 95 * 1024 * 1024:
        sys.exit("video.mp4 is over 95 MB; GitHub rejects files over 100 MB. Re-encode at a higher CRF.")
    chosen = (ep.get("thumbnail") or {}).get("chosen")
    thumb = os.path.join(build, chosen) if chosen else None
    if not thumb or not os.path.exists(thumb):
        thumb = next((os.path.join(build, n) for n in ("thumbnail.jpg", "thumbnail.png")
                      if os.path.exists(os.path.join(build, n))), None)

    forced = (ep.get("qa") or {}).get("forced_private_reason")
    if forced and a.override_forced_private:
        forced = None
    privacy = "private" if (forced or a.private) else chan.get("default_status", "private")
    meta = {"channel": ch, "slug": slug, "youtube_channel_id": chan["youtube_channel_id"],
            "title": seo["title"], "description": seo["description"], "tags": seo.get("tags", []),
            "category_id": seo.get("category_id") or chan.get("category_id") or (27 if ch == "whatis" else 26),
            "privacy": privacy, "publish_at": a.publish_at if privacy == "public" else None,
            "playlists": ep.get("playlists", []),
            "contains_synthetic_media": chan.get("contains_synthetic_media", True),
            "forced_private_reason": forced}

    pkg = tempfile.mkdtemp(prefix="pkg-")
    shutil.copy(video, os.path.join(pkg, "video.mp4"))
    if thumb:
        shutil.copy(thumb, os.path.join(pkg, "thumbnail" + os.path.splitext(thumb)[1].lower().replace(".jpeg", ".jpg")))
    caps = 0
    if os.path.exists(os.path.join(build, "timing.json")):
        caps = make_srt(os.path.join(build, "timing.json"), os.path.join(pkg, "captions.srt"))
    json.dump(meta, open(os.path.join(pkg, "meta.json"), "w"), indent=2)
    print(f"Package {pkg}: privacy={privacy} thumbnail={bool(thumb)} captions={caps} lines")
    subprocess.run([sys.executable, os.path.join(ROOT, "publisher", "upload.py"), "--pkg", pkg,
                    "--repo", ROOT, "--dry-run"], check=True)
    if a.no_push:
        return

    if a.target == "mcp":
        branch = f"upload/{ch}/{slug}"
        sh("git", "init", "-q", "-b", "media", cwd=pkg)
        sh("git", "add", "-f", ".", cwd=pkg)
        sh("git", "-c", "user.name=pipeline", "-c", "user.email=pipeline@users.noreply.github.com",
           "commit", "-qm", f"media {ch}/{slug}", cwd=pkg)
        sha = sh("git", "rev-parse", "HEAD", cwd=pkg)
        sh("git", "push", "-q", "-f", REMOTE, f"media:refs/heads/{branch}", cwd=pkg)
        base = f"https://raw.githubusercontent.com/precisebusiness/youtube-automation/{sha}"
        out = {"branch": branch, "commit": sha, "package_dir": pkg,
               "video_url": f"{base}/video.mp4",
               "thumbnail_url": f"{base}/{next((n for n in os.listdir(pkg) if n.startswith('thumbnail')), '')}" if thumb else None,
               "captions_url": f"{base}/captions.srt" if caps else None,
               "captions_srt_path": os.path.join(pkg, "captions.srt") if caps else None,
               "meta": meta}
        json.dump(out, open(os.path.join(ep_dir, "build", "upload_package.json"), "w"), indent=2)
        print(json.dumps(out, indent=2))
        return

    branch = f"publish/{ch}/{slug}"
    sh("git", "fetch", "-q", "origin", "main", cwd=ROOT)
    wt = tempfile.mkdtemp(prefix="wt-")
    shutil.rmtree(wt)
    sh("git", "worktree", "add", "-q", "-B", branch, wt, "origin/main", cwd=ROOT)
    try:
        dest = os.path.join(wt, "outbox", ch, slug)
        os.makedirs(dest)
        for n in os.listdir(pkg):
            shutil.copy(os.path.join(pkg, n), dest)
        sh("git", "add", "-f", "outbox", cwd=wt)
        sh("git", "commit", "-qm", f"publish {ch}/{slug}", cwd=wt)
        sh("git", "push", "-q", "-f", REMOTE, f"{branch}:{branch}", cwd=wt)
        print(f"Pushed {branch}: GitHub Actions will upload it. Watch: {REMOTE}/actions")
    finally:
        sh("git", "worktree", "remove", "--force", wt, cwd=ROOT)
        sh("git", "branch", "-D", branch, cwd=ROOT)


if __name__ == "__main__":
    main()
