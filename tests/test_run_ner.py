import pandas as pd
from pathlib import Path
from run_ner import process_file

def test_process_file(tmp_path):
    df = pd.DataFrame({'text': ['BRCA1 is linked to cancer', 'No entity here']})
    in_file = tmp_path / 'input.xlsx'
    out_file = tmp_path / 'output.xlsx'
    df.to_excel(in_file, index=False)
    resources = Path(__file__).parent.parent / 'resources'
    process_file(in_file, out_file, resources)
    assert out_file.exists()
