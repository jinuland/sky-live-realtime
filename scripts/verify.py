"""Check the API and record fresh native A/V metadata without printing signed URLs."""
import argparse
import json
from pathlib import Path
import subprocess
import time
import urllib.request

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
    with urllib.request.urlopen(deployment["ApiURL"],timeout=15) as response:
        state=json.load(response)
    clips=[clip for clip in state.get("clips",[]) if clip.get("epoch")==state.get("broadcast",{}).get("epoch")]
    if state.get("online") and clips and state.get("publishedAt",0)>=started:
        clip=clips[-1]
        probe=subprocess.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",clip["url"]],
                             check=True,capture_output=True,text=True,timeout=30)
        media=json.loads(probe.stdout)
        assert {stream["codec_type"] for stream in media["streams"]}>={"audio","video"}
        result={key:clip.get(key) for key in ("hostId","productId","seq","duration","renderSeconds","readySeconds","width","height","nativeAudio")}
        result["note"]="Server publication and decodable A/V confirmed. Browser canplay timing and perceptual quality require a browser review."
        (local/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
        print(json.dumps(result,ensure_ascii=False,indent=2))
        break
    print("Waiting",state.get("phase"),state.get("bootstrapStage",""),flush=True)
    time.sleep(5)
else:
    raise SystemExit("No newly published clip observed before timeout. Inspect worker/bootstrap.log and journalctl.")
