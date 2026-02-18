# Afforestation Model API Documentation

## Base URL

```
http://localhost:5050
```

## CORS

CORS is enabled for all `/api/*` endpoints, allowing requests from any origin during development.

---

## Endpoints

### 1. Health Check

Check if the API is running.

**Endpoint:** `GET /api/health`

**Response:**

```json
{
  "status": "ok",
  "message": "Afforestation Model API is running",
  "version": "1.0.0",
  "species_count": 49
}
```

---

### 2. Get All Species

Retrieve list of all available tree species.

**Endpoint:** `GET /api/species`

**Response:**

```json
{
  "success": true,
  "count": 49,
  "species": [
    {
      "common_name": "Teak",
      "scientific_name": "Tectona grandis",
      "native_region": "South India",
      "latitude": 13.0827,
      "longitude": 80.2707,
      "wood_density": 0.55,
      "max_height_m": 40
    },
    ...
  ]
}
```

---

### 3. Get Climate Data

Get climate data for a specific location.

**Endpoint:** `POST /api/climate`

**Request Body:**

```json
{
  "latitude": 28.6139,
  "longitude": 77.209
}
```

**Response:**

```json
{
  "success": true,
  "latitude": 28.6139,
  "longitude": 77.209,
  "climate": {
    "mean_annual_temp_c": 25.3,
    "mean_annual_precipitation_mm": 714.5
  }
}
```

---

### 4. Get Species Recommendations

Get top species recommendations for a location based on climate suitability and CO₂ sequestration.

**Endpoint:** `POST /api/recommendations`

**Request Body:**

```json
{
  "latitude": 28.6139,
  "longitude": 77.209,
  "years": 30,
  "trees": 1000,
  "top_n": 5
}
```

**Response:**

```json
{
  "success": true,
  "location": {
    "latitude": 28.6139,
    "longitude": 77.209,
    "climate": {
      "mean_annual_temp_c": 25.3,
      "mean_annual_precipitation_mm": 714.5
    }
  },
  "parameters": {
    "years": 30,
    "trees": 1000,
    "top_n": 5
  },
  "recommendations": [
    {
      "rank": 1,
      "common_name": "Jamun",
      "scientific_name": "Syzygium cumini",
      "native_region": "Eastern India",
      "climate_suitability_percent": 95.2,
      "co2_potential_tons": 11551.3,
      "combined_score_percent": 89.5,
      "pollution_profile": {
        "PM2_5": 5,
        "PM10": 4,
        "NO2": 4,
        "SO2": 3,
        "O3": 4,
        "notes": "Excellent for PM2.5 and PM10 absorption..."
      },
      "cost_analysis": {
        "sapling_cost_inr": 150000,
        "maintenance_cost_inr": 540000,
        "water_cost_inr": 1560000,
        "labor_cost_inr": 450000,
        "total_cost_inr": 2700000,
        "cost_per_tree_inr": 2700
      },
      "carbon_revenue": {
        "price_per_ton_usd": 20,
        "revenue_inr": 19251667,
        "revenue_range_low_inr": 14438750,
        "revenue_range_high_inr": 28877500
      },
      "roi": {
        "net_profit_inr": 16551667,
        "roi_percentage": 613.0,
        "payback_years": 0.14,
        "profitable": true
      }
    },
    ...
  ]
}
```

---

### 5. Get Global Rankings

Get top CO₂ sequestrators globally (independent of location).

**Endpoint:** `POST /api/rankings`

**Request Body:**

```json
{
  "years": 30,
  "trees": 1000,
  "top_n": 5
}
```

**Response:**

```json
{
  "success": true,
  "parameters": {
    "years": 30,
    "trees": 1000,
    "top_n": 5
  },
  "rankings": [
    {
      "rank": 1,
      "common_name": "Teak",
      "scientific_name": "Tectona grandis",
      "native_region": "South India",
      "co2_potential_tons": 15234.7
    },
    ...
  ]
}
```

---

### 6. Calculate CO₂ for Specific Species

Calculate detailed CO₂ sequestration data for a specific species over time.

**Endpoint:** `POST /api/calculate`

**Request Body:**

```json
{
  "species": "Teak",
  "years": 30,
  "trees": 1000,
  "latitude": 28.6139,
  "longitude": 77.209
}
```

**Parameters:**

- `species` (string, required): Common or scientific name
- `years` (integer, optional): Default 30
- `trees` (integer, optional): Default 1000
- `latitude` (float, optional): Include for climate-adjusted calculations
- `longitude` (float, optional): Include for climate-adjusted calculations

**Response:**

```json
{
  "success": true,
  "species": {
    "common_name": "Teak",
    "scientific_name": "Tectona grandis"
  },
  "parameters": {
    "years": 30,
    "trees": 1000
  },
  "location": {
    "latitude": 28.6139,
    "longitude": 77.209
  },
  "climate": {
    "mat_c": 25.3,
    "map_mm": 714.5,
    "multiplier": 0.85,
    "description": "Climate slightly cooler/drier than optimal"
  },
  "data": [
    {
      "age_years": 0,
      "trees_alive": 1000,
      "co2_tons_annual": 0.0,
      "co2_tons_cumulative": 0.0
    },
    {
      "age_years": 1,
      "trees_alive": 950,
      "co2_tons_annual": 45.2,
      "co2_tons_cumulative": 45.2
    },
    ...
    {
      "age_years": 30,
      "trees_alive": 523,
      "co2_tons_annual": 1234.5,
      "co2_tons_cumulative": 15234.7
    }
  ]
}
```

---

## Error Responses

All endpoints return errors in the following format:

```json
{
  "success": false,
  "error": "Error description here"
}
```

**Common HTTP Status Codes:**

- `200`: Success
- `400`: Bad Request (invalid parameters)
- `500`: Internal Server Error

---

## Usage Examples

### JavaScript/TypeScript (Next.js)

```typescript
// Get recommendations
const getRecommendations = async (lat: number, lon: number) => {
  const response = await fetch("http://localhost:5050/api/recommendations", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      latitude: lat,
      longitude: lon,
      years: 30,
      trees: 1000,
      top_n: 5,
    }),
  });

  const data = await response.json();
  return data;
};

// Get all species
const getSpecies = async () => {
  const response = await fetch("http://localhost:5050/api/species");
  const data = await response.json();
  return data.species;
};

// Calculate for specific species
const calculateCO2 = async (species: string, lat: number, lon: number) => {
  const response = await fetch("http://localhost:5050/api/calculate", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      species,
      latitude: lat,
      longitude: lon,
      years: 30,
      trees: 1000,
    }),
  });

  const data = await response.json();
  return data;
};
```

### Python

```python
import requests

# Get recommendations
response = requests.post('http://localhost:5050/api/recommendations', json={
    'latitude': 28.6139,
    'longitude': 77.2090,
    'years': 30,
    'trees': 1000,
    'top_n': 5
})
recommendations = response.json()

# Get species list
response = requests.get('http://localhost:5050/api/species')
species_list = response.json()['species']

# Calculate CO2
response = requests.post('http://localhost:5050/api/calculate', json={
    'species': 'Teak',
    'latitude': 28.6139,
    'longitude': 77.2090,
    'years': 30,
    'trees': 1000
})
data = response.json()
```

### cURL

```bash
# Health check
curl http://localhost:5050/api/health

# Get species
curl http://localhost:5050/api/species

# Get recommendations
curl -X POST http://localhost:5050/api/recommendations \
  -H "Content-Type: application/json" \
  -d '{
    "latitude": 28.6139,
    "longitude": 77.2090,
    "years": 30,
    "trees": 1000,
    "top_n": 5
  }'

# Get climate
curl -X POST http://localhost:5050/api/climate \
  -H "Content-Type: application/json" \
  -d '{
    "latitude": 28.6139,
    "longitude": 77.2090
  }'
```

---

## Installation & Setup

1. Install dependencies (including Flask-CORS):

```bash
pip install -r requirements.txt
```

2. Run the server:

```bash
python app.py
```

The API will be available at `http://localhost:5050`

---

## Notes

- **Climate Adjustment**: When latitude/longitude are provided in the `/api/calculate` endpoint, CO₂ values are adjusted based on climate suitability for that species at that location.

- **Pollution Ratings**: Star ratings (1-5) indicate effectiveness at absorbing different pollutants:

  - PM2.5: Fine particulate matter
  - PM10: Coarse particulate matter
  - NO₂: Nitrogen dioxide
  - SO₂: Sulfur dioxide
  - O₃: Ozone

- **Cost Analysis**: Includes sapling costs, maintenance (varying by year), water, and labor.

- **Carbon Revenue**: Based on carbon credit prices ($15-30/ton CO₂), converted to INR.

- **ROI**: Calculated as `(Carbon Revenue - Total Cost) / Total Cost × 100`

---

## Contact & Support

For issues or questions, please refer to the main project documentation.
