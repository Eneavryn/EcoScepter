# EcoScepter/scripts/tab_change.py
import os
import streamlit as st
import numpy as np
import pandas as pd
import io
import matplotlib.pyplot as plt
import plotly.express as px
from PIL import Image
from scipy.ndimage import binary_opening

from scripts.io import read_bands, read_metadata, extract_date
from scripts.visualize import stretch, sanitize_image, adjust_display, plot_with_grid
from scripts.indices import compute_ndvi, compute_mndwi, compute_ndbi
from scripts.masking import valid_data_mask, water_mask_from_mndwi
from scripts.change import compute_extended_stats, delta, composite_change_score, ndvi_slope
from scripts.thresholds import aggressiveness_to_threshold, apply_threshold
from scripts.assessment import otsu_threshold
from scripts.reporting import generate_change_report

p_bg, p_text = "#31363b", "#eff0f1"

def render_change_tab(raw_files, DATA_DIR, loc_name, loc_desc, aoi_config, report_prefix):
    all_dates = [extract_date(f) for f in raw_files]
    all_labels = [d.strftime("%Y-%m-%d") for d in all_dates]
    
    st.markdown("#### TEMPORAL RANGE")
    start_i, end_i = st.select_slider("TIMELINE WINDOW", options=list(range(len(raw_files))), value=(0, len(raw_files) - 1), format_func=lambda i: all_labels[i], label_visibility="collapsed")
    subset_indices = list(range(start_i, end_i + 1))
    subset_files = [raw_files[i] for i in subset_indices]
    subset_labels = [all_labels[i] for i in subset_indices]
    
    timeline_str = " >> ".join(subset_labels) if len(subset_labels) <= 4 else f"{subset_labels[0]} >> ... ({len(subset_labels)-2} frames) ... >> {subset_labels[-1]}"
    st.markdown(f'<div style="background:var(--bg-panel); padding:0.5rem 1rem; border-radius:6px; border:1px solid var(--border-main); font-family:\'JetBrains Mono\'; font-size:0.8rem; color:var(--text-muted); text-align:center; margin-bottom:1rem;">{timeline_str}</div>', unsafe_allow_html=True)
    
    if len(subset_files) < 2: st.warning("SELECT > 1 DATE"); st.stop()
    
    current_range_key = (start_i, end_i)
    if "cd_cache_key" not in st.session_state or st.session_state["cd_cache_key"] != current_range_key:
        with st.status("Computing Temporal Trends...", expanded=True) as status:
            sub_dates = [extract_date(f) for f in subset_files]
            DS = 2 
            def load_optimized(fpath):
                raw = read_bands(fpath)
                return raw[:, ::DS, ::DS] if (raw.ndim == 3 and raw.shape[1] > 500) else raw

            st.write("Streaming Raster Processing...")
            if len(subset_files) == 2:
                img0, img1 = load_optimized(subset_files[0]), load_optimized(subset_files[1])
                ndvi0, ndvi1 = compute_ndvi(img0), compute_ndvi(img1)
                ndbi0, ndbi1 = compute_ndbi(img0), compute_ndbi(img1)
                mndwi_ref = compute_mndwi(img1)
                
                water_t = float(np.clip(otsu_threshold(mndwi_ref), -0.2, 0.3))
                mask_ref = valid_data_mask(img1) & (~water_mask_from_mndwi(mndwi_ref, threshold=water_t))
                
                d_ndvi, d_ndbi = delta(ndvi0, ndvi1), delta(ndbi0, ndbi1)
                score, raw_change = composite_change_score(d_ndvi, d_ndbi, ndvi0), d_ndvi
                img_start, img_end = img0, img1
                ndvi_stack_masked = np.stack([np.where(mask_ref, ndvi0, np.nan), np.where(mask_ref, ndvi1, np.nan)])
            else:
                ndvi_list, img_start, img_end = [], None, None
                for idx, f in enumerate(subset_files):
                    current_img = load_optimized(f)
                    if idx == 0: img_start = current_img
                    elif idx == len(subset_files) - 1: img_end = current_img
                    ndvi_list.append(compute_ndvi(current_img))
                    if idx != 0 and idx != len(subset_files) - 1: del current_img
                
                ndvi_stack = np.stack(ndvi_list)
                mndwi_ref = compute_mndwi(img_end)
                water_t = float(np.clip(otsu_threshold(mndwi_ref), -0.2, 0.3))
                mask_ref = valid_data_mask(img_end) & (~water_mask_from_mndwi(mndwi_ref, threshold=water_t))
                
                ndvi_stack_masked = np.where(mask_ref, ndvi_stack, np.nan)
                years = np.array([d.year + d.timetuple().tm_yday/365.25 for d in sub_dates])
                slope = ndvi_slope(years, ndvi_stack_masked)
                score, raw_change = -slope, slope

            st.session_state["cd_result"] = {
                "score": score, "change_val": raw_change, "img_start": img_start, "img_end": img_end,
                "ndvi_stack": ndvi_stack_masked, "dates": sub_dates, "mask": mask_ref, "bounds": read_metadata(subset_files[-1]).get("bounds_wgs84")
            }
            st.session_state["cd_cache_key"] = current_range_key
            status.update(label="Trend Analysis Ready", state="complete", expanded=False)

    if "cd_result" in st.session_state:
        cd = st.session_state["cd_result"]
        with st.expander(":: VISUAL VALIDATION (BEFORE VS AFTER)", expanded=True):
            col_v1, col_v2 = st.columns(2)
            img_a = adjust_display(sanitize_image(stretch(np.stack(cd["img_start"][:3], axis=-1), pmin=2, pmax=98)))
            img_b = adjust_display(sanitize_image(stretch(np.stack(cd["img_end"][:3], axis=-1), pmin=2, pmax=98)))
            with col_v1:
                st.caption(f"INITIAL STATE: {subset_files[0].split(os.sep)[-1]}")
                st.image(img_a, use_container_width=True)
            with col_v2:
                st.caption(f"FINAL STATE: {subset_files[-1].split(os.sep)[-1]}")
                st.image(img_b, use_container_width=True)

        st.divider()
        sens = st.session_state.get("cd_sens", 0.5) 
        masked_score = np.where(cd["mask"], cd["score"], np.nan)
        
        deg_thresh = aggressiveness_to_threshold(masked_score, sens)
        deg_mask = binary_opening(apply_threshold(cd["score"], deg_thresh), structure=np.ones((3,3))) & cd["mask"]
        
        valid_change_vals = cd["change_val"][cd["mask"] & np.isfinite(cd["change_val"])]

        gain_thresh = max(np.percentile(valid_change_vals, 96 - (sens * 10)), 0.10) if valid_change_vals.size > 0 else 0.10

        gain_condition = (cd["change_val"] > gain_thresh) & (cd["change_val"] > 0.10)

        imp_mask = binary_opening(
            gain_condition,
            structure=np.ones((3,3))
        ) & cd["mask"]
                
        px_total = np.sum(cd["mask"])
        p_loss = (np.sum(deg_mask & cd["mask"]) / px_total * 100) if px_total > 0 else 0
        p_gain = (np.sum(imp_mask & cd["mask"]) / px_total * 100) if px_total > 0 else 0
        ext_stats = compute_extended_stats(cd["change_val"], cd["mask"], deg_mask, imp_mask)

        st.markdown(f'''
        <div class="metric-container" style="margin-bottom: 2rem;">
            <div class="metric-box loss"><div class="metric-label">VEGETATION REGRESSION</div><div class="metric-value" style="color:var(--accent-loss);">{p_loss:.2f}%</div><div class="metric-label" style="margin-top:0.2rem;">INTENSITY: {ext_stats["avg_loss_val"]:.3f}</div></div>
            <div class="metric-box gain"><div class="metric-label">VEGETATION ACCRETION</div><div class="metric-value" style="color:var(--accent-gain);">{p_gain:.2f}%</div><div class="metric-label" style="margin-top:0.2rem;">INTENSITY: {ext_stats["avg_gain_val"]:.3f}</div></div>
            <div class="metric-box"><div class="metric-label">NET SPECTRAL DELTA</div><div class="metric-value" style="color:var(--text-main);">{p_gain - p_loss:+.2f}%</div><div class="metric-label" style="margin-top:0.2rem;">COMPOSITE SCORE</div></div>
        </div>
        ''', unsafe_allow_html=True)
        
        c_dash, c_map = st.columns([1, 3], gap="large")
        with c_dash:
            st.markdown("##### SETTINGS")
            with st.expander(":: SENSITIVITY", expanded=True):
                sens = st.slider("Threshold Stringency", 0.0, 1.0, 0.5, 0.05, key="cd_sens")
                show_loss = st.checkbox("Show Regression", True)
                show_gain = st.checkbox("Show Accretion", True)
            with st.expander(":: MAP AESTHETICS", expanded=True):
                alpha = st.slider("Overlay Opacity", 0.0, 1.0, 0.6, 0.1, key="cd_alpha")
                cp_min, cp_max = st.slider("Base Clip %", 0, 100, (2, 98), 1, key="cd_clip")
                map_b = st.slider("Base Brightness", 0.1, 3.0, 0.30, 0.05, key="cd_bright")
                map_c = st.slider("Base Contrast", 0.1, 3.0, 1.0, 0.1, key="cd_cont")
            
        with c_map:
            rgb_base = adjust_display(sanitize_image(stretch(np.stack(cd["img_end"][:3], axis=-1), pmin=cp_min, pmax=cp_max)), brightness=map_b, contrast=map_c)
            out_img = rgb_base.copy()
            c_loss, c_gain = np.array([0.85, 0.26, 0.32]), np.array([0.15, 0.68, 0.37])
            if show_loss: out_img[deg_mask] = (1-alpha)*out_img[deg_mask] + alpha*c_loss
            if show_gain: out_img[imp_mask] = (1-alpha)*out_img[imp_mask] + alpha*c_gain
            
            cd_slot_plot, cd_slot_img = st.empty(), st.empty()
            if cd.get("bounds"):
                cd_slot_img.empty()
                plt.close('all')
                fig = plot_with_grid(sanitize_image(out_img), cd["bounds"], title=f"CHANGE MAP | SENSITIVITY: {sens}")
                cd_slot_plot.pyplot(fig, use_container_width=True); plt.close(fig)
            else:
                cd_slot_plot.empty()
                cd_slot_img.image(sanitize_image(out_img), use_container_width=True, caption=f"CHANGE MAP | SENSITIVITY: {sens}")

            img_pil = Image.fromarray((sanitize_image(out_img) * 255).astype(np.uint8))
            buf = io.BytesIO(); img_pil.save(buf, format="PNG")
            st.download_button(label=":material/download: Download Change Map", data=buf.getvalue(), file_name="change_map.png", mime="image/png")

        st.divider()
        col_chart1, col_chart2 = st.columns(2)
        with col_chart1:
            st.markdown("##### SPECTRAL PROFILING")
            if np.sum(deg_mask) > 0:
                stack = cd["ndvi_stack"]
                deg_profile = np.nanmean(stack[:, deg_mask], axis=1) 
                stable_profile = np.nanmean(stack[:, cd["mask"] & (~deg_mask)], axis=1)
                df_trend = pd.DataFrame({"Date": cd["dates"], "Regression Zone": deg_profile, "Stable Zone": stable_profile})
                fig_trend = px.line(df_trend, x="Date", y=["Regression Zone", "Stable Zone"], color_discrete_map={"Regression Zone": "#da4453", "Stable Zone": "#27ae60"})
                fig_trend.update_layout(plot_bgcolor=p_bg, paper_bgcolor=p_bg, font_color=p_text, height=350, margin=dict(l=20, r=20, t=20, b=20), legend=dict(orientation="h", y=1.1, x=0))
                st.plotly_chart(fig_trend, use_container_width=True)
            else:
                st.info("No significant change detected to profile.")
                
        with col_chart2:
            st.markdown("##### CHANGE MAGNITUDE DISTRIBUTION")
            sample_changes = valid_change_vals[::10] if len(valid_change_vals) > 10000 else valid_change_vals
            fig_hist = px.histogram(sample_changes, nbins=60, color_discrete_sequence=['#3daee9'])
            fig_hist.update_layout(plot_bgcolor=p_bg, paper_bgcolor=p_bg, font_color=p_text, height=350, margin=dict(l=20, r=20, t=20, b=20), showlegend=False, xaxis_title="Spectral Change")
            st.plotly_chart(fig_hist, use_container_width=True)

        st.divider()
        st.markdown("#### :material/summarize: REPORT EXPORT")
        c_rep1, c_rep2 = st.columns(2)
        with c_rep1:
            include_stats = st.checkbox("Include Executive Summary", True, key="cd_stats")
            include_map = st.checkbox("Include Change Map", True, key="cd_map")
        with c_rep2:
            include_hist = st.checkbox("Include Histogram", True, key="cd_hist")
            include_meta = st.checkbox("Include Metadata", True, key="cd_meta")

        if st.button("Generate Change PDF Report", type="primary"):
            with st.spinner("Compiling Change Report..."):
                map_path = os.path.join(DATA_DIR, "temp_map.png")
                img_pil.save(map_path)
                hist_path = os.path.join(DATA_DIR, "temp_hist.png")
                plt.figure(figsize=(6,4)); plt.hist(sample_changes, bins=60, color='#3daee9'); plt.title("Change Magnitude Distribution")
                plt.savefig(hist_path, bbox_inches='tight', dpi=150); plt.close()

                report_bytes = generate_change_report(
                    stats={"p_loss": p_loss, "p_gain": p_gain, "net_change": p_gain - p_loss, "avg_loss_val": ext_stats["avg_loss_val"], "avg_gain_val": ext_stats["avg_gain_val"]},
                    meta_info={"session_id": "0X8291A", "location_name": loc_name, "description": loc_desc, "aoi": aoi_config, "timeline": timeline_str, "file_count": len(subset_files), "sensitivity": sens, "brightness": map_b, "contrast": map_c, "clip": f"{cp_min}-{cp_max}%", "opacity": alpha},
                    images={'map': map_path, 'hist': hist_path}, 
                    selections={"include_stats": include_stats, "include_map": include_map, "include_hist": include_hist, "include_meta": include_meta}
                )

            st.download_button(label=":material/download: Download Change PDF Report", data=report_bytes, file_name=f"{report_prefix}_change_report.pdf", mime="application/pdf")