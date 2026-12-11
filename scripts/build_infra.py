"""Build the portable web/API stack. GPU allocation is an explicit separate step."""
import json
from pathlib import Path

ref = lambda name: {"Ref": name}
att = lambda name, prop: {"Fn::GetAtt": [name, prop]}
sub = lambda value: {"Fn::Sub": value}
trust = lambda service: {"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":service},"Action":"sts:AssumeRole"}]}
resources = {
 "StateBucket": {"Type":"AWS::S3::Bucket","DeletionPolicy":"Retain","UpdateReplacePolicy":"Retain","Properties":{
  "PublicAccessBlockConfiguration":{"BlockPublicAcls":True,"BlockPublicPolicy":True,"IgnorePublicAcls":True,"RestrictPublicBuckets":True},
  "BucketEncryption":{"ServerSideEncryptionConfiguration":[{"ServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]},
  "VersioningConfiguration":{"Status":"Enabled"},
  "LifecycleConfiguration":{"Rules":[{"Id":"ExpireGeneratedClips","Status":"Enabled","Prefix":"live-studio/clips/","ExpirationInDays":7,"NoncurrentVersionExpiration":{"NoncurrentDays":1}}]}}},
 "SiteBucket": {"Type":"AWS::S3::Bucket","DeletionPolicy":"Retain","UpdateReplacePolicy":"Retain","Properties":{
  "PublicAccessBlockConfiguration":{"BlockPublicAcls":True,"BlockPublicPolicy":True,"IgnorePublicAcls":True,"RestrictPublicBuckets":True},
  "BucketEncryption":{"ServerSideEncryptionConfiguration":[{"ServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}}},
 "SiteAccess": {"Type":"AWS::CloudFront::OriginAccessControl","Properties":{"OriginAccessControlConfig":{
  "Name":sub("${AWS::StackName}-site"),"OriginAccessControlOriginType":"s3","SigningBehavior":"always","SigningProtocol":"sigv4"}}},
 "Site": {"Type":"AWS::CloudFront::Distribution","Properties":{"DistributionConfig":{
  "Enabled":True,"DefaultRootObject":"index.html","HttpVersion":"http2and3","PriceClass":"PriceClass_100",
  "Origins":[{"Id":"site","DomainName":att("SiteBucket","RegionalDomainName"),"OriginAccessControlId":ref("SiteAccess"),"S3OriginConfig":{"OriginAccessIdentity":""}}],
  "DefaultCacheBehavior":{"TargetOriginId":"site","ViewerProtocolPolicy":"redirect-to-https","AllowedMethods":["GET","HEAD","OPTIONS"],"CachedMethods":["GET","HEAD"],"Compress":True,"ForwardedValues":{"QueryString":False,"Cookies":{"Forward":"none"}},"MinTTL":0,"DefaultTTL":0,"MaxTTL":60},
  "ViewerCertificate":{"CloudFrontDefaultCertificate":True}}}},
 "SitePolicy": {"Type":"AWS::S3::BucketPolicy","Properties":{"Bucket":ref("SiteBucket"),"PolicyDocument":{"Version":"2012-10-17","Statement":[{
  "Effect":"Allow","Principal":{"Service":"cloudfront.amazonaws.com"},"Action":"s3:GetObject","Resource":sub("${SiteBucket.Arn}/*"),
  "Condition":{"StringEquals":{"AWS:SourceArn":sub("arn:${AWS::Partition}:cloudfront::${AWS::AccountId}:distribution/${Site}")}}}]}}},
 "ApiRole": {"Type":"AWS::IAM::Role","Properties":{"AssumeRolePolicyDocument":trust("lambda.amazonaws.com"),"Policies":[{"PolicyName":"api-state","PolicyDocument":{
  "Version":"2012-10-17","Statement":[
   {"Effect":"Allow","Action":["s3:GetObject","s3:PutObject"],"Resource":sub("${StateBucket.Arn}/live-studio/*")},
   {"Effect":"Allow","Action":["s3:ListBucket"],"Resource":att("StateBucket","Arn")},
   {"Effect":"Allow","Action":["logs:CreateLogGroup","logs:CreateLogStream","logs:PutLogEvents"],"Resource":sub("arn:${AWS::Partition}:logs:${AWS::Region}:${AWS::AccountId}:*")} ]}}]}},
 "ApiFunction": {"Type":"AWS::Lambda::Function","Properties":{"Runtime":"python3.12","Handler":"api.handler","Role":att("ApiRole","Arn"),"MemorySize":256,"Timeout":30,"ReservedConcurrentExecutions":3,
  "Code":{"ZipFile":"def handler(event, context):\n    return {'statusCode':503,'body':'Run scripts/deploy.py to install the API'}"},
  "Environment":{"Variables":{"STATE_BUCKET":ref("StateBucket"),"OPERATOR_HASH":ref("OperatorHash"),"PUBLIC_CONTROLLER":"0","ALWAYS_ON":"1","PUBLIC_ORIGIN":sub("https://${Site.DomainName}")}}}},
 "HttpApi": {"Type":"AWS::ApiGatewayV2::Api","Properties":{"Name":sub("${AWS::StackName}-http"),"ProtocolType":"HTTP","CorsConfiguration":{
  "AllowOrigins":[sub("https://${Site.DomainName}")],"AllowMethods":["GET","POST","OPTIONS"],"AllowHeaders":["authorization","content-type"],"MaxAge":300}}},
 "ApiIntegration": {"Type":"AWS::ApiGatewayV2::Integration","Properties":{"ApiId":ref("HttpApi"),"IntegrationType":"AWS_PROXY","IntegrationUri":att("ApiFunction","Arn"),"PayloadFormatVersion":"2.0","TimeoutInMillis":30000}},
 "ApiRoute": {"Type":"AWS::ApiGatewayV2::Route","Properties":{"ApiId":ref("HttpApi"),"RouteKey":"$default","Target":sub("integrations/${ApiIntegration}")}},
 "ApiStage": {"Type":"AWS::ApiGatewayV2::Stage","Properties":{"ApiId":ref("HttpApi"),"StageName":"$default","AutoDeploy":True,"DefaultRouteSettings":{"ThrottlingBurstLimit":12,"ThrottlingRateLimit":8}}},
 "ApiPermission": {"Type":"AWS::Lambda::Permission","Properties":{"FunctionName":ref("ApiFunction"),"Action":"lambda:InvokeFunction","Principal":"apigateway.amazonaws.com","SourceArn":sub("arn:${AWS::Partition}:execute-api:${AWS::Region}:${AWS::AccountId}:${HttpApi}/*")}},
 "GpuRole": {"Type":"AWS::IAM::Role","Properties":{"AssumeRolePolicyDocument":trust("ec2.amazonaws.com"),"ManagedPolicyArns":[sub("arn:${AWS::Partition}:iam::aws:policy/AmazonSSMManagedInstanceCore")],
  "Policies":[{"PolicyName":"worker-state","PolicyDocument":{"Version":"2012-10-17","Statement":[
   {"Effect":"Allow","Action":["s3:GetObject","s3:PutObject","s3:AbortMultipartUpload"],"Resource":sub("${StateBucket.Arn}/live-studio/*")},
   {"Effect":"Allow","Action":["s3:ListBucket"],"Resource":att("StateBucket","Arn")},
   {"Effect":"Allow","Action":["bedrock:InvokeModel"],"Resource":[sub("arn:${AWS::Partition}:bedrock:*::foundation-model/*"),sub("arn:${AWS::Partition}:bedrock:*:${AWS::AccountId}:inference-profile/*")]}]}}]}},
 "GpuProfile": {"Type":"AWS::IAM::InstanceProfile","Properties":{"Roles":[ref("GpuRole")]}},
}
outputs = {"StateBucket":ref("StateBucket"),"SiteBucket":ref("SiteBucket"),"SiteURL":sub("https://${Site.DomainName}"),
           "DistributionId":ref("Site"),"ApiURL":att("HttpApi","ApiEndpoint"),"ApiFunction":ref("ApiFunction"),"GpuProfile":ref("GpuProfile")}
template = {"AWSTemplateFormatVersion":"2010-09-09","Description":"FastH3 live shopping viewer, operator API and private media storage",
 "Parameters":{"OperatorHash":{"Type":"String","NoEcho":True,"AllowedPattern":"[0-9a-f]{64}"}},
 "Resources":resources,"Outputs":{key:{"Value":value} for key,value in outputs.items()}}
Path(__file__).resolve().parents[1].joinpath("infra/stack.json").write_text(json.dumps(template,indent=2)+"\n")
