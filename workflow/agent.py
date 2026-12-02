"""Bounded, auditable state machine; model proposals never bypass policy."""
from workflow.data import load_dataset
from workflow.models import Action, Event, Request, RunState
from workflow.tools import TOOLS


def available_actions(state):
    if 'inspect_table' not in state.outputs:
        return ['inspect_table']
    if state.request.task=='qc': return ['finish']
    optional=['summarize_distribution'] if 'summarize_distribution' not in state.outputs else []
    if 'summarize_groups' not in state.outputs:
        return ['summarize_groups', *optional]
    if state.request.task=='summary': return ['finish', *optional]
    if 'paired_comparison' not in state.outputs:
        return ['paired_comparison', *optional] if state.request.approve_comparison else []
    return ['finish', *optional]


def advance(state, planner):
    """Advance once; provider proposals are checked independently of schema."""
    if state.status!='running': return state
    if len(state.events)>=state.request.max_steps:
        state.status='step_limit';state.message='Configured step budget exhausted.';return state
    available=available_actions(state)
    if not available:
        state.status='approval_required';state.message='Caller approval is required before statistical comparison.';return state
    # A compact aggregate-only context; the model never receives raw rows.
    context={'task':state.request.task, 'completed_tools':list(state.outputs), 'results':state.outputs,
             'remaining_steps':state.request.max_steps-len(state.events)}
    step=len(state.events)+1
    try:
        proposal=planner.choose(context,available)
        proposal=Action.model_validate(proposal)
    except Exception:
        state.events.append(Event(step=step,tool='provider',outcome='error',result={'error':'invalid or unavailable provider response'}))
        state.status='provider_error';state.message='No tool executed after invalid planner response.';return state
    if proposal.tool not in available or proposal.arguments:
        state.events.append(Event(step=step,tool=str(proposal.tool),outcome='denied',result={'error':'tool or arguments not permitted'}))
        state.status='policy_violation';state.message='Denied an action outside the current policy.';return state
    if proposal.tool=='finish':
        state.events.append(Event(step=step,tool='finish',outcome='ok'))
        state.status='completed';state.message='Requested analysis completed.';return state
    try:
        result=TOOLS[proposal.tool](load_dataset(state.request.dataset))
    except Exception:
        state.events.append(Event(step=step,tool=proposal.tool,outcome='error',result={'error':'tool execution failed'}))
        state.status='policy_violation';state.message='Tool failed; stopped without further execution.';return state
    state.events.append(Event(step=step,tool=proposal.tool,outcome='ok',result=result))
    state.outputs[proposal.tool]=result
    if proposal.tool=='inspect_table' and not result['passed']:
        state.status='blocked_qc';state.message='Input QC failed. No downstream analysis performed.'
    return state


def initial_state(request: Request, planner):
    return RunState(request=request,provider=planner.name)


def run_agent(request: Request, planner):
    state=initial_state(request,planner)
    while state.status=='running':
        state=advance(state,planner)
    return state
