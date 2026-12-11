"""Optional missing S3 objects must return NoSuchKey instead of masked AccessDenied."""
import json
from pathlib import Path
import unittest

TEMPLATE=json.loads((Path(__file__).resolve().parents[1]/'infra/stack.json').read_text())

class StateBucketPermissions(unittest.TestCase):
    def test_api_can_distinguish_missing_optional_state(self):self.check_role('ApiRole')
    def test_worker_can_distinguish_missing_optional_state(self):self.check_role('GpuRole')
    def check_role(self,name):
        statements=[s for p in TEMPLATE['Resources'][name]['Properties']['Policies'] for s in p['PolicyDocument']['Statement']]
        bucket=[s for s in statements if 's3:ListBucket' in s.get('Action',[])]
        self.assertTrue(bucket,'Missing optional objects are 403 without ListBucket')
        self.assertTrue(all(s['Resource']=={'Fn::GetAtt':['StateBucket','Arn']} for s in bucket),'Bucket listing must be scoped to this deployment')
        object_access=[s for s in statements if 's3:GetObject' in s.get('Action',[])]
        self.assertTrue(all(s['Resource']=={'Fn::Sub':'${StateBucket.Arn}/live-studio/*'} for s in object_access))

if __name__=='__main__':unittest.main()
