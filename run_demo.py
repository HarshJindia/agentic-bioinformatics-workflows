import argparse
import json
from pathlib import Path
from workflow.agent import run_agent
from workflow.models import Request
from workflow.providers import DeterministicPlanner, OpenAIPlanner
from workflow.report import render_report


def main():
    parser=argparse.ArgumentParser(description='Run a bounded agent over a fixed synthetic dataset.')
    parser.add_argument('--dataset',choices=['complete','missing','duplicate'],default='complete')
    parser.add_argument('--task',choices=['qc','summary','paired'],default='paired')
    parser.add_argument('--approve-comparison',action='store_true')
    parser.add_argument('--provider',choices=['mock','openai'],default='mock')
    parser.add_argument('--engine',choices=['native','langgraph'],default='native')
    parser.add_argument('--out',type=Path,default=Path('results/demo'))
    args=parser.parse_args()
    req=Request(dataset=args.dataset,task=args.task,approve_comparison=args.approve_comparison)
    planner=DeterministicPlanner() if args.provider=='mock' else OpenAIPlanner()
    if args.engine=='langgraph':
        from workflow.langgraph_adapter import run_graph
        state=run_graph(req,planner)
    else: state=run_agent(req,planner)
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/'trace.json').write_text(json.dumps(state.model_dump(mode='json'),indent=2,allow_nan=False)+'\n')
    report=render_report(state);(args.out/'report.md').write_text(report,encoding='utf-8');print(report)


if __name__=='__main__':main()
