#!/usr/bin/env python3
"""
Bio-NER Streamlit Visualization App
===================================

A comprehensive Streamlit application for visualizing biomedical named entity recognition
using the librairy/bio-ner package with specialized models for diseases, chemicals, and genetics.

Features:
- Multi-domain NER (diseases, chemicals, genetics)
- Interactive text input and file upload
- Real-time entity visualization
- Model performance metrics
- Export capabilities

Author: RareDisease Gene Entity Prediction Project
Date: September 11, 2025
"""

import streamlit as st
import pandas as pd
PLOTLY_AVAILABLE = False
px = None
go = None
make_subplots = None
import json
import io
import sys
import os
from datetime import datetime
import base64
import numpy as np
from tqdm import tqdm

# Add the bio-ner package to the path
current_dir = os.path.dirname(os.path.abspath(__file__))
bio_ner_root = os.path.dirname(current_dir)
sys.path.append(bio_ner_root)

# Set SOLR_URL to match the web interface configuration
# This ensures normalization works properly with the online database
if 'SOLR_URL' not in os.environ:
    os.environ['SOLR_URL'] = 'http://librairy.linkeddata.es/solr/'

# Add bio-ner package to Python path
import sys
import os
bio_ner_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'packages', 'bio-ner')
if bio_ner_path not in sys.path:
    sys.path.insert(0, bio_ner_path)

# Also try the user's known local checkout path to avoid copying the package
user_bioner_path = '/Users/Wolverine/Educative.io/GitHub/RareDisease_Gene_Entity_Prediction/packages/bio-ner'
if os.path.isdir(user_bioner_path) and user_bioner_path not in sys.path:
    sys.path.insert(0, user_bioner_path)

# Import bio-ner components
try:
    from bionlp.processors import DiseaseProcessor, ChemicalProcessor, GeneProcessor
    from bionlp import nlp, disease_service, chemical_service, genetic_service
    BIONLP_AVAILABLE = True
except ImportError as e:
    st.warning("Bio-NER package not available. The app will fall back to the local /ner API if available.")
    st.info(f"Error details: {e}")
    st.info(f"To install or provide the package, place it at: {bio_ner_path} or pip-install the package if available.")
    st.markdown("- Clone example: `git clone https://github.com/librairy/bio-ner.git packages/bio-ner`")
    st.markdown("- Or install in your env if a wheel/pip package is available")
    BIONLP_AVAILABLE = False

# Page configuration
st.set_page_config(
    page_title="Bio-NER Entity Visualizer",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling and readable dark theme
st.markdown("""
<style>
    /* Core app dark theme with better contrast */
    .stApp {
        background-color: #0e1117 !important;
        color: #fafafa !important;
    }
    
    /* Main content area */
    .main .block-container {
        background-color: #0e1117 !important;
        color: #fafafa !important;
    }
    
    /* Sidebar styling */
    .css-1d391kg {
        background-color: #262730 !important;
    }
    
    /* Text elements */
    .stMarkdown, .stText {
        color: #fafafa !important;
    }
    
    /* Headers */
    h1, h2, h3, h4, h5, h6 {
        color: #fafafa !important;
    }
    
    /* Entity highlighting with better contrast */
    .entity-disease { 
        background-color: #ff9800 !important; 
        color: #000000 !important; 
        padding: 2px 6px; 
        border-radius: 3px; 
        margin: 2px; 
        font-weight: bold;
    }
    .entity-chemical { 
        background-color: #4caf50 !important; 
        color: #ffffff !important; 
        padding: 2px 6px; 
        border-radius: 3px; 
        margin: 2px; 
        font-weight: bold;
    }
    .entity-genetic { 
        background-color: #f44336 !important; 
        color: #ffffff !important; 
        padding: 2px 6px; 
        border-radius: 3px; 
        margin: 2px; 
        font-weight: bold;
    }
    
    /* Input fields */
    .stTextInput > div > div > input {
        background-color: #262730 !important;
        color: #fafafa !important;
        border: 1px solid #4a4a4a !important;
    }
    
    .stTextArea > div > div > textarea {
        background-color: #262730 !important;
        color: #fafafa !important;
        border: 1px solid #4a4a4a !important;
    }
    
    /* Select boxes */
    .stSelectbox > div > div {
        background-color: #262730 !important;
        color: #fafafa !important;
        border: 1px solid #4a4a4a !important;
    }
    
    /* Dataframes */
    .stDataFrame {
        background-color: #262730 !important;
        color: #fafafa !important;
    }
    
    /* Metric cards */
    .metric-card { 
        background-color: #262730 !important; 
        padding: 1rem; 
        border-radius: 0.5rem; 
        border-left: 4px solid #ff6b6b;
        margin: 0.5rem 0;
        color: #fafafa !important;
    }
    
    /* Buttons */
    .stButton > button {
        background-color: #262730 !important;
        color: #fafafa !important;
        border: 1px solid #4a4a4a !important;
    }
    
    .stButton > button:hover {
        background-color: #3a3a3a !important;
        color: #ffffff !important;
        border: 1px solid #6a6a6a !important;
    }
    
    /* File uploader */
    .stFileUploader {
        background-color: #262730 !important;
        color: #fafafa !important;
    }
    
    /* Progress bars */
    .stProgress > div > div {
        background-color: #4caf50 !important;
    }
    
    /* Success/Error messages */
    .stSuccess {
        background-color: #1e3a1e !important;
        color: #90ee90 !important;
    }
    
    .stError {
        background-color: #3a1e1e !important;
        color: #ffb3b3 !important;
    }
    
    .stWarning {
        background-color: #3a3a1e !important;
        color: #ffeb3b !important;
    }
    
    /* Enhanced Tab styling with larger fonts and dividers */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px !important;
        background-color: #262730 !important;
        border-radius: 8px !important;
        padding: 8px !important;
        margin: 10px 0 !important;
    }
    
    .stTabs [data-baseweb="tab"] {
        background-color: #1e1e1e !important;
        color: #fafafa !important;
        font-size: 16px !important;
        font-weight: 600 !important;
        padding: 12px 20px !important;
        border-radius: 6px !important;
        border: 2px solid #404040 !important;
        border-right: 3px solid #666666 !important;
        margin-right: 4px !important;
        transition: all 0.3s ease !important;
        min-width: 140px !important;
        text-align: center !important;
    }
    
    .stTabs [data-baseweb="tab"]:hover {
        background-color: #333333 !important;
        border-color: #ff6b6b !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 4px 8px rgba(255, 107, 107, 0.3) !important;
    }
    
    .stTabs [aria-selected="true"] {
        background-color: #ff6b6b !important;
        color: #ffffff !important;
        border-color: #ff4757 !important;
        box-shadow: 0 6px 12px rgba(255, 107, 107, 0.4) !important;
        transform: translateY(-3px) !important;
        font-weight: 700 !important;
    }
    
    /* Enhanced button styling - red/pink theme for ALL Streamlit buttons */
    .analyze-button,
    div.stButton > button[data-testid="baseButton-primary"],
    div.stButton > button[data-testid="baseButton-secondary"],
    div.stButton > button,
    .stDownloadButton > button,
    button[data-testid="baseButton-primary"],
    button[data-testid="baseButton-secondary"],
    .stSelectbox > div > div > button,
    .stMultiSelect > div > div > button,
    .element-container button,
    .stForm button,
    .stFileUploader button {
        background: linear-gradient(135deg, #ff6b6b, #ff4757) !important;
        color: white !important;
        font-size: 16px !important;
        font-weight: 700 !important;
        padding: 12px 24px !important;
        border: none !important;
        border-radius: 8px !important;
        cursor: pointer !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 12px rgba(255, 107, 107, 0.3) !important;
        text-transform: uppercase !important;
        letter-spacing: 1px !important;
        margin: 10px 5px !important;
        min-width: 150px !important;
    }
    
    .analyze-button:hover,
    div.stButton > button[data-testid="baseButton-primary"]:hover,
    div.stButton > button[data-testid="baseButton-secondary"]:hover,
    div.stButton > button:hover,
    .stDownloadButton > button:hover,
    button[data-testid="baseButton-primary"]:hover,
    button[data-testid="baseButton-secondary"]:hover,
    .stSelectbox > div > div > button:hover,
    .stMultiSelect > div > div > button:hover,
    .element-container button:hover,
    .stForm button:hover,
    .stFileUploader button:hover {
        background: linear-gradient(135deg, #ff4757, #ff3838) !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 16px rgba(255, 107, 107, 0.5) !important;
    }
    
    .analyze-button:active,
    div.stButton > button[data-testid="baseButton-primary"]:active,
    div.stButton > button[data-testid="baseButton-secondary"]:active,
    div.stButton > button:active,
    .stDownloadButton > button:active,
    button[data-testid="baseButton-primary"]:active,
    button[data-testid="baseButton-secondary"]:active,
    .stSelectbox > div > div > button:active,
    .stMultiSelect > div > div > button:active,
    .element-container button:active,
    .stForm button:active,
    .stFileUploader button:active {
        transform: translateY(0) !important;
        box-shadow: 0 2px 8px rgba(255, 107, 107, 0.4) !important;
    }
    
    /* Special styling for download buttons */
    .stDownloadButton > button {
        background: linear-gradient(135deg, #e91e63, #c2185b) !important;
        font-size: 14px !important;
        min-width: 200px !important;
        text-transform: none !important;
        letter-spacing: 0.5px !important;
    }
    
    .stDownloadButton > button:hover {
        background: linear-gradient(135deg, #c2185b, #ad1457) !important;
    }
    
    /* Sidebar button styling */
    .css-1d391kg button,
    .stSidebar button {
        background: linear-gradient(135deg, #ff6b6b, #ff4757) !important;
        color: white !important;
        border: none !important;
        border-radius: 6px !important;
        padding: 8px 16px !important;
        font-weight: 600 !important;
        transition: all 0.3s ease !important;
    }
    
    .css-1d391kg button:hover,
    .stSidebar button:hover {
        background: linear-gradient(135deg, #ff4757, #ff3838) !important;
        transform: translateY(-1px) !important;
    }
</style>
""", unsafe_allow_html=True)

def convert_numpy_types(obj):
    """Convert numpy types to Python native types for JSON serialization."""
    if isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, dict):
        return {key: convert_numpy_types(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy_types(item) for item in obj]
    else:
        return obj

def normalize_cui_value(cui_value):
    """Normalize CUI values to handle mixed list and non-list types."""
    if cui_value is None:
        return 'N/A'
    elif isinstance(cui_value, list):
        if len(cui_value) == 0:
            return 'N/A'
        elif len(cui_value) == 1:
            return str(cui_value[0]) if cui_value[0] is not None else 'N/A'
        else:
            # Multiple CUIs - join them with semicolon
            return '; '.join([str(c) for c in cui_value if c is not None])
    elif isinstance(cui_value, str):
        return cui_value if cui_value.strip() else 'N/A'
    else:
        return str(cui_value)

def normalize_medical_code_value(code_value):
    """Normalize medical code values to handle mixed list and non-list types."""
    if code_value is None:
        return 'N/A'
    elif isinstance(code_value, list):
        if len(code_value) == 0:
            return 'N/A'
        elif len(code_value) == 1:
            return str(code_value[0]) if code_value[0] is not None else 'N/A'
        else:
            # Multiple codes - join them with semicolon
            return '; '.join([str(c) for c in code_value if c is not None])
    elif isinstance(code_value, str):
        return code_value if code_value.strip() else 'N/A'
    else:
        return str(code_value)

def create_normalized_disease_terms(entities):
    """Create normalized terms table specifically for disease entities."""
    disease_entities = [e for e in entities if e.get('category') == 'DISEASE']
    normalized_data = []
    
    for entity in disease_entities:
        # Only include entities that have normalization data
        if entity.get('found_term') or entity.get('cui') or entity.get('mesh_id') or entity.get('ICD10_id'):
            # Collect disease-specific IDs
            other_ids = []
            if entity.get('omim_id'):
                other_ids.append(f"OMIM: {normalize_medical_code_value(entity.get('omim_id'))}")
            if entity.get('snomed_id'):
                other_ids.append(f"SNOMED: {normalize_medical_code_value(entity.get('snomed_id'))}")
            if entity.get('do_id'):
                other_ids.append(f"DO: {normalize_medical_code_value(entity.get('do_id'))}")
            if entity.get('hpo_id'):
                other_ids.append(f"HPO: {normalize_medical_code_value(entity.get('hpo_id'))}")
            
            normalized_data.append({
                'Record': f"Record {entity.get('index', 'Unknown')}",
                'Term': entity.get('word', ''),
                'Found Term': entity.get('found_term', entity.get('word', '')),
                'Mesh ID': normalize_medical_code_value(entity.get('mesh_id')),
                'CUI': normalize_cui_value(entity.get('cui')),
                'ICD10': normalize_medical_code_value(entity.get('ICD10_id')),
                'Other Ids': '; '.join(other_ids) if other_ids else 'N/A',
                'Semantic Type': entity.get('semantic_type', 'Disease'),
                'Confidence': f"{entity.get('score', 0):.3f}"
            })
    
    return normalized_data

def create_normalized_chemical_terms(entities):
    """Create normalized terms table specifically for chemical entities."""
    chemical_entities = [e for e in entities if e.get('category') == 'CHEMICAL']
    normalized_data = []
    
    for entity in chemical_entities:
        # Only include entities that have normalization data
        if entity.get('found_term') or entity.get('cui') or entity.get('mesh_id') or entity.get('chebi_id'):
            # Collect chemical-specific IDs
            other_ids = []
            if entity.get('chebi_id'):
                other_ids.append(f"ChEBI: {normalize_medical_code_value(entity.get('chebi_id'))}")
            if entity.get('pubchem_id'):
                other_ids.append(f"PubChem: {normalize_medical_code_value(entity.get('pubchem_id'))}")
            if entity.get('drugbank_id'):
                other_ids.append(f"DrugBank: {normalize_medical_code_value(entity.get('drugbank_id'))}")
            if entity.get('cas_id'):
                other_ids.append(f"CAS: {normalize_medical_code_value(entity.get('cas_id'))}")
            
            normalized_data.append({
                'Record': f"Record {entity.get('index', 'Unknown')}",
                'Term': entity.get('word', ''),
                'Found Term': entity.get('found_term', entity.get('word', '')),
                'Mesh ID': normalize_medical_code_value(entity.get('mesh_id')),
                'CUI': normalize_cui_value(entity.get('cui')),
                'ICD10': normalize_medical_code_value(entity.get('ICD10_id')),
                'Other Ids': '; '.join(other_ids) if other_ids else 'N/A',
                'Semantic Type': entity.get('semantic_type', 'Chemical'),
                'Confidence': f"{entity.get('score', 0):.3f}"
            })
    
    return normalized_data

def create_normalized_genetic_terms(entities):
    """Create normalized terms table specifically for genetic entities."""
    genetic_entities = [e for e in entities if e.get('category') == 'GENETIC']
    normalized_data = []
    
    for entity in genetic_entities:
        # Only include entities that have normalization data
        if entity.get('found_term') or entity.get('gene_id') or entity.get('cui') or entity.get('mesh_id'):
            # Collect genetic-specific IDs
            other_ids = []
            if entity.get('gene_id'):
                other_ids.append(f"Gene ID: {normalize_medical_code_value(entity.get('gene_id'))}")
            if entity.get('uniprot_id'):
                other_ids.append(f"UniProt: {normalize_medical_code_value(entity.get('uniprot_id'))}")
            if entity.get('ensembl_id'):
                other_ids.append(f"Ensembl: {normalize_medical_code_value(entity.get('ensembl_id'))}")
            if entity.get('hgnc_id'):
                other_ids.append(f"HGNC: {normalize_medical_code_value(entity.get('hgnc_id'))}")
            
            normalized_data.append({
                'Record': f"Record {entity.get('index', 'Unknown')}",
                'Term': entity.get('word', ''),
                'Found Term': entity.get('found_term', entity.get('word', '')),
                'Mesh ID': normalize_medical_code_value(entity.get('mesh_id')),
                'CUI': normalize_cui_value(entity.get('cui')),
                'ICD10': normalize_medical_code_value(entity.get('ICD10_id')),
                'Other Ids': '; '.join(other_ids) if other_ids else 'N/A',
                'Semantic Type': entity.get('semantic_type', 'Genetic'),
                'Confidence': f"{entity.get('score', 0):.3f}"
            })
    
    return normalized_data

def create_normalized_covid19_terms(entities):
    """Create normalized terms table specifically for COVID-19 related entities."""
    # Look for COVID-19 related terms in any category
    covid_entities = []
    covid_keywords = ['covid', 'coronavirus', 'sars-cov-2', 'sars-cov', 'pandemic', 'spike protein', 'ace2', 'cytokine storm']
    
    for entity in entities:
        entity_text = entity.get('word', '').lower()
        found_term = entity.get('found_term', '').lower()
        if any(keyword in entity_text or keyword in found_term for keyword in covid_keywords):
            covid_entities.append(entity)
    
    normalized_data = []
    
    for entity in covid_entities:
        # Collect COVID-19 specific IDs
        other_ids = []
        if entity.get('gene_id'):
            other_ids.append(f"Gene ID: {normalize_medical_code_value(entity.get('gene_id'))}")
        if entity.get('chebi_id'):
            other_ids.append(f"ChEBI: {normalize_medical_code_value(entity.get('chebi_id'))}")
        if entity.get('omim_id'):
            other_ids.append(f"OMIM: {normalize_medical_code_value(entity.get('omim_id'))}")
        if entity.get('uniprot_id'):
            other_ids.append(f"UniProt: {normalize_medical_code_value(entity.get('uniprot_id'))}")
        
        normalized_data.append({
            'Record': f"Record {entity.get('index', 'Unknown')}",
            'Term': entity.get('word', ''),
            'Found Term': entity.get('found_term', entity.get('word', '')),
            'Mesh ID': normalize_medical_code_value(entity.get('mesh_id')),
            'CUI': normalize_cui_value(entity.get('cui')),
            'ICD10': normalize_medical_code_value(entity.get('ICD10_id')),
            'Other Ids': '; '.join(other_ids) if other_ids else 'N/A',
            'Semantic Type': entity.get('semantic_type', f"COVID-19 ({entity.get('category', 'Related')})"),
            'Confidence': f"{entity.get('score', 0):.3f}"
        })
    
    return normalized_data

def create_json_export_data(entities):
    """Create comprehensive JSON export data with all normalized terms organized by entity type."""
    export_data = {
        'timestamp': datetime.now().isoformat(),
        'total_entities': len(entities),
        'summary': {
            'disease_count': len([e for e in entities if e.get('category') == 'DISEASE']),
            'chemical_count': len([e for e in entities if e.get('category') == 'CHEMICAL']),
            'genetic_count': len([e for e in entities if e.get('category') == 'GENETIC']),
            'covid19_count': len(create_normalized_covid19_terms(entities))
        },
        'normalized_terms': {
            'diseases': create_normalized_disease_terms(entities),
            'chemicals': create_normalized_chemical_terms(entities),
            'genetic': create_normalized_genetic_terms(entities),
            'covid19': create_normalized_covid19_terms(entities)
        },
        'raw_entities': convert_numpy_types(entities)
    }
    
    return export_data

def segment_text_into_records(text):
    """
    Intelligently segment uploaded text into individual records for processing.
    
    This function handles various text formats:
    - Line-by-line records (each line is a separate record)
    - Paragraph-based records (separated by double newlines)
    - Structured records (with clear delimiters)
    """
    # Clean up the text
    text = text.strip()
    if not text:
        return []
    
    # Strategy 1: Check for structured delimiters (common in datasets)
    structured_delimiters = ['---', '===', '***', '|||', '###']
    for delimiter in structured_delimiters:
        if delimiter in text:
            records = [record.strip() for record in text.split(delimiter) if record.strip()]
            if len(records) > 1:
                return records
    
    # Strategy 2: Check for paragraph separation (double newlines)
    paragraph_records = [para.strip() for para in text.split('\n\n') if para.strip()]
    if len(paragraph_records) > 1:
        # Only use paragraph separation if paragraphs are substantial (>50 chars each)
        substantial_paragraphs = [para for para in paragraph_records if len(para) > 50]
        if len(substantial_paragraphs) > 1:
            return paragraph_records
    
    # Strategy 3: Line-by-line processing (for files with one record per line)
    line_records = [line.strip() for line in text.split('\n') if line.strip()]
    if len(line_records) > 1:
        # Only use line separation if lines are substantial (>30 chars each)
        substantial_lines = [line for line in line_records if len(line) > 30]
        if len(substantial_lines) > 1:
            return line_records
    
    # Strategy 4: Sentence-based splitting for very long texts (>2000 chars)
    if len(text) > 2000:
        # Split by sentence endings, but keep sentences together in chunks
        import re
        sentences = re.split(r'(?<=[.!?])\s+', text)
        if len(sentences) > 3:
            # Group sentences into chunks of 2-3 sentences each
            records = []
            current_chunk = ""
            for i, sentence in enumerate(sentences):
                current_chunk += sentence + " "
                if (i + 1) % 3 == 0 or i == len(sentences) - 1:
                    if current_chunk.strip():
                        records.append(current_chunk.strip())
                    current_chunk = ""
            if len(records) > 1:
                return records
    
    # Default: Return as single record if no clear segmentation is found
    return [text]

def process_multiple_text_records(text_records, use_disease=True, use_chemical=True, use_genetic=True):
    """
    Process multiple text records and return aggregated results with record tracking.
    Includes progress bar for better user experience.
    """
    all_entities = []
    record_info = []
    
    # Create progress containers for Streamlit
    progress_container = st.container()
    with progress_container:
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # Filter out empty records first
        valid_records = [(i, record) for i, record in enumerate(text_records) if record.strip()]
        total_records = len(valid_records)
        
        status_text.text(f"Processing {total_records} text records...")
        
        for processed_count, (original_index, record) in enumerate(valid_records):
            # Update progress
            progress_percentage = (processed_count + 1) / total_records
            progress_bar.progress(progress_percentage)
            status_text.text(f"Processing record {processed_count + 1} of {total_records} ({progress_percentage:.0%})")
            
            # Process this record
            entities = process_text_with_bioner(
                record, 
                use_disease=use_disease,
                use_chemical=use_chemical, 
                use_genetic=use_genetic
            )
            
            # Add record information to each entity
            for entity in entities:
                entity['index'] = original_index + 1
                entity['record_text'] = record[:100] + "..." if len(record) > 100 else record
                all_entities.append(entity)
            
            record_info.append({
                'index': original_index + 1,
                'text': record[:200] + "..." if len(record) > 200 else record,
                'entity_count': len(entities),
                'char_count': len(record)
            })
        
        # Final status update
        progress_bar.progress(1.0)
        status_text.text(f"✅ Completed processing {total_records} records! Found {len(all_entities)} entities total.")
    
    return all_entities, record_info

def process_excel_file(uploaded_file):
    """
    Process Excel file to extract text records from 'index' and 'text' columns.
    
    Args:
        uploaded_file: Streamlit uploaded file object
        
    Returns:
        tuple: (text_records, excel_info) where text_records is list of texts and 
               excel_info contains metadata about the Excel processing
    """
    try:
        # Read Excel file using pandas
        df = pd.read_excel(uploaded_file)
        
        # Make column names case-insensitive by creating a mapping
        column_mapping = {}
        for col in df.columns:
            col_lower = col.lower()
            if 'index' in col_lower:
                column_mapping['index'] = col
            elif 'text' in col_lower:
                column_mapping['text'] = col
        
        # Check if we found the required columns
        if 'index' not in column_mapping:
            # If no index column, create one
            df['Row_Index'] = range(1, len(df) + 1)
            column_mapping['index'] = 'Row_Index'
        
        if 'text' not in column_mapping:
            raise ValueError("No 'text' column found in Excel file. Please ensure your Excel file has a column containing 'text' in the name (case-insensitive).")
        
        index_col = column_mapping['index']
        text_col = column_mapping['text']
        
        # Extract text records, filtering out empty/null values
        text_records = []
        valid_records = []
        
        for idx, row in df.iterrows():
            text_content = row[text_col]
            index_value = row[index_col]
            
            # Skip empty or null text entries
            if pd.isna(text_content) or str(text_content).strip() == '':
                continue
                
            text_content = str(text_content).strip()
            if len(text_content) > 10:  # Only include substantial text entries
                text_records.append(text_content)
                valid_records.append({
                    'excel_index': index_value,
                    'row_number': idx + 1,
                    'text_length': len(text_content),
                    'text_preview': text_content[:100] + "..." if len(text_content) > 100 else text_content
                })
        
        excel_info = {
            'total_rows': len(df),
            'valid_text_records': len(text_records),
            'columns_found': list(df.columns),
            'index_column': index_col,
            'text_column': text_col,
            'skipped_rows': len(df) - len(text_records),
            'record_details': valid_records
        }
        
        return text_records, excel_info
        
    except Exception as e:
        raise Exception(f"Error processing Excel file: {str(e)}")

@st.cache_data
def process_text_with_bioner(text, use_disease=True, use_chemical=True, use_genetic=True):
    """Process text by calling the local `/ner` API, mapping outputs into the app schema.

    If the API call fails, fall back to the original `bionlp` processing implemented earlier.
    """
    # Try remote/local API first
    try:
        import requests
        payload = {'text': text}
        resp = requests.post('http://localhost:5001/ner', json=payload, timeout=5)
        resp.raise_for_status()
        results = resp.json() or []

        mapped = []
        for r in results:
            try:
                cat = r.get('entity_group') or r.get('category') or r.get('label')
                if not cat:
                    continue
                cat_up = str(cat).upper()
                # Filter by requested types
                if (cat_up == 'DISEASE' and not use_disease) or (cat_up == 'CHEMICAL' and not use_chemical) or (cat_up in ('GENE','GENETIC') and not use_genetic):
                    continue

                color = '#ff9800' if cat_up == 'DISEASE' else ('#4caf50' if cat_up == 'CHEMICAL' else ('#f44336' if cat_up in ('GENE','GENETIC') else '#ffd54f'))
                text_span = r.get('word') or r.get('entity') or r.get('text') or ''
                start = int(r.get('start', 0) or 0)
                end = int(r.get('end', 0) or 0)
                score = float(r.get('score', 0) or 0)
                src = r.get('source_model')

                entity = {
                    'word': text_span,
                    'category': cat_up if cat_up in ('DISEASE','CHEMICAL','GENE','GENETIC') else cat_up,
                    'color': color,
                    'text_color': 'black' if cat_up == 'DISEASE' else 'white',
                    'start': start,
                    'end': end,
                    'score': score,
                    'source_model': src,
                    'cui': r.get('cui')
                }
                mapped.append(entity)
            except Exception:
                continue

        return mapped
    except Exception:
        # Fallback to original bionlp logic
        if not BIONLP_AVAILABLE:
            return []
        try:
            doc = nlp(text)

            # Extract and normalize with existing services
            chemicals = [f.text for f in doc.ents if f.label_ == 'CHEMICAL']
            diseases = [f.text for f in doc.ents if f.label_ == 'DISEASE']
            genetics = [f.text for f in doc.ents if f.label_ == 'GENETIC']

            normalized_chems = chemical_service.normalize_chemical_entities(chemicals) if use_chemical else []
            normalized_dis = disease_service.normalize_disease_entities(diseases) if use_disease else []
            normalized_gen = genetic_service.normalize_genetic_entities(genetics) if use_genetic else []

            all_entities = []
            # Process diseases
            if use_disease and normalized_dis:
                for entity in normalized_dis:
                    original_entity = None
                    for ent in doc.ents:
                        if ent.label_ == 'DISEASE' and ent.text == entity.get('text_term', ''):
                            original_entity = ent
                            break
                    entity_data = convert_numpy_types(entity)
                    entity_dict = {
                        'word': entity.get('text_term', ''),
                        'category': 'DISEASE',
                        'color': '#ff9800',
                        'text_color': 'black',
                        'start': original_entity.start_char if original_entity else 0,
                        'end': original_entity.end_char if original_entity else 0,
                        'score': 0.95
                    }
                    if isinstance(entity_data, dict):
                        entity_dict.update(entity_data)
                    all_entities.append(entity_dict)

            # Process chemicals
            if use_chemical and normalized_chems:
                for entity in normalized_chems:
                    original_entity = None
                    for ent in doc.ents:
                        if ent.label_ == 'CHEMICAL' and ent.text == entity.get('text_term', ''):
                            original_entity = ent
                            break
                    entity_data = convert_numpy_types(entity)
                    entity_dict = {
                        'word': entity.get('text_term', ''),
                        'category': 'CHEMICAL',
                        'color': '#4caf50',
                        'text_color': 'white',
                        'start': original_entity.start_char if original_entity else 0,
                        'end': original_entity.end_char if original_entity else 0,
                        'score': 0.95
                    }
                    if isinstance(entity_data, dict):
                        entity_dict.update(entity_data)
                    all_entities.append(entity_dict)

            # Process genetics
            if use_genetic and normalized_gen:
                for entity in normalized_gen:
                    original_entity = None
                    for ent in doc.ents:
                        if ent.label_ == 'GENETIC' and ent.text == entity.get('text_term', ''):
                            original_entity = ent
                            break
                    entity_data = convert_numpy_types(entity)
                    entity_dict = {
                        'word': entity.get('text_term', ''),
                        'category': 'GENETIC',
                        'color': '#f44336',
                        'text_color': 'white',
                        'start': original_entity.start_char if original_entity else 0,
                        'end': original_entity.end_char if original_entity else 0,
                        'score': 0.95
                    }
                    if isinstance(entity_data, dict):
                        entity_dict.update(entity_data)
                    all_entities.append(entity_dict)

            return all_entities
        except Exception as e:
            st.error(f"Error processing text in fallback: {e}")
            return []

def highlight_entities_in_text(text, entities):
    """Create HTML highlighting for entities in text."""
    if not entities:
        return text
    
    # Sort entities by start position (reverse order for proper replacement)
    sorted_entities = sorted(entities, key=lambda x: x.get('start', 0), reverse=True)
    
    highlighted_text = text
    
    for entity in sorted_entities:
        start = entity.get('start', 0)
        end = entity.get('end', 0)
        word = entity.get('word', '')
        category = entity.get('category', 'UNKNOWN')
        color = entity.get('color', '#cccccc')
        text_color = entity.get('text_color', 'black')
        confidence = entity.get('score', 0)
        
        # Create highlighted span
        highlight_html = f"""<span style="background-color: {color}; color: {text_color}; 
                           padding: 2px 6px; border-radius: 3px; margin: 2px; 
                           font-weight: bold;" title="{category}: {confidence:.3f}">
                           {word}</span>"""
        
        # Replace in text
        if start < len(highlighted_text) and end <= len(highlighted_text):
            highlighted_text = highlighted_text[:start] + highlight_html + highlighted_text[end:]
    
    return highlighted_text

def create_entity_metrics(entities):
    """Create metrics cards for entity statistics."""
    if not entities:
        return
    
    # Count entities by category
    entity_counts = {}
    confidence_scores = {}
    
    for entity in entities:
        category = entity.get('category', 'UNKNOWN')
        confidence = entity.get('score', 0)
        
        if category not in entity_counts:
            entity_counts[category] = 0
            confidence_scores[category] = []
        
        entity_counts[category] += 1
        confidence_scores[category].append(confidence)
    
    # Display metrics
    cols = st.columns(len(entity_counts))
    
    for i, (category, count) in enumerate(entity_counts.items()):
        avg_confidence = sum(confidence_scores[category]) / len(confidence_scores[category])
        
        with cols[i]:
            st.metric(
                label=f"{category} Entities",
                value=count,
                delta=f"Avg: {avg_confidence:.3f}"
            )

def create_confidence_chart(entities):
    """Create a confidence score distribution chart."""
    if not entities:
        return
    
    # Prepare data for plotting with numpy type conversion
    df_data = []
    for entity in entities:
        df_data.append({
            'Entity': str(entity.get('word', '')),
            'Category': str(entity.get('category', 'UNKNOWN')),
            'Confidence': float(convert_numpy_types(entity.get('score', 0))),
            'Start': int(convert_numpy_types(entity.get('start', 0))),
            'End': int(convert_numpy_types(entity.get('end', 0)))
        })
    
    df = pd.DataFrame(df_data)
    if df.empty:
        return

    # Try to import plotly at call time to support environments without it
    global PLOTLY_AVAILABLE, px, go, make_subplots
    try:
        import plotly.express as px
        import plotly.graph_objects as go
        from plotly.subplots import make_subplots
        PLOTLY_AVAILABLE = True
    except Exception:
        PLOTLY_AVAILABLE = False

    if PLOTLY_AVAILABLE:
        fig = px.bar(
            df,
            x='Entity',
            y='Confidence',
            color='Category',
            title='Entity Confidence Scores',
            color_discrete_map={
                'DISEASE': '#ffeb3b',
                'CHEMICAL': '#4caf50',
                'GENETIC': '#f44336'
            }
        )
        fig.update_layout(
            xaxis_title="Detected Entities",
            yaxis_title="Confidence Score",
            xaxis={'categoryorder': 'total descending'},
            height=400
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        # Fallback: use Streamlit native bar chart
        st.write("Plotly not available — showing fallback bar chart")
        pivot = df.groupby(['Entity', 'Category'])['Confidence'].mean().reset_index()
        # Show a simple table and Streamlit bar chart per category
        st.dataframe(pivot)
        for cat in pivot['Category'].unique():
            cat_df = pivot[pivot['Category'] == cat]
            st.bar_chart(cat_df.set_index('Entity')['Confidence'])
    
    st.plotly_chart(fig, use_container_width=True)

def create_entity_timeline(text, entities):
    """Create a timeline view of entities in the text."""
    if not entities:
        return
    
    # Prepare timeline data
    timeline_data = []
    for i, entity in enumerate(entities):
        timeline_data.append({
            'Entity': entity.get('word', ''),
            'Start': entity.get('start', 0),
            'End': entity.get('end', 0),
            'Category': entity.get('category', 'UNKNOWN'),
            'Confidence': entity.get('score', 0),
            'Y': i  # For vertical spacing
        })
    
    df = pd.DataFrame(timeline_data)
    
    if df.empty:
        return
    
    # Create timeline chart
    fig = go.Figure()
    
    colors = {'DISEASE': '#ff9800', 'CHEMICAL': '#4caf50', 'GENETIC': '#f44336'}
    
    for category in df['Category'].unique():
        category_data = df[df['Category'] == category]
        
        fig.add_trace(go.Scatter(
            x=category_data['Start'],
            y=category_data['Y'],
            mode='markers+text',
            marker=dict(
                size=category_data['Confidence'] * 20,  # Size based on confidence
                color=colors.get(category, '#cccccc'),
                line=dict(width=2, color='white')
            ),
            text=category_data['Entity'],
            textposition="middle right",
            name=category,
            hovertemplate="<b>%{text}</b><br>" +
                         "Position: %{x}<br>" +
                         "Category: " + category + "<br>" +
                         "Confidence: %{marker.size:.3f}<extra></extra>"
        ))
    
    fig.update_layout(
        title="Entity Timeline in Text",
        xaxis_title="Character Position in Text",
        yaxis_title="Entity Index",
        height=400,
        showlegend=True
    )
    
    st.plotly_chart(fig, use_container_width=True)

def export_results(text, entities):
    """Create export functionality for results."""
    if not entities:
        return
    
    # Entities should already be converted by process_text_with_bioner
    # But apply conversion as safety measure
    entities_safe = convert_numpy_types(entities)
    
    # Prepare data for export
    export_data = {
        'input_text': text,
        'timestamp': datetime.now().isoformat(),
        'total_entities': len(entities),
        'entities': entities_safe
    }
    
    try:
        # Create downloadable JSON
        json_str = json.dumps(export_data, indent=2)
        
        # Create download button
        st.download_button(
            label="📄 Download Results (JSON)",
            data=json_str,
            file_name=f"bio_ner_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json"
        )
        
        # Create CSV for entities
        if entities:
            # Normalize entities for DataFrame conversion
            normalized_entities = []
            for entity in entities:
                normalized_entity = entity.copy()
                # Normalize all potentially problematic fields that could be lists
                if 'cui' in normalized_entity:
                    normalized_entity['cui'] = normalize_cui_value(normalized_entity['cui'])
                if 'mesh_id' in normalized_entity:
                    normalized_entity['mesh_id'] = normalize_medical_code_value(normalized_entity['mesh_id'])
                if 'gene_id' in normalized_entity:
                    normalized_entity['gene_id'] = normalize_medical_code_value(normalized_entity['gene_id'])
                if 'chebi_id' in normalized_entity:
                    normalized_entity['chebi_id'] = normalize_medical_code_value(normalized_entity['chebi_id'])
                if 'ICD10_id' in normalized_entity:
                    normalized_entity['ICD10_id'] = normalize_medical_code_value(normalized_entity['ICD10_id'])
                normalized_entities.append(normalized_entity)
            
            df = pd.DataFrame(normalized_entities)
            csv = df.to_csv(index=False)
            
            st.download_button(
                label="📊 Download Entities (CSV)",
                data=csv,
                file_name=f"bio_ner_entities_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )
    except TypeError as e:
        st.error(f"Error preparing export data: {e}")
        st.error("This may be due to numpy data types. Please try again.")
    except Exception as e:
        st.error(f"Export error: {e}")

def main():
    """Main Streamlit application."""
    
    # Title and description
    st.title("🧬 Bio-NER Entity Visualizer")
    st.markdown("""
    **Comprehensive Biomedical Named Entity Recognition**
    
    This application uses specialized Enhanced BioBERT models to identify and visualize:
    - 🏥 **Diseases**: Medical conditions, disorders, syndromes
    - 💊 **Chemicals**: Drugs, compounds, medications
    - 🧬 **Genetics**: Genes, proteins, genetic elements
    """)
    
    # Sidebar configuration
    st.sidebar.header("🔧 Configuration")
    
    # Database Configuration Section
    st.sidebar.subheader("🗄️ Database Configuration")
    current_solr = os.environ.get('SOLR_URL', 'http://localhost:8983/solr/')
    
    # Show current SOLR URL with status indicator
    if 'librairy.linkeddata.es' in current_solr:
        st.sidebar.success(f"✅ Connected to online database")
        st.sidebar.code(current_solr, language="text")
    else:
        st.sidebar.warning("⚠️ Using local database (limited normalization)")
        st.sidebar.code(current_solr, language="text")
    
    # Option to override SOLR URL
    with st.sidebar.expander("🔧 Advanced: Override Database URL"):
        custom_solr = st.text_input(
            "Custom SOLR URL:",
            value=current_solr,
            help="Override the database URL for entity normalization"
        )
        if st.button("Apply Database URL"):
            os.environ['SOLR_URL'] = custom_solr
            st.success(f"Database URL updated to: {custom_solr}")
            st.rerun()
    
    st.sidebar.markdown("---")
    
    # Model selection
    st.sidebar.subheader("Model Selection")
    use_disease = st.sidebar.checkbox("Disease Recognition", value=True)
    use_chemical = st.sidebar.checkbox("Chemical Recognition", value=True)
    use_genetic = st.sidebar.checkbox("Genetic Recognition", value=True)
    
    # Confidence threshold
    confidence_threshold = st.sidebar.slider(
        "Confidence Threshold",
        min_value=0.0,
        max_value=1.0,
        value=0.5,
        step=0.05,
        help="Minimum confidence score for entity display"
    )
    
    # Input method selection
    st.sidebar.subheader("Input Method")
    input_method = st.sidebar.radio(
        "Choose input method:",
        ["Text Input", "File Upload", "Example Text"]
    )
    
    # Clear uploaded records when switching input methods
    if 'last_input_method' not in st.session_state:
        st.session_state.last_input_method = input_method
    elif st.session_state.last_input_method != input_method:
        # Input method changed, clear previous records
        if 'uploaded_text_records' in st.session_state:
            del st.session_state.uploaded_text_records
        st.session_state.last_input_method = input_method
    
    # Input text
    text_input = ""
    
    if input_method == "Text Input":
        text_input = st.text_area(
            "Enter biomedical text for analysis:",
            height=150,
            placeholder="e.g., Patient diagnosed with acute myeloid leukemia. Genetic testing revealed mutations in BRCA1 and TP53 genes. Treatment includes imatinib therapy..."
        )
    
    elif input_method == "File Upload":
        uploaded_file = st.file_uploader(
            "Upload a text or Excel file",
            type=['txt', 'md', 'xlsx', 'xls'],
            help="Upload a plain text file or Excel file containing biomedical text"
        )
        
        if uploaded_file is not None:
            file_type = uploaded_file.name.split('.')[-1].lower()
            
            if file_type in ['xlsx', 'xls']:
                # Process Excel file
                try:
                    text_records, excel_info = process_excel_file(uploaded_file)
                    
                    # Display Excel file analysis
                    st.success(f"✅ **Excel file processed successfully!**")
                    
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Total Rows", excel_info['total_rows'])
                    with col2:
                        st.metric("Valid Text Records", excel_info['valid_text_records'])
                    with col3:
                        st.metric("Skipped Rows", excel_info['skipped_rows'])
                    with col4:
                        st.info("📊 Excel")
                    
                    # Show Excel processing details
                    with st.expander("📊 Excel File Details", expanded=True):
                        st.write(f"**Index Column:** `{excel_info['index_column']}`")
                        st.write(f"**Text Column:** `{excel_info['text_column']}`")
                        st.write(f"**All Columns:** {', '.join([f'`{col}`' for col in excel_info['columns_found']])}")
                        
                        if excel_info['valid_text_records'] > 0:
                            st.write("**Sample Records:**")
                            sample_records = excel_info['record_details'][:5]
                            for record in sample_records:
                                st.text_area(
                                    f"Row {record['row_number']} (Index: {record['excel_index']}):", 
                                    record['text_preview'], 
                                    height=60, 
                                    disabled=True,
                                    key=f"excel_preview_{record['row_number']}"
                                )
                            if len(excel_info['record_details']) > 5:
                                st.info(f"... and {len(excel_info['record_details']) - 5} more records")
                    
                    # Set up for processing
                    text_input = "\n\n".join(text_records)  # Join for text highlighting
                    
                    # Store the records for later processing
                    if 'uploaded_text_records' not in st.session_state:
                        st.session_state.uploaded_text_records = []
                    st.session_state.uploaded_text_records = text_records
                    st.session_state.excel_info = excel_info
                    
                except Exception as e:
                    st.error(f"❌ **Error processing Excel file:** {str(e)}")
                    st.info("💡 **Tips for Excel files:**")
                    st.write("- Ensure your file has a column containing 'text' in the name")
                    st.write("- Index column is optional (will be auto-generated if missing)")
                    st.write("- Empty text cells will be skipped automatically")
                    return
                    
            else:
                # Process text file (existing logic)
                file_content = uploaded_file.read().decode('utf-8')
                
                # Segment the file content into individual records
                text_records = segment_text_into_records(file_content)
                
                # Display file analysis
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("File Size", f"{len(file_content)} chars")
                with col2:
                    st.metric("Text Records Found", len(text_records))
                with col3:
                    if len(text_records) > 1:
                        st.success("✅ Multi-record")
                    else:
                        st.info("📄 Single record")
                
                # Show preview of segmented records
                with st.expander("📄 Preview of Text Records", expanded=False):
                    for i, record in enumerate(text_records[:5]):  # Show first 5 records
                        st.text_area(
                            f"Record {i+1}:", 
                            record[:300] + "..." if len(record) > 300 else record, 
                            height=80, 
                            disabled=True,
                            key=f"record_preview_{i}"
                        )
                    if len(text_records) > 5:
                        st.info(f"... and {len(text_records) - 5} more records")
                
                # Set text_input to the full content for processing
                text_input = file_content
                # Store the records for later processing
                if 'uploaded_text_records' not in st.session_state:
                    st.session_state.uploaded_text_records = []
                st.session_state.uploaded_text_records = text_records
    
    elif input_method == "Example Text":
        examples = {
            "Rare Disease Case": """Patient diagnosed with Huntington disease at age 45. 
            Genetic testing revealed CAG repeat expansion in the HTT gene. 
            Family history positive for neurodegenerative disorders. 
            Current medications include tetrabenazine for chorea and antidepressants.""",
            
            "Cancer Case": """Patient with metastatic breast cancer. 
            Molecular profiling shows BRCA1 and TP53 mutations. 
            Treatment protocol includes doxorubicin, cyclophosphamide, and trastuzumab. 
            EGFR and HER2 expression levels elevated.""",
            
            "Pharmacogenomics": """CYP2D6 genotype affects metabolism of codeine and tramadol. 
            DPYD deficiency increases risk of fluorouracil toxicity. 
            TPMT variants influence thiopurine drug response. 
            Warfarin dosing guided by CYP2C9 and VKORC1 polymorphisms.""",
            
            "Diabetes Case": """Type 2 diabetes mellitus with insulin resistance. 
            Metformin and glipizide prescribed for glucose control. 
            HbA1c levels indicate need for intensive management."""
        }
        
        selected_example = st.selectbox("Choose an example:", list(examples.keys()))
        text_input = examples[selected_example]
        st.text_area("Example Text:", text_input, height=100, disabled=True)
        
        # Automatically process example text and create records
        import re
        sentences = re.split(r'(?<=[.!?])\s+', text_input)
        example_sentences = [sentence.strip() for sentence in sentences if sentence.strip() and len(sentence.strip()) > 10]
        
        # Ensure we have exactly 4 records for the example
        if len(example_sentences) < 4:
            # Split by periods and create 4 segments
            words = text_input.split('.')
            example_sentences = []
            for i, segment in enumerate(words[:4]):
                if segment.strip():
                    example_sentences.append(segment.strip() + '.')
        elif len(example_sentences) > 4:
            example_sentences = example_sentences[:4]
        
        # Store the segmented example text for processing
        if 'uploaded_text_records' not in st.session_state:
            st.session_state.uploaded_text_records = []
        st.session_state.uploaded_text_records = example_sentences
        
        # Automatically process the examples and show results
        if BIONLP_AVAILABLE:
            with st.spinner("Processing example text with Bio-NER models..."):
                # Process multiple records with progress tracking
                entities, record_info = process_multiple_text_records(
                    example_sentences,
                    use_disease=use_disease,
                    use_chemical=use_chemical, 
                    use_genetic=use_genetic
                )
                
                # Skip the completion message and jump directly to interactive dataframe
                if record_info and len(record_info) >= 4:
                    # Create DataFrame for record selection
                    record_df = pd.DataFrame(record_info)
                    
                    # Column configuration
                    column_config = {
                        "index": st.column_config.NumberColumn(
                            "Record #",
                            help="Record identifier",
                            width="small",
                            format="%d"
                        ),
                        "text": st.column_config.TextColumn(
                            "Text Preview",
                            help="Text content preview",
                            width="large"
                        ),
                        "entity_count": st.column_config.NumberColumn(
                            "Entities",
                            help="Number of entities found",
                            width="small",
                            format="%d"
                        ),
                        "char_count": st.column_config.NumberColumn(
                            "Characters",
                            help="Text length in characters",
                            width="small",
                            format="%d"
                        )
                    }
                    
                    # Display interactive dataframe with selection
                    st.markdown("### 📋 Select Records for Analysis")
                    st.markdown("Select one or more rows in the table below to analyze. Use Ctrl/Cmd+click for multiple selections:")
                    
                    # Display the interactive dataframe with multi-selection
                    selected_data = st.dataframe(
                        record_df,
                        column_config=column_config,
                        use_container_width=True,
                        hide_index=True,
                        on_select="rerun",
                        selection_mode="multi-row",
                        key="example_records_selection_table"
                    )
                    
                    # Get selected rows from dataframe
                    selected_records = []
                    if (selected_data and 
                        "selection" in selected_data and 
                        selected_data["selection"] and 
                        "rows" in selected_data["selection"] and 
                        selected_data["selection"]["rows"]):
                        selected_records = selected_data["selection"]["rows"]
                    
                    # Store data for analysis
                    st.session_state.processed_entities = entities
                    st.session_state.processed_record_info = record_info
                    st.session_state.example_mode = True
                    
                    # Show selection status
                    if selected_records:
                        st.success(f"✅ Selected {len(selected_records)} record(s): {', '.join([f'Record {i+1}' for i in selected_records])}")
                    else:
                        st.info("💡 Select one or more rows in the table above to analyze. Use Ctrl/Cmd+click for multiple selections.")
                    
                    if st.button("🔬 Analyze Text", type="primary", key="analyze_selected_records"):
                        # Process selected records
                        if selected_records:
                            selected_entities = []
                            selected_record_data = []
                            
                            for idx in selected_records:
                                # Filter entities for this record
                                record_entities = [e for e in entities if e.get('index', 0) == idx + 1]
                                selected_entities.extend(record_entities)
                                selected_record_data.append(record_info[idx])
                            
                            if selected_entities:
                                # Store selected data for visualization
                                st.session_state.filtered_entities = selected_entities
                                st.session_state.filtered_record_info = selected_record_data
                                st.session_state.show_analysis = True
                                st.rerun()  # Refresh to show results
                            else:
                                st.warning("No entities found in selected records.")
                        else:
                            st.warning("Please select at least one record to analyze.")
                    
                    # Display analysis results if available
                    if st.session_state.get('show_analysis', False) and st.session_state.get('filtered_entities'):
                        st.markdown("---")
                        st.markdown("### 🔬 Analysis Results")
                        
                        filtered_entities = st.session_state.filtered_entities
                        selected_record_data = st.session_state.get('filtered_record_info', [])
                        
                        # Show summary metrics
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            st.metric("Total Entities", len(filtered_entities))
                        with col2:
                            disease_count = len([e for e in filtered_entities if e.get('category') == 'DISEASE'])
                            st.metric("Disease", disease_count)
                        with col3:
                            chemical_count = len([e for e in filtered_entities if e.get('category') == 'CHEMICAL'])
                            st.metric("Chemical", chemical_count)
                        with col4:
                            genetic_count = len([e for e in filtered_entities if e.get('category') == 'GENETIC'])
                            st.metric("Genetic", genetic_count)
                        
                        # Display results in enhanced tabs
                        tab1, tab2, tab3, tab4, tab5 = st.tabs([
                            "📝 Highlighted Text", 
                            "📋 Entity",
                            "📊 Metrics",
                            "📈 Charts",
                            "💾 Export"
                        ])
                        
                        with tab1:
                            st.subheader("Text with Highlighted Entities")
                            for i, record_data in enumerate(selected_record_data):
                                st.markdown(f"**Record {record_data['index']}:**")
                                record_entities = [e for e in filtered_entities if e.get('index', 0) == record_data['index']]
                                if record_entities:
                                    # Get the full text for this record
                                    full_text = example_sentences[record_data['index'] - 1]
                                    highlighted_html = highlight_entities_in_text(full_text, record_entities)
                                    st.markdown(highlighted_html, unsafe_allow_html=True)
                                else:
                                    st.markdown(f"*{example_sentences[record_data['index'] - 1]}*")
                                    st.warning("No entities found in this record.")
                                st.markdown("---")
                        
                        with tab3:
                            st.subheader("📊 Analysis Metrics")
                            if filtered_entities:
                                # Entity statistics
                                total_entities = len(filtered_entities)
                                disease_entities = [e for e in filtered_entities if e.get('category') == 'DISEASE']
                                chemical_entities = [e for e in filtered_entities if e.get('category') == 'CHEMICAL']
                                genetic_entities = [e for e in filtered_entities if e.get('category') == 'GENETIC']
                                covid_entities = create_normalized_covid19_terms(filtered_entities)
                                
                                # Confidence statistics
                                confidences = [e.get('score', 0) for e in filtered_entities]
                                avg_confidence = sum(confidences) / len(confidences) if confidences else 0
                                
                                # Display metrics
                                col1, col2 = st.columns(2)
                                with col1:
                                    st.markdown("**Entity Counts by Category:**")
                                    st.metric("🦠 Disease Entities", len(disease_entities))
                                    st.metric("🧪 Chemical Entities", len(chemical_entities))
                                    st.metric("🧬 Genetic Entities", len(genetic_entities))
                                    st.metric("😷 COVID-19 Entities", len(covid_entities))
                                
                                with col2:
                                    st.markdown("**Quality Metrics:**")
                                    st.metric("Average Confidence", f"{avg_confidence:.3f}")
                                    st.metric("High Confidence (>0.9)", len([e for e in filtered_entities if e.get('score', 0) > 0.9]))
                                    st.metric("Records Analyzed", len(selected_record_data))
                                
                                # Consolidated normalized terms tables
                                st.markdown("---")
                                st.markdown("### 🔬 Normalized Terms by Category")
                                
                                # Disease Terms Section
                                st.markdown("#### 🦠 Disease Normalized Terms")
                                disease_data = create_normalized_disease_terms(filtered_entities)
                                if disease_data:
                                    disease_df = pd.DataFrame(disease_data)
                                    st.dataframe(disease_df, use_container_width=True)
                                    
                                    # Disease statistics
                                    col1, col2, col3 = st.columns(3)
                                    with col1:
                                        st.metric("Disease Entities", len(disease_data))
                                    with col2:
                                        normalized_diseases = len([d for d in disease_data if d['CUI'] != 'N/A' or d['Mesh ID'] != 'N/A'])
                                        st.metric("Normalized", normalized_diseases)
                                    with col3:
                                        norm_rate = (normalized_diseases / len(disease_data) * 100) if disease_data else 0
                                        st.metric("Normalization Rate", f"{norm_rate:.1f}%")
                                else:
                                    st.info("No disease entities found or normalized in the selected records.")
                                
                                st.markdown("---")
                                
                                # Chemical Terms Section
                                st.markdown("#### 🧪 Chemical Normalized Terms")
                                chemical_data = create_normalized_chemical_terms(filtered_entities)
                                if chemical_data:
                                    chemical_df = pd.DataFrame(chemical_data)
                                    st.dataframe(chemical_df, use_container_width=True)
                                    
                                    # Chemical statistics
                                    col1, col2, col3 = st.columns(3)
                                    with col1:
                                        st.metric("Chemical Entities", len(chemical_data))
                                    with col2:
                                        normalized_chemicals = len([c for c in chemical_data if c['CUI'] != 'N/A' or c['Mesh ID'] != 'N/A'])
                                        st.metric("Normalized", normalized_chemicals)
                                    with col3:
                                        norm_rate = (normalized_chemicals / len(chemical_data) * 100) if chemical_data else 0
                                        st.metric("Normalization Rate", f"{norm_rate:.1f}%")
                                else:
                                    st.info("No chemical entities found or normalized in the selected records.")
                                
                                st.markdown("---")
                                
                                # Genetic Terms Section
                                st.markdown("#### 🧬 Genetic Normalized Terms")
                                genetic_data = create_normalized_genetic_terms(filtered_entities)
                                if genetic_data:
                                    genetic_df = pd.DataFrame(genetic_data)
                                    st.dataframe(genetic_df, use_container_width=True)
                                    
                                    # Genetic statistics
                                    col1, col2, col3 = st.columns(3)
                                    with col1:
                                        st.metric("Genetic Entities", len(genetic_data))
                                    with col2:
                                        normalized_genetic = len([g for g in genetic_data if g['CUI'] != 'N/A' or g['Mesh ID'] != 'N/A'])
                                        st.metric("Normalized", normalized_genetic)
                                    with col3:
                                        norm_rate = (normalized_genetic / len(genetic_data) * 100) if genetic_data else 0
                                        st.metric("Normalization Rate", f"{norm_rate:.1f}%")
                                else:
                                    st.info("No genetic entities found or normalized in the selected records.")
                                
                                st.markdown("---")
                                
                                # COVID-19 Terms Section
                                st.markdown("#### 😷 COVID-19 Related Terms")
                                covid_data = create_normalized_covid19_terms(filtered_entities)
                                if covid_data:
                                    covid_df = pd.DataFrame(covid_data)
                                    st.dataframe(covid_df, use_container_width=True)
                                    
                                    # COVID-19 statistics
                                    col1, col2, col3 = st.columns(3)
                                    with col1:
                                        st.metric("COVID-19 Entities", len(covid_data))
                                    with col2:
                                        normalized_covid = len([c for c in covid_data if c['CUI'] != 'N/A' or c['Mesh ID'] != 'N/A'])
                                        st.metric("Normalized", normalized_covid)
                                    with col3:
                                        norm_rate = (normalized_covid / len(covid_data) * 100) if covid_data else 0
                                        st.metric("Normalization Rate", f"{norm_rate:.1f}%")
                                else:
                                    st.info("No COVID-19 related entities found in the selected records.")
                                
                                st.markdown("---")
                                
                                # JSON Export Section
                                st.markdown("#### 🔬 JSON Export Options")
                                if filtered_entities:
                                    # Create comprehensive JSON export
                                    json_export_data = create_json_export_data(filtered_entities)
                                    
                                    # JSON download buttons
                                    col1, col2, col3 = st.columns(3)
                                    
                                    with col1:
                                        # Individual entity type downloads
                                        if disease_data:
                                            disease_json = json.dumps(disease_data, indent=2)
                                            st.download_button(
                                                "📄 Disease Terms JSON",
                                                disease_json,
                                                f"disease_terms_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                                                "application/json",
                                                key="disease_export_metrics"
                                            )
                                        
                                        if chemical_data:
                                            chemical_json = json.dumps(chemical_data, indent=2)
                                            st.download_button(
                                                "📄 Chemical Terms JSON",
                                                chemical_json,
                                                f"chemical_terms_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                                                "application/json",
                                                key="chemical_export_metrics"
                                            )
                                    
                                    with col2:
                                        if genetic_data:
                                            genetic_json = json.dumps(genetic_data, indent=2)
                                            st.download_button(
                                                "📄 Genetic Terms JSON",
                                                genetic_json,
                                                f"genetic_terms_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                                                "application/json",
                                                key="genetic_export_metrics"
                                            )
                                        
                                        if covid_data:
                                            covid_json = json.dumps(covid_data, indent=2)
                                            st.download_button(
                                                "📄 COVID-19 Terms JSON",
                                                covid_json,
                                                f"covid19_terms_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                                                "application/json",
                                                key="covid_export_metrics"
                                            )
                                    
                                    with col3:
                                        # Complete dataset download
                                        complete_json = json.dumps(json_export_data, indent=2)
                                        st.download_button(
                                            "📥 Complete Dataset JSON",
                                            complete_json,
                                            f"complete_bioNER_dataset_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                                            "application/json",
                                            key="complete_export_metrics"
                                        )
                        
                        with tab4:
                            st.subheader("📈 Visual Analysis")
                            if filtered_entities:
                                # Enhanced entity distribution chart including COVID-19
                                entity_counts = {}
                                for entity in filtered_entities:
                                    category = entity.get('category', 'Unknown')
                                    entity_counts[category] = entity_counts.get(category, 0) + 1
                                
                                # Add COVID-19 category
                                covid_count = len(create_normalized_covid19_terms(filtered_entities))
                                if covid_count > 0:
                                    entity_counts['COVID-19'] = covid_count
                                
                                if entity_counts:
                                    # Entity distribution chart
                                    chart_df = pd.DataFrame(list(entity_counts.items()), columns=['Category', 'Count'])
                                    fig = px.bar(chart_df, x='Category', y='Count', 
                                               title='Entity Distribution by Category',
                                               color='Category',
                                               color_discrete_map={
                                                   'DISEASE': '#ff9800',
                                                   'CHEMICAL': '#4caf50', 
                                                   'GENETIC': '#f44336',
                                                   'COVID-19': '#e91e63'
                                               })
                                    st.plotly_chart(fig, use_container_width=True)
                                
                                # Confidence distribution
                                confidences = [e.get('score', 0) for e in filtered_entities]
                                if confidences:
                                    fig_conf = px.histogram(confidences, 
                                                          title='Confidence Score Distribution',
                                                          labels={'value': 'Confidence Score', 'count': 'Number of Entities'},
                                                          nbins=20)
                                    st.plotly_chart(fig_conf, use_container_width=True)
                                
                                # Entity length distribution
                                entity_lengths = [len(e.get('word', '')) for e in filtered_entities]
                                if entity_lengths:
                                    fig_length = px.histogram(entity_lengths,
                                                            title='Entity Length Distribution',
                                                            labels={'value': 'Entity Length (characters)', 'count': 'Number of Entities'},
                                                            nbins=15)
                                    st.plotly_chart(fig_length, use_container_width=True)
                            else:
                                st.info("No entities available for visualization.")
                        
                        with tab2:
                            st.subheader("📋 Entity Analysis & Normalized Terms")
                            if filtered_entities:
                                # Create comprehensive entity table
                                entity_data = []
                                for entity in filtered_entities:
                                    entity_data.append({
                                        'Record': f"Record {entity.get('index', 'Unknown')}",
                                        'Entity': entity.get('word', ''),
                                        'Category': entity.get('category', ''),
                                        'Confidence': f"{entity.get('score', 0):.3f}",
                                        'Normalized Term': entity.get('found_term', 'Not available'),
                                        'Start': entity.get('start', 0),
                                        'End': entity.get('end', 0),
                                        'CUI': normalize_cui_value(entity.get('cui')),
                                        'Medical Codes': normalize_medical_code_value(entity.get('mesh_id'))
                                    })
                                
                                entity_df = pd.DataFrame(entity_data)
                                
                                # Add filtering options
                                col1, col2, col3 = st.columns(3)
                                with col1:
                                    category_filter = st.selectbox(
                                        "Filter by Category:",
                                        ['All'] + list(entity_df['Category'].unique()),
                                        key="entity_table_category_filter"
                                    )
                                with col2:
                                    min_confidence = st.slider(
                                        "Minimum Confidence:",
                                        0.0, 1.0, 0.0, 0.1,
                                        key="entity_table_confidence_filter"
                                    )
                                with col3:
                                    search_term = st.text_input(
                                        "Search entities:",
                                        placeholder="Enter search term...",
                                        key="entity_table_search"
                                    )
                                
                                # Apply filters
                                filtered_df = entity_df.copy()
                                if category_filter != 'All':
                                    filtered_df = filtered_df[filtered_df['Category'] == category_filter]
                                
                                # Convert confidence to float for filtering
                                filtered_df['Confidence_float'] = filtered_df['Confidence'].astype(float)
                                filtered_df = filtered_df[filtered_df['Confidence_float'] >= min_confidence]
                                
                                if search_term:
                                    filtered_df = filtered_df[
                                        filtered_df['Entity'].str.contains(search_term, case=False, na=False) |
                                        filtered_df['Normalized Term'].str.contains(search_term, case=False, na=False)
                                    ]
                                
                                # Display filtered table
                                filtered_df = filtered_df.drop('Confidence_float', axis=1)
                                st.dataframe(filtered_df, use_container_width=True)
                                
                                # Display filter statistics
                                st.info(f"Showing {len(filtered_df)} of {len(entity_df)} entities")
                                
                                # Add separator and consolidated normalized terms below
                                st.markdown("---")
                                st.markdown("### 🔬 Normalized Terms by Category")
                                
                                # Disease Terms Section
                                st.markdown("#### 🦠 Disease Normalized Terms")
                                disease_data = create_normalized_disease_terms(filtered_entities)
                                if disease_data:
                                    disease_df = pd.DataFrame(disease_data)
                                    st.dataframe(disease_df, use_container_width=True)
                                    
                                    # Disease statistics
                                    col1, col2, col3 = st.columns(3)
                                    with col1:
                                        st.metric("Disease Entities", len(disease_data))
                                    with col2:
                                        normalized_diseases = len([d for d in disease_data if d['CUI'] != 'N/A' or d['Mesh ID'] != 'N/A'])
                                        st.metric("Normalized", normalized_diseases)
                                    with col3:
                                        norm_rate = (normalized_diseases / len(disease_data) * 100) if disease_data else 0
                                        st.metric("Normalization Rate", f"{norm_rate:.1f}%")
                                    
                                    # Download button for disease terms JSON
                                    disease_json = json.dumps(disease_data, indent=2)
                                    st.download_button(
                                        "📄 Download Disease Terms JSON",
                                        disease_json,
                                        f"disease_terms_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                                        "application/json",
                                        key="disease_export_entity_tab"
                                    )
                                else:
                                    st.info("No disease entities found or normalized in the selected records.")
                                
                                st.markdown("---")
                                
                                # Chemical Terms Section
                                st.markdown("#### 🧪 Chemical Normalized Terms")
                                chemical_data = create_normalized_chemical_terms(filtered_entities)
                                if chemical_data:
                                    chemical_df = pd.DataFrame(chemical_data)
                                    st.dataframe(chemical_df, use_container_width=True)
                                    
                                    # Chemical statistics
                                    col1, col2, col3 = st.columns(3)
                                    with col1:
                                        st.metric("Chemical Entities", len(chemical_data))
                                    with col2:
                                        normalized_chemicals = len([c for c in chemical_data if c['CUI'] != 'N/A' or c['Mesh ID'] != 'N/A'])
                                        st.metric("Normalized", normalized_chemicals)
                                    with col3:
                                        norm_rate = (normalized_chemicals / len(chemical_data) * 100) if chemical_data else 0
                                        st.metric("Normalization Rate", f"{norm_rate:.1f}%")
                                    
                                    # Download button for chemical terms JSON
                                    chemical_json = json.dumps(chemical_data, indent=2)
                                    st.download_button(
                                        "📄 Download Chemical Terms JSON",
                                        chemical_json,
                                        f"chemical_terms_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                                        "application/json",
                                        key="chemical_export_entity_tab"
                                    )
                                else:
                                    st.info("No chemical entities found or normalized in the selected records.")
                                
                                st.markdown("---")
                                
                                # Genetic Terms Section
                                st.markdown("#### 🧬 Genetic Normalized Terms")
                                genetic_data = create_normalized_genetic_terms(filtered_entities)
                                if genetic_data:
                                    genetic_df = pd.DataFrame(genetic_data)
                                    st.dataframe(genetic_df, use_container_width=True)
                                    
                                    # Genetic statistics
                                    col1, col2, col3 = st.columns(3)
                                    with col1:
                                        st.metric("Genetic Entities", len(genetic_data))
                                    with col2:
                                        normalized_genetic = len([g for g in genetic_data if g['CUI'] != 'N/A' or g['Mesh ID'] != 'N/A'])
                                        st.metric("Normalized", normalized_genetic)
                                    with col3:
                                        norm_rate = (normalized_genetic / len(genetic_data) * 100) if genetic_data else 0
                                        st.metric("Normalization Rate", f"{norm_rate:.1f}%")
                                    
                                    # Download button for genetic terms JSON
                                    genetic_json = json.dumps(genetic_data, indent=2)
                                    st.download_button(
                                        "📄 Download Genetic Terms JSON",
                                        genetic_json,
                                        f"genetic_terms_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                                        "application/json",
                                        key="genetic_export_entity_tab"
                                    )
                                else:
                                    st.info("No genetic entities found or normalized in the selected records.")
                                
                                st.markdown("---")
                                
                                # COVID-19 Terms Section
                                st.markdown("#### 😷 COVID-19 Related Terms")
                                covid_data = create_normalized_covid19_terms(filtered_entities)
                                if covid_data:
                                    covid_df = pd.DataFrame(covid_data)
                                    st.dataframe(covid_df, use_container_width=True)
                                    
                                    # COVID-19 statistics
                                    col1, col2, col3 = st.columns(3)
                                    with col1:
                                        st.metric("COVID-19 Entities", len(covid_data))
                                    with col2:
                                        normalized_covid = len([c for c in covid_data if c['CUI'] != 'N/A' or c['Mesh ID'] != 'N/A'])
                                        st.metric("Normalized", normalized_covid)
                                    with col3:
                                        norm_rate = (normalized_covid / len(covid_data) * 100) if covid_data else 0
                                        st.metric("Normalization Rate", f"{norm_rate:.1f}%")
                                    
                                    # Download button for COVID-19 terms JSON
                                    covid_json = json.dumps(covid_data, indent=2)
                                    st.download_button(
                                        "📄 Download COVID-19 Terms JSON",
                                        covid_json,
                                        f"covid19_terms_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                                        "application/json",
                                        key="covid_export_entity_tab"
                                    )
                                else:
                                    st.info("No COVID-19 related entities found in the selected records.")
                                
                                st.markdown("---")
                                
                                # JSON View Section
                                st.markdown("#### 🔬 JSON View - All Normalized Terms")
                                # Create comprehensive JSON export
                                json_export_data = create_json_export_data(filtered_entities)
                                
                                # Display JSON in expandable sections
                                with st.expander("📊 Summary Statistics", expanded=True):
                                    col1, col2, col3, col4 = st.columns(4)
                                    with col1:
                                        st.metric("Disease Terms", json_export_data['summary']['disease_count'])
                                    with col2:
                                        st.metric("Chemical Terms", json_export_data['summary']['chemical_count'])
                                    with col3:
                                        st.metric("Genetic Terms", json_export_data['summary']['genetic_count'])
                                    with col4:
                                        st.metric("COVID-19 Terms", json_export_data['summary']['covid19_count'])
                                
                                with st.expander("🦠 Disease Terms JSON"):
                                    st.json(json_export_data['normalized_terms']['diseases'])
                                
                                with st.expander("🧪 Chemical Terms JSON"):
                                    st.json(json_export_data['normalized_terms']['chemicals'])
                                
                                with st.expander("🧬 Genetic Terms JSON"):
                                    st.json(json_export_data['normalized_terms']['genetic'])
                                
                                with st.expander("😷 COVID-19 Terms JSON"):
                                    st.json(json_export_data['normalized_terms']['covid19'])
                                
                                with st.expander("🔍 Raw Entity Data JSON"):
                                    st.json(json_export_data['raw_entities'])
                                
                                # Download complete JSON
                                complete_json = json.dumps(json_export_data, indent=2)
                                st.download_button(
                                    "📥 Download Complete JSON Dataset",
                                    complete_json,
                                    f"complete_bioNER_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                                    "application/json",
                                    key="complete_json_export_entity_tab"
                                )
                            else:
                                st.info("No entities available for detailed view.")
                        
                        with tab5:
                            st.subheader("💾 Enhanced Export Options")
                            if filtered_entities:
                                col1, col2 = st.columns(2)
                                
                                with col1:
                                    st.markdown("**📊 Standard Export Formats**")
                                    
                                    # Prepare standard export data
                                    export_data = []
                                    for entity in filtered_entities:
                                        record_text = example_sentences[entity.get('index', 1) - 1] if entity.get('index', 1) <= len(example_sentences) else "Unknown"
                                        export_data.append({
                                            'record_id': entity.get('index', 'Unknown'),
                                            'record_text': record_text[:100] + "..." if len(record_text) > 100 else record_text,
                                            'entity': entity.get('word', ''),
                                            'category': entity.get('category', ''),
                                            'confidence': entity.get('score', 0),
                                            'normalized_term': entity.get('found_term', ''),
                                            'cui': normalize_cui_value(entity.get('cui')),
                                            'start_pos': entity.get('start', 0),
                                            'end_pos': entity.get('end', 0),
                                            'analysis_time': datetime.now().isoformat()
                                        })
                                    
                                    if export_data:
                                        export_df = pd.DataFrame(export_data)
                                        
                                        # CSV download
                                        csv = export_df.to_csv(index=False)
                                        st.download_button(
                                            "📄 Download as CSV",
                                            csv,
                                            f"bio_ner_example_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                                            "text/csv",
                                            key="csv_export_tab5"
                                        )
                                        
                                        # Excel download
                                        buffer = io.BytesIO()
                                        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                                            export_df.to_excel(writer, sheet_name='Bio-NER Results', index=False)
                                        
                                        st.download_button(
                                            "📊 Download as Excel",
                                            buffer.getvalue(),
                                            f"bio_ner_example_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                                            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                            key="excel_export_tab5"
                                        )
                                
                                with col2:
                                    st.markdown("**🔬 Specialized JSON Exports**")
                                    
                                    # All entity types JSON export
                                    complete_json_data = create_json_export_data(filtered_entities)
                                    complete_json = json.dumps(complete_json_data, indent=2)
                                    
                                    st.download_button(
                                        "🧬 Complete Bio-NER Dataset",
                                        complete_json,
                                        f"complete_bioNER_dataset_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                                        "application/json",
                                        key="complete_json_export_tab5"
                                    )
                                    
                                    # Individual entity type downloads
                                    disease_data = create_normalized_disease_terms(filtered_entities)
                                    if disease_data:
                                        disease_json = json.dumps(disease_data, indent=2)
                                        st.download_button(
                                            "🦠 Disease Terms Only",
                                            disease_json,
                                            f"disease_terms_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                                            "application/json",
                                            key="disease_export_tab5"
                                        )
                                    
                                    chemical_data = create_normalized_chemical_terms(filtered_entities)
                                    if chemical_data:
                                        chemical_json = json.dumps(chemical_data, indent=2)
                                        st.download_button(
                                            "🧪 Chemical Terms Only",
                                            chemical_json,
                                            f"chemical_terms_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                                            "application/json",
                                            key="chemical_export_tab5"
                                        )
                                    
                                    genetic_data = create_normalized_genetic_terms(filtered_entities)
                                    if genetic_data:
                                        genetic_json = json.dumps(genetic_data, indent=2)
                                        st.download_button(
                                            "🧬 Genetic Terms Only",
                                            genetic_json,
                                            f"genetic_terms_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                                            "application/json",
                                            key="genetic_export_tab5"
                                        )
                                    
                                    covid_data = create_normalized_covid19_terms(filtered_entities)
                                    if covid_data:
                                        covid_json = json.dumps(covid_data, indent=2)
                                        st.download_button(
                                            "� COVID-19 Terms Only",
                                            covid_json,
                                            f"covid19_terms_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                                            "application/json",
                                            key="covid_export_tab5"
                                        )
                                
                                # Export statistics
                                st.markdown("---")
                                st.markdown("**📈 Export Statistics**")
                                col1, col2, col3, col4 = st.columns(4)
                                with col1:
                                    st.metric("Total Entities", len(filtered_entities))
                                with col2:
                                    st.metric("Records", len(selected_record_data))
                                with col3:
                                    disease_count = len([e for e in filtered_entities if e.get('category') == 'DISEASE'])
                                    chemical_count = len([e for e in filtered_entities if e.get('category') == 'CHEMICAL'])
                                    genetic_count = len([e for e in filtered_entities if e.get('category') == 'GENETIC'])
                                    st.metric("Categories", len(set([e.get('category') for e in filtered_entities])))
                                with col4:
                                    covid_count = len(create_normalized_covid19_terms(filtered_entities))
                                    st.metric("COVID-19 Related", covid_count)
                            else:
                                st.info("No data available for export. Please analyze some text first.")
                        
                        # Clear results button
                        if st.button("🔄 Clear Results", key="clear_analysis_results"):
                            st.session_state.show_analysis = False
                            if 'filtered_entities' in st.session_state:
                                del st.session_state.filtered_entities
                            if 'filtered_record_info' in st.session_state:
                                del st.session_state.filtered_record_info
                            st.rerun()
        
        # Skip the manual analyze button section for Example Text
        return
    
    # Process text - Always show the analyze button
    st.markdown("---")
    
    # Add helpful instruction
    if not text_input:
        st.info("💡 **Ready to analyze!** Enter text above or select an example, then click the Analyze button below.")
    else:
        st.success(f"✅ **Text ready!** {len(text_input)} characters loaded. Click Analyze to detect biomedical entities.")
    
    if st.button("🔍 Analyze Text", type="primary"):
        
        if not text_input:
            st.warning("⚠️ Please enter some text to analyze before clicking the Analyze button.")
            return
        
        if not BIONLP_AVAILABLE:
            st.error("Bio-NER package is not available. Please check the installation.")
            return
        
        with st.spinner("Processing text with Bio-NER models..."):
            # Check if we have multiple records from file upload
            if ('uploaded_text_records' in st.session_state and 
                st.session_state.uploaded_text_records and 
                len(st.session_state.uploaded_text_records) > 1):
                
                # Process multiple records with progress tracking
                entities, record_info = process_multiple_text_records(
                    st.session_state.uploaded_text_records,
                    use_disease=use_disease,
                    use_chemical=use_chemical, 
                    use_genetic=use_genetic
                )
                
                # Show record summary
                if record_info:
                    with st.expander("📊 Record Processing Summary", expanded=True):
                        record_df = pd.DataFrame(record_info)
                        
                        # Create an interactive dataframe with clickable text and proper column configuration
                        st.subheader("Click on any text to analyze that specific record")
                        
                        # Configure column widths and display
                        column_config = {
                            "index": st.column_config.NumberColumn(
                                "Index",
                                help="Record number",
                                width="small",
                                format="%d"
                            ),
                            "text": st.column_config.TextColumn(
                                "Text",
                                help="Click to analyze this text",
                                width="large"
                            ),
                            "entity_count": st.column_config.NumberColumn(
                                "Entities",
                                help="Number of entities found",
                                width="small",
                                format="%d"
                            ),
                            "char_count": st.column_config.NumberColumn(
                                "Characters",
                                help="Text length in characters",
                                width="small",
                                format="%d"
                            )
                        }
                        
                        # Enhanced Table Selection for Record Analysis
                        st.markdown("### 📋 Select Records for Analysis")
                        st.markdown("Select one or more rows in the table below to analyze entities. Use checkboxes to select multiple records.")
                        
                        # Display interactive dataframe with multi-selection capability
                        selected_data = st.dataframe(
                            record_df,
                            column_config=column_config,
                            use_container_width=True,
                            hide_index=True,
                            on_select="rerun",
                            selection_mode="multi-row",
                            key="record_selection_table"
                        )
                        
                        # Handle record selection for individual analysis
                        has_selection = (
                            selected_data is not None and 
                            "selection" in selected_data and 
                            selected_data["selection"] is not None and
                            "rows" in selected_data["selection"] and 
                            len(selected_data["selection"]["rows"]) > 0
                        )
                        
                        if has_selection:
                            selected_row_index = selected_data["selection"]["rows"][0]
                            selected_text = record_df.iloc[selected_row_index]["text"]
                            selected_index = record_df.iloc[selected_row_index]["index"]
                            
                            # Check if this is a different selection than the current one
                            current_selection = st.session_state.get('selected_record', {}).get('index', None)
                            
                            if current_selection != selected_index:
                                # New selection - process it
                                st.info(f"🎯 **Selected Record {selected_index}** for individual analysis")
                                
                                # Process the selected text individually
                                with st.spinner(f"Analyzing selected record {selected_index}..."):
                                    # Get the full text (not truncated) from the original records
                                    full_text = st.session_state.uploaded_text_records[selected_index - 1]
                                    individual_entities = process_text_with_bioner(
                                        full_text,
                                        use_disease=use_disease,
                                        use_chemical=use_chemical,
                                        use_genetic=use_genetic
                                    )
                                    
                                    # Filter by confidence
                                    individual_filtered = [
                                        entity for entity in individual_entities 
                                        if entity.get('score', 0) >= confidence_threshold
                                    ]
                                    
                                    # Store selected record data in session state for main display
                                    st.session_state.selected_record = {
                                        'index': selected_index,
                                        'text': full_text,
                                        'entities': individual_filtered,
                                        'is_selected': True
                                    }
                                    
                                    if individual_filtered:
                                        st.success(f"✅ Found {len(individual_filtered)} entities in selected record")
                                        st.info("👆 **The main 'Text with Highlighted Entities' tab now shows this selected record**")
                                    else:
                                        st.warning("No entities found in selected record above the confidence threshold.")
                                    
                                    # Force refresh to update all tabs
                                    st.rerun()
                            else:
                                # Same selection - just show the info
                                st.info(f"🎯 **Record {selected_index} is currently selected**")
                                if 'selected_record' in st.session_state:
                                    entity_count = len(st.session_state.selected_record['entities'])
                                    if entity_count > 0:
                                        st.success(f"✅ Found {entity_count} entities in this record")
                                    else:
                                        st.warning("No entities found in this record above the confidence threshold.")
                        
                        
                        if st.button("🔬 Analyze Text", type="primary", key="analyze_selection_button"):
                            if 'selected_record' in st.session_state:
                                del st.session_state.selected_record
                            st.rerun()
                        
                        # Display full text of selected record below the table
                        if has_selection:
                            try:
                                selected_row_index = selected_data["selection"]["rows"][0]
                                selected_text = record_df.iloc[selected_row_index]["text"]
                                selected_index = record_df.iloc[selected_row_index]["index"]
                                
                                # Get the full text (not truncated) from the original records
                                full_text = st.session_state.uploaded_text_records[selected_index - 1]
                                
                                st.markdown("---")
                                st.markdown(f"### 📄 Full Text of Selected Record {selected_index}")
                                
                                # Display the full text in an expandable container
                                with st.expander(f"📖 Complete Text Content - Record {selected_index}", expanded=True):
                                    st.markdown(f"**Record Index:** {selected_index}")
                                    st.markdown(f"**Text Length:** {len(full_text)} characters")
                                    st.markdown("**Full Text:**")
                                    st.text_area(
                                        f"Record {selected_index} Text",
                                        value=full_text,
                                        height=200,
                                        disabled=True,
                                        label_visibility="collapsed"
                                    )
                                    
                                    # Also show a formatted version
                                    st.markdown("**Formatted Text:**")
                                    st.markdown(full_text)
                            except (KeyError, IndexError, TypeError) as e:
                                st.warning("Error displaying selected record. Please try selecting again.")
                
            else:
                # Process single text as before
                entities = process_text_with_bioner(
                    text_input, 
                    use_disease=use_disease,
                    use_chemical=use_chemical, 
                    use_genetic=use_genetic
                )
            
            # Filter by confidence
            filtered_entities = [
                entity for entity in entities 
                if entity.get('score', 0) >= confidence_threshold
            ]
        
        if not filtered_entities:
            st.warning("No entities found above the confidence threshold.")
            return
        
        # Display results in tabs
        tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
            "📝 Highlighted Text", 
            "🏥 Normalized Terms",
            "📊 Metrics", 
            "📈 Charts", 
            "📋 Entity Table", 
            "💾 Export"
        ])
        
        # Determine which entities and text to display based on selection
        if 'selected_record' in st.session_state and st.session_state.selected_record.get('is_selected', False):
            display_entities = st.session_state.selected_record['entities']
            display_text = st.session_state.selected_record['text']
            display_context = f"Record {st.session_state.selected_record['index']}"
        else:
            display_entities = filtered_entities
            display_text = text_input
            display_context = "All Records"
        
        with tab1:
            # Check if a specific record is selected
            if 'selected_record' in st.session_state and st.session_state.selected_record.get('is_selected', False):
                selected_record = st.session_state.selected_record
                st.subheader(f"Text with Highlighted Entities - Record {selected_record['index']}")
                st.info(f"📌 **Showing selected record {selected_record['index']}** - Click 'Clear Selection' to view all records")
                
                
                if st.button("🔬 Analyze Text", type="primary", key="analyze_main_tab"):
                    del st.session_state.selected_record
                    st.rerun()
                
                # Display the selected record's highlighted text
                if selected_record['entities']:
                    highlighted_html = highlight_entities_in_text(selected_record['text'], selected_record['entities'])
                    st.markdown(highlighted_html, unsafe_allow_html=True)
                else:
                    st.markdown(f"**Text:** {selected_record['text']}")
                    st.warning("No entities found in this record above the confidence threshold.")
            else:
                # Show all records combined (default behavior)
                st.subheader("Text with Highlighted Entities - All Records")
                highlighted_html = highlight_entities_in_text(display_text, display_entities)
                st.markdown(highlighted_html, unsafe_allow_html=True)
            
            # Legend
            st.markdown("### Legend")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown('<span class="entity-disease">🏥 Disease</span>', unsafe_allow_html=True)
            with col2:
                st.markdown('<span class="entity-chemical">💊 Chemical</span>', unsafe_allow_html=True)
            with col3:
                st.markdown('<span class="entity-genetic">🧬 Genetic</span>', unsafe_allow_html=True)
        
        with tab2:
            st.subheader(f"🏥 Normalized Medical Terms - {display_context}")
            if display_entities:
                # Create normalized terms table matching Bio-NER package output format
                normalized_data = []
                for entity in display_entities:
                    # Only include entities that have normalization data
                    if entity.get('found_term') or entity.get('cui') or entity.get('mesh_id') or entity.get('ICD10_id'):
                        # Collect other IDs
                        other_ids = []
                        if entity.get('gene_id'):
                            other_ids.append(f"Gene: {normalize_medical_code_value(entity.get('gene_id'))}")
                        if entity.get('chebi_id'):
                            other_ids.append(f"ChEBI: {normalize_medical_code_value(entity.get('chebi_id'))}")
                        if entity.get('omim_id'):
                            other_ids.append(f"OMIM: {normalize_medical_code_value(entity.get('omim_id'))}")
                        if entity.get('snomed_id'):
                            other_ids.append(f"SNOMED: {normalize_medical_code_value(entity.get('snomed_id'))}")
                        
                        normalized_data.append({
                            'Term': entity.get('word', ''),
                            'Found Term': entity.get('found_term', entity.get('word', '')),
                            'Mesh ID': normalize_medical_code_value(entity.get('mesh_id')),
                            'CUI': normalize_cui_value(entity.get('cui')),
                            'ICD10': normalize_medical_code_value(entity.get('ICD10_id')),
                            'Other Ids': '; '.join(other_ids) if other_ids else 'N/A',
                            'Semantic Type': entity.get('semantic_type', entity.get('category', 'N/A')),
                            'Category': entity.get('category', 'N/A'),
                            'Confidence': f"{entity.get('score', 0):.3f}"
                        })
                
                if normalized_data:
                    normalized_df = pd.DataFrame(normalized_data)
                    st.dataframe(normalized_df, use_container_width=True)
                    
                    # Summary statistics for normalization
                    total_entities = len(display_entities)
                    normalized_entities = len(normalized_data)
                    coding_rate = (normalized_entities / total_entities * 100) if total_entities > 0 else 0
                    
                    st.markdown("### 📈 Normalization Summary")
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Total Entities", total_entities)
                    with col2:
                        st.metric("With Normalization Data", normalized_entities)
                    with col3:
                        st.metric("Normalization Rate", f"{coding_rate:.1f}%")
                else:
                    st.info("No entities with normalization data found. The Bio-NER models may not have returned normalized terms for the detected entities.")
            else:
                st.warning("No entities available for normalization.")
        
        with tab3:
            st.subheader(f"Entity Statistics - {display_context}")
            create_entity_metrics(display_entities)
            
            # Detailed metrics
            st.markdown("### Detailed Metrics")
            total_entities = len(display_entities)
            avg_confidence = sum(e.get('score', 0) for e in display_entities) / total_entities if total_entities > 0 else 0
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Entities", total_entities)
            with col2:
                st.metric("Average Confidence", f"{avg_confidence:.3f}")
            with col3:
                st.metric("Text Length", len(display_text))
            with col4:
                entity_density = (total_entities / len(display_text.split())) * 100 if display_text else 0
                st.metric("Entity Density", f"{entity_density:.1f}%")
        
        with tab4:
            st.subheader(f"Visualization Charts - {display_context}")
            
            # Confidence chart
            create_confidence_chart(display_entities)
            
            # Timeline chart
            st.markdown("### Entity Timeline")
            create_entity_timeline(display_text, display_entities)
        
        with tab5:
            st.subheader(f"Entity Details Table - {display_context}")
            
            # Create detailed table with normalized information
            table_data = []
            for entity in display_entities:
                # Base entity information
                entity_row = {
                    'Entity': entity.get('word', ''),
                    'Category': entity.get('category', ''),
                    'Confidence': f"{entity.get('score', 0):.3f}",
                    'Start Position': entity.get('start', 0),
                    'End Position': entity.get('end', 0),
                    'Length': entity.get('end', 0) - entity.get('start', 0)
                }
                
                # Add record information if available (for multi-record files)
                if entity.get('index'):
                    entity_row['Record #'] = entity.get('index')
                    entity_row['Record Preview'] = entity.get('record_text', '')[:50] + "..." if len(entity.get('record_text', '')) > 50 else entity.get('record_text', '')
                    
                    # Add Excel-specific information if available
                    if 'excel_info' in st.session_state:
                        record_num = entity.get('index', 1)
                        if record_num <= len(st.session_state.excel_info['record_details']):
                            excel_record = st.session_state.excel_info['record_details'][record_num - 1]
                            entity_row['Excel Row'] = excel_record['row_number']
                            entity_row['Excel Index'] = excel_record['excel_index']
                
                # Add normalization information if available
                found_term = entity.get('found_term', '')
                if found_term and found_term != entity.get('word', ''):
                    entity_row['Normalized Term'] = found_term
                else:
                    entity_row['Normalized Term'] = 'Not available'
                
                # Add medical codes based on category
                medical_codes = []
                if entity.get('cui'):
                    medical_codes.append(f"CUI: {normalize_cui_value(entity.get('cui'))}")
                if entity.get('mesh_id'):
                    medical_codes.append(f"MeSH: {normalize_medical_code_value(entity.get('mesh_id'))}")
                if entity.get('ICD10_id'):
                    medical_codes.append(f"ICD-10: {normalize_medical_code_value(entity.get('ICD10_id'))}")
                if entity.get('gene_id'):
                    medical_codes.append(f"Gene ID: {normalize_medical_code_value(entity.get('gene_id'))}")
                if entity.get('chebi_id'):
                    medical_codes.append(f"ChEBI: {normalize_medical_code_value(entity.get('chebi_id'))}")
                if entity.get('cross_references'):
                    cross_refs = entity.get('cross_references', [])
                    if isinstance(cross_refs, list) and cross_refs:
                        medical_codes.extend([f"Ref: {ref}" for ref in cross_refs[:2]])  # Limit to first 2 refs
                
                entity_row['Medical Codes'] = '; '.join(medical_codes) if medical_codes else 'Not available'
                
                # Add semantic type if available
                semantic_type = entity.get('semantic_type', entity.get('type', ''))
                entity_row['Semantic Type'] = semantic_type if semantic_type else 'Not specified'
                
                table_data.append(entity_row)
            
            df = pd.DataFrame(table_data)
            
            # Display options for table
            col1, col2 = st.columns([3, 1])
            with col1:
                st.dataframe(df, width="stretch")
            
            with col2:
                st.markdown("### Table Info")
                st.metric("Total Rows", len(df))
                
                # Show normalization status
                normalized_count = sum(1 for _, row in df.iterrows() if row['Normalized Term'] != 'Not available')
                st.metric("Normalized", f"{normalized_count}/{len(df)}")
                
                coded_count = sum(1 for _, row in df.iterrows() if row['Medical Codes'] != 'Not available')
                st.metric("With Codes", f"{coded_count}/{len(df)}")
            
            # Add expandable section for detailed entity information
            if filtered_entities:
                with st.expander("🔍 Detailed Entity Information"):
                    selected_entity_idx = st.selectbox(
                        "Select entity for detailed view:",
                        range(len(filtered_entities)),
                        format_func=lambda x: f"{filtered_entities[x].get('word', 'Unknown')} ({filtered_entities[x].get('category', 'Unknown')})"
                    )
                    
                    if selected_entity_idx is not None:
                        selected_entity = filtered_entities[selected_entity_idx]
                        
                        # Display all available fields
                        st.markdown("**Complete Entity Information:**")
                        
                        # Core fields
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**Text Term:** {selected_entity.get('word', 'N/A')}")
                            st.write(f"**Category:** {selected_entity.get('category', 'N/A')}")
                            st.write(f"**Confidence:** {selected_entity.get('score', 0):.4f}")
                            st.write(f"**Position:** {selected_entity.get('start', 0)}-{selected_entity.get('end', 0)}")
                        
                        with col2:
                            st.write(f"**Normalized Term:** {selected_entity.get('found_term', 'Not available')}")
                            st.write(f"**Semantic Type:** {selected_entity.get('semantic_type', selected_entity.get('type', 'Not available'))}")
                            if selected_entity.get('cui'):
                                st.write(f"**UMLS CUI:** {normalize_cui_value(selected_entity.get('cui'))}")
                            if selected_entity.get('mesh_id'):
                                st.write(f"**MeSH ID:** {selected_entity.get('mesh_id')}")
                        
                        # Show all additional fields
                        additional_fields = {k: v for k, v in selected_entity.items() 
                                           if k not in ['word', 'category', 'score', 'start', 'end', 'found_term', 'semantic_type', 'cui', 'mesh_id', 'color', 'text_color']}
                        
                        if additional_fields:
                            st.markdown("**Additional Information:**")
                            st.json(additional_fields)
        
        with tab6:
            st.subheader(f"Export Results - {display_context}")
            export_results(display_text, display_entities)
            
            # Analysis summary
            st.markdown("### Analysis Summary")
            summary = f"""
            **Text Analysis Completed**
            - **Input Length**: {len(display_text)} characters
            - **Entities Found**: {len(display_entities)}
            - **Context**: {display_context}
            - **Models Used**: {', '.join([m for m, used in [('Disease', use_disease), ('Chemical', use_chemical), ('Genetic', use_genetic)] if used])}
            - **Confidence Threshold**: {confidence_threshold}
            - **Analysis Time**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            """
            st.markdown(summary)
    
    # Footer
    st.markdown("---")
    st.markdown("""
    **About Bio-NER**
    
    This application uses the [librairy/bio-ner](https://github.com/librairy/bio-ner) package with specialized Enhanced BioBERT models:
    - Disease Model: `models/disease_ner/` (local)
    - Chemical Model: `models/chemical_ner/`  (local)
    - Genetic Model: `models/genetic_ner/` (local)
    
    Built for the RareDisease Gene Entity Prediction Project | September 2025
    """)

if __name__ == "__main__":
    main()