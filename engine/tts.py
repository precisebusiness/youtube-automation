"""Narration: one WAV per scene with Kokoro (local, free), plus timing for captions.

Usage: python engine/tts.py <episode_dir>            (local Kokoro voice)
       python engine/tts.py <episode_dir> --external (clips already generated, e.g. Higgsfield clone)
Reads <episode_dir>/episode.json, writes <episode_dir>/build/audio/*.wav and timing.json.
Model files are fetched once into ~/.cache/kokoro (from the kokoro-onnx GitHub release).
"""
import json, os, re, sys, urllib.request
import numpy as np
import soundfile as sf

REL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
CACHE = os.path.expanduser("~/.cache/kokoro")
FILES = {"kokoro-v1.0.int8.onnx": "kokoro.onnx", "voices-v1.0.bin": "voices.bin"}
SR = 24000
GAP = 0.35  # seconds of silence after each scene


def ensure_model():
    os.makedirs(CACHE, exist_ok=True)
    for remote, local in FILES.items():
        p = os.path.join(CACHE, local)
        if not os.path.exists(p) or os.path.getsize(p) < 1_000_000:
            urllib.request.urlretrieve(REL + remote, p)
    from kokoro_onnx import Kokoro
    return Kokoro(os.path.join(CACHE, "kokoro.onnx"), os.path.join(CACHE, "voices.bin"))


class ElevenLabs:
    """Cloned voice via ElevenLabs. Needs ELEVENLABS_API_KEY in the environment and api.elevenlabs.io
    allowed in the session's network settings. Returns float32 mono at 24 kHz, same as Kokoro."""

    def __init__(self, voice_id, model="eleven_multilingual_v2"):
        self.key = os.environ["ELEVENLABS_API_KEY"]
        self.voice_id, self.model = voice_id, model
        self.prev = ""

    def create(self, text, **_):
        body = json.dumps({"text": text, "model_id": self.model, "previous_text": self.prev[-300:],
                           "voice_settings": {"stability": 0.5, "similarity_boost": 0.8, "style": 0.15}}).encode()
        req = urllib.request.Request(
            f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}?output_format=pcm_24000",
            data=body, headers={"xi-api-key": self.key, "Content-Type": "application/json"})
        pcm = urllib.request.urlopen(req, timeout=120).read()
        self.prev += " " + text
        return np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0, SR


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]


def from_external(ep_dir):
    """Higgsfield path: the run generates one clip per scene with the MCP tool (Richard's cloned voice)
    and saves them as build/audio/raw/NN.<ext>. This converts them, pads each scene, and builds timing.
    Caption timing inside a scene is spread by sentence length (clips carry no word timestamps)."""
    ep = json.load(open(os.path.join(ep_dir, "episode.json")))
    raw = os.path.join(ep_dir, "build", "audio", "raw")
    out = os.path.join(ep_dir, "build", "audio")
    timing, t0 = [], 0.0
    import subprocess, glob
    for i, sc in enumerate(ep["scenes"]):
        src = sorted(glob.glob(os.path.join(raw, f"{i:02d}.*")))
        if not src:
            sys.exit(f"missing clip for scene {i}")
        wav = os.path.join(out, f"{i:02d}.wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src[0], "-af",
                        f"silenceremove=start_periods=1:start_threshold=-50dB,areverse,"
                        f"silenceremove=start_periods=1:start_threshold=-50dB,areverse,apad=pad_dur={GAP}",
                        "-ac", "1", "-ar", str(SR), wav], check=True)
        a, _ = sf.read(wav)
        dur = len(a) / SR
        sents = sentences(sc["narration"])
        speak = max(0.1, dur - GAP)
        total_chars = sum(len(x) for x in sents) or 1
        caps, t = [], 0.0
        for x in sents:
            d = speak * len(x) / total_chars
            caps.append({"text": x, "start": t, "end": t + d})
            t += d
        timing.append({"scene": i, "start": t0, "duration": dur, "captions": caps})
        t0 += dur
        print(f"scene {i}: {dur:.1f}s", flush=True)
    json.dump({"total": t0, "scenes": timing}, open(os.path.join(ep_dir, "build", "timing.json"), "w"), indent=1)
    print(f"total {t0:.1f}s")


def main(ep_dir):
    ep = json.load(open(os.path.join(ep_dir, "episode.json")))
    ch = json.load(open(os.path.join(ep_dir, "..", "..", "channel.json")))
    v = ch["voice"]
    voice, speed = v["kokoro_voice"], v.get("speed", 1.0)
    out = os.path.join(ep_dir, "build", "audio")
    os.makedirs(out, exist_ok=True)
    if v.get("provider") == "elevenlabs" and v.get("elevenlabs_voice_id") and os.environ.get("ELEVENLABS_API_KEY"):
        k = ElevenLabs(v["elevenlabs_voice_id"])
        print("voice: ElevenLabs clone", flush=True)
    else:
        if v.get("provider") == "elevenlabs":
            print("WARNING: clone not available (no voice id or key); falling back to Kokoro", flush=True)
        k = ensure_model()
    timing, t0 = [], 0.0
    for i, sc in enumerate(ep["scenes"]):
        parts, caps, t = [], [], 0.0
        for s in sentences(sc["narration"]):
            a, sr = k.create(s, voice=voice, speed=speed, lang="en-us")
            caps.append({"text": s, "start": t, "end": t + len(a) / sr})
            parts += [a, np.zeros(int(0.12 * sr), dtype=a.dtype)]
            t += len(a) / sr + 0.12
        parts.append(np.zeros(int(GAP * SR), dtype=np.float32))
        audio = np.concatenate(parts)
        sf.write(os.path.join(out, f"{i:02d}.wav"), audio, SR)
        dur = len(audio) / SR
        timing.append({"scene": i, "start": t0, "duration": dur, "captions": caps})
        t0 += dur
        print(f"scene {i}: {dur:.1f}s", flush=True)
    json.dump({"total": t0, "scenes": timing}, open(os.path.join(ep_dir, "build", "timing.json"), "w"), indent=1)
    print(f"total {t0:.1f}s")


if __name__ == "__main__":
    if "--external" in sys.argv:
        from_external(sys.argv[1])
    else:
        main(sys.argv[1])
