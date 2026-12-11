"""Check the API and record fresh native A/V metadata without printing signed URLs."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time
import urllib.request
import urllib.error

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--stack",default="sky-live-realtime")
parser.add_argument("--timeout",type=int,default=180)
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
local=root/".runtime"/args.stack
deployment=json.loads((local/"deployment.json").read_text())
deadline=time.monotonic()+args.timeout
started=time.time()
while time.monotonic()<deadline:
    try:
        with urllib.request.urlopen(deployment["ApiURL"],timeout=15) as response:
            state=json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code!=429 and not 500<=exc.code<600:
            raise
        print("Waiting: API HTTP",exc.code,flush=True)
        time.sleep(5)
        continue
    except (urllib.error.URLError,TimeoutError,OSError) as exc:
        print("Waiting: temporary API connection failure",type(exc).__name__,flush=True)
        time.sleep(5)
        continue
    clips=[clip for clip in state.get("clips",[]) if clip.get("epoch")==state.get("broadcast",{}).get("epoch")]
    if state.get("online") and clips and state.get("publishedAt",0)>=started:
        clip=clips[-1]
        # Keep signed URLs out of subprocess errors and verify the complete file.
        with urllib.request.urlopen(clip["url"],timeout=60) as response:
            raw=response.read()
        digest=hashlib.sha256(raw).hexdigest()
        if clip.get("sha256") and digest!=clip["sha256"]:
            raise RuntimeError("Downloaded MP4 hash differs from the worker result")
        path=local/"verified.mp4"
        path.write_bytes(raw)
        probe=subprocess.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)],
                             check=True,capture_output=True,text=True,timeout=30)
        media=json.loads(probe.stdout)
        assert {stream["codec_type"] for stream in media["streams"]}>={"audio","video"}
        subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(path),"-f","null","-"],
                       check=True,capture_output=True,timeout=120)
        (local/"verified-media.json").write_text(json.dumps(media,indent=2))
        result={key:clip.get(key) for key in ("hostId","productId","seq","duration","renderSeconds","readySeconds","width","height","nativeAudio")}
        result.update(sha256=digest,fullDecode=True,actualDuration=float(media['format']['duration']))
        result["note"]="Fresh publication, MP4 hash and full audio/video decoding confirmed. Browser canplay timing and perceptual quality require a browser review."
        (local/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
        print(json.dumps(result,ensure_ascii=False,indent=2))
        break
    print("Waiting",state.get("phase"),state.get("bootstrapStage",""),flush=True)
    time.sleep(5)
else:
    raise SystemExit("No newly published clip observed before timeout. Inspect worker/bootstrap.log and journalctl.")
