# 🌳 Afforestation Model - New Features Guide

## Overview

The afforestation application has been significantly enhanced with intelligent species recommendation, climate-based analysis, and air quality impact assessment features.

---

## 🆕 New Features

### 1. **Climate-Smart Species Recommendation (Map Feature)**

**Location:** `/map`

#### What it does:

- Click anywhere on the map to analyze that location's climate
- Get **Top 5 species recommendations** specifically suited for that location
- Recommendations based on:
  - **Climate Suitability (40%):** How well the species matches local temperature and precipitation
  - **CO₂ Sequestration Potential (60%):** Total carbon capture capability

#### Example Use Case:

**Delhi (28.6139°N, 77.2090°E) - Most Polluted City**

1. Click on Delhi on the map
2. System analyzes:
   - Mean Annual Temperature: ~25°C
   - Mean Annual Precipitation: ~700mm
3. Returns top 5 suitable species like:
   - Sheesham (Dalbergia sissoo) - Native to Delhi region
   - Neem (Azadirachta indica) - Drought tolerant
   - Etc.

#### Air Quality Improvement Metrics:

For each location, you'll see:

- **CO₂ Sequestered:** Total tons captured
- **PPM Reduction:** Estimated reduction in local CO₂ concentration
- **Percentage Improvement:** Air quality improvement %
- **People Benefited:** Estimated number of people helped

---

### 2. **Global Top 5 CO₂ Sequestrators**

**Location:** `/rankings`

#### What it does:

- Ranks all 51 species by pure CO₂ sequestration potential
- Climate-independent analysis
- Shows which species capture the most CO₂ globally

#### Features:

- 🥇🥈🥉 Medal system for top 3
- Detailed cards showing:
  - Species common name and scientific name
  - Total CO₂ captured
  - Wood density
  - Maximum height
  - Native region
  - Explanation of why it ranks that position

#### Combined Impact Analysis:

- Shows total CO₂ if all top 5 planted together
- Equivalent cars removed from roads
- Oxygen production estimates
- Overall environmental impact

---

### 3. **Common Names Throughout**

All species are now displayed using **common names** instead of scientific names for better user understanding.

**Examples:**

- ✅ "Teak" instead of "Tectona grandis"
- ✅ "Neem" instead of "Azadirachta indica"
- ✅ "Sal" instead of "Shorea robusta"

Scientific names are still shown as secondary information where relevant.

---

## 🔧 Technical Implementation

### New Files Created:

#### `src/recommendation.py`

Contains the recommendation engine with functions:

- `recommend_species_for_location()` - Smart species selection based on climate and CO₂ potential
- `get_top_co2_sequestrators()` - Global rankings
- `calculate_air_quality_improvement()` - Air quality metrics
- `calculate_climate_suitability()` - Climate matching algorithm

#### `templates/rankings.html`

Beautiful ranking display with:

- Color-coded cards (gold, silver, bronze)
- Detailed species information
- Environmental impact summaries

#### Updated Files:

- `app.py` - New routes and common name handling
- `templates/map.html` - Enhanced with recommendations display
- `templates/landing.html` - Links to new features
- `templates/index.html` - Links to rankings
- `src/data_loader.py` - Proper handling of species_scientific and common_name

---

## 📊 How Climate Suitability Works

### Temperature Factor (Bell Curve)

```python
temp_factor = exp(-((temperature - 25°C) / 12°C)²)
```

- Optimal at 25°C (tropical species)
- Tolerance range ±12°C
- Decreases for extreme temperatures

### Precipitation Factor (Saturation Response)

```python
rain_factor = (1.0 - exp(-precipitation / 900mm)) × 1.2
```

- Saturates around 900mm annual rainfall
- Bonus for very wet climates (up to 1.2x)

### Combined Score

```
Combined Score = (CO₂ Score × 60%) + (Climate Score × 40%)
```

---

## 🌍 Air Quality Improvement Calculation

### Metrics Calculated:

1. **CO₂ Sequestered:** Direct from model (tons)
2. **PPM Reduction:** Estimated local atmospheric CO₂ reduction
3. **Percentage Improvement:** Relative to baseline CO₂ levels
4. **People Benefited:** Rough estimate (~7 people per ton CO₂/year)

### Assumptions:

- Area: 100 km² (configurable)
- Atmospheric mixing height: 1 km
- Baseline CO₂: 450 ppm

---

## 🎯 User Workflows

### Scenario 1: Planting in Delhi (Polluted City)

1. Go to Map (`/map`)
2. Default location is Delhi (28.6139°N, 77.2090°E)
3. Click "🔍 Analyze Location"
4. See:
   - Top 5 recommended species
   - Air quality improvement estimates
   - Climate suitability scores

### Scenario 2: Finding Best Global Species

1. Go to Rankings (`/rankings`)
2. Adjust years and trees if needed
3. See top 5 CO₂ sequestrators
4. Learn why each species ranks where it does

### Scenario 3: Custom Location Analysis

1. Go to Map
2. Click anywhere on the map
3. Latitude/Longitude auto-populate
4. Click "🔍 Analyze Location"
5. Get customized recommendations

---

## 🔢 Sample Output

### Delhi Location Analysis:

```
📍 Location: Delhi (28.61°N, 77.21°E)
🌡️ Climate: MAT 25.2°C, MAP 715mm

🌳 Top 5 Recommended Species:
#1 Sheesham (Dalbergia sissoo) - Score: 87.3%
   CO₂: 2,840 tons over 20 years (1000 trees)

#2 Neem (Azadirachta indica) - Score: 84.1%
   CO₂: 2,650 tons over 20 years (1000 trees)

... etc

💨 Air Quality Impact (planting #1):
   CO₂ Sequestered: 2,840 tons
   Air Quality Improvement: ~0.063%
   People Benefited: ~19,880
   Impact: Measurable positive impact on local air quality
```

### Global Rankings:

```
🏆 Top 5 CO₂ Sequestrators (1000 trees, 20 years)

🥇 Sal (Shorea robusta) - 3,450 tons
   Exceptional wood density (0.88 g/cm³)

🥈 Jamun (Syzygium cumini) - 3,210 tons
   High density and excellent survival rate

🥉 Arjun (Terminalia arjuna) - 2,950 tons
   Strong biomass accumulation

... etc
```

---

## 📱 Navigation

### From Landing Page:

- 🌳 Dashboard - Multi-species comparison
- 🗺️ Smart Map - Location-based recommendations
- 🏆 Top Species - Global rankings

### From Dashboard:

- 🗺️ Climate-Smart Map
- 🏆 View Rankings

### From Map:

- ← Dashboard
- 🏆 Top 5 Species

---

## 🎨 Visual Enhancements

- **Color-coded rankings:** Gold (🥇), Silver (🥈), Bronze (🥉)
- **Emojis for clarity:** Trees 🌳, Maps 🗺️, Rankings 🏆, Air 💨
- **Climate info:** Temperature 🌡️ and rainfall 💧 indicators
- **Score visualization:** Green progress-style indicators

---

## 🚀 Performance Notes

- Recommendations calculated in real-time
- Climate data sampled from WorldClim rasters
- All 51 species analyzed per location
- Typical response time: <2 seconds

---

## 📝 Future Enhancements Possible

1. **Historical pollution data integration**
2. **Multi-location batch analysis**
3. **Seasonal variation modeling**
4. **Soil type considerations**
5. **Cost-benefit analysis**
6. **Export recommendations as PDF**
7. **API endpoints for programmatic access**

---

## 🐛 Troubleshooting

### Issue: No recommendations shown

- **Check:** WorldClim data files present in `data/worldclim/bio/`
- **Required files:**
  - `wc2.1_10m_bio_1.tif` (temperature)
  - `wc2.1_10m_bio_12.tif` (precipitation)

### Issue: Species not found

- **Check:** CSV files loaded correctly
- **Verify:** `species_scientific` and `common_name` columns exist

### Issue: Air quality metrics show as None

- **Cause:** Climate data not available for location (e.g., ocean)
- **Solution:** Click on land areas with valid climate data

---

## 📚 References

- **Allometric Equation:** Chave et al. 2014 (pantropical)
- **Climate Data:** WorldClim v2.1
- **Wood Density:** Global Wood Density Database (Zanne 2009)
- **Carbon Fraction:** IPCC 2006 guidelines (0.47)

---

**Version:** 2.0 with Climate Intelligence
**Last Updated:** November 2025
