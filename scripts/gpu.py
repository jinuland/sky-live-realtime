"""Start one isolated B200/B300 Spot worker, inspect it, or terminate it."""
import argparse
import base64
import io
import json
from pathlib import Path
import shlex
import tarfile
import datetime
import time
import uuid

import boto3

ROOT = Path(__file__).resolve().parents[1]

def install_shutdown(session, instance_id, region, hours, stack):
    account=session.client("sts").get_caller_identity()["Account"]
    iam=session.client("iam")
    scheduler=session.client("scheduler")
    role="sky-live-stop-"+instance_id
    schedule="sky-live-stop-"+instance_id
    trust={"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"scheduler.amazonaws.com"},
           "Action":"sts:AssumeRole","Condition":{"StringEquals":{"aws:SourceAccount":account}}}]}
    iam.create_role(RoleName=role,AssumeRolePolicyDocument=json.dumps(trust),Tags=[{"Key":"Project","Value":stack}])
    iam.put_role_policy(RoleName=role,PolicyName="stop-one",PolicyDocument=json.dumps({"Version":"2012-10-17","Statement":[
        {"Effect":"Allow","Action":"ec2:TerminateInstances","Resource":f"arn:aws:ec2:{region}:{account}:instance/{instance_id}"}]}))
    deadline=datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=hours)
    kwargs=dict(Name=schedule,ScheduleExpression="at("+deadline.strftime("%Y-%m-%dT%H:%M:%S")+")",
                ScheduleExpressionTimezone="UTC",FlexibleTimeWindow={"Mode":"OFF"},ActionAfterCompletion="DELETE",
                Target={"Arn":"arn:aws:scheduler:::aws-sdk:ec2:terminateInstances","RoleArn":f"arn:aws:iam::{account}:role/{role}",
                        "Input":json.dumps({"InstanceIds":[instance_id]}),"RetryPolicy":{"MaximumEventAgeInSeconds":300,"MaximumRetryAttempts":3}})
    for attempt in range(12):
        try:
            scheduler.create_schedule(**kwargs)
            return {"role":role,"schedule":schedule,"deadline":deadline.isoformat()}
        except scheduler.exceptions.ValidationException:
            if attempt==11:
                raise
            time.sleep(5)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["start","status","stop"])
    parser.add_argument("--stack",default="sky-live-realtime")
    parser.add_argument("--region",default="us-west-2")
    parser.add_argument("--instance-type",choices=["p6-b300.48xlarge","p6-b200.48xlarge"],default="p6-b300.48xlarge")
    parser.add_argument("--max-hours",type=int,default=4)
    args=parser.parse_args()
    local=ROOT/".runtime"/args.stack
    record=json.loads((local/"deployment.json").read_text())
    session=boto3.Session(profile_name=record["profile"],region_name=args.region)
    assert session.client("sts").get_caller_identity()["Account"]==record["account"],"AWS account differs from web deployment"
    ec=session.client("ec2")
    gpu_path=local/"gpu.json"
    tags=[{"Key":"Project","Value":args.stack},{"Key":"Name","Value":args.stack+"-gpu"}]
    existing=ec.describe_instances(Filters=[{"Name":"tag:Project","Values":[args.stack]},
        {"Name":"instance-state-name","Values":["pending","running","stopping","stopped","shutting-down"]}])["Reservations"]
    instances=[instance for group in existing for instance in group["Instances"]]
    if args.action=="status":
        print(json.dumps([{"id":x["InstanceId"],"state":x["State"]["Name"],"type":x["InstanceType"]} for x in instances],indent=2))
        return
    if args.action=="stop":
        if gpu_path.exists():
            previous=json.loads(gpu_path.read_text())
            assert previous["region"]==args.region,"Use the region stored in .runtime/<stack>/gpu.json"
            ids=[x["InstanceId"] for x in instances if x["InstanceId"]==previous["instance"]]
        else:
            ids=[x["InstanceId"] for x in instances]
        if ids:
            ec.terminate_instances(InstanceIds=ids)
            print("Termination requested",*ids)
        else:
            print("No matching GPU instance")
        store=session.client("s3",region_name=record["region"])
        for key in ("control","runtime"):
            for _ in range(5):
                obj=store.get_object(Bucket=record["StateBucket"],Key=f"live-studio/{key}.json")
                value=json.loads(obj["Body"].read())
                if key=="control":
                    value["enabled"]=False
                else:
                    value.update(online=False,phase="stopped")
                try:
                    store.put_object(Bucket=record["StateBucket"],Key=f"live-studio/{key}.json",
                                     Body=json.dumps(value).encode(),ContentType="application/json",IfMatch=obj["ETag"])
                    break
                except store.exceptions.ClientError as exc:
                    if exc.response["Error"]["Code"] not in ("PreconditionFailed","412","ConditionalRequestConflict"):
                        raise
            else:
                raise RuntimeError("Concurrent state writes prevented stopping the broadcast")
        return
    if gpu_path.exists():
        prior=json.loads(gpu_path.read_text())
        prior_ec=session.client("ec2",region_name=prior["region"])
        state=prior_ec.describe_instances(InstanceIds=[prior["instance"]])["Reservations"][0]["Instances"][0]["State"]["Name"]
        if state!="terminated":
            raise SystemExit("The recorded worker still exists. Stop it in its recorded region first.")
    if instances:
        raise SystemExit("A GPU is already allocated in this region. Use status before allocating another.")
    if not 1<=args.max_hours<=24:
        raise SystemExit("--max-hours must be 1..24")
    vpc=ec.describe_vpcs(Filters=[{"Name":"is-default","Values":["true"]}])["Vpcs"][0]["VpcId"]
    groups=ec.describe_security_groups(Filters=[{"Name":"group-name","Values":[args.stack+"-gpu"]},{"Name":"vpc-id","Values":[vpc]}])["SecurityGroups"]
    group=groups[0]["GroupId"] if groups else ec.create_security_group(GroupName=args.stack+"-gpu",Description="SSM only, no inbound ports",VpcId=vpc,TagSpecifications=[{"ResourceType":"security-group","Tags":tags}])["GroupId"]
    assert not ec.describe_security_groups(GroupIds=[group])["SecurityGroups"][0]["IpPermissions"],"GPU security group has inbound rules"
    images=ec.describe_images(Owners=["amazon"],Filters=[{"Name":"name","Values":["Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 24.04)*"]},
        {"Name":"state","Values":["available"]},{"Name":"architecture","Values":["x86_64"]}])["Images"]
    image=max(images,key=lambda row:row["CreationDate"])
    bundle=io.BytesIO()
    with tarfile.open(fileobj=bundle,mode="w:gz") as tar:
        for path in sorted((ROOT/"worker").iterdir()):
            if path.is_file() and path.suffix in (".py",".sh"):
                tar.add(path,arcname=path.name)
    key="live-studio/releases/"+uuid.uuid4().hex+".tar.gz"
    session.client("s3",region_name=record["region"]).put_object(Bucket=record["StateBucket"],Key=key,Body=bundle.getvalue())
    env="\n".join(["STATE_BUCKET="+record["StateBucket"],"STATE_REGION="+record["region"],"NUM_GPUS=8"])+"\n"
    encoded=base64.b64encode(env.encode()).decode()
    user=f"""#!/bin/bash
set -euo pipefail
mkdir -p /opt/sky-gpu
printf %s {shlex.quote(encoded)} | base64 -d > /etc/sky-live-runtime.env
chmod 600 /etc/sky-live-runtime.env
shutdown -h +{args.max_hours*60}
aws s3 cp s3://{record['StateBucket']}/{key} /opt/sky-gpu/release.tgz --region {record['region']} --only-show-errors
tar -xzf /opt/sky-gpu/release.tgz -C /opt/sky-gpu
systemd-run --unit=sky-live-bootstrap /bin/bash /opt/sky-gpu/bootstrap.sh
"""
    instance=ec.run_instances(ImageId=image["ImageId"],InstanceType=args.instance_type,MinCount=1,MaxCount=1,
        ClientToken=uuid.uuid4().hex,IamInstanceProfile={"Name":record["GpuProfile"]},
        NetworkInterfaces=[{"DeviceIndex":0,"AssociatePublicIpAddress":True,"Groups":[group]}],
        MetadataOptions={"HttpTokens":"required"},UserData=user,InstanceInitiatedShutdownBehavior="terminate",
        InstanceMarketOptions={"MarketType":"spot","SpotOptions":{"SpotInstanceType":"one-time","InstanceInterruptionBehavior":"terminate"}},
        BlockDeviceMappings=[{"DeviceName":image["RootDeviceName"],"Ebs":{"VolumeSize":500,"VolumeType":"gp3","Encrypted":True,"DeleteOnTermination":True}}],
        TagSpecifications=[{"ResourceType":kind,"Tags":tags} for kind in ("instance","volume")])["Instances"][0]
    result={"instance":instance["InstanceId"],"region":args.region,"type":args.instance_type,"maxHours":args.max_hours,"market":"spot","securityGroup":group}
    gpu_path.write_text(json.dumps(result,indent=2))
    try:
        result["shutdown"]=install_shutdown(session,instance["InstanceId"],args.region,args.max_hours,args.stack)
    except Exception:
        ec.terminate_instances(InstanceIds=[instance["InstanceId"]])
        raise
    gpu_path.write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    print("Use SSM to inspect /opt/sky-gpu/bootstrap.log and journalctl -u sky-live-realtime")

if __name__=="__main__":
    main()
