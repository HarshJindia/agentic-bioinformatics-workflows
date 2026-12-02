"""Optional LangGraph orchestration over the same bounded engine."""
from typing import TypedDict
from workflow.agent import advance, initial_state
from workflow.models import RunState


class GraphState(TypedDict):
    run: RunState


def run_graph(request, planner):
    from langgraph.graph import StateGraph, START, END
    builder=StateGraph(GraphState)
    builder.add_node('step',lambda s:{'run':advance(s['run'].model_copy(deep=True),planner)})
    builder.add_edge(START,'step')
    builder.add_conditional_edges('step',lambda s:'again' if s['run'].status=='running' else 'done',
                                  {'again':'step','done':END})
    return builder.compile().invoke({'run':initial_state(request,planner)},
                                    config={'recursion_limit':request.max_steps+5})['run']
