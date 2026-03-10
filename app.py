# EcoScepter/app.py
import os
import glob
import tempfile
import re
import streamlit as st
import gc

# Import the new modular tabs
from scripts.tab_analysis import render_analysis_tab
from scripts.tab_change import render_change_tab
from scripts.io import extract_date

# ==============================================================================
# 1. CORE CONFIGURATION & THEME LOADER
# ==============================================================================
st.set_page_config(
    layout="wide",
    page_title="EcoScepter | Remote Sensing Analytics",
    initial_sidebar_state="expanded"
)

def load_css(file_name):
    if os.path.exists(file_name):
        with open(file_name) as f:
            st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)

load_css("style.css")

# ==============================================================================
# 2. SIDEBAR: DATA INGESTION & METADATA
# ==============================================================================
with st.sidebar:
    st.markdown("## EcoScepter")
    st.markdown('<div style="font-size: 0.75rem; color: var(--text-muted); margin-top: -1rem; margin-bottom: 2rem;">V5.0 // PRO ANALYTICS</div>', unsafe_allow_html=True)
    
    st.markdown("### :material/info: CONTEXTUAL METADATA")
    loc_name = st.text_input("Location Name", key="loc_name", placeholder="e.g. Amazon Rainforest Sector 7")
    loc_desc = st.text_area("Description", key="loc_desc", placeholder="Brief description of the monitoring site...")
    # Explicitly maintained AOI configuration definition
    aoi_config = st.text_input("Area of Interest (AOI)", key="aoi_config", placeholder="e.g., [min_lon, min_lat, max_lon, max_lat]")
    
    st.divider()
    
    st.markdown("### :material/cloud_upload: DATA IMPORT")
    uploaded_files = st.file_uploader("Drop Satellite Images Here", type=["tif", "tiff"], accept_multiple_files=True)
    
    if not uploaded_files:
        st.info("ℹ️ Waiting for data...")
        st.stop()
        
    if "temp_data_dir" not in st.session_state:
        st.session_state["temp_data_dir"] = tempfile.mkdtemp()
    
    DATA_DIR = st.session_state["temp_data_dir"]
    current_upload_names = {f.name for f in uploaded_files}
    
    for uploaded_file in uploaded_files:
        file_path = os.path.join(DATA_DIR, uploaded_file.name)
        if not os.path.exists(file_path):
            with open(file_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
    
    existing_files = set(os.listdir(DATA_DIR))
    for filename in existing_files:
        if filename not in current_upload_names:
            os.remove(os.path.join(DATA_DIR, filename))

    raw_files = glob.glob(os.path.join(DATA_DIR, "*.tif"))
    if not raw_files:
        st.error("Error processing files."); st.stop()
        
    try:
        raw_files = sorted(raw_files, key=extract_date)
        st.markdown("### :material/analytics: STATUS")
        st.markdown(f"""
        <div style="background: var(--bg-panel); padding: 1.25rem; border-radius: 6px; border: 1px solid var(--border-main);">
            <div style="display:flex; justify-content:space-between; align-items:baseline;">
                <span style="font-size:0.8rem; color:var(--text-muted); font-weight:600;">LOADED SCENES</span>
                <span style="font-family:'JetBrains Mono'; font-size:1.25rem; color:var(--text-main); font-weight:700;">{len(raw_files)}</span>
            </div>
            <div style="margin-top:0.75rem; display:flex; gap:0.5rem; align-items:center;">
                <div style="width:8px; height:8px; background:var(--accent-primary); border-radius:50%; box-shadow: 0 0 8px var(--accent-primary);"></div>
                <span style="font-size:0.7rem; font-weight:600; color:var(--accent-primary); letter-spacing:0.05em;">SYSTEM READY</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    except ValueError as e:
        st.error(f"Date Parsing Error: {e}"); st.stop()

# Force garbage collection after file parsing
gc.collect()

# ==============================================================================
# 3. MAIN INTERFACE TABS
# ==============================================================================
session_title = loc_name if loc_name else "Target Area Analysis"
st.markdown(f"""<div class="header-bar"><div class="app-brand">{session_title}</div><div class="session-tag">ID: 0X8291A</div></div>""", unsafe_allow_html=True)

tab_analysis, tab_change, tab_docs = st.tabs(["VEGETATION INDICES", "CHANGE DETECTION", "DOCUMENTATION"])

safe_loc_name = re.sub(r'[^a-zA-Z0-9_]', '_', loc_name.strip()) if loc_name.strip() else ""
report_prefix = f"ecoscepter_{safe_loc_name}" if safe_loc_name else "ecoscepter"

with tab_analysis:
    render_analysis_tab(raw_files, DATA_DIR, loc_name, loc_desc, aoi_config, report_prefix)

with tab_change:
    render_change_tab(raw_files, DATA_DIR, loc_name, loc_desc, aoi_config, report_prefix)

with tab_docs:
    st.markdown("""### SYSTEM DOCUMENTATION\n#### 1. ANALYSIS WORKFLOW\n* **Automated Computation:** The engine now proactively calculates spectral trends upon data ingestion.\n* **Smart Memory:** Visual adjustments happen on-demand with active garbage collection.\n#### 2. CLASSIFICATION SYSTEM\n* **Basic Classification:** Segment image into generic Water, Clear Land, and Vegetation gradients.\n#### 3. TERMINOLOGY\n* **Vegetation Regression:** Area where biomass density has statistically significantly decreased.\n* **Vegetation Accretion:** Area where biomass density has increased.\n* **Net Spectral Delta:** The composite balance of ecological gain versus loss.""")