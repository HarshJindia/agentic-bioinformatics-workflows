"""Local demonstration API. No live LLM or arbitrary input files exposed."""
from fastapi import FastAPI
from workflow.models import Request
from workflow.providers import DeterministicPlanner
from workflow.agent import run_agent
from workflow.report import render_report

app=FastAPI(title='Bounded scientific workflow agent',version='0.1.0')


@app.get('/health')
def health():return {'status':'ok','provider':'deterministic-mock'}


@app.post('/run')
def run(request: Request):
    state=run_agent(request,DeterministicPlanner())
    return {'trace':state.model_dump(mode='json'),'report':render_report(state)}
