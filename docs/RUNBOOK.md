# Episode runbook (what each scheduled run does)

One run = one episode for one channel. The scheduled task names the channel (`whatis`, `precise-roofing`, `pbs`).
Every step either passes or stops the run. **When in doubt, upload PRIVATE and notify — never publish a doubt.**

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
6. CTA — whatis: subscribe line. Brand channels: one offer line + website + business phone from
   channel.json `cta` (never a personal number).
7. Max 3 hashtags.

## 4. Gates — each run by a SEPARATE subagent that has not seen the drafting (≈5 min)
| Gate | Prompt | Fails when |
|---|---|---|
| Fact check | `qa/fact_check.md` | any claim unverified or contradicted |
| Policy & originality | `qa/policy_originality.md` | score < 8/10, or any channel guardrail tripped |
| SEO | `qa/seo.md` | title/description/tags don't meet the checklist |
One revision round is allowed per failed gate. A second failure → stop, write `rejected` with the reason, notify.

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

## 6. Publish (≈2 min)
Uploads run in GitHub Actions with Richard's own Google Cloud project (docs/SETUP_YOUTUBE_API.md).
Zapier upload is retired (shared quota → 429s); Zapier stays for reads.
1. Add `playlists` (titles) to episode.json if the topic belongs in one. Commit episode.json to main first.
2. `python3 publisher/stage.py channels/<channel>/episodes/<slug> --publish-at <next cadence slot, UTC RFC 3339>`
   It builds captions.srt from timing.json, dry-run validates every YouTube limit, then pushes
   `publish/<channel>/<slug>`. Privacy = channel default, forced PRIVATE when qa.forced_private_reason is set
   (Kokoro fallback, a gate revision round, a render fix). Never pass `--override-forced-private` unless
   Richard approved that specific episode.
3. GitHub Actions uploads (token's channel id must match, ledger + last-50-titles duplicate check), sets
   thumbnail, captions, playlists, AI-content disclosure, then writes `channels/<c>/ledger/uploads.json` and
   episode.json status on main and deletes the branch.
4. `git pull` and read uploads.json for the slug (allow ~3 min). Missing after 10 min, or a GitHub issue
   "Upload failed" exists → set status `rendered_upload_pending`, notify Richard with the run link, stop.
   Never stage the same slug twice while its branch exists.
5. If the record's `privacy` differs from what was requested, notify Richard (likely the API audit rule).

## 6b. A/B test
Follow docs/ABTEST.md: try Track 1 (native, via Chrome or Richard), else schedule Track 2 rotation.

## 7. Close out
- Append to `published`: slug, title, youtube id, date, `format` {structure, style}, original_angle.
- Commit `episode.json` + ledger (never `build/`). Push.
- Notify Richard: title, link, privacy status, and anything that forced PRIVATE.
