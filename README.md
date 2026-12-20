# youtube-automation

Automated 2–4 minute motion-graphics explainers for three channels, run on a schedule by Claude.

| Channel | Folder | Cadence | Default privacy |
|---|---|---|---|
| What Is? (@whatis-everythingnow) | `channels/whatis` | Tue + Fri | public |
| Precise Roofing Systems | `channels/precise-roofing` | Wed | private until first 3 approved |
| Precise Business Solutions | `channels/pbs` | Thu | private until first 3 approved |

**Pipeline:** topic research → format picker (`engine/variation.py`) → script + SEO → three independent QA
gates (`qa/`) → narration (`engine/tts.py`: cloned voice via ElevenLabs, Kokoro fallback) → render
(`engine/render.py`) → thumbnail → GitHub release (temporary hand-off) → Zapier YouTube upload → ledger.

Full procedure: `docs/RUNBOOK.md`. Story structures: `docs/FORMATS.md`. Keywords/tags: `docs/SEO.md`.

This repo is public because YouTube (via Zapier) pulls each video from its release URL. Release files are
deleted after upload. No keys or secrets are ever committed here.

## Uploading
GitHub Actions uploads each video with your own Google Cloud project: one-time setup in docs/SETUP_YOUTUBE_API.md, flow in publisher/ and .github/workflows/youtube-upload.yml.
