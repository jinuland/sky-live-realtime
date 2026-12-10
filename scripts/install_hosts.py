"""Upload bundled selectable host profiles and references into the new deployment."""
import argparse
import hashlib
import json
import mimetypes
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

ROOT=Path(__file__).resolve().parents[1]

def install(session, deployment):
    s3=session.client("s3")
    manifest=json.loads((ROOT/"assets/hosts.json").read_text())
    profiles=[]
    for source in manifest["hosts"]:
        host={key:value for key,value in source.items() if not key.endswith("File") and not key.endswith("SHA256")}
        for field,key in (("portraitFile","portraitKey"),("voiceFile","voiceKey")):
            if not source.get(field):
                continue
            path=ROOT/source[field]
            data=path.read_bytes()
            assert hashlib.sha256(data).hexdigest()==source[field+"SHA256"],f"Bundled asset changed: {path.name}"
            media_type=mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            asset_key="live-studio/assets/hosts/"+path.name
            s3.put_object(Bucket=deployment["StateBucket"],Key=asset_key,Body=data,ContentType=media_type)
            host[key]=asset_key
            if key=="portraitKey":
                public_key="assets/hosts/"+path.name
                s3.put_object(Bucket=deployment["SiteBucket"],Key=public_key,Body=data,ContentType=media_type)
                host["portraitUrl"]="/"+public_key
        profiles.append(host)
    for _ in range(5):
        result=s3.get_object(Bucket=deployment["StateBucket"],Key="live-studio/hosts.json")
        previous=json.loads(result["Body"].read())
        bundled={host["id"] for host in profiles}
        previous["hosts"]=[host for host in previous.get("hosts",[]) if host["id"] not in bundled]+profiles
        try:
            s3.put_object(Bucket=deployment["StateBucket"],Key="live-studio/hosts.json",
                Body=json.dumps(previous,ensure_ascii=False).encode(),ContentType="application/json",IfMatch=result["ETag"])
            print("Installed",len(profiles),"bundled selectable hosts")
            return
        except ClientError as exc:
            if exc.response["Error"]["Code"] not in ("PreconditionFailed","412","ConditionalRequestConflict"):
                raise
    raise RuntimeError("Concurrent host edits prevented installation")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stack",default="sky-live-realtime")
    args=parser.parse_args()
    config=json.loads((ROOT/".runtime"/args.stack/"deployment.json").read_text())
    session=boto3.Session(profile_name=config["profile"],region_name=config["region"])
    assert session.client("sts").get_caller_identity()["Account"]==config["account"]
    install(session,config)
