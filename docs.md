# EcoScepter Remote Sensing Pipeline

EcoScepter operates in **two stages**:

1. **Satellite Data Extraction (Google Earth Engine)**
2. **Local Analytical Pipeline (EcoScepter Streamlit App)**

The workflow is intentionally simple:

```
Google Earth Engine
        │
        │  Export GeoTIFF
        ▼
Local TIFF Dataset
        │
        │  Load into EcoScepter
        ▼
Spectral Analysis + Change Detection
```

---

# 1. Data Extraction Pipeline (Google Earth Engine)

Satellite imagery is exported from **Google Earth Engine (GEE)** using a preprocessing pipeline designed to generate **clean seasonal composites**.

The pipeline:

- Defines ecological **Areas of Interest (AOIs)**
- Applies **Cloud Score+ masking**
- Removes haze artifacts
- Uses **NDVI-driven quality mosaics**
- Produces **yearly seasonal composites**
- Exports **multi-band GeoTIFFs**

Exported bands:

| Band | Description |
|-----|-------------|
| B4 | Red |
| B3 | Green |
| B2 | Blue |
| B8 | Near Infrared |
| B11 | Shortwave Infrared |

These are required for vegetation and change analysis.

---

# 2. Google Earth Engine Export Script

```javascript
// 1. DEFINE AOIs — 25km x 25km

var kakkiCenter = ee.Geometry.Point([77.15, 9.35]);
var kakkiROI = kakkiCenter.buffer(12500).bounds();

var amazonCenter = ee.Geometry.Point([-62.0, -3.0]);
var amazonROI = amazonCenter.buffer(12500).bounds();

var serengetiCenter = ee.Geometry.Point([34.8, -2.3]);
var serengetiROI = serengetiCenter.buffer(12500).bounds();

var tharCenter = ee.Geometry.Point([71.0, 27.0]);
var tharROI = tharCenter.buffer(12500).bounds();

var ghatsCenter = ee.Geometry.Point([75.3, 11.5]);
var ghatsROI = ghatsCenter.buffer(12500).bounds();

var caatingaCenter = ee.Geometry.Point([-40.5, -9.2]);
var caatingaROI = caatingaCenter.buffer(12500).bounds();

var titiarreCenter = ee.Geometry.Point([-61.21, 2.72]);
var titiarreROI = titiarreCenter.buffer(12500).bounds();

var tucuruiCenter = ee.Geometry.Point([-49.67, -3.83]);
var tucuruiROI = tucuruiCenter.buffer(12500).bounds();

var karibaCenter = ee.Geometry.Point([28.76, -16.52]);
var karibaROI = karibaCenter.buffer(12500).bounds();

var cahoraBassaCenter = ee.Geometry.Point([32.88, -15.60]);
var cahoraBassaROI = cahoraBassaCenter.buffer(12500).bounds();

var tonleSapCenter = ee.Geometry.Point([104.20, 12.90]);
var tonleSapROI = tonleSapCenter.buffer(12500).bounds();

var cerradoCenter = ee.Geometry.Point([-47.50, -13.60]);
var cerradoROI = cerradoCenter.buffer(12500).bounds();

var llanosCenter = ee.Geometry.Point([-67.50, 7.50]);
var llanosROI = llanosCenter.buffer(12500).bounds();

var arnhemCenter = ee.Geometry.Point([133.50, -12.70]);
var arnhemROI = arnhemCenter.buffer(12500).bounds();

var miomboCenter = ee.Geometry.Point([34.00, -8.50]);
var miomboROI = miomboCenter.buffer(12500).bounds();

var AOIS = {
  kakki: kakkiROI,
  amazon: amazonROI,
  serengeti: serengetiROI,
  thar: tharROI,
  ghats: ghatsROI,
  caatinga: caatingaROI,
  titiarre: titiarreROI,
  tucurui: tucuruiROI,
  kariba: karibaROI,
  cahora_bassa: cahoraBassaROI,
  tonle_sap: tonleSapROI,
  cerrado: cerradoROI,
  llanos: llanosROI,
  arnhem: arnhemROI,
  miombo: miomboROI
};

// Change AOI
var selectedAOI = 'miombo';

var CONFIG = {
  region: AOIS[selectedAOI],
  regionName: selectedAOI,
  hazeThresh: 0.12,
  exportFolderBase: 'data',
  scale: 10,
  startYear: 2020,
  windowDays: 40,
  minObservations: 1,
  exportBands: ['B4','B3','B2','B8','B11'],
  csPlusThresh: 0.80,
  maskBuffer: 30
};
```

*(Remaining processing performs cloud masking, NDVI mosaicking, and yearly exports.)*

Exports follow this naming convention:

```
DD_MM_YYYY.tif
```

Example:

```
14_09_2023.tif
```

---

# 3. Analytical Pipeline (EcoScepter)

After exporting TIFF files, they are processed by the **EcoScepter Streamlit application**.

The analytical pipeline performs:

### Data Ingestion
- Upload multiple GeoTIFF scenes
- Automatic chronological sorting
- Temporary storage during session

### Vegetation Analysis
Spectral indices computed:

- NDVI
- Vegetation density trends
- biomass gradients

### Change Detection
Multi-temporal comparison between scenes:

- vegetation regression
- vegetation accretion
- net ecological delta

### Classification
Basic land segmentation:

- Water
- Clear land
- Vegetation

---

# 4. Workflow Summary

```
GEE Sentinel-2 Collection
        │
        │ cloud + haze filtering
        │ NDVI quality mosaics
        ▼
Seasonal Composite
        │
        │ Export GeoTIFF
        ▼
EcoScepter App
        │
        ├ Vegetation Indices
        ├ Change Detection
        └ Ecological Trends
```

---

# 5. Purpose

The system is designed for **rapid ecological monitoring** using Sentinel-2 imagery.

Typical use cases:

- vegetation recovery analysis
- deforestation monitoring
- reservoir landscape change
- savanna ecosystem dynamics

---

# 6. Notes

- Sentinel-2 spatial resolution: **10m**
- Composite window: **±40 days**
- Cloud filtering: **Cloud Score+**
- Export CRS: **EPSG:4326**

---

EcoScepter provides a **minimal but robust pipeline** for converting raw satellite imagery into interpretable ecological insights.