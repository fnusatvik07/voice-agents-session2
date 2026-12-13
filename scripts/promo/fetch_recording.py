"""Download the latest recording of the latest inbound call, split it, transcribe it, print timings.

    uv run python scripts/promo/fetch_recording.py                 # latest call to our number
    uv run python scripts/promo/fetch_recording.py --call CAxxxx   # a specific call
    uv run python scripts/promo/fetch_recording.py --swap          # if channels came out the wrong way round
    uv run python scripts/promo/fetch_recording.py --wav X.wav     # skip Twilio, analyse a local stereo wav

Twilio REST calls used (all with HTTP basic auth: account SID + auth token from .env):
    GET  /2010-04-01/Accounts/{sid}/Calls.json?To=<our number>&PageSize=1        latest inbound call
    GET  /2010-04-01/Accounts/{sid}/Calls/{CallSid}/Recordings.json              its recordings
    GET  /2010-04-01/Accounts/{sid}/Recordings/{RecSid}.wav                      the audio (2 channels)
(the recording itself is started by bots/acme_agent.py when RECORD_CALLS=1).

Writes into WORK/call/:  recording.wav (stereo)  caller.wav  agent.wav  call.json  captions.json
  call.json      call sid, recording sid, rec_start_epoch (wall clock of second 0 of the recording)
  captions.json  [{who, start, end, text}] in recording seconds (edit it by hand if a word is wrong); OpenAI whisper-1
"""
import argparse, json, os, time, wave
from email.utils import parsedate_to_datetime
import httpx, numpy as np
from common import ROOT, WORK, load_env

API = "https://api.twilio.com/2010-04-01"


def read_wav(path):
    with wave.open(str(path)) as w:
        sr, ch = w.getframerate(), w.getnchannels()
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, ch).astype(np.float32) / 32768
    return sr, a


def write_wav(path, sr, a):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())


def speech_segments(x, sr, thresh=None, gap=0.6, min_len=0.3):
    """Rough 'who is talking when': 50 ms energy frames above a threshold, joined across short gaps."""
    thresh = thresh or max(0.004, 0.08 * float(np.percentile(np.abs(x), 99.5)))   # relative to how loud this channel is
    hop = int(sr * 0.05)
    n = len(x) // hop
    rms = np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(1))
    segs, start, last = [], None, None
    for i, loud in enumerate(rms > thresh):
        t = i * 0.05
        if loud:
            if start is None: start = t
            last = t + 0.05
        elif start is not None and t - last > gap:
            if last - start >= min_len: segs.append((start, last))
            start = None
    if start is not None and last - start >= min_len: segs.append((start, last))
    return segs


def transcribe(x, sr, segs, who):
    """Words for each stretch of speech. Whisper on a whole mostly-silent channel invents timings, so we cut the
    channel at the pauses we already found (speech_segments) and transcribe each piece: the timings are exact."""
    import io
    from openai import OpenAI
    client, out = OpenAI(), []
    for s, e in segs:
        piece = x[max(0, int((s - 0.25) * sr)): int((e + 0.25) * sr)]
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(piece, -1, 1) * 32767).astype(np.int16).tobytes())
        buf.name = "piece.wav"; buf.seek(0)
        text = client.audio.transcriptions.create(model="whisper-1", file=buf, language="en").text.strip()
        if text: out.append({"who": who, "start": round(s, 2), "end": round(e, 2), "text": text})
    return out


def twilio(client, path, **params):
    r = client.get(f"{API}{path}", params=params)
    r.raise_for_status()
    return r.json()


def download(args, out):
    load_env()
    sid, token = os.environ["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"]
    acct = f"/Accounts/{sid}"
    with httpx.Client(auth=(sid, token), timeout=30, follow_redirects=True) as client:
        if args.call:
            call = twilio(client, f"{acct}/Calls/{args.call}.json")
        else:
            calls = twilio(client, f"{acct}/Calls.json", To=os.getenv("TWILIO_PHONE_NUMBER", ""), PageSize=1)["calls"]
            if not calls: raise SystemExit("no inbound calls to our number yet")
            call = calls[0]
        print(f"call {call['sid']}  {call['direction']}  {call['status']}  started {call['start_time']}  duration {call['duration']}s")
        rec = None
        for _ in range(30):                     # Twilio needs a few seconds after hang-up to finish the file
            recs = twilio(client, f"{acct}/Calls/{call['sid']}/Recordings.json")["recordings"]
            recs = [r for r in recs if r["status"] == "completed"]
            if recs: rec = recs[0]; break       # newest first
            if _ == 0: print("  waiting for the recording to complete ...")
            time.sleep(2)
        if not rec: raise SystemExit("no completed recording for this call (was the agent started with RECORD_CALLS=1?)")
        print(f"recording {rec['sid']}  channels={rec['channels']}  duration {rec['duration']}s  started {rec['start_time']}")
        audio = client.get(f"{API}{acct}/Recordings/{rec['sid']}.wav")
        audio.raise_for_status()
        (out / "recording.wav").write_bytes(audio.content)
    return {"call_sid": call["sid"], "recording_sid": rec["sid"], "call_start": call["start_time"],
            "rec_start_epoch": parsedate_to_datetime(rec["start_time"]).timestamp(), "rec_duration": int(rec["duration"])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--call"); ap.add_argument("--wav"); ap.add_argument("--swap", action="store_true")
    ap.add_argument("--no-transcribe", action="store_true")
    args = ap.parse_args()
    out = WORK / "call"; out.mkdir(exist_ok=True)

    if args.wav:
        (out / "recording.wav").write_bytes(open(args.wav, "rb").read()); meta = {"rec_start_epoch": None}
    else:
        meta = download(args, out)
    sr, a = read_wav(out / "recording.wav")
    if a.shape[1] != 2: raise SystemExit(f"expected a 2-channel file, got {a.shape[1]}")
    ch = [a[:, 0], a[:, 1]]
    # Which channel is the agent? The bot greets first, so the channel that speaks first is the agent.
    segs = [speech_segments(c, sr) for c in ch]
    first = [s[0][0] if s else 1e9 for s in segs]
    agent = 0 if first[0] < first[1] else 1
    if args.swap: agent = 1 - agent
    caller = 1 - agent
    print(f"channel {agent} = agent (spoke first at {first[agent]:.1f}s), channel {caller} = caller (first at {first[caller]:.1f}s)"
          + ("  [swapped by --swap]" if args.swap else "") + "   (if wrong, re-run with --swap)")
    write_wav(out / "agent.wav", sr, ch[agent]); write_wav(out / "caller.wav", sr, ch[caller])
    meta.update(agent_channel=agent, caller_channel=caller, sample_rate=sr, seconds=round(len(a) / sr, 2))

    print(f"recording length {len(a) / sr:.1f}s")
    for who, c in (("agent", ch[agent]), ("caller", ch[caller])):
        print(f"  {who}: " + ", ".join(f"{s:.1f}-{e:.1f}" for s, e in speech_segments(c, sr)))
    if meta.get("rec_start_epoch"):
        print(f"recording second 0 = epoch {meta['rec_start_epoch']:.0f} ({time.strftime('%H:%M:%S', time.localtime(meta['rec_start_epoch']))} local)")
    json.dump(meta, open(out / "call.json", "w"), indent=1)

    if not args.no_transcribe:
        load_env()
        caps = sorted(transcribe(ch[caller], sr, speech_segments(ch[caller], sr), "caller")
                      + transcribe(ch[agent], sr, speech_segments(ch[agent], sr), "agent"), key=lambda s: s["start"])
        json.dump(caps, open(out / "captions.json", "w"), indent=1)
        for c in caps: print(f"  {c['start']:6.1f}-{c['end']:5.1f}  {c['who']:6}  {c['text']}")
    print(f"saved to {out}")


if __name__ == "__main__":
    main()
