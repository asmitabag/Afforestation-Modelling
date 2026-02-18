"""
Test script to verify climate-based recommendations work correctly
"""
import sys
sys.path.insert(0, '.')

from src.data_loader import load_growth_curves, load_species_master
from src.climate import climate_at_latlon
from src.recommendation import recommend_species_for_location

# Load data
print("Loading data...")
df_growth = load_growth_curves()
df_species = load_species_master()

print(f"Loaded {len(df_species)} species")
print(f"Loaded {len(df_growth)} growth records")

# Test 1: Delhi (dry, moderate temp)
print("\n" + "="*60)
print("TEST 1: DELHI (Most Polluted City)")
print("="*60)
delhi_lat, delhi_lon = 28.6139, 77.2090
mat_delhi, map_delhi = climate_at_latlon(delhi_lat, delhi_lon)
print(f"Location: {delhi_lat}, {delhi_lon}")
print(f"Climate: {mat_delhi}°C, {map_delhi}mm")

delhi_recs = recommend_species_for_location(
    df_growth, df_species, delhi_lat, delhi_lon, mat_delhi, map_delhi,
    years=20, trees=1000, top_n=5
)

# Test 2: Mumbai (wet, warm)
print("\n" + "="*60)
print("TEST 2: MUMBAI (Coastal, High Rainfall)")
print("="*60)
mumbai_lat, mumbai_lon = 19.0760, 72.8777
mat_mumbai, map_mumbai = climate_at_latlon(mumbai_lat, mumbai_lon)
print(f"Location: {mumbai_lat}, {mumbai_lon}")
print(f"Climate: {mat_mumbai}°C, {map_mumbai}mm")

mumbai_recs = recommend_species_for_location(
    df_growth, df_species, mumbai_lat, mumbai_lon, mat_mumbai, map_mumbai,
    years=20, trees=1000, top_n=5
)

# Test 3: Kolkata (wet, warm)
print("\n" + "="*60)
print("TEST 3: KOLKATA (High Humidity)")
print("="*60)
kolkata_lat, kolkata_lon = 22.5726, 88.3639
mat_kolkata, map_kolkata = climate_at_latlon(kolkata_lat, kolkata_lon)
print(f"Location: {kolkata_lat}, {kolkata_lon}")
print(f"Climate: {mat_kolkata}°C, {map_kolkata}mm")

kolkata_recs = recommend_species_for_location(
    df_growth, df_species, kolkata_lat, kolkata_lon, mat_kolkata, map_kolkata,
    years=20, trees=1000, top_n=5
)

# Compare recommendations
print("\n" + "="*60)
print("COMPARISON: Are recommendations different?")
print("="*60)

delhi_top = [r['common_name'] for r in delhi_recs]
mumbai_top = [r['common_name'] for r in mumbai_recs]
kolkata_top = [r['common_name'] for r in kolkata_recs]

print(f"Delhi top 5:   {delhi_top}")
print(f"Mumbai top 5:  {mumbai_top}")
print(f"Kolkata top 5: {kolkata_top}")

if delhi_top == mumbai_top == kolkata_top:
    print("\n❌ ERROR: All locations have SAME recommendations!")
    print("Climate matching is NOT working properly.")
else:
    print("\n✅ SUCCESS: Recommendations are DIFFERENT!")
    print("Climate matching is working correctly.")

print("\n" + "="*60)
print("SCORE VARIATIONS")
print("="*60)

# Check if scores vary significantly
delhi_scores = [r['combined_score'] for r in delhi_recs]
mumbai_scores = [r['combined_score'] for r in mumbai_recs]

print(f"Delhi scores:  {delhi_scores}")
print(f"Mumbai scores: {mumbai_scores}")

if len(set(delhi_scores)) == 1:
    print("\n❌ WARNING: All scores are IDENTICAL in Delhi!")
else:
    print(f"\n✅ Delhi score range: {min(delhi_scores):.1f}% - {max(delhi_scores):.1f}%")

if len(set(mumbai_scores)) == 1:
    print("❌ WARNING: All scores are IDENTICAL in Mumbai!")
else:
    print(f"✅ Mumbai score range: {min(mumbai_scores):.1f}% - {max(mumbai_scores):.1f}%")
