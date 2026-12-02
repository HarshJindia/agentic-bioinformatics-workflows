"""Deterministic, allowlisted QC and sample-level statistics."""
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon


def inspect_table(table):
    required = {'sample', 'group', 'value'}
    if not required <= set(table.columns):
        return {'passed': False, 'errors': ['missing required columns']}
    numeric = pd.to_numeric(table.value, errors='coerce')
    missing = int((~np.isfinite(numeric)).sum())
    missing_keys = int(table[['sample','group']].isna().any(axis=1).sum())
    duplicates = int(table.duplicated(['sample','group']).sum())
    groups = sorted(table.group.dropna().astype(str).unique().tolist())
    complete = 0
    if not duplicates and not missing_keys and groups == ['A','B']:
        wide = table.assign(value=numeric).pivot(index='sample', columns='group', values='value')
        complete = int(wide.replace([np.inf,-np.inf], np.nan).dropna().shape[0])
    errors = []
    if missing: errors.append('nonfinite measurements')
    if missing_keys: errors.append('missing sample/group identifiers')
    if duplicates: errors.append('duplicate sample-group keys')
    if groups != ['A','B']: errors.append('expected exactly A and B groups')
    if complete < 3: errors.append('fewer than three complete pairs')
    return {'passed': not errors, 'rows': int(len(table)), 'groups': groups, 'nonfinite_values': missing,
            'duplicate_keys': duplicates, 'complete_pairs': complete, 'errors': errors}


def summarize_groups(table):
    if not inspect_table(table)['passed']: raise ValueError('QC must pass')
    rows=[]
    for group,d in table.groupby('group',sort=True):
        rows.append({'group': group, 'n': int(len(d)), 'mean': float(d.value.mean()),
                     'median': float(d.value.median()), 'sd': float(d.value.std(ddof=1))})
    return {'groups': rows}


def paired_comparison(table):
    if not inspect_table(table)['passed']: raise ValueError('QC must pass')
    x=table.pivot(index='sample',columns='group',values='value').dropna()
    difference=x.A-x.B
    p=1.0 if (difference==0).all() else float(wilcoxon(difference, alternative='two-sided').pvalue)
    return {'n_pairs':int(len(x)), 'comparison':'A minus B','mean_difference':float(difference.mean()),
            'median_difference':float(difference.median()), 'p_value':p,
            'method':'Wilcoxon signed-rank test; exploratory synthetic example'}


def summarize_distribution(table):
    """Optional descriptive diagnostic, independent of group mean summaries."""
    if not inspect_table(table)['passed']: raise ValueError('QC must pass')
    rows=[]
    for group,d in table.groupby('group',sort=True):
        q=d.value.quantile([.25,.5,.75])
        rows.append({'group':group,'q25':float(q.loc[.25]),'median':float(q.loc[.5]),'q75':float(q.loc[.75])})
    return {'groups':rows}


TOOLS={'inspect_table':inspect_table, 'summarize_groups':summarize_groups,
       'summarize_distribution':summarize_distribution,'paired_comparison':paired_comparison}
