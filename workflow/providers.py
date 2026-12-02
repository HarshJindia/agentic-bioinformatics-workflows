"""Deterministic test planner and optional OpenAI Responses function calling."""
import json
import os
from typing import Protocol
from workflow.models import Action


class Planner(Protocol):
    name: str
    def choose(self, context: dict, available: list[str]) -> Action: ...


class DeterministicPlanner:
    """Offline policy fixture, not an LLM; avoids API calls in tests and demos."""
    name='deterministic-mock'
    def choose(self, context, available):
        return Action(tool=available[0])


DESCRIPTIONS={
    'inspect_table':'Inspect synthetic table completeness, duplicate keys, and matched sample coverage.',
    'summarize_groups':'Compute descriptive group-level summaries after QC.',
    'summarize_distribution':'Optional diagnostic: compute group-specific quartiles after QC.',
    'paired_comparison':'Compute a paired sample-level comparison only when caller approval exists.',
    'finish':'End the workflow and render a deterministic report from computed evidence.'}


class OpenAIPlanner:
    name='openai-function-calling'
    def __init__(self, model=None, client=None):
        self.model=model or os.getenv('OPENAI_MODEL')
        if not self.model: raise ValueError('Set OPENAI_MODEL explicitly')
        if client is None:
            from openai import OpenAI
            client=OpenAI(timeout=30.0,max_retries=0)
        self.client=client

    def choose(self, context, available):
        # Only currently permitted no-argument functions are exposed. No raw
        # rows, filesystem paths, credentials, or user-supplied instructions.
        tools=[{'type':'function','name':name,'description':DESCRIPTIONS[name],
                'parameters':{'type':'object','properties':{},'required':[],
                              'additionalProperties':False},'strict':True}
               for name in available]
        response=self.client.responses.create(model=self.model,store=False,
            input=[{'role':'system','content':'Choose exactly one offered function based on the supplied synthetic analysis state. Do not invent results.'},
                   {'role':'user','content':json.dumps(context,allow_nan=False)}],
            tools=tools,tool_choice='required',parallel_tool_calls=False)
        calls=[item for item in response.output if item.type=='function_call']
        if len(calls)!=1: raise ValueError('Expected exactly one function call')
        parsed=json.loads(calls[0].arguments)
        return Action(tool=calls[0].name,arguments=parsed)
