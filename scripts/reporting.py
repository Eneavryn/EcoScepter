# EcoScepter/scripts/reporting.py
import os
from datetime import datetime
from fpdf import FPDF

class EcoReport(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 12)
        self.set_text_color(200, 200, 200)
        self.cell(0, 10, 'EcoScepter | Analytics Report', 0, 1, 'R')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.set_text_color(128)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

def generate_assessment_report(stats: dict, meta_info: dict, images: dict, selections: dict) -> bytes:
    """
    Generates an EcoScepter Assessment Report for individual scenes dynamically based on user selections.
    """
    pdf = EcoReport()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    
    # --- TITLE SECTION ---
    pdf.set_font("Arial", "B", 24)
    pdf.set_text_color(20, 20, 20)
    pdf.cell(0, 15, "EcoScepter Assessment Report", ln=True)
    
    # --- METADATA SECTION ---
    pdf.set_font("Arial", "", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 5, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", ln=True)
    loc_name = meta_info.get("location_name", "").strip()
    if loc_name:
        pdf.cell(0, 5, f"Location Name: {loc_name}", ln=True)
    
    desc = meta_info.get("description", "").strip()
    if desc:
        pdf.ln(2)
        pdf.multi_cell(0, 5, f"Description:\n{desc}")
    pdf.ln(10)

    # --- VEGETATION SUMMARY & STATISTICS ---
    if selections.get("include_stats", True):
        pdf.set_font("Arial", "B", 14)
        pdf.set_text_color(0)
        pdf.cell(0, 10, "1. Vegetation Summary", ln=True)
        pdf.set_font("Arial", "", 11)
        
        mean_ndvi = stats.get('mean_ndvi', 0)
        if mean_ndvi > 0.6: veg_health = "High vegetation health"
        elif mean_ndvi >= 0.3: veg_health = "Moderate vegetation health"
        else: veg_health = "Low vegetation health"

        pdf.cell(0, 8, f"Mean Area NDVI: {mean_ndvi:.3f}", ln=True)
        pdf.cell(0, 8, f"Health Category: {veg_health}", ln=True)
        pdf.ln(5)

        # --- LAND COVER COMPOSITION ---
        pdf.set_font("Arial", "B", 14)
        pdf.cell(0, 10, "2. Land Cover Composition", ln=True)
        pdf.set_font("Arial", "", 11)
        
        categories = [
            ("Water", f"{stats.get('pct_water', 0):.2f}%"),
            ("Clear Land", f"{stats.get('pct_clear', 0):.2f}%"),
            ("Dry Soil", f"{stats.get('pct_dry_soil', 0):.2f}%"),
            ("Dense Vegetation", f"{stats.get('pct_dveg', 0):.2f}%"),
            ("Agricultural Vegetation", f"{stats.get('pct_agri', 0):.2f}%"),
            ("Sparse Vegetation", f"{stats.get('pct_sveg', 0):.2f}%"),
        ]
        
        pdf.set_fill_color(245, 245, 245)
        for label, value in categories:
            pdf.cell(95, 8, label, 1, 0, 'L', 1)
            pdf.cell(95, 8, value, 1, 1, 'R', 0)
        pdf.ln(10)

    # --- CLASSIFICATION PARAMETERS ---
    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, "Classification Parameters", ln=True)
    pdf.set_font("Arial", "", 10)
    pdf.cell(0, 6, f"Basic Method: {selections.get('basic_method', 'N/A')}", ln=True)
    pdf.cell(0, 6, f"  - Water Threshold (MNDWI): {selections.get('t_water', 'N/A'):.2f}", ln=True)
    pdf.cell(0, 6, f"  - Clear Land Threshold (NDVI): {selections.get('t_clear', 'N/A'):.2f}", ln=True)
    
    pdf.ln(2)
    pdf.cell(0, 6, f"Advanced Method: {selections.get('advanced_method', 'N/A')}", ln=True)
    pdf.cell(0, 6, f"  - Water Threshold (MNDWI): {selections.get('adv_t_water', 'N/A'):.2f}", ln=True)
    pdf.cell(0, 6, f"  - Vegetation Low (NDVI): {selections.get('adv_t_vlow', 'N/A'):.2f}", ln=True)
    pdf.cell(0, 6, f"  - Vegetation High (NDVI): {selections.get('adv_t_vhigh', 'N/A'):.2f}", ln=True)
    pdf.cell(0, 6, f"  - Clear Land Threshold (NDBI): {selections.get('adv_t_clear', 'N/A'):.2f}", ln=True)
    pdf.ln(10)

    # --- LEGEND SECTION ---
    if selections.get("include_legend", True):
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, "Map Legend", ln=True)
        pdf.set_font("Arial", "", 10)
        
        legend_colors = [
            ("Water", (46, 107, 171)),
            ("Dense Vegetation", (41, 115, 51)),
            ("Agricultural Vegetation", (102, 184, 82)),
            ("Sparse Vegetation", (184, 222, 153)),
            ("Dry Soil", (201, 171, 122)),
            ("Clear Land", (140, 110, 71))
        ]
        
        for name, rgb in legend_colors:
            pdf.set_fill_color(*rgb)
            pdf.cell(10, 5, "", border=1, fill=True)
            pdf.set_xy(pdf.get_x() + 2, pdf.get_y())
            pdf.cell(0, 5, name, ln=True)
            pdf.ln(1)
        pdf.ln(10)

    # --- VISUAL MAPS ---
    pdf.add_page()
    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, "Visual Maps & Data", ln=True)
    pdf.ln(5)
    
    map_configs = []
    if selections.get("include_tc", True) and "tc" in images:
        map_configs.append(('tc', 'True Color Composite'))
    if selections.get("include_ndvi", True) and "ndvi" in images:
        map_configs.append(('ndvi', 'NDVI Map (Vegetation Index)'))
    if selections.get("include_basic", True) and "basic" in images:
        map_configs.append(('basic', 'Basic Classification'))
    if selections.get("include_adv", True) and "adv" in images:
        map_configs.append(('adv', 'Advanced Classification'))
    if "hist" in images:
        map_configs.append(('hist', 'NDVI Distribution'))
        
    for key, title in map_configs:
        try:
            # Force page break if image will overflow
            if pdf.get_y() > 200:
                pdf.add_page()
            
            pdf.set_font("Arial", "B", 12)
            pdf.cell(0, 8, title, ln=True)
            pdf.image(images[key], x=20, w=170)
            pdf.set_y(pdf.get_y() + 5)
            pdf.ln(5)
        except Exception as e:
            pdf.cell(0, 8, f"[Error loading {title} image: {str(e)}]", ln=True)

    # --- TECHNICAL METADATA ---
    if selections.get("include_meta", True):
        pdf.add_page()
        pdf.set_font("Arial", "B", 14)
        pdf.cell(0, 10, "Technical Metadata", ln=True)
        pdf.set_font("Courier", "", 10)
        
        tech_txt = f"""
        -- RASTER PROPERTIES --
        Scene Date:     {meta_info.get('date', 'N/A')}
        Scene File:     {meta_info.get('scene', 'N/A')}
        Image Width:    {meta_info.get('width', 'N/A')}
        Image Height:   {meta_info.get('height', 'N/A')}
        Band Count:     {meta_info.get('count', 'N/A')}
        Driver:         {meta_info.get('driver', 'N/A')}
        Coordinate Sys: {meta_info.get('crs_raw', 'N/A')}
        """
        pdf.multi_cell(0, 6, tech_txt)

    return pdf.output(dest='S').encode('latin-1')


def generate_change_report(
    stats: dict, 
    meta_info: dict,
    images: dict, 
    selections: dict
) -> bytes:
    """
    Generates a PDF report based on user selections.
    """
    pdf = EcoReport()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    
    # --- TITLE SECTION ---
    pdf.set_font("Arial", "B", 24)
    pdf.set_text_color(20, 20, 20)
    pdf.cell(0, 15, "Change Detection Analysis", ln=True)
    
    pdf.set_font("Arial", "", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 5, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", ln=True)
    pdf.cell(0, 5, f"Session ID: {meta_info.get('session_id', 'N/A')}", ln=True)
    
    # Contextual Metadata Injection
    loc_name = meta_info.get("location_name", "").strip()
    if loc_name:
        pdf.cell(0, 5, f"Location Name: {loc_name}", ln=True)
        
    desc = meta_info.get("description", "").strip()
    if desc:
        pdf.ln(2)
        pdf.multi_cell(0, 5, f"Description:\n{desc}")
        
    pdf.ln(10)

    # --- 1. GLOBAL STATISTICS ---
    if selections.get("include_stats", True):
        pdf.set_font("Arial", "B", 14)
        pdf.set_text_color(0)
        pdf.cell(0, 10, "1. Executive Summary", ln=True)
        
        pdf.set_font("Arial", "", 11)
        pdf.set_fill_color(245, 245, 245)
        
        # Simple Table
        metrics = [
            ("Total Loss Detected", f"{stats['p_loss']:.2f}%"),
            ("Total Gain Detected", f"{stats['p_gain']:.2f}%"),
            ("Net Ecological Shift", f"{stats['net_change']:+.2f}%"),
            ("Avg. Degradation Intensity", f"{stats['avg_loss_val']:.4f}"),
            ("Avg. Recovery Intensity", f"{stats['avg_gain_val']:.4f}"),
        ]
        
        for label, value in metrics:
            pdf.cell(95, 8, label, 1, 0, 'L', 1)
            pdf.cell(95, 8, value, 1, 1, 'R', 0)
        pdf.ln(10)

    # --- 2. CHANGE MAP VISUALIZATION ---
    if selections.get("include_map", True) and "map" in images:
        pdf.set_font("Arial", "B", 14)
        pdf.cell(0, 10, "2. Geospatial Change Map", ln=True)
        pdf.ln(2)
        
        # Image fits within page width (approx 190mm)
        try:
            pdf.image(images['map'], x=10, w=190)
            pdf.ln(5)
            pdf.set_font("Arial", "I", 9)
            pdf.multi_cell(0, 5, f"Figure 1: Spatial distribution of change. Purple indicates degradation/loss, Green indicates gain/recovery. Sensitivity Setting: {meta_info.get('sensitivity', 'N/A')}")
        except Exception as e:
            pdf.cell(0, 10, f"Error loading map image: {str(e)}", ln=True)
        pdf.ln(10)

    # --- 3. DISTRIBUTION ANALYSIS ---
    if selections.get("include_hist", True) and "hist" in images:
        pdf.set_font("Arial", "B", 14)
        pdf.cell(0, 10, "3. Change Magnitude Distribution", ln=True)
        pdf.ln(2)
        try:
            pdf.image(images['hist'], x=30, w=150)
            pdf.ln(5)
            pdf.set_font("Arial", "I", 9)
            pdf.multi_cell(0, 5, "Figure 2: Histogram of spectral change values. Skewness towards negative values indicates prevalent degradation.")
        except Exception as e:
             pdf.cell(0, 10, f"Error loading histogram: {str(e)}", ln=True)
        pdf.ln(10)

    # --- 4. METADATA (UPDATED) ---
    if selections.get("include_meta", True):
        pdf.add_page()
        pdf.set_font("Arial", "B", 14)
        pdf.cell(0, 10, "4. Technical & Visual Metadata", ln=True)
        
        pdf.set_font("Courier", "", 9)
        meta_txt = f"""
        -- DATA PARAMETERS --
        Timeline:       {meta_info.get('timeline', 'N/A')}
        Algorithm:      {meta_info.get('algorithm', 'N/A')}
        Input Scenes:   {meta_info.get('file_count', 0)}
        
        -- ANALYSIS PARAMETERS --
        Sensitivity:    {meta_info.get('sensitivity', 0.5)}
        
        -- VISUAL PARAMETERS --
        Brightness:     {meta_info.get('brightness', 'N/A')}
        Contrast:       {meta_info.get('contrast', 'N/A')}
        Clip Range:     {meta_info.get('clip', 'N/A')}
        Opacity:        {meta_info.get('opacity', 'N/A')}
        """
        pdf.multi_cell(0, 5, meta_txt)

    return pdf.output(dest='S').encode('latin-1')