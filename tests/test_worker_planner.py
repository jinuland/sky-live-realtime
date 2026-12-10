"""Regression for the production empty-LLM-response outage, without loading CUDA."""
import ast
import json
from pathlib import Path
import unittest

class PlannerTests(unittest.TestCase):
    def setUp(self):
        path=Path("worker/worker.py")
        module=ast.parse(path.read_text())
        nodes=[node for node in module.body if isinstance(node,ast.FunctionDef) and node.name=="request_speech_plan"]
        self.namespace={"json":json}
        exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),"exec"),self.namespace)

    def call(self, responses):
        class Client:
            def __init__(self):
                self.responses=iter(responses)
                self.calls=0
            def converse(self, **kwargs):
                self.calls+=1
                return next(self.responses)
        client=Client()
        self.namespace["br"]=client
        result=self.namespace["request_speech_plan"]("model","system","prompt")
        return result,client.calls

    def response(self,text,reason="end_turn"):
        return {"stopReason":reason,"output":{"message":{"content":[{"text":text}]}}}

    def test_empty_first_response_retries_and_returns_valid_second(self):
        result,calls=self.call([self.response(""),self.response('Here is the JSON: {"speech":"제품을 보여드릴게요."}')])
        self.assertEqual(result["speech"],"제품을 보여드릴게요.")
        self.assertEqual(calls,2)

    def test_malformed_responses_request_fallback_instead_of_raising(self):
        result,calls=self.call([self.response("{"),self.response('{"speech":""}')])
        self.assertIsNone(result)
        self.assertEqual(calls,2)

    def test_filtered_response_ends_retry(self):
        result,calls=self.call([self.response("","content_filtered")])
        self.assertIsNone(result)
        self.assertEqual(calls,1)
