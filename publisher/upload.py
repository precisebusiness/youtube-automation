"""Upload one packaged episode to YouTube with the channel owner's own Google Cloud project.

Runs inside GitHub Actions (see .github/workflows/youtube-upload.yml). A package is a folder:
    outbox/<channel>/<slug>/
        video.mp4        required
        thumbnail.jpg    optional (.png also accepted)
        captions.srt     optional
        meta.json        required (written by publisher/stage.py)

Secrets come from environment variables only (never from files in the repo):
    GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, YT_REFRESH_TOKEN_<CHANNEL>   e.g. YT_REFRESH_TOKEN_WHATIS

Safety checks, in order — any failure stops before anything is uploaded:
  1. the token's channel id must equal meta.youtube_channel_id (stops a wrong-brand-account upload)
  2. the slug must not already be in channels/<channel>/ledger/uploads.json
  3. no video with the same title in the channel's last 50 uploads
Writes the result to the ledger and, if present, the episode's episode.json.
"""
import argparse, datetime as dt, json, os, sys, time

SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube.force-ssl"]


def die(msg):
    print(f"::error::{msg}")
    sys.exit(1)


def load_json(path, default=None):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return default


def youtube_client(channel):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    var = "YT_REFRESH_TOKEN_" + channel.upper().replace("-", "_")
    need = {"GOOGLE_CLIENT_ID": os.environ.get("GOOGLE_CLIENT_ID"),
            "GOOGLE_CLIENT_SECRET": os.environ.get("GOOGLE_CLIENT_SECRET"),
            var: os.environ.get(var)}
    missing = [k for k, v in need.items() if not v]
    if missing:
        die("Missing GitHub secrets: " + ", ".join(missing) + " (see docs/SETUP_YOUTUBE_API.md)")
    creds = Credentials(None, refresh_token=need[var], token_uri="https://oauth2.googleapis.com/token",
                        client_id=need["GOOGLE_CLIENT_ID"], client_secret=need["GOOGLE_CLIENT_SECRET"],
                        scopes=SCOPES)
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def with_retry(fn, what, tries=5):
    from googleapiclient.errors import HttpError
    for i in range(tries):
        try:
            return fn()
        except HttpError as e:
            code = e.resp.status
            if code in (500, 502, 503, 504) and i < tries - 1:
                wait = 2 ** i * 5
                print(f"{what}: HTTP {code}, retrying in {wait}s")
                time.sleep(wait)
                continue
            raise


def recent_titles(yt, channel_id):
    uploads = "UU" + channel_id[2:]
    r = with_retry(lambda: yt.playlistItems().list(part="snippet", playlistId=uploads, maxResults=50).execute(),
                   "list uploads")
    return {it["snippet"]["title"].strip().lower(): it["snippet"]["resourceId"]["videoId"] for it in r.get("items", [])}


def resolve_playlists(yt, wanted):
    if not wanted:
        return []
    found, token = {}, None
    while True:
        r = yt.playlists().list(part="snippet", mine=True, maxResults=50, pageToken=token).execute()
        for p in r.get("items", []):
            found[p["snippet"]["title"].strip().lower()] = p["id"]
        token = r.get("nextPageToken")
        if not token:
            break
    out = []
    for w in wanted:
        pid = w if w.startswith("PL") else found.get(w.strip().lower())
        if pid:
            out.append(pid)
        else:
            print(f"::warning::Playlist not found, skipped: {w}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg", required=True, help="package folder")
    ap.add_argument("--repo", required=True, help="checkout of main (for the ledger)")
    ap.add_argument("--dry-run", action="store_true", help="validate the package only; no network")
    a = ap.parse_args()

    meta = load_json(os.path.join(a.pkg, "meta.json"))
    if not meta:
        die("meta.json missing")
    for k in ("channel", "slug", "youtube_channel_id", "title", "description", "privacy"):
        if not meta.get(k):
            die(f"meta.json is missing '{k}'")
    if meta["privacy"] not in ("public", "private", "unlisted"):
        die("privacy must be public, private or unlisted")
    if len(meta["title"]) > 100:
        die("title is over YouTube's 100-character limit")
    if len(meta["description"].encode()) > 5000:
        die("description is over YouTube's 5,000-byte limit")
    if "<" in meta["description"] or ">" in meta["description"]:
        die("description contains < or >, which YouTube rejects")
    tags = meta.get("tags", [])
    if sum(len(t) + (2 if " " in t else 0) for t in tags) + max(len(tags) - 1, 0) > 500:
        die("tags exceed YouTube's 500-character total")
    video = os.path.join(a.pkg, "video.mp4")
    if not os.path.exists(video):
        die("video.mp4 missing")
    thumb = next((os.path.join(a.pkg, n) for n in ("thumbnail.jpg", "thumbnail.png")
                  if os.path.exists(os.path.join(a.pkg, n))), None)
    if thumb and os.path.getsize(thumb) > 2 * 1024 * 1024:
        die("thumbnail is over YouTube's 2 MB limit")
    srt = os.path.join(a.pkg, "captions.srt")
    srt = srt if os.path.exists(srt) else None

    ch, slug = meta["channel"], meta["slug"]
    ledger_path = os.path.join(a.repo, "channels", ch, "ledger", "uploads.json")
    ledger = load_json(ledger_path, {})
    if slug in ledger:
        print(f"Already uploaded: {slug} -> {ledger[slug].get('url')}. Nothing to do.")
        return

    status = {"privacyStatus": meta["privacy"], "selfDeclaredMadeForKids": False,
              "containsSyntheticMedia": bool(meta.get("contains_synthetic_media", True)),
              "embeddable": True, "license": "youtube"}
    if meta.get("publish_at") and meta["privacy"] == "public":
        status["privacyStatus"] = "private"          # YouTube schedules from private
        status["publishAt"] = meta["publish_at"]
    body = {"snippet": {"title": meta["title"], "description": meta["description"], "tags": tags,
                        "categoryId": str(meta.get("category_id", 27)),
                        "defaultLanguage": "en", "defaultAudioLanguage": "en"},
            "status": status}

    print(json.dumps({"channel": ch, "slug": slug, "status": status, "thumbnail": bool(thumb),
                      "captions": bool(srt), "playlists": meta.get("playlists", [])}, indent=1))
    if a.dry_run:
        print("Dry run: package is valid.")
        return

    from googleapiclient.http import MediaFileUpload
    yt = youtube_client(ch)

    me = with_retry(lambda: yt.channels().list(part="id,snippet", mine=True).execute(), "whoami")
    ids = [c["id"] for c in me.get("items", [])]
    if meta["youtube_channel_id"] not in ids:
        die(f"Token belongs to channel {ids}, not {meta['youtube_channel_id']}. Re-create "
            f"YT_REFRESH_TOKEN_{ch.upper().replace('-', '_')} choosing the right channel.")

    dup = recent_titles(yt, meta["youtube_channel_id"]).get(meta["title"].strip().lower())
    if dup:
        print(f"::warning::A video titled '{meta['title']}' is already on the channel ({dup}). Recording it, not uploading.")
        vid = dup
    else:
        media = MediaFileUpload(video, mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
        req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
        resp = None
        while resp is None:
            st, resp = with_retry(req.next_chunk, "upload chunk")
            if st:
                print(f"uploaded {int(st.progress() * 100)}%")
        vid = resp["id"]
        print(f"Video id: {vid}  final status: {resp.get('status', {}).get('privacyStatus')}"
              f"  uploadStatus: {resp.get('status', {}).get('uploadStatus')}")

    warnings = []
    if thumb:
        try:
            with_retry(lambda: yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(thumb)).execute(), "thumbnail")
        except Exception as e:
            warnings.append(f"thumbnail: {e}")
    if srt:
        try:
            with_retry(lambda: yt.captions().insert(
                part="snippet", body={"snippet": {"videoId": vid, "language": "en", "name": "English",
                                                  "isDraft": False}},
                media_body=MediaFileUpload(srt, mimetype="application/octet-stream")).execute(), "captions")
        except Exception as e:
            warnings.append(f"captions: {e}")
    for pid in resolve_playlists(yt, meta.get("playlists", [])):
        try:
            with_retry(lambda: yt.playlistItems().insert(part="snippet", body={"snippet": {
                "playlistId": pid, "resourceId": {"kind": "youtube#video", "videoId": vid}}}).execute(), "playlist")
        except Exception as e:
            warnings.append(f"playlist {pid}: {e}")

    # Read back what YouTube actually set (catches a forced-private lock)
    v = with_retry(lambda: yt.videos().list(part="status", id=vid).execute(), "readback")["items"][0]["status"]
    rec = {"video_id": vid, "url": f"https://youtu.be/{vid}", "title": meta["title"],
           "uploaded_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "requested_privacy": meta["privacy"], "privacy": v.get("privacyStatus"),
           "publish_at": v.get("publishAt"), "duplicate_of_existing": bool(dup), "warnings": warnings}
    if meta["privacy"] == "public" and not meta.get("publish_at") and v.get("privacyStatus") != "public":
        rec["warnings"].append("Requested public but YouTube kept it " + str(v.get("privacyStatus")) +
                               " — the API project may need Google's compliance audit.")
    ledger[slug] = rec
    os.makedirs(os.path.dirname(ledger_path), exist_ok=True)
    with open(ledger_path, "w") as f:
        json.dump(ledger, f, indent=2)
    ep_path = os.path.join(a.repo, "channels", ch, "episodes", slug, "episode.json")
    ep = load_json(ep_path)
    if ep is not None:
        ep["status"] = {"state": "uploaded", "youtube_id": vid, "privacy": v.get("privacyStatus"),
                        "publish_at": v.get("publishAt"), "at": rec["uploaded_at"]}
        with open(ep_path, "w") as f:
            json.dump(ep, f, indent=2)
    print(json.dumps(rec, indent=1))
    with open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a") as f:
        f.write(f"### Uploaded {meta['title']}\n{rec['url']} — {rec['privacy']}"
                + (f", publishes {rec['publish_at']}" if rec["publish_at"] else "") + "\n")
        for w in rec["warnings"]:
            f.write(f"- ⚠️ {w}\n")
    for w in rec["warnings"]:
        print(f"::warning::{w}")


if __name__ == "__main__":
    main()
