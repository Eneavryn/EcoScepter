# EcoScepter/scripts/tab_analysis.py
import os
import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image
from matplotlib import colormaps

from scripts.io import read_bands, read_metadata, extract_date
from scripts.visualize import stretch, index_to_rgb, plot_with_grid, sanitize_image, adjust_display
from scripts.assessment import assess_vegetation, auto_tune_assessment_thresholds
from scripts.reporting import generate_assessment_report

REFERENCE_THRESHOLDS = {
    "water_t": 0.0, "clear_t": 0.60, "veg_low": 0.60, "veg_high": 0.90
}

def render_analysis_tab(raw_files, DATA_DIR, loc_name, loc_desc, aoi_config, report_prefix):
    col_ctrl, col_view = st.columns([1, 3])
    with col_ctrl:
        st.markdown("#### INPUT SELECTION")
        selected_file = st.selectbox("SATELLITE IMAGE", options=[os.path.basename(f) for f in raw_files], label_visibility="collapsed")
        file_path = os.path.join(DATA_DIR, selected_file)
        
        if "an_cache_key" not in st.session_state or st.session_state["an_cache_key"] != selected_file:
            with st.status(f"Processing {selected_file}...", expanded=True) as status:
                st.write("Reading raster bands...")
                arr = read_bands(file_path)
                meta_run = read_metadata(file_path)
                st.write("Computing indices & masks...")
                res = assess_vegetation(arr)
                st.write("Optimizing threshold logic...")
                auto_thr = auto_tune_assessment_thresholds(res["ndvi"], res["mndwi"])
                st.session_state["analysis_result"] = {"arr": arr, "bounds": meta_run.get("bounds_wgs84"), "meta": meta_run, **res, "auto_stats": auto_thr}
                st.session_state["an_cache_key"] = selected_file
                status.update(label="Analysis Complete", state="complete", expanded=False)
        
        if "analysis_result" in st.session_state:
            st.divider()
            mean_ndvi = np.nanmean(st.session_state["analysis_result"]["ndvi"])
            st.metric("Mean Area NDVI", f"{mean_ndvi:.3f}", help="Overall vegetation health index for this scene.")
            
            st.markdown("#### VISUALIZATION")
            layer_mode = st.radio("Layer Mode", ["CLASSIFICATION", "TRUE COLOR (RGB)", "NDVI (VEGETATION)", "MNDWI (WATER)", "NDBI (CLEARINGS)"], label_visibility="collapsed")
            ar = st.session_state["analysis_result"]
            tuning_mode = "EXPLICIT (PHYSICAL)"

            if layer_mode == "CLASSIFICATION":
                with st.expander(":: CLASSIFICATION LOGIC", expanded=True):
                    tuning_mode = st.radio("Method", ["EXPLICIT (PHYSICAL)", "ADAPTIVE (OTSU)", "MANUAL"], label_visibility="collapsed")
                    if tuning_mode == "EXPLICIT (PHYSICAL)":
                        t_water, t_clear, t_vlow, t_vhigh = REFERENCE_THRESHOLDS.values()
                    elif tuning_mode == "ADAPTIVE (OTSU)":
                        stats = ar["auto_stats"]
                        t_water, t_clear, t_vlow, t_vhigh = stats["water_t"], stats["clear_t"], stats["veg_low"], stats["veg_high"]
                    else:
                        t_water = st.slider("Water", -1.0, 1.0, 0.0, 0.05, key="an_t_water")
                        t_clear = st.slider("Clear Land", -1.0, 1.0, 0.6, 0.05, key="an_t_clear")
                        t_vlow, t_vhigh = st.slider("Veg", -1.0, 1.0, (0.6, 0.9), 0.05, key="an_t_veg")

            with st.expander(":: IMAGE AESTHETICS", expanded=False):
                p_min, p_max = st.slider("Histogram Clip %", 0, 100, (2, 98), 1, key="an_clip")
                b_val = st.slider("Brightness", 0.1, 3.0, 1.0, 0.1, key="an_bright")
                c_val = st.slider("Contrast", 0.1, 3.0, 1.0, 0.1, key="an_cont")

            with st.expander(":: SCENE METADATA", expanded=False):
                st.json(st.session_state["analysis_result"].get("meta", {}))

    with col_view:
        if "analysis_result" in st.session_state:
            plt.close('all'); plt.clf()
            res = st.session_state["analysis_result"]
            base_rgb = sanitize_image(stretch(np.stack(res["arr"][:3], axis=-1), pmin=p_min, pmax=p_max))
            base_rgb = adjust_display(base_rgb, b_val, c_val)
            display_img, caption = base_rgb, "TRUE COLOR COMPOSITE"
            legend_slot = st.empty()
            
            valid_mask = ~np.isnan(res["ndvi"])
            if 't_water' not in locals(): t_water, t_clear, t_vlow, t_vhigh = REFERENCE_THRESHOLDS.values()
            
            water_mask = valid_mask & (res["mndwi"] > t_water)
            clear_mask = valid_mask & (~water_mask) & (res["ndvi"] < t_clear)
            veg_mask = valid_mask & (~water_mask) & (~clear_mask)

            if layer_mode == "NDVI (VEGETATION)":
                display_img = sanitize_image(index_to_rgb(res["ndvi"], "RdYlGn", pmin=p_min, pmax=p_max))
                caption = "NDVI (VEGETATION HEALTH)"
            elif layer_mode == "MNDWI (WATER)":
                display_img = sanitize_image(index_to_rgb(res["mndwi"], "Blues", pmin=p_min, pmax=p_max))
                caption = "MNDWI (WATER CONTENT)"
            elif layer_mode == "NDBI (CLEARINGS)":
                display_img = sanitize_image(index_to_rgb(res["ndbi"], "inferno", pmin=p_min, pmax=p_max))
                caption = "NDBI (URBAN/BAREN)"
            elif layer_mode == "CLASSIFICATION":
                overlay = base_rgb.copy()
                overlay[water_mask] = [0.18, 0.42, 0.67]
                overlay[clear_mask] = [0.55, 0.43, 0.28]
                veg_norm = np.clip((np.where(veg_mask, res["ndvi"], np.nan) - t_vlow) / (t_vhigh - t_vlow + 1e-6), 0, 1)
                overlay[veg_mask] = colormaps["YlGn"](veg_norm)[..., :3][veg_mask]
                display_img = sanitize_image(overlay)
                caption = "LAND COVER CLASSIFICATION"
                legend_slot.markdown("""<div class="legend-box"><div class="l-item"><div class="l-swatch" style="background:rgb(46, 107, 171);"></div><span>WATER</span></div><div class="l-item"><div class="l-swatch" style="background:rgb(140, 110, 71);"></div><span>CLEAR LAND</span></div><div class="l-item"><div class="l-swatch" style="background:#aadd66;"></div><span>VEG (LOW)</span></div><div class="l-item"><div class="l-swatch" style="background:#228b22;"></div><span>VEG (HIGH)</span></div></div>""", unsafe_allow_html=True)
                
                basic_stats = {"water": water_mask.sum(), "clear": clear_mask.sum(), "veg": veg_mask.sum(), "total": valid_mask.sum()}

            slot_plot, slot_img = st.empty(), st.empty()
            if res.get("bounds"):
                slot_img.empty()
                fig = plot_with_grid(display_img, res["bounds"], title=f"GEO-REFERENCED: {caption}")
                slot_plot.pyplot(fig, use_container_width=True)
                plt.close(fig) 
            else:
                slot_plot.empty()
                slot_img.image(display_img, use_container_width=True, channels="RGB", caption=caption)

            if layer_mode == "CLASSIFICATION" and basic_stats["total"] > 0:
                st.markdown("##### Class Distribution")
                tot = basic_stats["total"]
                c_w, c_c, c_v = st.columns(3)
                c_w.metric("Water", f"{(basic_stats['water']/tot*100):.1f}%")
                c_c.metric("Clear Land", f"{(basic_stats['clear']/tot*100):.1f}%")
                c_v.metric("Vegetation", f"{(basic_stats['veg']/tot*100):.1f}%")

            st.divider()
            st.markdown("#### :material/summarize: ASSESSMENT REPORT EXPORT")
            c_exp1, c_exp2, c_exp3 = st.columns(3)
            with c_exp1:
                include_tc = st.checkbox("Include True Color", True)
                include_ndvi = st.checkbox("Include NDVI Map", True)
                include_basic = st.checkbox("Include Basic Classification", True)
                include_stats = st.checkbox("Include Statistics", True)
                include_meta = st.checkbox("Include Metadata", True)
            with c_exp2:
                include_legend = st.checkbox("Include Legend", True)
            with c_exp3:
                st.info("Report will use the currently selected classification methods and threshold values.")

            if st.button("Generate Assessment PDF Report", type="primary"):
                with st.spinner("Compiling Assessment Report..."):
                    selections = {"include_tc": include_tc, "include_ndvi": include_ndvi, "include_basic": include_basic, "include_stats": include_stats, "include_meta": include_meta, "include_legend": include_legend, "basic_method": tuning_mode, "t_water": t_water if 't_water' in locals() else REFERENCE_THRESHOLDS["water_t"], "t_clear": t_clear if 't_clear' in locals() else REFERENCE_THRESHOLDS["clear_t"]}
                    images_dict = {}

                    if include_tc:
                        p_tc_path = os.path.join(DATA_DIR, "tc_rep.png")
                        Image.fromarray((base_rgb * 255).astype(np.uint8)).save(p_tc_path)
                        images_dict["tc"] = p_tc_path

                    if include_ndvi:
                        p_ndvi_path = os.path.join(DATA_DIR, "ndvi_rep.png")
                        Image.fromarray((sanitize_image(index_to_rgb(res["ndvi"], "RdYlGn", pmin=p_min, pmax=p_max)) * 255).astype(np.uint8)).save(p_ndvi_path)
                        images_dict["ndvi"] = p_ndvi_path
                        hist_path = os.path.join(DATA_DIR, "ndvi_hist.png")
                        plt.figure(figsize=(6, 4)); plt.hist(res["ndvi"].flatten(), bins=80, color='green'); plt.title("NDVI Distribution")
                        plt.savefig(hist_path, bbox_inches='tight', dpi=150); plt.close()
                        images_dict["hist"] = hist_path
                    
                    if include_basic:
                        mw = valid_mask & (res["mndwi"] > selections["t_water"])
                        mc = valid_mask & (~mw) & (res["ndvi"] < selections["t_clear"])
                        mv = valid_mask & (~mw) & (~mc)
                        p_basic_path = os.path.join(DATA_DIR, "basic_rep.png")
                        t_vl, t_vh = REFERENCE_THRESHOLDS["veg_low"], REFERENCE_THRESHOLDS["veg_high"]
                        ov_basic = base_rgb.copy()
                        ov_basic[mw] = [0.18, 0.42, 0.67]
                        ov_basic[mc] = [0.55, 0.43, 0.28]
                        v_norm = np.clip((np.where(mv, res["ndvi"], np.nan) - t_vl) / (t_vh - t_vl + 1e-6), 0, 1)
                        ov_basic[mv] = colormaps["YlGn"](v_norm)[..., :3][mv]
                        Image.fromarray((sanitize_image(ov_basic) * 255).astype(np.uint8)).save(p_basic_path)
                        images_dict["basic"] = p_basic_path

                    tot = valid_mask.sum()
                    stats = {
                        "mean_ndvi": mean_ndvi,
                        "pct_water": (mw.sum()/tot*100) if (include_basic and tot > 0) else 0,
                        "pct_clear": (mc.sum()/tot*100) if (include_basic and tot > 0) else 0,
                        "pct_veg": (mv.sum()/tot*100) if (include_basic and tot > 0) else 0,
                    }
                    meta_info = {"location_name": loc_name, "description": loc_desc, "aoi": aoi_config, "date": extract_date(file_path).strftime("%Y-%m-%d"), "scene": selected_file, **res["meta"]}
                    pdf_bytes = generate_assessment_report(stats=stats, meta_info=meta_info, images=images_dict, selections=selections)

                st.download_button(label=":material/download: Download Assessment PDF Report", data=pdf_bytes, file_name=f"{report_prefix}_assessment_report.pdf", mime="application/pdf")