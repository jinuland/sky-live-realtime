# Actual deployment validation

On 2026-12-11, an independent stack was created in a personal AWS account: web/API in us-east-1 and a separate eight-GPU B300 Spot worker in us-west-2. Existing production resources were not modified.

- CloudFormation creation/update, private buckets, CloudFront, Lambda, API Gateway and dedicated IAM roles succeeded.
- All 18 bundled profiles were registered and all 18 portraits loaded in the browser.
- Twenty web/API checks passed, including anonymous control rejection, authenticated controls, public chat persistence, localized pages and CORS.
- The new worker downloaded models, built kernels and published 210 actual MP4 objects. Eight recent files passed SHA-256 matching, A/V stream checks and full decoding.
- Public browser playback worked without an operator credential, with 384×672 video and decoded, unmuted audio.
- CloudTrail confirmed termination by the dedicated Scheduler role after approximately two hours.

## Measurements and limits

The test used Newton and two actual apple-cutter reference photographs, eight resident B300 GPUs, NVFP4 weights with BF16 datacenter VSA, and 384×672 / 24fps / 15.084-second files. Eight recent server-ready measurements ranged from 13.623 to 14.240 seconds (median 13.835). These worker readySeconds measurements include dialogue, rendering and MP4 upload. Final state publication, API polling, download and browser decoding are separate; this is not full browser canplay latency. The first file was published approximately 15 minutes after the GPU request, including cold provisioning work.

Browser playback was reviewed from preserved clips after scheduled GPU termination. This new-stack test did not separately generate spoken chat replies, post-transition host clips or English/Japanese audio. Public chat acceptance and unit coverage do not substitute for those generation tests. This is not final approval of product geometry, naturalness or lip sync.

## Fixes validated

An optional missing host-intro object caused S3 AccessDenied and an API 500 because the roles lacked bucket-list permission. Listing is now scoped to the deployment's own state bucket, and optional metadata is initialized. A deliberately missing object was retested successfully.

The verifier now retries bounded transient connection errors, 429 and 5xx, downloads media without putting signed URLs in subprocess errors, checks its hash and fully decodes audio/video. Deployment identity is persisted before provisioning and checked against later account/region changes.

The new destroy.py validates ownership, waits for termination, removes shutdown schedules/roles and GPU resources, deletes the stack and Lambda logs, and optionally deletes retained buckets with all versions and markers. It also handles terminated instances that EC2 has already retired. There are 117 passing unit/regression tests.

## Teardown

Eight sample MP4s and 212 request metadata files were preserved locally. Actual AWS checks confirmed complete=true, leftovers=[] and retainedBuckets=[]. The verification EC2/EBS/security group, Scheduler and termination role, stack, Lambda/API Gateway, CloudFront/OAC, dedicated roles/profile, Lambda logs and both buckets (including versions and markers) were removed. Existing production resources were outside the deletion plan. Repeating the teardown command succeeded without errors. The pre-existing B300 and the other baseline instance were rechecked and remained running.
