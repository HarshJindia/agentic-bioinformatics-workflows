"""Fixed synthetic fixtures; no arbitrary file access or patient data."""
import pandas as pd


def load_dataset(dataset_id: str) -> pd.DataFrame:
    values_a = [2.4, 3.0, 2.8, 3.6, 2.9, 3.4]
    values_b = [1.9, 2.9, 2.4, 3.0, 2.5, 3.1]
    rows = [(f'S{i+1:02d}', group, val) for i, (a, b) in enumerate(zip(values_a, values_b))
            for group, val in [('A', a), ('B', b)]]
    table = pd.DataFrame(rows, columns=['sample', 'group', 'value'])
    if dataset_id == 'missing':
        table.loc[3, 'value'] = None
    elif dataset_id == 'duplicate':
        table = pd.concat([table, table.iloc[[0]]], ignore_index=True)
    elif dataset_id != 'complete':
        raise ValueError('Unknown synthetic dataset')
    return table
