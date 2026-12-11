"""Deploy an isolated stack and static UI without allocating a GPU."""
import argparse
import hashlib
import io
import json
import mimetypes
from pathlib import Path
import secrets
import time
import zipfile

import boto3
from botocore.exceptions import ClientError

ROOT = Path(__file__).resolve().parents[1]

def deploy(profile, region, stack):
    session = boto3.Session(profile_name=profile, region_name=region)
    account = session.client("sts").get_caller_identity()["Account"]
    local = ROOT/".runtime"/stack
    local.mkdir(parents=True, exist_ok=True, mode=0o700)
    record_path = local/"deployment.json"
    if record_path.exists():
        prior = json.loads(record_path.read_text())
        if any(prior.get(key) != value for key,value in (("account",account),("region",region),("stack",stack))):
            raise RuntimeError("Local deployment belongs to another account or region; use a different stack name")
    else:
        # Preserve ownership even if CloudFormation creation fails before outputs exist.
        record_path.write_text(json.dumps(dict(profile=profile,region=region,account=account,stack=stack),indent=2))
    token_path = local/"operator-token"
    token = token_path.read_text().strip() if token_path.exists() else secrets.token_urlsafe(32)
    token_path.write_text(token)
    token_path.chmod(0o600)
    cf = session.client("cloudformation")
    args = dict(StackName=stack, TemplateBody=(ROOT/"infra/stack.json").read_text(),
                Capabilities=["CAPABILITY_IAM"],
                Parameters=[{"ParameterKey":"OperatorHash","ParameterValue":hashlib.sha256(token.encode()).hexdigest()}])
    try:
        cf.describe_stacks(StackName=stack)
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "ValidationError":
            raise
        cf.create_stack(**args)
        cf.get_waiter("stack_create_complete").wait(StackName=stack)
    else:
        try:
            cf.update_stack(**args)
        except ClientError as exc:
            if "No updates are to be performed" not in str(exc):
                raise
        else:
            cf.get_waiter("stack_update_complete").wait(StackName=stack)
    data = cf.describe_stacks(StackName=stack)["Stacks"][0]
    outputs = {entry["OutputKey"]:entry["OutputValue"] for entry in data["Outputs"]}
    outputs.update(profile=profile,region=region,account=account,stack=stack)
    (local/"deployment.json").write_text(json.dumps(outputs,indent=2))
    bundle = io.BytesIO()
    with zipfile.ZipFile(bundle,"w",zipfile.ZIP_DEFLATED) as archive:
        for path in sorted((ROOT/"api").glob("*.py")):
            archive.write(path,path.name)
    fn = session.client("lambda")
    fn.update_function_code(FunctionName=outputs["ApiFunction"],ZipFile=bundle.getvalue())
    fn.get_waiter("function_updated_v2").wait(FunctionName=outputs["ApiFunction"])
    s3 = session.client("s3")
    # An existing catalog or selected host is preserved on every redeploy.
    defaults = {
        "control.json":{"enabled":False,"messages":[],"playedSeq":0,"epoch":"initial"},
        "runtime.json":{"online":False,"phase":"stopped","clips":[],"messages":[],"seq":0,"updatedAt":time.time()},
        "hosts.json":{"hosts":[]}, "catalog.json":{"products":[]}, "host-intros.json":{},
        "prompt-config.json":{"model":"global.amazon.nova-2-lite-v1:0","mode":"fast","videoPreset":"fast-384","width":384,"height":672}
    }
    for name,value in defaults.items():
        try:
            s3.put_object(Bucket=outputs["StateBucket"],Key="live-studio/"+name,
                          Body=json.dumps(value).encode(),ContentType="application/json",IfNoneMatch="*")
        except ClientError as exc:
            if exc.response["Error"]["Code"] not in ("PreconditionFailed","412"):
                raise
    from install_hosts import install
    install(session, outputs)
    for path in sorted((ROOT/"web").iterdir()):
        if not path.is_file() or path.name.endswith(".example.js") or path.name=="realtime-config.js":
            continue
        s3.upload_file(str(path),outputs["SiteBucket"],path.name,
                       ExtraArgs={"ContentType":mimetypes.guess_type(path.name)[0] or "application/octet-stream","CacheControl":"no-cache"})
    config = "window.LIVE_API = "+json.dumps(outputs["ApiURL"])+";\n"
    s3.put_object(Bucket=outputs["SiteBucket"],Key="realtime-config.js",Body=config.encode(),ContentType="application/javascript",CacheControl="no-cache")
    session.client("cloudfront").create_invalidation(DistributionId=outputs["DistributionId"],
        InvalidationBatch={"Paths":{"Quantity":1,"Items":["/*"]},"CallerReference":str(time.time_ns())})
    print("Site",outputs["SiteURL"]+"/realtime.html")
    print("Controller",outputs["SiteURL"]+"/realtime-controller.html")
    print("Operator credential saved to",token_path)
    print("GPU allocation is available through scripts/gpu.py start.")

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile",default="default")
    parser.add_argument("--region",default="us-east-1")
    parser.add_argument("--stack",default="sky-live-realtime")
    args=parser.parse_args()
    deploy(args.profile,args.region,args.stack)
