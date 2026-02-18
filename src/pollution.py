# src/pollution.py
"""
Pollution-specific tree recommendations and cost analysis.
"""
from typing import Dict, List, Optional
import pandas as pd


# Pollution absorption data based on research studies
# PM2.5, PM10, NO2, SO2, O3 absorption capabilities (scale: 0-5)
# 5 = Excellent, 4 = Very Good, 3 = Good, 2 = Moderate, 1 = Low, 0 = Minimal
POLLUTION_DATA = {
    "Tectona grandis": {
        "PM2.5": 3, "PM10": 3, "NO2": 2, "SO2": 2, "O3": 2,
        "notes": "Moderate pollution absorption; dense foliage"
    },
    "Shorea robusta": {
        "PM2.5": 4, "PM10": 4, "NO2": 3, "SO2": 3, "O3": 3,
        "notes": "Excellent PM absorber; large leaf surface area"
    },
    "Dalbergia sissoo": {
        "PM2.5": 3, "PM10": 3, "NO2": 3, "SO2": 2, "O3": 2,
        "notes": "Good all-round pollution tolerance"
    },
    "Azadirachta indica": {
        "PM2.5": 5, "PM10": 5, "NO2": 4, "SO2": 4, "O3": 4,
        "notes": "Excellent PM2.5 absorber; proven air purifier"
    },
    "Mangifera indica": {
        "PM2.5": 3, "PM10": 4, "NO2": 3, "SO2": 2, "O3": 2,
        "notes": "Good PM10 absorption; dense canopy"
    },
    "Ficus benghalensis": {
        "PM2.5": 4, "PM10": 5, "NO2": 4, "SO2": 3, "O3": 4,
        "notes": "Excellent overall air purifier; large canopy"
    },
    "Ficus religiosa": {
        "PM2.5": 5, "PM10": 5, "NO2": 4, "SO2": 4, "O3": 5,
        "notes": "Exceptional O3 and PM absorber; oxygen production"
    },
    "Syzygium cumini": {
        "PM2.5": 4, "PM10": 4, "NO2": 3, "SO2": 3, "O3": 3,
        "notes": "Very good PM absorber; evergreen"
    },
    "Terminalia arjuna": {
        "PM2.5": 4, "PM10": 4, "NO2": 4, "SO2": 3, "O3": 3,
        "notes": "Excellent NO2 reducer; good PM absorption"
    },
    "Pongamia pinnata": {
        "PM2.5": 3, "PM10": 4, "NO2": 3, "SO2": 3, "O3": 2,
        "notes": "Good pollution tolerance; nitrogen fixer"
    },
}

# Cost data (INR per sapling) - market averages
COST_DATA = {
    "Tectona grandis": 25,      # Teak
    "Shorea robusta": 20,        # Sal
    "Dalbergia sissoo": 18,      # Sheesham
    "Azadirachta indica": 12,    # Neem
    "Mangifera indica": 35,      # Mango
    "Ficus benghalensis": 40,    # Banyan
    "Ficus religiosa": 30,       # Peepal
    "Syzygium cumini": 22,       # Jamun
    "Terminalia arjuna": 15,     # Arjun
    "Pongamia pinnata": 10,      # Karanj
}

# Water requirements (liters per tree per week during growth phase)
WATER_REQUIREMENTS = {
    "Tectona grandis": 50,       # Teak - moderate
    "Shorea robusta": 45,         # Sal - moderate
    "Dalbergia sissoo": 40,       # Sheesham - low-moderate
    "Azadirachta indica": 25,     # Neem - low (drought resistant)
    "Mangifera indica": 60,       # Mango - high
    "Ficus benghalensis": 70,     # Banyan - high
    "Ficus religiosa": 55,        # Peepal - moderate-high
    "Syzygium cumini": 50,        # Jamun - moderate
    "Terminalia arjuna": 45,      # Arjun - moderate
    "Pongamia pinnata": 30,       # Karanj - low-moderate
}


def get_pollution_score(species_scientific: str, pollutant: str = "PM2.5") -> int:
    """
    Get pollution absorption score for a species.
    
    Args:
        species_scientific: Scientific name of species
        pollutant: Type of pollutant (PM2.5, PM10, NO2, SO2, O3)
    
    Returns:
        Score from 0-5 (5 being best)
    """
    data = POLLUTION_DATA.get(species_scientific, {})
    return data.get(pollutant, 0)


def get_pollution_profile(species_scientific: str) -> Dict:
    """Get complete pollution absorption profile for a species."""
    return POLLUTION_DATA.get(species_scientific, {
        "PM2.5": 2, "PM10": 2, "NO2": 2, "SO2": 2, "O3": 2,
        "notes": "General pollution tolerance (data pending)"
    })


def recommend_for_pollution(df_species: pd.DataFrame, 
                            pollutant: str = "PM2.5",
                            top_n: int = 5) -> List[Dict]:
    """
    Recommend species specifically for a pollutant type.
    
    Args:
        df_species: Species master dataframe
        pollutant: Target pollutant (PM2.5, PM10, NO2, SO2, O3)
        top_n: Number of recommendations
    
    Returns:
        List of species sorted by pollution absorption capability
    """
    recommendations = []
    
    for _, row in df_species.iterrows():
        sci_name = row.get("species_scientific")
        common_name = row.get("common_name", sci_name)
        
        if not sci_name:
            continue
        
        pollution_score = get_pollution_score(sci_name, pollutant)
        profile = get_pollution_profile(sci_name)
        
        # Overall pollution capability (average across all pollutants)
        avg_score = sum([
            profile.get("PM2.5", 0),
            profile.get("PM10", 0),
            profile.get("NO2", 0),
            profile.get("SO2", 0),
            profile.get("O3", 0)
        ]) / 5.0
        
        recommendations.append({
            "species_scientific": sci_name,
            "common_name": common_name,
            "pollution_score": pollution_score,
            "avg_pollution_score": round(avg_score, 1),
            "profile": profile,
            "rating": get_rating(pollution_score)
        })
    
    # Sort by target pollutant score
    recommendations.sort(key=lambda x: x["pollution_score"], reverse=True)
    
    return recommendations[:top_n]


def get_rating(score: int) -> str:
    """Convert numeric score to rating."""
    if score >= 5:
        return "Excellent"
    elif score >= 4:
        return "Very Good"
    elif score >= 3:
        return "Good"
    elif score >= 2:
        return "Moderate"
    else:
        return "Low"


def calculate_project_cost(species_scientific: str, 
                          trees: int,
                          include_maintenance: bool = True,
                          years: int = 5) -> Dict:
    """
    Calculate total project cost including saplings and maintenance.
    
    Args:
        species_scientific: Scientific name
        trees: Number of trees
        include_maintenance: Include ongoing costs
        years: Maintenance period
    
    Returns:
        Dict with cost breakdown
    """
    # Sapling cost
    cost_per_sapling = COST_DATA.get(species_scientific, 20)  # Default ₹20
    sapling_cost = cost_per_sapling * trees
    
    # Maintenance costs (estimated)
    # Year 1: 100% of sapling cost (intensive care)
    # Year 2: 50%
    # Year 3+: 30% per year
    maintenance_cost = 0
    if include_maintenance:
        if years >= 1:
            maintenance_cost += sapling_cost * 1.0  # Year 1
        if years >= 2:
            maintenance_cost += sapling_cost * 0.5  # Year 2
        if years >= 3:
            maintenance_cost += sapling_cost * 0.3 * (years - 2)  # Year 3+
    
    # Water cost
    water_req = WATER_REQUIREMENTS.get(species_scientific, 50)  # liters/tree/week
    water_cost_per_year = trees * water_req * 52 * 0.002  # ₹0.002 per liter (avg)
    total_water_cost = water_cost_per_year * years if include_maintenance else 0
    
    # Labor cost (estimated ₹500 per 100 trees per month in year 1, reducing)
    labor_cost = 0
    if include_maintenance:
        labor_cost = (trees / 100) * 500 * 12  # Year 1
        if years >= 2:
            labor_cost += (trees / 100) * 300 * 12  # Year 2
        if years >= 3:
            labor_cost += (trees / 100) * 200 * 12 * (years - 2)  # Year 3+
    
    total_cost = sapling_cost + maintenance_cost + total_water_cost + labor_cost
    cost_per_tree = total_cost / trees if trees > 0 else 0
    
    return {
        "sapling_cost": round(sapling_cost, 2),
        "maintenance_cost": round(maintenance_cost, 2),
        "water_cost": round(total_water_cost, 2),
        "labor_cost": round(labor_cost, 2),
        "total_cost": round(total_cost, 2),
        "cost_per_tree": round(cost_per_tree, 2),
        "cost_per_sapling": cost_per_sapling,
        "water_liters_per_week": water_req
    }


def calculate_carbon_credit_value(co2_tons: float, 
                                  price_per_ton: float = 20.0) -> Dict:
    """
    Calculate potential carbon credit revenue.
    
    Args:
        co2_tons: Total CO2 sequestered
        price_per_ton: Carbon credit price (USD/ton, default $20)
    
    Returns:
        Dict with revenue calculations
    """
    # Current exchange rate (approximate)
    usd_to_inr = 83.0
    
    revenue_usd = co2_tons * price_per_ton
    revenue_inr = revenue_usd * usd_to_inr
    
    return {
        "co2_tons": round(co2_tons, 2),
        "price_per_ton_usd": price_per_ton,
        "revenue_usd": round(revenue_usd, 2),
        "revenue_inr": round(revenue_inr, 2),
        "price_range_inr_low": round(co2_tons * 15 * usd_to_inr, 2),  # $15/ton
        "price_range_inr_high": round(co2_tons * 30 * usd_to_inr, 2),  # $30/ton
    }


def calculate_roi(total_cost: float, carbon_revenue: float, years: int) -> Dict:
    """
    Calculate return on investment.
    
    Args:
        total_cost: Total project cost
        carbon_revenue: Revenue from carbon credits
        years: Time period
    
    Returns:
        Dict with ROI metrics
    """
    net_profit = carbon_revenue - total_cost
    roi_percentage = (net_profit / total_cost * 100) if total_cost > 0 else 0
    payback_years = (total_cost / (carbon_revenue / years)) if carbon_revenue > 0 else float('inf')
    
    return {
        "total_cost": round(total_cost, 2),
        "carbon_revenue": round(carbon_revenue, 2),
        "net_profit": round(net_profit, 2),
        "roi_percentage": round(roi_percentage, 1),
        "payback_years": round(payback_years, 1) if payback_years != float('inf') else "N/A",
        "profitable": net_profit > 0
    }


# Delhi pollution profile (most polluted city)
DELHI_POLLUTION = {
    "primary_pollutant": "PM2.5",
    "secondary_pollutants": ["PM10", "NO2"],
    "aqi_average": 350,  # Poor to Very Poor
    "critical_months": ["Nov", "Dec", "Jan"]
}

# Mumbai pollution profile
MUMBAI_POLLUTION = {
    "primary_pollutant": "PM10",
    "secondary_pollutants": ["NO2", "SO2"],
    "aqi_average": 150,  # Moderate
    "critical_months": ["Oct", "Nov", "Dec"]
}

# Kolkata pollution profile
KOLKATA_POLLUTION = {
    "primary_pollutant": "PM2.5",
    "secondary_pollutants": ["PM10", "SO2"],
    "aqi_average": 200,  # Poor
    "critical_months": ["Nov", "Dec", "Jan", "Feb"]
}


def get_city_pollution_profile(city_name: str) -> Optional[Dict]:
    """Get pollution profile for major Indian cities."""
    profiles = {
        "Delhi": DELHI_POLLUTION,
        "Mumbai": MUMBAI_POLLUTION,
        "Kolkata": KOLKATA_POLLUTION,
    }
    return profiles.get(city_name)
