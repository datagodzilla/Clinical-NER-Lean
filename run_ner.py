#!/usr/bin/env python3
"""Simple offline NER for Disease and Gene entities.
Reads input Excel, annotates `text` column, writes output Excel with annotations.
"""
import argparse
import re
import pandas as pd
from pathlib import Path
import sys
from typing import List
# use central config for default paths
try:
    from src.config import MODELS_DIR, DATA_DIR, DEFAULT_MODEL_MAPPING
except Exception:
    # fallback to local resources directory
    MODELS_DIR = Path(__file__).resolve().parent / 'models'
    DATA_DIR = Path(__file__).resolve().parent / 'data'
    DEFAULT_MODEL_MAPPING = {'alvaroalon2/biobert_diseases_ner': 'Disease',
                             'alvaroalon2/biobert_genetic_ner': 'Gene'}

def load_dictionary(path):
    terms = set()
    with open(path, encoding='utf-8') as f:
        for line in f:
            term = line.strip()
            if term:
                terms.add(term.lower())
    return terms

class SimpleNER:
    def __init__(self, disease_terms, gene_terms):
        self.diseases = disease_terms
        self.genes = gene_terms
        self.gene_pattern = re.compile(r"\b([A-Z0-9]{2,})\b")

    def annotate(self, text):
        if not isinstance(text, str):
            return []
        text_lower = text.lower()
        annotations = []
        matched_spans = []
        # dictionary matches (diseases) - find all occurrences
        for term in self.diseases:
            start = 0
            while True:
                idx = text_lower.find(term, start)
                if idx == -1:
                    break
                end = idx + len(term)
                # avoid overlapping duplicates
                if not any(s <= idx < e or s < end <= e for s, e in matched_spans):
                    annotations.append({
                        'label': 'DISEASE',
                        'text': text[idx:end],
                        'start': idx,
                        'end': end,
                    })
                    matched_spans.append((idx, end))
                start = end
        # simple gene heuristics: uppercase tokens matching known genes
        for m in self.gene_pattern.finditer(text):
            token = m.group(1)
            token_lower = token.lower()
            # check known genes by lowercase match
            if token_lower in self.genes or token in (g.upper() for g in self.genes):
                s = m.start(1)
                e = m.end(1)
                if not any(s <= s0 < e or s < e0 <= e for s0, e0 in matched_spans):
                    annotations.append({
                        'label': 'GENE',
                        'text': token,
                        'start': s,
                        'end': e,
                    })
                    matched_spans.append((s, e))
        return annotations


def process_file(input_path, output_path, resources_dir):
    df = pd.read_excel(input_path)
    if 'text' not in df.columns:
        raise ValueError("Input Excel must contain a 'text' column")
    disease_terms = load_dictionary(Path(resources_dir) / 'diseases.txt')
    gene_terms = load_dictionary(Path(resources_dir) / 'genes.txt')
    ner = SimpleNER(disease_terms, gene_terms)

    # attempt to load local HF token-classification pipelines for Disease/Gene
    hf_pipelines = {}
    try:
        from transformers import pipeline, AutoTokenizer, AutoModelForTokenClassification
        def load_local_pipeline(target):
            model_path = MODELS_DIR / target
            if not model_path.exists():
                return None
            # create a token-classification pipeline from local files only
            try:
                tokenizer = AutoTokenizer.from_pretrained(str(model_path), local_files_only=True)
                model = AutoModelForTokenClassification.from_pretrained(str(model_path), local_files_only=True)
                pipe = pipeline('token-classification', model=model, tokenizer=tokenizer, aggregation_strategy='simple')
                return pipe
            except Exception:
                return None

        # map targets (expecting mapping values like 'Disease' and 'Gene')
        inverse_map = {v: v for v in DEFAULT_MODEL_MAPPING.values()}
        for tgt in inverse_map.values():
            p = load_local_pipeline(tgt)
            if p is not None:
                hf_pipelines[tgt] = p
    except Exception:
        # transformers not installed or loading failed; continue with SimpleNER only
        hf_pipelines = {}
    results = []
    for idx, row in df.iterrows():
        text = row['text']
        annotations = []
        # if HF pipeline available for Disease/Gene, use it first
        if 'Disease' in hf_pipelines:
            try:
                ents = hf_pipelines['Disease'](str(text))
                for e in ents:
                    annotations.append({'label': 'DISEASE', 'text': e.get('word') or e.get('entity_group') or e.get('entity'), 'start': e.get('start'), 'end': e.get('end')})
            except Exception:
                pass
        if 'Gene' in hf_pipelines:
            try:
                ents = hf_pipelines['Gene'](str(text))
                for e in ents:
                    annotations.append({'label': 'GENE', 'text': e.get('word') or e.get('entity_group') or e.get('entity'), 'start': e.get('start'), 'end': e.get('end')})
            except Exception:
                pass
        # fall back to dictionary/heuristic NER (only add non-duplicates)
        fallback = ner.annotate(text)
        # add fallback annotations that don't overlap existing ones
        existing_spans = {(a['start'], a['end']) for a in annotations if 'start' in a and a['start'] is not None}
        for a in fallback:
            span = (a['start'], a['end'])
            if span not in existing_spans:
                annotations.append(a)
        results.append({'index': idx, 'text': text, 'annotations': annotations})
    # expand annotations into a flat DataFrame
    rows = []
    for item in results:
        idx = item['index']
        for a in item['annotations']:
            rows.append({
                'index': idx,
                'label': a['label'],
                'entity_text': a['text'],
                'start': a['start'],
                'end': a['end'],
            })
    out_df = pd.DataFrame(rows)
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='input', index=False)
        out_df.to_excel(writer, sheet_name='annotations', index=False)
    print(f'Wrote output to {output_path}')


def main():
    parser = argparse.ArgumentParser(description='Run lightweight offline NER for Disease and Gene')
    parser.add_argument('--input', '-i', required=True, help='Input Excel file (with column "text")')
    parser.add_argument('--output', '-o', required=True, help='Output Excel file')
    parser.add_argument('--resources', '-r', default=str(Path(__file__).resolve().parent / 'resources'), help='Resources directory path')
    parser.add_argument('--require-local-models', dest='require_local_models', action='store_true', help='Fail if mapped local model folders are missing')
    args = parser.parse_args()

    # use built-in SimpleNER and resources path
    resources_path = Path(args.resources)
    if not resources_path.exists():
        # try a resources directory under package root
        candidate = Path(__file__).resolve().parent / 'resources'
        if candidate.exists():
            resources_path = candidate

    # If requested, ensure mapped model folders exist before processing
    if args.require_local_models:
        missing = []
        for tgt in DEFAULT_MODEL_MAPPING.values():
            if not (MODELS_DIR / tgt).exists():
                missing.append(str(MODELS_DIR / tgt))
        if missing:
            raise FileNotFoundError(f'Required local model folders missing: {missing}. Prepare them with src/prepare_local_models.py')

    process_file(args.input, args.output, resources_path)

if __name__ == '__main__':
    main()
