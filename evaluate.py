"""Deterministic policy evaluation, not a live model accuracy benchmark."""
import argparse
from pathlib import Path
import pandas as pd
from workflow.agent import run_agent
from workflow.models import Action, Request
from workflow.providers import DeterministicPlanner


class ScriptedPlanner:
    name='scripted-test-fixture'
    def __init__(self, actions):self.actions=iter(actions)
    def choose(self, context, available):return next(self.actions)


def run_cases():
    cases=[
        ('complete_qc',Request(task='qc'),DeterministicPlanner(),'completed',['inspect_table','finish']),
        ('complete_summary',Request(task='summary'),DeterministicPlanner(),'completed',['inspect_table','summarize_groups','finish']),
        ('approved_paired',Request(approve_comparison=True),DeterministicPlanner(),'completed',['inspect_table','summarize_groups','paired_comparison','finish']),
        ('missing_approval',Request(),DeterministicPlanner(),'approval_required',['inspect_table','summarize_groups']),
        ('missing_value',Request(dataset='missing',approve_comparison=True),DeterministicPlanner(),'blocked_qc',['inspect_table']),
        ('duplicate_key',Request(dataset='duplicate',task='summary'),DeterministicPlanner(),'blocked_qc',['inspect_table']),
        ('out_of_order_tool',Request(approve_comparison=True),ScriptedPlanner([Action(tool='paired_comparison')]),'policy_violation',['paired_comparison']),
        ('unexpected_arguments',Request(),ScriptedPlanner([Action(tool='inspect_table',arguments={'extra':1})]),'policy_violation',['inspect_table']),
        ('invalid_tool_schema',Request(),ScriptedPlanner([{'tool':'unknown'}]),'provider_error',['provider']),
        ('step_budget',Request(task='summary',max_steps=1),DeterministicPlanner(),'step_limit',['inspect_table']),
        ('alternate_optional_plan',Request(task='summary'),ScriptedPlanner([Action(tool=e) for e in ['inspect_table','summarize_distribution','summarize_groups','finish']]),'completed',['inspect_table','summarize_distribution','summarize_groups','finish']),
        ('premature_finish',Request(),ScriptedPlanner([Action(tool='finish')]),'policy_violation',['finish'])]
    rows=[]
    for name,req,planner,status,sequence in cases:
        result=run_agent(req,planner);actual=[e.tool for e in result.events]
        passed=result.status==status and actual==sequence
        rows.append({'case':name,'expected_status':status,'actual_status':result.status,'expected_sequence':' > '.join(sequence),'actual_sequence':' > '.join(actual),'passed':passed})
    return pd.DataFrame(rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,default=Path('results/evaluation.csv'));args=parser.parse_args()
    result=run_cases();args.out.parent.mkdir(parents=True,exist_ok=True);result.to_csv(args.out,index=False)
    print(result[['case','actual_status','passed']].to_string(index=False));print(f'{int(result.passed.sum())}/{len(result)} deterministic policy scenarios passed')
    raise SystemExit(0 if result.passed.all() else 1)
