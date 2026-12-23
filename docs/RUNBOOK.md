# Episode runbook (what each scheduled run does)

One run = one episode for one channel. The scheduled task names the channel (`whatis`, `precise-roofing`, `pbs`).
Every step either passes or stops the run. **When in doubt, upload PRIVATE and notify — never publish a doubt.**

**Privacy rule (changed 2026-12-22 by Richard): episodes go PUBLIC the same day once every check passes.**
A gate that passes after its one allowed revision round, or a render problem that was fixed and re-checked,
does NOT force private: the final versions passed, so publish. Only these keep a video private:
- narration fell back to the Kokoro voice (never publish the fallback voice),
- uploaded captions are still missing after the one retry,
- processing failed, wrong channel, or the custom thumbnail could not be set,
- a gate failed twice (the episode is rejected and not uploaded at all).
Record any revision round or render fix in episode.json `qa` (as a note, not `forced_private_reason`) and
mention it in the notification.

## 0. Setup (≈2 min)
```
git clone https://github.com/precisebusiness/youtube-automation && cd youtube-automation
pip install --break-system-packages -q -r requirements.txt -r publisher/requirements.txt
```
Credit watchdog: check Higgsfield `balance`. Under 60 credits → stop and notify Richard (never publish in the
fallback voice silently). Under 200 → continue, and include a top-up warning in the run's notification.
Read `channels/<id>/channel.json` (audience, pillars, guardrails, voice, cadence) and `ledger/topics.json`.

## 1. Topic (≈3 min)
- Search for what people are asking now in this channel's pillars ("what is ___" spikes, People Also Ask,
  YouTube autocomplete via web search, news in the niche). For `whatis`, alternate evergreen and trending.
- Reject anything already in `published`, `rejected`, or within 90 days of a near-duplicate.
- Prefer topics where the top-ranking videos are old (>2 yrs), long (>10 min) or weak: that's the opening.
- Write the pick + 2 runners-up into `backlog`.

## 2. Format
`python engine/variation.py channels/<id> <slug>` → copy `structure` and `style` into `episode.json`.

## 3. Script + SEO (≈5 min)
Write `channels/<id>/episodes/<slug>/episode.json` following `docs/FORMATS.md` for the chosen structure:
- 420–600 spoken words (≈3–4 min), 7–12 scenes, using at least 4 different scene types.
- **Original angle required**: one analogy, misconception or "what this means for you" that the top 5 ranking
  videos don't have. State it in `"original_angle"`.
- If `channel.json` has `"host_takes"`, use the next unused one as a 10–20 s first-person aside.
- SEO block: `seo.title` (≤60 chars, keyword first) plus `seo.title_variants` (3 titles, different angles:
  plain answer / curiosity / contrast; all keyword-first, all true to the video), and `seo.description`
  built from the template below, `seo.tags` (8–15, see docs/SEO.md),
  `thumb_text` (2–4 words, not the title), `thumb_mark`.
- Every number/claim goes in `"claims": [{"text":..., "source_url":...}]`.

### Description template (every video)
1. Lines 1–2: the direct answer in plain words with the primary keyword (this is what search shows).
2. Line 3: why it matters to the viewer / the video's original angle.
3. `Chapters` from build/timing.json (0:00 first, each ≥10 s).
4. `Sources` — every claim's source URL.
5. Disclosure: "Narrated with an AI voice clone of the channel owner."
6. CTA — whatis: subscribe line; then, only when the topic's ledger `cluster` is listed in channel.json
   `partner_cta.applies_to_clusters` (AI and tech topics), add the `partner_cta.line` on its own line with
   `{url}` filled from `partner_cta.url` (`{slug}` = the episode slug). Brand channels: one offer line + website + business phone from
   channel.json `cta` (never a personal number).
7. Max 3 hashtags.

## 4. Gates — each run by a SEPARATE subagent that has not seen the drafting (≈5 min)
| Gate | Prompt | Fails when |
|---|---|---|
| Fact check | `qa/fact_check.md` | any claim unverified or contradicted |
| Policy & originality | `qa/policy_originality.md` | score < 8/10, or any channel guardrail tripped |
| SEO | `qa/seo.md` | title/description/tags don't meet the checklist |
One revision round is allowed per failed gate; re-run the gate on the revised script. If it then passes, carry on
(this does not force private). A second failure → stop, write `rejected` with the reason, notify.

## 5. Produce (≈10 min)
Narration in Richard's cloned voice (channel.json `voice.provider = "higgsfield"`):
- For each scene i, call Higgsfield `generate_audio` with model `text2speech_v2`, `variant: "elevenlabs"`,
  `voice_id` / `voice_type` from channel.json, prompt = that scene's narration. Use `generate_audio_batch`
  in groups of at most 6 (Higgsfield caps concurrent jobs at 6), `jobs_wait` each group.
  Record every result URL in episode.json `narration_clips` so a failed run never pays twice.
- Download each result (host d8j0ntlcm91z4.cloudfront.net must be allowed in Claude's network settings) into `build/audio/raw/NN.<ext>` (NN = scene index, 2 digits).
- `python engine/tts.py channels/<id>/episodes/<slug> --external`
- If credits are short, the model is refused, or a download is blocked: run `python engine/tts.py <dir>` (Kokoro)
  instead, and force PRIVATE in step 6.
```
python engine/render.py    channels/<id>/episodes/<slug>
python engine/thumbnail.py channels/<id>/episodes/<slug>   # fallback only
```
**AI thumbnails (default):** with Higgsfield `generate_image_batch` (model `auto`, `use_case: "ads_social"`,
`aspect_ratio: "16:9"`, ≈0.75 credits each) make 3 concepts that differ in idea, not just color:
  1. split/contrast scene + 2–4 word headline drawn in by the model,
  2. cinematic text-free image with one empty third → `python engine/ai_thumbnail.py in.png out.jpg --text "..." --side left|right`,
  3. expressive cartoon character (never a real person) reacting + bold headline.
Headline: 2–4 words, complements the title (never repeats it), creates a question or tension.
Download → `python engine/ai_thumbnail.py <png> build/thumbs/thumb_<x>.jpg` (1280x720, <2 MB).
**Look at every candidate** and reject any with misspelled/garbled text, extra stray text, logos or brand
marks, a real or look-alike person, or a claim the video doesn't support. Score the rest on: readable at
168 px wide, one focal subject, contrast, curiosity. Upload the best as the thumbnail; list the others in
episode.json `thumb_alternates` (for YouTube Studio's Test & Compare, which the API can't start).
Render check: extract 8 stills spread across the video and LOOK at them (text overflow, overlaps, empty
scenes, caption collisions). Check duration is within `length_seconds`. Fix and re-render once if needed.

## 6. Publish — Precise MCP connector (≈3 min)
All uploads go through the **Precise MCP** connector (Richard's own YouTube API server, audited, all 3 channels
linked). Load its tools with ToolSearch ("select:mcp__Precise_MCP__server_status,mcp__Precise_MCP__list_videos,
mcp__Precise_MCP__upload_video,mcp__Precise_MCP__list_captions,mcp__Precise_MCP__upload_captions,
mcp__Precise_MCP__update_video,mcp__Precise_MCP__list_playlists,mcp__Precise_MCP__add_to_playlist,
mcp__Precise_MCP__set_thumbnail,mcp__Precise_MCP__get_video"). Zapier upload and the GitHub Actions uploader are
retired (kept only as a fallback if Precise MCP is down — then upload nothing, notify Richard, stop).

1. `server_status` → uploads enabled and the channel is linked. If not, status `rendered_upload_pending`, notify, stop.
2. Duplicate guard: `list_videos` (max 20) for the channel. Same title, or the slug already in the ledger's
   `published` → do NOT upload; record the existing id and continue at step 6.
3. Stage the files: `python3 publisher/stage.py channels/<channel>/episodes/<slug>` (default target mcp).
   It builds captions.srt from timing.json, dry-run validates every YouTube limit, pushes an orphan
   `upload/<channel>/<slug>` branch and writes build/upload_package.json with pinned raw.githubusercontent URLs.
   Commit the SRT to the episode folder as `captions.srt` (it is the permanent caption record).
4. `upload_video` with: channel = channel.json youtube_handle; video_url and thumbnail_url from
   upload_package.json; title/description/tags/category_id from meta; contains_synthetic_media = true;
   made_for_kids = false; default_language "en"; **captions_text = the full SRT text (never captions_url:
   raw GitHub text files have no Content-Length and the connector rejects them)**; playlist_id = the first
   playlist (ids via `list_playlists`). Privacy: always upload privacy_status "private" with no publish_at; step 6b makes it public after the
   checks pass (What Is? publishes same day; brand channels follow their channel.json default_status). Set
   qa.forced_private_reason ONLY for the reasons in the privacy rule at the top (Kokoro voice); if set →
   stay private, no publish_at, and tell Richard why.
5. Any further playlists → `add_to_playlist`. If the upload response shows no thumbnail → `set_thumbnail`.
6. **Captions are mandatory.** `list_captions` must show a track with kind "uploaded", language en. If missing,
   `upload_captions` (captions_text, name "English", replace_existing true) once more. Still missing → 
   `update_video` privacy_status "private" with NO publish_at (unschedules it), status `captions_failed`,
   notify Richard, stop. A video never goes public without uploaded captions.
7. `get_video` → confirm channel id, processing succeeded, hasCustomThumbnail true.
6b/7b. If meta.privacy is public and nothing forced private: `update_video` privacy_status "public". 
8. Delete the hand-off branch: `git push origin --delete upload/<channel>/<slug>`.

## 6b. A/B test
Follow docs/ABTEST.md: try Track 1 (native, via Chrome or Richard), else schedule Track 2 rotation.

## 7. Close out
- Append to `published`: slug, title, youtube id, date, `format` {structure, style}, original_angle.
- Commit `episode.json` + ledger (never `build/`). Push.
- Notify Richard: title, link, privacy status, and anything that forced PRIVATE.
