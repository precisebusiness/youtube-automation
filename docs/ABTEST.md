# A/B testing (titles + thumbnails)

Every episode ships with **3 titles and 3 thumbnails** (seo.title_variants, thumbnail.alternates).
Never run both tracks on the same video: changing a title or thumbnail stops a native test.

## Track 1 — Native YouTube A/B test (preferred: concurrent, judged on watch time)
- Lives only in desktop YouTube Studio (no API). Up to 3 titles, 3 thumbnails, or 3 pairs. Needs the
  channel's Advanced Features (identity verification); not for private or made-for-kids videos.
- How it gets started, in order of preference:
  1. Claude in Chrome on Richard's PC: open Studio → video → A/B testing → upload the 3 pairs → Done.
     Only when Chrome + the extension are running; otherwise fall back to 2.
  2. Richard does it by hand (≈2 min): the run's notification lists the 3 titles and links the 3 thumbnails.
- Results land in Studio within days, up to 2 weeks. Record the winner in the ledger by hand or via Chrome.

## Track 2 — Automated rotation (fallback, fully unattended via Zapier)
Used when Track 1 isn't started within 48 h of publishing.
- Day 0–3: variant A (title A + thumb A). Day 3–6: variant B. Day 6–9: variant C (optional).
  Swap with Zapier: `youtube_update_video_thumbnail` + `youtube_make_api_mutating_request`
  PUT videos?part=snippet (title; resend categoryId and the full snippet).
- Measure per window with YouTube Analytics (`youtube_get_report` / Analytics API): impressions and
  `videoThumbnailImpressionsClickRate`, plus averageViewPercentage.
- Decide only with ≥1,000 impressions per window; otherwise keep A and mark "inconclusive".
  Winner = higher CTR with no drop in average view percentage. Set it permanently.
- Caveat: windows see different traffic (time, traffic source). Treat single-video results as weak;
  the useful signal is aggregated across videos (see below).

## Learning loop (both tracks)
Ledger records, per variant: model, concept type (split / cinematic / character), headline style
(question / claim / vs), title pattern. After every 10 episodes per channel, aggregate winners and
bias the next batch's concepts and title patterns toward what wins on THAT channel.
