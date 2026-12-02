import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock
import importlib.util
from fastapi.testclient import TestClient
from api import app
from evaluate import run_cases, ScriptedPlanner
from workflow.agent import run_agent
from workflow.models import Action, Request
from workflow.providers import DeterministicPlanner, OpenAIPlanner
from workflow.report import render_report


class AgentTests(unittest.TestCase):
    def test_policy_scenarios(self):
        results=run_cases();self.assertEqual(len(results),12);self.assertTrue(results.passed.all())

    def test_grounded_comparison(self):
        state=run_agent(Request(approve_comparison=True),DeterministicPlanner())
        self.assertEqual(state.status,'completed');r=state.outputs['paired_comparison']
        self.assertEqual(r['n_pairs'],6);self.assertAlmostEqual(r['mean_difference'],.3833333333333333)
        self.assertAlmostEqual(r['p_value'],.03125)
        self.assertIn('0.031250',render_report(state))

    def test_policy_denies_without_executing(self):
        state=run_agent(Request(),ScriptedPlanner([Action(tool='paired_comparison')]))
        self.assertEqual(state.status,'policy_violation');self.assertEqual(state.outputs,{})

    def test_provider_function_call_contract(self):
        client=MagicMock();client.responses.create.return_value=SimpleNamespace(output=[SimpleNamespace(type='function_call',name='inspect_table',arguments='{}')])
        p=OpenAIPlanner(model='test-model',client=client)
        self.assertEqual(p.choose({'task':'qc'},['inspect_table']).tool,'inspect_table')
        kw=client.responses.create.call_args.kwargs
        self.assertFalse(kw['store']);self.assertFalse(kw['parallel_tool_calls'])
        self.assertEqual([x['name'] for x in kw['tools']],['inspect_table'])
        self.assertFalse(kw['tools'][0]['parameters']['additionalProperties'])

    def test_provider_rejects_multiple_calls(self):
        client=MagicMock();call=SimpleNamespace(type='function_call',name='inspect_table',arguments='{}')
        client.responses.create.return_value=SimpleNamespace(output=[call,call])
        with self.assertRaises(ValueError):OpenAIPlanner(model='test-model',client=client).choose({},['inspect_table'])

    def test_api_contract_and_validation(self):
        client=TestClient(app)
        result=client.post('/run',json={'task':'paired','approve_comparison':False})
        self.assertEqual(result.status_code,200);self.assertEqual(result.json()['trace']['status'],'approval_required')
        self.assertEqual(client.post('/run',json={'dataset':'../file.csv'}).status_code,422)

    @unittest.skipUnless(importlib.util.find_spec('langgraph'),'Optional LangGraph dependency not installed')
    def test_optional_graph_matches_native(self):
        from workflow.langgraph_adapter import run_graph
        req=Request(approve_comparison=True)
        self.assertEqual(run_graph(req,DeterministicPlanner()).model_dump(),run_agent(req,DeterministicPlanner()).model_dump())


if __name__=='__main__':unittest.main()
