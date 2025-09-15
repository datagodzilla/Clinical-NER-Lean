"""Streamlit app scaffold to load local models and visualize entity predictions offline.
Run with: `streamlit run app/streamlit_app.py` after installing streamlit.
"""
import streamlit as st
from pathlib import Path
import pandas as pd

st.set_page_config(page_title='Offline NER Viewer')

st.title('Offline NER Viewer')

models_dir = Path(__file__).parent.parent / 'models'

st.sidebar.header('Local resources')
st.sidebar.write(f'Models dir: {models_dir}')

uploaded = st.file_uploader('Upload input Excel (with `text` column)', type=['xlsx'])

if uploaded is not None:
    df = pd.read_excel(uploaded)
    if 'text' not in df.columns:
        st.error("Uploaded file must contain a 'text' column")
    else:
        st.write('Preview')
        st.dataframe(df.head())
        # Placeholder: load local model and run NER
        st.info('This app will load local models from `models/` and show predictions. Add model loading code in `app/streamlit_app.py`.')
        if st.button('Run local NER'):
            st.write('Running NER (placeholder)')
            # ... load model from models_dir and predict
            st.success('Done - add model integration to show results')
