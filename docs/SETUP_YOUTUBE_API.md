# One-time setup: uploads through your own Google Cloud project (about 15 minutes)

Why: Zapier's YouTube upload shares one quota across every Zapier customer and kept returning 429.
Your own project gets its own allowance (100 uploads a day). You do this once; after that GitHub
uploads every video by itself.

Nothing here is ever pasted into chat or committed to the repo. The keys go only into GitHub's
encrypted secrets, which stay hidden even though the repo is public.

## 1. Create the Google Cloud project
1. Go to https://console.cloud.google.com and sign in with the Google account that owns the channels.
2. Top bar → project picker → **New project** → name it `youtube-automation` → Create → select it.
3. Search bar → **YouTube Data API v3** → **Enable**.

## 2. Consent screen (the "app" you'll sign in to)
1. Search bar → **Google Auth Platform** (older name: OAuth consent screen) → **Get started**.
2. App name `YouTube Automation`, support email = yours → User type **External** → contact email → Create.
3. **Data access** → Add or remove scopes → paste both, then Update → Save:
   - `https://www.googleapis.com/auth/youtube.upload`
   - `https://www.googleapis.com/auth/youtube.force-ssl`
4. **Audience** → **Publish app** → confirm, so it says *In production*.
   **Important:** left in *Testing*, Google expires the sign-in after 7 days and uploads stop.
   You don't need Google's app verification — you're the only user. You'll just see a warning screen.

## 3. Create the client keys
1. **Clients** → **Create client** → Application type **Web application** → name `playground`.
2. Under **Authorized redirect URIs** add exactly: `https://developers.google.com/oauthplayground`
3. Create → copy the **Client ID** and **Client secret** somewhere temporary.

## 4. Get one sign-in token per channel
1. Open https://developers.google.com/oauthplayground
2. Gear icon (top right) → tick **Use your own OAuth credentials** → paste Client ID and secret → Close.
3. Left side, box "Input your own scopes": paste
   `https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.force-ssl`
   → **Authorize APIs**.
4. Choose your Google account → **choose the channel** (What Is?) → "Google hasn't verified this app"
   → Advanced → Go to YouTube Automation → Continue/Allow.
5. Back in the Playground → **Exchange authorization code for tokens** → copy the **Refresh token**.
6. Repeat 3–5 for **Precise Roofing Systems**, then **Precise Business Solutions**, picking that channel
   at step 4 each time. (If it doesn't ask which channel, click the gear → reset, or use a private window.)

The uploader checks every token's channel before uploading, so a mix-up stops the run instead of posting
to the wrong channel.

## 5. Put the keys into GitHub
github.com/precisebusiness/youtube-automation → **Settings** → **Secrets and variables** → **Actions** →
**New repository secret**, five times:

| Name | Value |
|---|---|
| `GOOGLE_CLIENT_ID` | Client ID from step 3 |
| `GOOGLE_CLIENT_SECRET` | Client secret from step 3 |
| `YT_REFRESH_TOKEN_WHATIS` | What Is? refresh token |
| `YT_REFRESH_TOKEN_PRECISE_ROOFING` | Precise Roofing refresh token |
| `YT_REFRESH_TOKEN_PBS` | Precise Business Solutions refresh token |

Then delete the temporary copy of the keys. Tell Claude "done" and it runs the first test upload.

## If something breaks later
- **Upload failed** → GitHub opens an issue in the repo (and emails you). The video stays queued; fix and
  click *Re-run jobs* on the failed run.
- **"invalid_grant"** → the app is still in Testing, or you changed your Google password / removed access.
  Set the app to In production and redo step 4 for that channel.
- **Video stays private when it should be public** → Google is applying its old rule for unaudited apps.
  Fill in the YouTube API Services audit form (Google's "Audit and Quota Extension Form").
- To cut access at any time: https://myaccount.google.com/permissions → remove YouTube Automation.
