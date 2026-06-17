# EcoScepter Remote Sensing Pipeline

EcoScepter operates in **two stages**:

1. **Satellite Data Extraction (Google Earth Engine)**
2. **Local Analytical Pipeline (EcoScepter Streamlit App)**
3. **This is a analytical project**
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

// Kerala
// Kakki Reservoir – Western Ghats, Kerala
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

// Near Water Body
// Lago do Tucuruí (Brazil) – Large reservoir in drier Amazon fringe
var tucuruiCenter = ee.Geometry.Point([-49.67, -3.83]);
var tucuruiROI = tucuruiCenter.buffer(12500).bounds();

// Lake Kariba (Zambia/Zimbabwe) – Semi-arid tropical reservoir
var karibaCenter = ee.Geometry.Point([28.76, -16.52]);
var karibaROI = karibaCenter.buffer(12500).bounds();

// Lake Cahora Bassa (Mozambique) – Tropical reservoir with dry climate
var cahoraBassaCenter = ee.Geometry.Point([32.88, -15.60]);
var cahoraBassaROI = cahoraBassaCenter.buffer(12500).bounds();

// Tonlé Sap edge (Cambodia dry belt) – Wetland with strong seasonal clearing
var tonleSapCenter = ee.Geometry.Point([104.20, 12.90]);
var tonleSapROI = tonleSapCenter.buffer(12500).bounds();


// AOI with clear Lands
// Cerrado Agricultural Frontier (Brazil) – Very stable clear skies
var cerradoCenter = ee.Geometry.Point([-47.50, -13.60]);
var cerradoROI = cerradoCenter.buffer(12500).bounds();

// Llanos Savanna (Venezuela) – Open tropical grassland
var llanosCenter = ee.Geometry.Point([-67.50, 7.50]);
var llanosROI = llanosCenter.buffer(12500).bounds();

// Northern Australia Savanna – Very low cloud noise
var arnhemCenter = ee.Geometry.Point([133.50, -12.70]);
var arnhemROI = arnhemCenter.buffer(12500).bounds();

// Tanzania Miombo Woodland Clearing
var miomboCenter = ee.Geometry.Point([34.00, -8.50]);
var miomboROI = miomboCenter.buffer(12500).bounds();

// ===============================
// 2. AOI REGISTRY
// ===============================
var AOIS = {

  //Kerala (Water Body / Reservoir Landscape)
  kakki: kakkiROI, // Kakki Reservoir – Western Ghats reservoir surrounded by tropical forest

  //Classic Reference Sites
  amazon: amazonROI, // Amazon rainforest reference site (dense tropical forest)
  serengeti: serengetiROI, // Serengeti savanna – open tropical grassland ecosystem
  thar: tharROI, // Thar desert fringe – arid open land
  ghats: ghatsROI, // Western Ghats tropical evergreen forest
  caatinga: caatingaROI, // Brazilian Caatinga – dry tropical shrubland
  titiarre: titiarreROI, // Guyana Shield rainforest region

  //Tropical Areas Near Large Water Bodies
  tucurui: tucuruiROI, // Tucuruí Reservoir (Brazil) – large hydroelectric reservoir on Tocantins River :contentReference[oaicite:0]{index=0}
  kariba: karibaROI, // Lake Kariba (Zambia/Zimbabwe) – major tropical reservoir
  cahora_bassa: cahoraBassaROI, // Cahora Bassa Lake (Mozambique) – Zambezi River reservoir
  tonle_sap: tonleSapROI, // Tonlé Sap Lake (Cambodia) – largest freshwater lake in SE Asia :contentReference[oaicite:1]{index=1}

  //Tropical Clear / Open Land Systems
  cerrado: cerradoROI, // Brazilian Cerrado – tropical savanna with open vegetation :contentReference[oaicite:2]{index=2}
  llanos: llanosROI, // Venezuelan Llanos – tropical grassland plains
  arnhem: arnhemROI, // Northern Australia savanna – open woodland savanna
  miombo: miomboROI // East African Miombo woodland – seasonal dry woodland
};

// Change ONLY this line to switch AOIs
var selectedAOI = 'miombo';



// 3. CONFIGURATION
var CONFIG = {

  region: AOIS[selectedAOI],
  regionName: selectedAOI,

  hazeThresh: 0.12,

  exportFolderBase: 'data',
  scale: 10,
  startYear: 2020,
  windowDays: 40,
  minObservations: 1,

  exportBands: ['B4', 'B3', 'B2', 'B8', 'B11'],

  csPlusThresh: 0.80,
  maskBuffer: 30
};

print('Initializing Pipeline for: ' + CONFIG.regionName);



// 4. LOAD & JOIN COLLECTIONS
var s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(CONFIG.region)
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 90));

var csPlus = ee.ImageCollection('GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED')
  .filterBounds(CONFIG.region);

var joined = ee.Join.saveFirst('cs_plus').apply({
  primary: s2,
  secondary: csPlus,
  condition: ee.Filter.equals({
    leftField: 'system:index',
    rightField: 'system:index'
  })
});



// 5. PRE-PROCESS & MASK
function prepAndMask(img){

  var csImg = ee.Image(img.get('cs_plus'));

  var clearMask = csImg.select('cs_cdf').gte(CONFIG.csPlusThresh);

  var erodedMask = clearMask.focal_min({
    radius: CONFIG.maskBuffer,
    units: 'meters'
  });

  var optical = img.select(['B2','B3','B4','B8','B11']).multiply(0.0001);

  var hazeMask = optical.select('B2').lt(CONFIG.hazeThresh);

  var finalMask = erodedMask.and(hazeMask);

  var imgScaled = img.addBands(optical, null, true)
                     .updateMask(finalMask);

  var ndvi = imgScaled.normalizedDifference(['B8','B4'])
                      .rename('ndvi');

  return imgScaled.addBands(ndvi);
}

var S2_Clean = ee.ImageCollection(joined).map(prepAndMask);


// 6. DYNAMIC ANCHOR SELECTION
var latestImg = S2_Clean.sort('system:time_start', false).first();

var globalAnchorDate = ee.Date(latestImg.get('system:time_start'));

var targetMonth = globalAnchorDate.get('month');
var targetDay = globalAnchorDate.get('day');
var endYear = globalAnchorDate.get('year');

globalAnchorDate.format('YYYY-MM-dd').evaluate(function(dateString){
  print('Dynamic Anchor Date Set To: ' + dateString);
});



// 7. REPLICATE SEASONAL SLICE
var yearlyImages = ee.ImageCollection(

  ee.List.sequence(CONFIG.startYear, endYear).map(function(year){

    year = ee.Number(year);

    var yearAnchor = ee.Date.fromYMD(year, targetMonth, targetDay);

    var start = yearAnchor.advance(-CONFIG.windowDays, 'day');
    var end = yearAnchor.advance(1, 'day');

    var col = S2_Clean.filterDate(start, end);

    var composite = col.qualityMosaic('ndvi');

    var finalComposite = composite.select(CONFIG.exportBands);

    return ee.Algorithms.If(
      col.size().gte(CONFIG.minObservations),

      finalComposite.set({
        'system:time_start': yearAnchor.millis(),
        'year': year,
        'image_count': col.size()
      }).toFloat(),

      null
    );

  })

).filter(ee.Filter.notNull(['system:time_start']));



// 8. MAP PREVIEW
Map.centerObject(CONFIG.region, 12);

Map.addLayer(
  yearlyImages.sort('system:time_start', false).first(),
  {bands:['B4','B3','B2'], min:0.0, max:0.15},
  CONFIG.regionName + ' Latest Composite'
);


// 9. EXPORT PIPELINE
var timestamps = yearlyImages.aggregate_array('system:time_start');

timestamps.evaluate(function(tsList){

  if(!tsList || tsList.length === 0){
    print('Warning: No valid data generated for this window.');
    return;
  }

  tsList.forEach(function(ts){

    var img = yearlyImages
      .filter(ee.Filter.eq('system:time_start', ts))
      .first();

    var d = new Date(ts);

    var day = ('0'+d.getUTCDate()).slice(-2);
    var month = ('0'+(d.getUTCMonth()+1)).slice(-2);
    var year = d.getUTCFullYear();

    var strictName = day + '_' + month + '_' + year;
    var targetFolder = CONFIG.exportFolderBase + '_' + CONFIG.regionName;

    Export.image.toDrive({
      image: img,
      description: strictName,
      fileNamePrefix: strictName,
      folder: targetFolder,
      region: CONFIG.region,
      scale: CONFIG.scale,
      maxPixels: 1e13,
      crs: 'EPSG:4326'
    });

  });

});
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