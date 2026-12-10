"""Register your host and actual product photos. Existing catalog entries are upserted."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import boto3
from PIL import Image, ImageOps
from botocore.exceptions import ClientError

ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stack",default="sky-live-realtime")
    p.add_argument("--config",type=Path,default=ROOT/"examples/demo.json")
    p.add_argument("--portrait",type=Path,required=True)
    p.add_argument("--voice",type=Path)
    p.add_argument("--product-images",type=Path,nargs="+",required=True)
    a=p.parse_args()
    if not 1<=len(a.product_images)<=3:
        p.error("Provide one to three real product images")
    data=json.loads(a.config.read_text())
    deployment=json.loads((ROOT/".runtime"/a.stack/"deployment.json").read_text())
    s=boto3.Session(profile_name=deployment["profile"],region_name=deployment["region"])
    assert s.client("sts").get_caller_identity()["Account"]==deployment["account"]
    s3=s.client("s3")
    def image(path,kind):
        with Image.open(path) as source:
            picture=ImageOps.exif_transpose(source).convert("RGB")
            picture.thumbnail((1024,1280))
            output=io.BytesIO()
            picture.save(output,format="JPEG",quality=94)
        raw=output.getvalue()
        digest=hashlib.sha256(raw).hexdigest()
        key=f"live-studio/assets/{kind}/{digest}.jpg"
        s3.put_object(Bucket=deployment["StateBucket"],Key=key,Body=raw,ContentType="image/jpeg")
        public_key=f"assets/{digest}.jpg"
        s3.put_object(Bucket=deployment["SiteBucket"],Key=public_key,Body=raw,ContentType="image/jpeg")
        return {"key":key,"sha256":digest,"width":picture.width,"height":picture.height,
                "role":"complete product and visible geometry","source":"operator-supplied photograph"}, "/"+public_key
    host=data["host"]
    portrait,url=image(a.portrait,"hosts")
    host.update(portraitKey=portrait["key"],portraitUrl=url)
    if a.voice:
        if a.voice.suffix.lower() not in (".wav",".mp3",".m4a"):
            p.error("Voice reference must be WAV, MP3 or M4A")
        voice=a.voice.read_bytes()
        digest=hashlib.sha256(voice).hexdigest()
        host["voiceKey"]="live-studio/assets/voices/"+digest+a.voice.suffix.lower()
        s3.put_object(Bucket=deployment["StateBucket"],Key=host["voiceKey"],Body=voice)
    product=data["product"]
    refs=[image(path,"products") for path in a.product_images]
    product.update(imageKey=refs[0][0]["key"],imageUrl=refs[0][1],
                   imageReferences=[ref for ref,url in refs],referenceStatus="operator-supplied")
    for key,field,value in (("hosts.json","hosts",host),("catalog.json","products",product)):
        for _ in range(5):
            result=s3.get_object(Bucket=deployment["StateBucket"],Key="live-studio/"+key)
            obj=json.loads(result["Body"].read())
            obj[field]=[x for x in obj[field] if x["id"]!=value["id"]]+[value]
            try:
                s3.put_object(Bucket=deployment["StateBucket"],Key="live-studio/"+key,
                              Body=json.dumps(obj,ensure_ascii=False).encode(),ContentType="application/json",IfMatch=result["ETag"])
                break
            except ClientError as exc:
                if exc.response["Error"]["Code"] not in ("PreconditionFailed","412","ConditionalRequestConflict"):
                    raise
        else:
            raise RuntimeError("Concurrent catalog changes; rerun seed")
    print("Registered host",host["id"],"and product",product["id"])

if __name__=="__main__":
    main()
