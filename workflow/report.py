"""Render a grounded report directly from computed tool outputs."""


def render_report(state):
    lines=['# Synthetic analysis report','',f'**Status:** {state.status}',f'**Planner:** {state.provider}','',state.message,'',
           'All measurements are simulated. This report is not a biological or clinical conclusion.','']
    for event in state.events:
        if event.outcome!='ok' or event.tool=='finish': continue
        r=event.result
        lines += [f'## {event.tool.replace("_", " ").title()} (tool step {event.step})','']
        if event.tool=='inspect_table':
            lines += [f'QC passed: {r["passed"]}.', f'Records: {r["rows"]}; complete biological-sample pairs: {r["complete_pairs"]}; duplicate keys: {r["duplicate_keys"]}; nonfinite values: {r["nonfinite_values"]}.']
            if r['errors']: lines += ['Errors: '+', '.join(r['errors'])+'.']
        elif event.tool=='summarize_groups':
            lines += ['| Group | n | Mean | Median | SD |','| --- | ---: | ---: | ---: | ---: |']
            lines += [f'| {x["group"]} | {x["n"]} | {x["mean"]:.3f} | {x["median"]:.3f} | {x["sd"]:.3f} |' for x in r['groups']]
        elif event.tool=='summarize_distribution':
            lines += ['| Group | Q25 | Median | Q75 |','| --- | ---: | ---: | ---: |']
            lines += [f'| {x["group"]} | {x["q25"]:.3f} | {x["median"]:.3f} | {x["q75"]:.3f} |' for x in r['groups']]
        elif event.tool=='paired_comparison':
            lines += [f'{r["n_pairs"]} paired samples; mean A−B = {r["mean_difference"]:.3f}; median A−B = {r["median_difference"]:.3f}; two-sided p = {r["p_value"]:.6f}.',r['method']+'.']
        lines+=['']
    return '\n'.join(lines)+'\n'
