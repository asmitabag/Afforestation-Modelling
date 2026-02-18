# src/recommendation.py
"""
Species recommendation engine based on climate suitability and CO2 sequestration potential.
"""
import math
import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional
from src.pollution import (
    get_pollution_score, 
    get_pollution_profile,
    calculate_project_cost,
    calculate_carbon_credit_value,
    calculate_roi
)

def calculate_climate_suitability_for_species(target_mat: float, target_map: float,
                                               native_mat: float, native_map: float) -> float:
    """
    Calculate climate suitability score based on similarity to native climate.
    
    Args:
        target_mat: Target location mean annual temperature (°C)
        target_map: Target location mean annual precipitation (mm)
        native_mat: Species native climate temperature (°C)
        native_map: Species native climate precipitation (mm)
    
    Returns:
        Suitability score between 0 and 1 (higher = more suitable)
    """
    # Temperature similarity (tolerance ±5°C optimal, ±10°C acceptable)
    temp_diff = abs(target_mat - native_mat)
    if temp_diff <= 5:
        temp_score = 1.0
    elif temp_diff <= 10:
        temp_score = 1.0 - ((temp_diff - 5) / 5) * 0.5  # Linear decrease to 0.5
    else:
        temp_score = 0.5 * math.exp(-((temp_diff - 10) / 8.0) ** 2)  # Exponential decay
    
    # Precipitation similarity (tolerance ±300mm optimal, ±600mm acceptable)
    precip_diff = abs(target_map - native_map)
    if precip_diff <= 300:
        precip_score = 1.0
    elif precip_diff <= 600:
        precip_score = 1.0 - ((precip_diff - 300) / 300) * 0.5  # Linear decrease to 0.5
    else:
        precip_score = 0.5 * math.exp(-((precip_diff - 600) / 400.0) ** 2)  # Exponential decay
    
    # Combined score (temperature weighted more heavily)
    combined = temp_score * 0.65 + precip_score * 0.35
    
    return combined


def calculate_climate_suitability(mat_c: float, map_mm: float, 
                                   optimal_temp: float = 25.0, 
                                   optimal_precip: float = 1500.0) -> float:
    """
    DEPRECATED: Use calculate_climate_suitability_for_species instead.
    Calculate climate suitability score (0-1) based on temperature and precipitation.
    
    Args:
        mat_c: Mean annual temperature (°C)
        map_mm: Mean annual precipitation (mm)
        optimal_temp: Optimal temperature for tropical species
        optimal_precip: Optimal precipitation for tropical species
    
    Returns:
        Suitability score between 0 and 1
    """
    # Temperature suitability (bell curve)
    temp_score = math.exp(-((mat_c - optimal_temp) / 12.0) ** 2)
    
    # Precipitation suitability (sigmoid-like response)
    precip_score = (1.0 - math.exp(-map_mm / 900.0))
    
    # Combined score
    return (temp_score * 0.6 + precip_score * 0.4)


def get_species_native_climate(df_species: pd.DataFrame, species_scientific: str) -> Tuple[Optional[float], Optional[float]]:
    """
    Get the native climate conditions for a species from its reference location.
    
    Args:
        df_species: Species master dataframe
        species_scientific: Scientific name of the species
    
    Returns:
        Tuple of (latitude, longitude) or (None, None) if not found
    """
    row = df_species[df_species['species_scientific'] == species_scientific]
    if row.empty:
        return None, None
    
    lat = row.iloc[0].get('latitude')
    lon = row.iloc[0].get('longitude')
    
    if pd.isna(lat) or pd.isna(lon):
        return None, None
    
    return float(lat), float(lon)


def calculate_co2_potential_score(df_growth: pd.DataFrame, df_species: pd.DataFrame,
                                   species_scientific: str, years: int = 20, 
                                   trees: int = 100) -> float:
    """
    Calculate total CO2 sequestration potential for a species.
    
    Args:
        df_growth: Growth curves dataframe
        df_species: Species master dataframe
        species_scientific: Scientific name
        years: Number of years to simulate
        trees: Number of trees
    
    Returns:
        Total CO2 in tons over the period
    """
    from src.model import agb_from_chave, total_biomass_kg, biomass_to_co2
    
    g = df_growth[df_growth["species_scientific"] == species_scientific].copy()
    if g.empty:
        return 0.0
    
    g = g[g["age_years"] <= years].copy()
    if g.empty:
        return 0.0
    
    srow = df_species[df_species["species_scientific"] == species_scientific]
    if srow.empty:
        return 0.0
    srow = srow.iloc[0]
    
    rho = float(srow.get("wood_density_g_cm3", 0.6))
    CF = float(srow.get("carbon_fraction_CF", 0.47))
    R = float(srow.get("root_to_shoot_ratio_R", 0.27))
    surv = float(srow.get("annual_survival_rate", 0.95))
    
    # Calculate biomass
    agb = agb_from_chave(g["dbh_cm"].values, g["height_m"].values, rho)
    total_biomass = total_biomass_kg(agb, R)
    
    # Apply survival
    ages = g["age_years"].values.astype(int)
    alive = np.array([trees * (surv ** t) for t in ages])
    
    # Calculate CO2
    co2_per_tree = biomass_to_co2(total_biomass, CF)
    co2_total_kg = co2_per_tree * alive
    co2_total_t = co2_total_kg / 1000.0
    
    # Return cumulative total
    return float(np.sum(co2_total_t))


def recommend_species_for_location(df_growth: pd.DataFrame, df_species: pd.DataFrame,
                                    lat: float, lon: float, mat_c: float, map_mm: float,
                                    years: int = 20, trees: int = 1000,
                                    top_n: int = 5) -> List[Dict]:
    """
    Recommend top N species for a given location based on climate suitability and CO2 potential.
    
    Args:
        df_growth: Growth curves dataframe
        df_species: Species master dataframe
        lat: Target latitude
        lon: Target longitude
        mat_c: Mean annual temperature at location (°C)
        map_mm: Mean annual precipitation at location (mm)
        years: Simulation years
        trees: Number of trees
        top_n: Number of recommendations to return
    
    Returns:
        List of dicts with species recommendations sorted by combined score
    """
    from src.climate import climate_at_latlon
    
    recommendations = []
    
    species_list = df_species["species_scientific"].unique()
    
    print(f"\n[RECOMMENDATION] Analyzing {len(species_list)} species for location ({lat:.4f}, {lon:.4f})")
    print(f"[RECOMMENDATION] Target climate: {mat_c:.1f}°C, {map_mm:.0f}mm")
    
    for species in species_list:
        # Get species info
        srow = df_species[df_species["species_scientific"] == species]
        if srow.empty:
            continue
        srow = srow.iloc[0]
        
        common_name = srow.get("common_name", species)
        
        # Get species native climate from its reference location
        native_lat = srow.get("latitude")
        native_lon = srow.get("longitude")
        
        climate_score = 0.5  # Default moderate score if no native climate data
        
        if pd.notna(native_lat) and pd.notna(native_lon):
            # Sample climate at species native location
            native_mat, native_map = climate_at_latlon(float(native_lat), float(native_lon))
            
            if native_mat is not None and native_map is not None:
                # Calculate similarity between target and native climate
                climate_score = calculate_climate_suitability_for_species(
                    mat_c, map_mm, native_mat, native_map
                )
                # Debug: print for a few species
                if len(recommendations) < 3:
                    print(f"  {common_name}: Native {native_mat:.1f}°C/{native_map:.0f}mm → Climate score: {climate_score:.3f}")
            else:
                # Fallback: use generic tropical suitability
                climate_score = calculate_climate_suitability(mat_c, map_mm)
        else:
            # Fallback: use generic tropical suitability
            climate_score = calculate_climate_suitability(mat_c, map_mm)
        
        # Calculate CO2 potential
        co2_total = calculate_co2_potential_score(df_growth, df_species, species, years, trees)
        
        if co2_total <= 0:
            continue
        
        # Calculate wood density factor for additional weighting
        wood_density = float(srow.get("wood_density_g_cm3", 0.6))
        survival_rate = float(srow.get("annual_survival_rate", 0.95))
        
        # Normalize CO2 score dynamically based on actual range
        # Don't cap at a fixed value - this will be done relative to max in dataset
        co2_score_raw = co2_total
        
        # Get pollution absorption data
        pollution_profile = get_pollution_profile(species)
        
        # Calculate average pollution score
        avg_pollution = sum([
            pollution_profile.get("PM2.5", 0),
            pollution_profile.get("PM10", 0),
            pollution_profile.get("NO2", 0),
            pollution_profile.get("SO2", 0),
            pollution_profile.get("O3", 0)
        ]) / 5.0
        
        # Calculate costs and ROI
        cost_data = calculate_project_cost(species, trees, include_maintenance=True, years=years)
        carbon_revenue = calculate_carbon_credit_value(co2_total)
        roi_data = calculate_roi(cost_data["total_cost"], carbon_revenue["revenue_inr"], years)
        
        recommendations.append({
            "species_scientific": species,
            "common_name": common_name,
            "climate_suitability": round(climate_score * 100, 1),
            "co2_potential_tons": round(co2_total, 2),
            "co2_score_raw": co2_score_raw,
            "climate_score_raw": climate_score,
            "wood_density": round(wood_density, 2),
            "survival_rate": survival_rate,
            "max_height_m": srow.get("max_height_m", "N/A"),
            "native_region": srow.get("region", "India"),
            "pollution_profile": pollution_profile,
            "pollution_score": round(avg_pollution, 1),
            "cost_data": cost_data,
            "carbon_revenue": carbon_revenue,
            "roi": roi_data
        })
    
    # Normalize CO2 scores based on actual range in this dataset
    if recommendations:
        max_co2 = max(r["co2_score_raw"] for r in recommendations)
        min_co2 = min(r["co2_score_raw"] for r in recommendations)
        co2_range = max_co2 - min_co2 if max_co2 > min_co2 else 1.0
        
        for rec in recommendations:
            # Normalize CO2 to 0-1 based on actual range
            co2_normalized = (rec["co2_score_raw"] - min_co2) / co2_range
            climate_normalized = rec["climate_score_raw"]
            
            # Combined score (50% CO2 potential, 50% climate suitability for better balance)
            combined_score = (co2_normalized * 0.5 + climate_normalized * 0.5) * 100
            rec["combined_score"] = round(combined_score, 1)
    
    # Sort by combined score
    recommendations.sort(key=lambda x: x["combined_score"], reverse=True)
    
    # Debug: Print top 5
    print(f"\n[RECOMMENDATION] Top {top_n} species:")
    for i, rec in enumerate(recommendations[:top_n], 1):
        print(f"  #{i} {rec['common_name']}: Score={rec['combined_score']:.1f}% "
              f"(Climate={rec['climate_suitability']:.1f}%, CO2={rec['co2_potential_tons']:.0f}t)")
    
    return recommendations[:top_n]


def get_top_co2_sequestrators(df_growth: pd.DataFrame, df_species: pd.DataFrame,
                               years: int = 20, trees: int = 1000,
                               top_n: int = 5) -> List[Dict]:
    """
    Get top N species globally for CO2 sequestration (without location bias).
    
    Args:
        df_growth: Growth curves dataframe
        df_species: Species master dataframe
        years: Simulation years
        trees: Number of trees
        top_n: Number of species to return
    
    Returns:
        List of dicts with top CO2 sequestrators
    """
    species_list = df_species["species_scientific"].unique()
    rankings = []
    
    for species in species_list:
        srow = df_species[df_species["species_scientific"] == species]
        if srow.empty:
            continue
        srow = srow.iloc[0]
        
        common_name = srow.get("common_name", species)
        
        # Calculate CO2 potential
        co2_total = calculate_co2_potential_score(df_growth, df_species, species, years, trees)
        
        if co2_total <= 0:
            continue
        
        rankings.append({
            "rank": 0,  # Will be set after sorting
            "species_scientific": species,
            "common_name": common_name,
            "co2_total_tons": round(co2_total, 2),
            "wood_density": round(float(srow.get("wood_density_g_cm3", 0.6)), 2),
            "max_height_m": srow.get("max_height_m", "N/A"),
            "region": srow.get("region", "India")
        })
    
    # Sort by CO2 total
    rankings.sort(key=lambda x: x["co2_total_tons"], reverse=True)
    
    # Assign ranks
    for i, item in enumerate(rankings[:top_n]):
        item["rank"] = i + 1
    
    return rankings[:top_n]


def calculate_air_quality_improvement(co2_tons: float, area_km2: float = 100, 
                                       baseline_co2_ppm: float = 450) -> Dict:
    """
    Estimate air quality improvement from CO2 sequestration.
    
    Args:
        co2_tons: Total CO2 sequestered (tons)
        area_km2: Area covered (square kilometers)
        baseline_co2_ppm: Baseline atmospheric CO2 (ppm)
    
    Returns:
        Dict with air quality metrics
    """
    # Convert tons to kg
    co2_kg = co2_tons * 1000
    
    # Estimate local CO2 reduction (simplified model)
    # Assume atmospheric mixing within boundary layer (~1 km height)
    volume_km3 = area_km2 * 1.0  # 1 km height
    volume_m3 = volume_km3 * 1e9
    
    # CO2 density at STP: ~1.98 kg/m³
    # Reduction in concentration (very simplified)
    co2_density_reduction = co2_kg / volume_m3
    
    # Convert to ppm reduction (rough estimate)
    # 1 ppm CO2 ≈ 1.96 kg/m³
    ppm_reduction = (co2_density_reduction / 1.96) * 1e6
    
    # Calculate percentage improvement
    percentage_improvement = (ppm_reduction / baseline_co2_ppm) * 100
    
    # Health benefits (trees/year)
    # Rough estimate: 1 ton CO2 sequestered ≈ improvement for ~7 people annually
    people_benefited = int(co2_tons * 7)
    
    return {
        "co2_sequestered_tons": round(co2_tons, 2),
        "ppm_reduction": round(ppm_reduction, 6),
        "percentage_improvement": round(percentage_improvement, 4),
        "people_benefited_estimate": people_benefited,
        "area_km2": area_km2,
        "interpretation": get_air_quality_interpretation(percentage_improvement)
    }


def get_air_quality_interpretation(percentage_improvement: float) -> str:
    """
    Provide interpretation of air quality improvement.
    
    Args:
        percentage_improvement: Percentage improvement in CO2 levels
    
    Returns:
        Human-readable interpretation
    """
    if percentage_improvement >= 1.0:
        return "Significant positive impact on local air quality"
    elif percentage_improvement >= 0.1:
        return "Moderate positive impact on local air quality"
    elif percentage_improvement >= 0.01:
        return "Measurable positive impact on local air quality"
    else:
        return "Minor but beneficial impact on local air quality"
