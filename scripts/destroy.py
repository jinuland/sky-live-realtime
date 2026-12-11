"""Delete only an identified deployment and its GPU resources.

The default removes compute and the CloudFormation stack but preserves retained
buckets. --delete-data also permanently removes those buckets and all versions.
Use --dry-run to save and review the exact resource plan before any mutation.
"""
import argparse
import json
from pathlib import Path
import time

import boto3
from botocore.exceptions import ClientError

ROOT=Path(__file__).resolve().parents[1]
ACTIVE_STATES={'pending','running','stopping','stopped','shutting-down'}

def missing(exc):
    return isinstance(exc,ClientError) and exc.response['Error']['Code'] in {
        'NoSuchEntity','NoSuchEntityException','NoSuchBucket','ResourceNotFoundException',
        'NotFoundException','NoSuchDistribution','NoSuchOriginAccessControl','InvalidInstanceID.NotFound'}

def wait_until(check,description,timeout=1800):
    deadline=time.monotonic()+timeout
    while not check():
        if time.monotonic()>=deadline:
            raise RuntimeError('Timed out: '+description+'. Resources and shutdown safeguards remain recorded; rerun to resume.')
        print('Waiting:',description,flush=True)
        time.sleep(15)

def validate_identity(record,account,stack):
    if record.get('account')!=account or record.get('stack')!=stack:
        raise RuntimeError('Deployment account/stack does not match the authenticated cleanup target')

def owned(instance,stack):
    return any(t['Key']=='Project' and t['Value']==stack for t in instance.get('Tags',[]))

def inventory(session,record,local,gpu_regions):
    cf=session.client('cloudformation',region_name=record['region'])
    path=local/'cleanup-plan.json'
    try:
        stack=cf.describe_stacks(StackName=record['stack'])['Stacks'][0]
    except ClientError as exc:
        if exc.response['Error']['Code']!='ValidationError' or 'does not exist' not in str(exc):raise
        if not path.exists():raise RuntimeError('Stack missing and no verified cleanup plan is available') from exc
        plan=json.loads(path.read_text())
        validate_identity(plan,record['account'],record['stack'])
    else:
        rows=[]
        for page in cf.get_paginator('list_stack_resources').paginate(StackName=stack['StackId']):rows+=page['StackResourceSummaries']
        resources={r['LogicalResourceId']:{'type':r['ResourceType'],'id':r['PhysicalResourceId']} for r in rows if r.get('PhysicalResourceId')}
        for key in ['StateBucket','SiteBucket','ApiFunction','DistributionId','GpuProfile']:
            logical={'DistributionId':'Site'}.get(key,key)
            if record.get(key) and resources.get(logical,{}).get('id')!=record[key]:
                raise RuntimeError('Local deployment differs from the live stack resource: '+key)
        plan={'account':record['account'],'stack':record['stack'],'region':record['region'],
              'stackId':stack['StackId'],'resources':resources,'gpus':{},'createdAt':time.time()}
        if path.exists():plan['gpus']=json.loads(path.read_text()).get('gpus',{})
    regions=set(gpu_regions)
    if (local/'gpu.json').exists():regions.add(json.loads((local/'gpu.json').read_text())['region'])
    for region in sorted(regions):
        ec=session.client('ec2',region_name=region)
        rows=ec.describe_instances(Filters=[{'Name':'tag:Project','Values':[record['stack']]}])['Reservations']
        previous=plan['gpus'].get(region,{'instances':[],'groups':[],'spotRequests':[]})
        for reservation in rows:
            for instance in reservation['Instances']:
                if not owned(instance,record['stack']):raise RuntimeError('Instance tag changed during inventory')
                previous['instances'].append(instance['InstanceId'])
                if instance.get('SpotInstanceRequestId'):previous['spotRequests'].append(instance['SpotInstanceRequestId'])
        # This deployment's exact group name is also discoverable after capacity failure.
        groups=ec.describe_security_groups(Filters=[{'Name':'group-name','Values':[record['stack']+'-gpu']}])['SecurityGroups']
        for group in groups:
            if group.get('IpPermissions'):raise RuntimeError('Unexpected inbound GPU rules; inspect before cleanup')
            previous['groups'].append(group['GroupId'])
        plan['gpus'][region]={k:sorted(set(v)) for k,v in previous.items()}
    path.write_text(json.dumps(plan,indent=2))
    return plan

def stop_workers(session,plan):
    for region,data in plan['gpus'].items():
        ec=session.client('ec2',region_name=region)
        for instance_id in data['instances']:
            def lookup():
                try:
                    reservations=ec.describe_instances(InstanceIds=[instance_id])['Reservations']
                    return next((i for r in reservations for i in r['Instances']),None)
                except ClientError as exc:
                    if missing(exc):return None
                    raise
            instance=lookup()
            if instance is not None:
                if not owned(instance,plan['stack']):raise RuntimeError('Refusing to terminate a differently tagged instance')
                if instance['State']['Name'] in ACTIVE_STATES:
                    ec.terminate_instances(InstanceIds=[instance_id]);print('Termination requested:',instance_id,flush=True)
                def ended():
                    current=lookup()
                    return current is None or current['State']['Name']=='terminated'
                wait_until(ended,'EC2 terminated '+instance_id)
            # Independent termination safeguards are removed only after termination.
            name='sky-live-stop-'+instance_id; scheduler=session.client('scheduler',region_name=region)
            try:
                schedule=scheduler.get_schedule(Name=name)
                targets=json.loads(schedule['Target']['Input']).get('InstanceIds',[])
                if targets!=[instance_id]:raise RuntimeError('Shutdown schedule target differs from this worker')
                scheduler.delete_schedule(Name=name)
            except ClientError as exc:
                if not missing(exc):raise
            iam=session.client('iam')
            try:
                role=iam.get_role(RoleName=name)['Role']
                if not any(t['Key']=='Project' and t['Value']==plan['stack'] for t in role.get('Tags',[])):
                    raise RuntimeError('Shutdown role belongs to another project')
                for policy in iam.list_role_policies(RoleName=name)['PolicyNames']:iam.delete_role_policy(RoleName=name,PolicyName=policy)
                iam.delete_role(RoleName=name)
            except ClientError as exc:
                if not missing(exc):raise
        if data.get('spotRequests'):
            for request_id in data['spotRequests']:
                try:rows=ec.describe_spot_instance_requests(SpotInstanceRequestIds=[request_id])['SpotInstanceRequests']
                except ClientError as exc:
                    if exc.response['Error']['Code']=='InvalidSpotInstanceRequestID.NotFound':continue
                    raise
                ids=[r['SpotInstanceRequestId'] for r in rows if r['State'] not in ['closed','cancelled','failed']]
                if ids:ec.cancel_spot_instance_requests(SpotInstanceRequestIds=ids)
        volumes=ec.describe_volumes(Filters=[{'Name':'tag:Project','Values':[plan['stack']]}])['Volumes']
        for v in volumes:
            if v['State']=='available' and not v['Attachments']:ec.delete_volume(VolumeId=v['VolumeId'])
            elif v['State']!='deleting':raise RuntimeError('Unexpected remaining attached volume; refusing to delete it')
        for group in data['groups']:
            def deleted():
                try:ec.delete_security_group(GroupId=group);return True
                except ClientError as exc:
                    if exc.response['Error']['Code']=='InvalidGroup.NotFound':return True
                    if exc.response['Error']['Code']=='DependencyViolation':return False
                    raise
            wait_until(deleted,'GPU security group deletion '+group)

def remove_stack(session,plan):
    cf=session.client('cloudformation',region_name=plan['region'])
    def deleted():
        try:
            state=cf.describe_stacks(StackName=plan['stackId'])['Stacks'][0]['StackStatus']
            if state=='DELETE_FAILED':
                failed=[r['LogicalResourceId'] for r in cf.list_stack_resources(StackName=plan['stackId'])['StackResourceSummaries'] if r['ResourceStatus']=='DELETE_FAILED']
                raise RuntimeError('CloudFormation deletion failed: '+', '.join(failed))
            return state=='DELETE_COMPLETE'
        except ClientError as exc:
            if exc.response['Error']['Code']=='ValidationError' and 'does not exist' in str(exc):return True
            raise
    if not deleted():cf.delete_stack(StackName=plan['stackId']);wait_until(deleted,'CloudFormation deletion')
    # Lambda-created logs are not template resources in older deployments.
    function=plan['resources'].get('ApiFunction',{}).get('id')
    if function:
        try:session.client('logs',region_name=plan['region']).delete_log_group(logGroupName='/aws/lambda/'+function)
        except ClientError as exc:
            if not missing(exc):raise

def remove_bucket(s3,bucket,account):
    try:s3.head_bucket(Bucket=bucket,ExpectedBucketOwner=account)
    except ClientError as exc:
        if exc.response['Error']['Code'] in ['404','NoSuchBucket']:return
        raise
    for page in s3.get_paginator('list_multipart_uploads').paginate(Bucket=bucket,ExpectedBucketOwner=account):
        for upload in page.get('Uploads',[]):s3.abort_multipart_upload(Bucket=bucket,Key=upload['Key'],UploadId=upload['UploadId'],ExpectedBucketOwner=account)
    # Re-list from the beginning after each deletion batch; do not retain stale page markers.
    while True:
        page=s3.list_object_versions(Bucket=bucket,MaxKeys=1000,ExpectedBucketOwner=account)
        objects=[{'Key':v['Key'],'VersionId':v['VersionId']} for k in ['Versions','DeleteMarkers'] for v in page.get(k,[])]
        if not objects:break
        result=s3.delete_objects(Bucket=bucket,Delete={'Objects':objects,'Quiet':True},ExpectedBucketOwner=account)
        if result.get('Errors'):raise RuntimeError('S3 object-version deletion failed')
    s3.delete_bucket(Bucket=bucket,ExpectedBucketOwner=account)

def verify_removed(session,plan,delete_data):
    leftovers=[]
    for region,data in plan['gpus'].items():
        ec=session.client('ec2',region_name=region)
        live=ec.describe_instances(Filters=[{'Name':'tag:Project','Values':[plan['stack']]},{'Name':'instance-state-name','Values':list(ACTIVE_STATES)}])['Reservations']
        if live:leftovers.append('EC2 workers in '+region)
        volumes=ec.describe_volumes(Filters=[{'Name':'tag:Project','Values':[plan['stack']]}])['Volumes']
        if volumes:leftovers.append('EBS volumes in '+region)
        groups=ec.describe_security_groups(Filters=[{'Name':'group-name','Values':[plan['stack']+'-gpu']}])['SecurityGroups']
        if groups:leftovers.append('GPU security groups in '+region)
        for iid in data['instances']:
            for client,call,arg in [('scheduler','get_schedule',{'Name':'sky-live-stop-'+iid}),('iam','get_role',{'RoleName':'sky-live-stop-'+iid})]:
                try:getattr(session.client(client,region_name=region),call)(**arg);leftovers.append(client+' shutdown safeguard')
                except ClientError as exc:
                    if not missing(exc):raise
    api_clients={'AWS::Lambda::Function':('lambda','get_function',lambda x:{'FunctionName':x}),
       'AWS::ApiGatewayV2::Api':('apigatewayv2','get_api',lambda x:{'ApiId':x}),
       'AWS::CloudFront::Distribution':('cloudfront','get_distribution',lambda x:{'Id':x}),
       'AWS::CloudFront::OriginAccessControl':('cloudfront','get_origin_access_control',lambda x:{'Id':x}),
       'AWS::IAM::Role':('iam','get_role',lambda x:{'RoleName':x}),
       'AWS::IAM::InstanceProfile':('iam','get_instance_profile',lambda x:{'InstanceProfileName':x})}
    for name,r in plan['resources'].items():
        if r['type'] in api_clients:
            service,method,args=api_clients[r['type']]
            try:getattr(session.client(service,region_name=plan['region']),method)(**args(r['id']));leftovers.append(name)
            except ClientError as exc:
                if not missing(exc):raise
        if delete_data and r['type']=='AWS::S3::Bucket':
            try:session.client('s3').head_bucket(Bucket=r['id'],ExpectedBucketOwner=plan['account']);leftovers.append(name)
            except ClientError as exc:
                if exc.response['Error']['Code'] not in ['404','NoSuchBucket']:raise
    fn=plan['resources'].get('ApiFunction',{}).get('id')
    if fn:
        logs=session.client('logs',region_name=plan['region']).describe_log_groups(logGroupNamePrefix='/aws/lambda/'+fn)['logGroups']
        if any(x['logGroupName']=='/aws/lambda/'+fn for x in logs):leftovers.append('API log group')
    return leftovers

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stack',required=True);p.add_argument('--gpu-region',action='append',default=[])
    p.add_argument('--delete-data',action='store_true');p.add_argument('--dry-run',action='store_true')
    a=p.parse_args();local=ROOT/'.runtime'/a.stack
    record=json.loads((local/'deployment.json').read_text())
    session=boto3.Session(profile_name=record['profile'],region_name=record['region'])
    validate_identity(record,session.client('sts').get_caller_identity()['Account'],a.stack)
    plan=inventory(session,record,local,a.gpu_region or ['us-west-2'])
    print(json.dumps({'stack':a.stack,'resources':plan['resources'],'gpus':plan['gpus'],'deleteData':a.delete_data},indent=2),flush=True)
    if a.dry_run:print('Dry run: no AWS resource was changed');return
    stop_workers(session,plan);remove_stack(session,plan)
    buckets=[r['id'] for r in plan['resources'].values() if r['type']=='AWS::S3::Bucket']
    if a.delete_data:
        for bucket in buckets:remove_bucket(session.client('s3',region_name=record['region']),bucket,record['account'])
    leftovers=[]
    def absent():
        leftovers[:]=verify_removed(session,plan,a.delete_data)
        return not leftovers
    verified=False
    try:
        wait_until(absent,'absence of stack-owned resources',timeout=600)
        verified=True
    finally:
        report={'stack':a.stack,'finishedAt':time.time(),'dataDeleted':a.delete_data,'retainedBuckets':[] if a.delete_data else buckets,'leftovers':leftovers,'complete':verified and not leftovers}
        (local/'cleanup.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
    if leftovers:raise SystemExit('Cleanup incomplete; inspect the saved report and rerun')

if __name__=='__main__':main()
