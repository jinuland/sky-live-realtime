"""Cleanup must never accept a different account, stack or project tag."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import Mock
from botocore.exceptions import ClientError

spec=importlib.util.spec_from_file_location('destroy',Path(__file__).resolve().parents[1]/'scripts/destroy.py')
destroy=importlib.util.module_from_spec(spec);spec.loader.exec_module(destroy)

class CleanupGuards(unittest.TestCase):
    def test_identity_accepts_same_deployment(self):
        destroy.validate_identity({'account':'test-account','stack':'test-stack'},'test-account','test-stack')
    def test_account_mismatch_rejected(self):
        with self.assertRaises(RuntimeError):destroy.validate_identity({'account':'another','stack':'test-stack'},'test-account','test-stack')
    def test_stack_mismatch_rejected(self):
        with self.assertRaises(RuntimeError):destroy.validate_identity({'account':'test-account','stack':'another'},'test-account','test-stack')
    def test_unrelated_or_untagged_instance_is_not_owned(self):
        self.assertFalse(destroy.owned({},'test-stack'))
        self.assertFalse(destroy.owned({'Tags':[{'Key':'Project','Value':'live-production'}]},'test-stack'))
        self.assertTrue(destroy.owned({'Tags':[{'Key':'Project','Value':'test-stack'}]},'test-stack'))
    def test_access_denied_is_not_treated_as_deleted(self):
        exc=ClientError({'Error':{'Code':'AccessDenied','Message':'denied'}},'GetRole')
        self.assertFalse(destroy.missing(exc))
    def test_inventory_rejects_different_bucket_before_ec2_or_mutation(self):
        session=Mock();cf=session.client.return_value
        cf.describe_stacks.return_value={'Stacks':[{'StackId':'test-stack-arn'}]}
        cf.get_paginator.return_value.paginate.return_value=[{'StackResourceSummaries':[{'LogicalResourceId':'StateBucket','PhysicalResourceId':'different-bucket','ResourceType':'AWS::S3::Bucket'}]}]
        with self.assertRaisesRegex(RuntimeError,'StateBucket'):
            destroy.inventory(session,{'stack':'test-stack','region':'test-region','account':'test-account','StateBucket':'expected-bucket'},Path('/unused'),[])
        session.client.assert_called_once_with('cloudformation',region_name='test-region')
        cf.delete_stack.assert_not_called()

class RetiredInstanceCleanup(unittest.TestCase):
    def test_shutdown_role_removed_even_after_ec2_forgets_terminated_instance(self):
        ec=Mock();ec.describe_instances.return_value={'Reservations':[]};ec.describe_volumes.return_value={'Volumes':[]}
        scheduler=Mock();scheduler.get_schedule.side_effect=ClientError({'Error':{'Code':'ResourceNotFoundException','Message':'expired'}},'GetSchedule')
        iam=Mock();iam.get_role.return_value={'Role':{'Tags':[{'Key':'Project','Value':'test-stack'}]}};iam.list_role_policies.return_value={'PolicyNames':['stop-one']}
        session=Mock();session.client.side_effect=lambda service,**kw: {'ec2':ec,'scheduler':scheduler,'iam':iam}[service]
        destroy.stop_workers(session,{'stack':'test-stack','gpus':{'test-region':{'instances':['worker-1'],'groups':[],'spotRequests':[]}}})
        ec.terminate_instances.assert_not_called()
        iam.delete_role_policy.assert_called_once_with(RoleName='sky-live-stop-worker-1',PolicyName='stop-one')
        iam.delete_role.assert_called_once_with(RoleName='sky-live-stop-worker-1')

if __name__=='__main__':unittest.main()
