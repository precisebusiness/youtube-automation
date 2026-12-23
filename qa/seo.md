Check the SEO block of episode.json against this list. Fix what you can; fail only on what you can't.

- seo.title ≤ 60 characters, primary keyword in the first 3 words, matches what the video actually answers.
- Title and thumb_text are different (thumbnail complements, doesn't repeat).
- seo.description: line 1–2 answer the question and contain the primary keyword naturally; then chapters
  (`0:00 Intro` first, ≥3 chapters, each ≥10 s, timestamps from build/timing.json); then sources; then CTA (whatis AI/tech clusters only: the channel.json `partner_cta` line with the
  UTM link and the episode slug; absent on every other cluster);
  then 3 hashtags max.
- seo.tags: 8–15, primary keyword first, then variants/misspellings, then 2–3 broad channel tags from docs/SEO.md.
  Total ≤ 450 characters.
- No keyword stuffing (primary keyword ≤ 3 times in description).
Output JSON: {"pass": bool, "fixed_seo": {...}, "notes": [...]}
