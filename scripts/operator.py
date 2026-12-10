"""Open the controller with its private local credential."""
import argparse
import json
from pathlib import Path
import webbrowser

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--stack",default="sky-live-realtime")
args=parser.parse_args()
local=root/".runtime"/args.stack
state=json.loads((local/"deployment.json").read_text())
token=(local/"operator-token").read_text().strip()
webbrowser.open(state["SiteURL"]+"/realtime-controller.html#operator="+token)
print("Opened the controller. The page removes the credential fragment after storing it in this browser.")
