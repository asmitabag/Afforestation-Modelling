import math
from flask import Flask, request, render_template, send_file, Response, url_for, jsonify
from flask_cors import CORS
import io, base64, os, json, traceback
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.graph_objs as go
import folium
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader

from src.data_loader import load_growth_curves, load_species_master
from src.model import agb_from_chave, total_biomass_kg, biomass_to_co2
from src.climate import climate_at_latlon  # <-- climate sampler (WorldClim)
from src.recommendation import (
    recommend_species_for_location, 
    get_top_co2_sequestrators,
    calculate_air_quality_improvement
)
from src.pollution import recommend_for_pollution

# Use explicit folders
app = Flask(__name__, template_folder="templates", static_folder="static")

# Enable CORS for API endpoints (for Next.js frontend)
try:
    from flask_cors import CORS
    CORS(app, resources={
        r"/api/*": {
            "origins": "*",
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })
    print("[CORS] Enabled for /api/* endpoints with full access")
except ImportError:
    print("[CORS] flask-cors not installed. Install with: pip install flask-cors")
    print("[CORS] API will still work, but may have CORS issues with frontend")

# ---------- Data load ----------
def _safe_load_data():
    try:
        df_growth = load_growth_curves()
        print("[DATA] growth loaded:", getattr(df_growth, "shape", None))
    except Exception as e:
        print("[DATA] ERROR growth:", e)
        traceback.print_exc()
        df_growth = None

    try:
        df_species = load_species_master()
        print("[DATA] species loaded:", getattr(df_species, "shape", None))
    except Exception as e:
        print("[DATA] ERROR species:", e)
        traceback.print_exc()
        df_species = None

    return df_growth, df_species

DF_GROWTH, DF_SPECIES = _safe_load_data()

# Create a mapping of scientific names to common names and vice versa
SPECIES_NAME_MAP = {}  # scientific -> common (alias for backward compatibility)
SCIENTIFIC_TO_COMMON = {}  # scientific -> common
COMMON_TO_SCIENTIFIC = {}  # common -> scientific
SPECIES_LIST = []  # Common names for display

if DF_SPECIES is not None:
    if "species_scientific" in DF_SPECIES.columns and "common_name" in DF_SPECIES.columns:
        for _, row in DF_SPECIES.iterrows():
            sci_name = row.get("species_scientific")
            common_name = row.get("common_name", sci_name)
            if pd.notna(sci_name):
                SPECIES_NAME_MAP[sci_name] = common_name
                SCIENTIFIC_TO_COMMON[sci_name] = common_name
                COMMON_TO_SCIENTIFIC[common_name] = sci_name
        SPECIES_LIST = sorted(SPECIES_NAME_MAP.values())
    elif "species" in DF_SPECIES.columns:
        # Fallback if species_scientific not present
        SPECIES_LIST = sorted(DF_SPECIES["species"].dropna().unique().tolist())

# ---------- Core model (with optional climate scaling) ----------
def compute_curve(species: str, years: int, trees: int, lat=None, lon=None):
    """
    Compute CO2 sequestration curve for a species.
    species can be either common name or scientific name.
    """
    if DF_GROWTH is None or DF_SPECIES is None:
        return None, "Datasets failed to load."

    if "species_scientific" not in DF_GROWTH.columns:
        return None, "Column 'species_scientific' missing in growth dataset."
    
    # Convert common name to scientific name if needed
    species_scientific = COMMON_TO_SCIENTIFIC.get(species, species)
    
    g = DF_GROWTH[DF_GROWTH["species_scientific"] == species_scientific].copy()
    if g.empty:
        return None, f"No growth records for '{species}'."

    if "age_years" not in g.columns or "dbh_cm" not in g.columns or "height_m" not in g.columns:
        return None, "Growth dataset missing one of: age_years, dbh_cm, height_m."

    g = g[g["age_years"] <= years].copy()
    if g.empty:
        return None, f"No growth records ≤ {years} years for '{species}'."

    srow = DF_SPECIES[DF_SPECIES["species_scientific"] == species_scientific]
    if srow.empty:
        return None, f"Species '{species}' not found in species master."
    srow = srow.iloc[0]
    
    # Get common name for display
    common_name = SPECIES_NAME_MAP.get(species_scientific, species)

    rho  = float(srow.get("wood_density_g_cm3", 0.6))
    CF   = float(srow.get("carbon_fraction_CF", 0.47))
    R    = float(srow.get("root_to_shoot_ratio_R", 0.27))
    surv = float(srow.get("annual_survival_rate", 0.95))

    # biomass
    agb = agb_from_chave(g["dbh_cm"].values, g["height_m"].values, rho)  # kg per tree
    total_biomass = total_biomass_kg(agb, R)  # kg per tree

    # survival
    ages = g["age_years"].values.astype(int)
    alive = np.array([trees * (surv ** t) for t in ages])

    # CO2
    co2_per_tree = biomass_to_co2(total_biomass, CF)     # kg per tree
    co2_total_kg = co2_per_tree * alive                  # kg plantation that year
    co2_total_t  = co2_total_kg / 1000.0                 # tons
    co2_cum_t    = np.cumsum(co2_total_t)

    out = pd.DataFrame({
        "species": common_name,  # Use common name
        "species_scientific": species_scientific,  # Keep scientific for reference
        "age_years": ages,
        "trees_alive": alive,
        "CO2_tons": co2_total_t,
        "CO2_cumulative_tons": co2_cum_t
    })

    # ---- Climate scaling if lat/lon given ----
    if (lat is not None) and (lon is not None):
        mat_c, map_mm = climate_at_latlon(float(lat), float(lon))
        mult, dbg = climate_multiplier_from_mat_map(mat_c, map_mm)

        # scale yearly and cumulative
        out["CO2_tons"] *= mult
        out["CO2_cumulative_tons"] *= mult

        # stash climate info
        out.attrs["climate_info"] = dbg

    return out, None


def compute_multi(species_list, years: int, trees: int):
    results = []
    for sp in species_list:
        df, err = compute_curve(sp, years, trees)  # dashboard has no lat/lon
        if err:
            return None, err
        results.append(df)
    return results, None

# ---------- Plot helpers ----------
def plot_matplotlib_overlay(dfs, years, trees):
    """Return base64 PNG overlay of yearly bars (stacked) + lines for cumulative per species."""
    fig = plt.figure(figsize=(9.5, 5.2), dpi=130)
    ax = plt.gca()

    ages = dfs[0]["age_years"].values
    stacked_yearly = np.zeros_like(ages, dtype=float)
    for df in dfs:
        stacked_yearly += df["CO2_tons"].values
    ax.bar(ages, stacked_yearly, alpha=0.25, label="Total yearly CO₂ (t)")

    for df in dfs:
        ax.plot(df["age_years"], df["CO2_cumulative_tons"], marker="o", linewidth=2,
                label=f"{df['species'].iloc[0]} (cum)")

    title_species = ", ".join([df["species"].iloc[0] for df in dfs])
    ax.set_title(f"CO₂ Sequestration — {title_species} • {years} yrs • {trees} trees/species")
    ax.set_xlabel("Age (years)")
    ax.set_ylabel("CO₂ (tons)")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(ncol=2)
    fig.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return "data:image/png;base64," + base64.b64encode(buf.read()).decode("utf-8")


def make_plotly_json(dfs):
    """Return JSON serializable figure for interactive chart."""
    traces = []
    ages = dfs[0]["age_years"].tolist()
    stacked = np.sum([df["CO2_tons"].values for df in dfs], axis=0).tolist()
    traces.append(go.Bar(x=ages, y=stacked, name="Total yearly CO₂ (t)", opacity=0.35))

    for df in dfs:
        traces.append(go.Scatter(
            x=df["age_years"].tolist(),
            y=df["CO2_cumulative_tons"].tolist(),
            mode="lines+markers",
            name=f"{df['species'].iloc[0]} (cum)"
        ))

    layout = go.Layout(
        title="Interactive CO₂ Sequestration",
        xaxis=dict(title="Age (years)"),
        yaxis=dict(title="CO₂ (tons)"),
        hovermode="x unified",
        legend=dict(orientation="h")
    )
    fig = go.Figure(data=traces, layout=layout)
    return json.loads(fig.to_json())

# ---- Climate response curve (documented, not dummy) ----
def climate_multiplier_from_mat_map(mat_c, map_mm):
    """
    mat_c: mean annual temperature in °C
    map_mm: mean annual precipitation in mm
    Returns a scalar multiplier ~[0.5, 1.6]
    """
    if mat_c is None or map_mm is None:
        return 1.0, {"mat_c": None, "map_mm": None, "temp_factor": None, "rain_factor": None, "multiplier": 1.0}

    # Temperature bell curve centered ~25C with wide tolerance
    temp_factor = math.exp(-((mat_c - 25.0) / 12.0) ** 2)

    # Rainfall saturating response; approaches ~1.2 in very wet climates
    rain_factor = (1.0 - math.exp(-map_mm / 900.0)) * 1.2

    mult = max(0.5, min(1.6, temp_factor * rain_factor))

    dbg = {
        "mat_c": round(mat_c, 2),
        "map_mm": round(map_mm, 0),
        "temp_factor": round(temp_factor, 3),
        "rain_factor": round(rain_factor, 3),
        "multiplier": round(mult, 3),
    }
    return mult, dbg


def _parse_int(value, default, minimum=None, maximum=None):
    """Safely parse integer request params with optional bounds."""
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = default

    if minimum is not None:
        parsed = max(minimum, parsed)
    if maximum is not None:
        parsed = min(maximum, parsed)
    return parsed

# ---------- Landing page ----------
@app.route("/")
def landing():
    return render_template("landing.html")

# ---------- Dashboard (moved to /app) ----------
@app.route("/app", methods=["GET", "POST"])
def app_page():
    years = _parse_int(request.form.get("years", 20), 20, minimum=1, maximum=100)
    trees = _parse_int(request.form.get("trees", 100), 100, minimum=1)

    sel_species = request.form.getlist("species")
    if not sel_species:
        sel_species = [SPECIES_LIST[0]] if SPECIES_LIST else []

    dfs, error = (None, None)
    plot_url = None
    plotly_fig = None
    table_rows = []

    try:
        if sel_species:
            dfs, error = compute_multi(sel_species, years, trees)
            if not error:
                plot_url = plot_matplotlib_overlay(dfs, years, trees)
                plotly_fig = make_plotly_json(dfs)
                for df in dfs:
                    last = df.iloc[-1]
                    table_rows.append({
                        "species": df["species"].iloc[0],
                        "age_years": int(last["age_years"]),
                        "trees_alive": int(round(last["trees_alive"])),
                        "co2_year_t": round(float(last["CO2_tons"]), 3),
                        "co2_cum_t": round(float(last["CO2_cumulative_tons"]), 3)
                    })
    except Exception as e:
        error = f"Unexpected error: {e}"
        traceback.print_exc()

    csv_url = url_for("export_csv") + "?" + "&".join([f"species={s}" for s in sel_species]) + f"&years={years}&trees={trees}"
    pdf_url = url_for("export_pdf") + "?" + "&".join([f"species={s}" for s in sel_species]) + f"&years={years}&trees={trees}"

    return render_template(
        "index.html",
        species_list=SPECIES_LIST,
        selected_species=sel_species,
        years=years,
        trees=trees,
        error=error,
        plot_url=plot_url,
        plotly_fig=plotly_fig,
        table_rows=table_rows,
        csv_url=csv_url,
        pdf_url=pdf_url
    )

# ---------- Exports ----------
@app.route("/export/csv")
def export_csv():
    species = request.args.getlist("species")
    years = int(request.args.get("years", 20))
    trees = int(request.args.get("trees", 100))
    if not species:
        return Response("species required", status=400)

    dfs, err = compute_multi(species, years, trees)
    if err:
        return Response(err, status=400)

    out = pd.concat(dfs, ignore_index=True)
    buf = io.StringIO()
    out.to_csv(buf, index=False)
    buf.seek(0)
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=simulation.csv"}
    )


@app.route("/export/pdf")
def export_pdf():
    species = request.args.getlist("species")
    years = int(request.args.get("years", 20))
    trees = int(request.args.get("trees", 100))
    if not species:
        return Response("species required", status=400)

    dfs, err = compute_multi(species, years, trees)
    if err:
        return Response(err, status=400)

    img_b64 = plot_matplotlib_overlay(dfs, years, trees)
    img_bytes = base64.b64decode(img_b64.split(",", 1)[1])
    img_reader = ImageReader(io.BytesIO(img_bytes))

    pdf_buf = io.BytesIO()
    c = canvas.Canvas(pdf_buf, pagesize=A4)
    width, height = A4

    c.setFont("Helvetica-Bold", 16)
    c.drawString(40, height - 50, "Afforestation Impact — Simulation Report")

    c.setFont("Helvetica", 10)
    c.drawString(40, height - 70, f"Species: {', '.join(species)}")
    c.drawString(40, height - 85, f"Years: {years}   Trees/species: {trees}")

    img_w, img_h = 520, 280
    c.drawImage(img_reader, 40, height - 90 - img_h, width=img_w, height=img_h)

    y = height - 100 - img_h
    c.setFont("Helvetica-Bold", 11)
    c.drawString(40, y, "Final-year stats")
    y -= 14
    c.setFont("Helvetica", 10)
    for df in dfs:
        last = df.iloc[-1]
        line = f"- {df['species'].iloc[0]}: Alive={int(round(last['trees_alive']))}, Yearly CO₂={last['CO2_tons']:.3f} t, Cumulative CO₂={last['CO2_cumulative_tons']:.3f} t"
        c.drawString(40, y, line)
        y -= 12

    c.showPage()
    c.save()
    pdf_buf.seek(0)

    return send_file(
        pdf_buf,
        mimetype="application/pdf",
        as_attachment=True,
        download_name="simulation_report.pdf"
    )

# ---------- Map View (Folium in iframe; marker handled via JS) ----------
@app.route("/map", methods=["GET", "POST"])
def map_view():
    # Defaults; the form values carry the last chosen point
    try:
        lat = float(request.form.get("lat", 28.6139))
    except (TypeError, ValueError):
        lat = 28.6139

    try:
        lon = float(request.form.get("lon", 77.2090))
    except (TypeError, ValueError):
        lon = 77.2090

    years = _parse_int(request.form.get("years", 20), 20, minimum=1, maximum=100)
    trees = _parse_int(request.form.get("trees", 1000), 1000, minimum=1)
    species = request.form.get("species", SPECIES_LIST[0] if SPECIES_LIST else "")

    df, err = (None, None)
    stats = None
    recommendations = None
    air_quality = None
    
    try:
        # Get climate data for the location
        mat_c, map_mm = climate_at_latlon(lat, lon)
        
        # Get species recommendations if climate data available
        if mat_c is not None and map_mm is not None:
            recommendations = recommend_species_for_location(
                DF_GROWTH, DF_SPECIES, lat, lon, mat_c, map_mm, years, trees, top_n=5
            )
            
            # Calculate air quality improvement for top recommendation
            if recommendations:
                top_co2 = recommendations[0]["co2_potential_tons"]
                air_quality = calculate_air_quality_improvement(top_co2, area_km2=100)
        
        if species:
            # pass lat/lon so climate scaling applies
            df, err = compute_curve(species, years, trees, lat=lat, lon=lon)
            if not err:
                last = df.iloc[-1]
                stats = {
                    "species": species,
                    "years": years,
                    "trees": trees,
                    "trees_alive": int(round(last["trees_alive"])),
                    "co2_year_t": round(float(last["CO2_tons"]), 3),
                    "co2_cum_t": round(float(last["CO2_cumulative_tons"]), 3),
                }
                clim = df.attrs.get("climate_info")
                if clim:
                    stats.update({
                        "mat_c": clim.get("mat_c"),
                        "map_mm": clim.get("map_mm"),
                        "temp_factor": clim.get("temp_factor"),
                        "rain_factor": clim.get("rain_factor"),
                        "climate_multiplier": clim.get("multiplier"),
                    })
    except Exception as e:
        err = f"Unexpected error: {e}"
        traceback.print_exc()

    # Build map (no server-side marker; JS inside iframe manages it)
    fmap = folium.Map(location=[lat, lon], zoom_start=10, tiles="CartoDB positron")
    map_name = fmap.get_name()
    map_html = fmap._repr_html_()

    return render_template(
        "map.html",
        species_list=SPECIES_LIST,
        species=species,
        years=years,
        trees=trees,
        lat=lat, lon=lon,
        error=err,
        stats=stats,
        recommendations=recommendations,
        air_quality=air_quality,
        map_html=map_html,
        map_name=map_name,
    )

@app.route("/health")
def health():
    ok = (DF_GROWTH is not None) and (DF_SPECIES is not None) and (len(SPECIES_LIST) > 0)
    return {"ok": ok, "species_count": len(SPECIES_LIST)}

# ---------- Top CO2 Sequestrators (Global Rankings) ----------
@app.route("/rankings", methods=["GET"])
def rankings():
    years = _parse_int(request.args.get("years", 20), 20, minimum=1, maximum=100)
    trees = _parse_int(request.args.get("trees", 1000), 1000, minimum=1)
    
    try:
        top_species = get_top_co2_sequestrators(DF_GROWTH, DF_SPECIES, years, trees, top_n=5)
        
        # Calculate total CO2 if all top 5 planted together
        total_co2_all = sum([s["co2_total_tons"] for s in top_species])
        air_quality_all = calculate_air_quality_improvement(total_co2_all, area_km2=100)
        
        return render_template(
            "rankings.html",
            top_species=top_species,
            years=years,
            trees=trees,
            total_co2_all=round(total_co2_all, 2),
            air_quality=air_quality_all
        )
    except Exception as e:
        return render_template(
            "rankings.html",
            error=f"Error generating rankings: {e}",
            top_species=[],
            years=years,
            trees=trees
        )

# ---------- Pollution-Specific Recommendations ----------
@app.route("/pollution", methods=["GET"])
def pollution_recommendations():
    pollutant = request.args.get("pollutant", "PM2.5")
    years = int(request.args.get("years", 20))
    trees = int(request.args.get("trees", 1000))
    
    try:
        top_species = recommend_for_pollution(DF_SPECIES, pollutant, top_n=5)
        
        return render_template(
            "pollution.html",
            top_species=top_species,
            pollutant=pollutant,
            years=years,
            trees=trees
        )
    except Exception as e:
        return render_template(
            "pollution.html",
            error=f"Error generating pollution recommendations: {e}",
            top_species=[],
            pollutant=pollutant,
            years=years,
            trees=trees
        )

# ============================================================
# API ENDPOINTS FOR NEXT.JS FRONTEND
# ============================================================

@app.route('/api/health', methods=['GET'])
def api_health():
    """Health check endpoint"""
    return jsonify({
        "status": "ok",
        "message": "Afforestation Model API is running",
        "version": "1.0.0",
        "species_count": len(SPECIES_LIST)
    })

@app.route('/api/species', methods=['GET'])
def api_get_species():
    """Get list of all available species"""
    try:
        species_data = []
        for _, row in DF_SPECIES.iterrows():
            species_data.append({
                "common_name": row.get('common_name', ''),
                "scientific_name": row.get('species_scientific', ''),
                "native_region": row.get('region', ''),
                "latitude": float(row.get('latitude', 0)) if pd.notna(row.get('latitude')) else None,
                "longitude": float(row.get('longitude', 0)) if pd.notna(row.get('longitude')) else None,
                "wood_density": float(row.get('wood_density_g_cm3', 0)) if pd.notna(row.get('wood_density_g_cm3')) else None,
                "max_height_m": float(row.get('max_height_m', 0)) if pd.notna(row.get('max_height_m')) else None,
            })
        
        return jsonify({
            "success": True,
            "count": len(species_data),
            "species": species_data
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/climate', methods=['POST'])
def api_get_climate():
    """Get climate data for a location"""
    try:
        data = request.get_json()
        lat = float(data.get('latitude'))
        lon = float(data.get('longitude'))
        
        mat_c, map_mm = climate_at_latlon(lat, lon)
        
        return jsonify({
            "success": True,
            "latitude": lat,
            "longitude": lon,
            "climate": {
                "mean_annual_temp_c": round(mat_c, 2),
                "mean_annual_precipitation_mm": round(map_mm, 2)
            }
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 400

@app.route('/api/recommendations', methods=['POST'])
def api_get_recommendations():
    """Get species recommendations for a location"""
    try:
        data = request.get_json()
        lat = float(data.get('latitude'))
        lon = float(data.get('longitude'))
        years = int(data.get('years', 30))
        trees = int(data.get('trees', 1000))
        top_n = int(data.get('top_n', 5))
        
        # Get climate data
        mat_c, map_mm = climate_at_latlon(lat, lon)
        
        # Get recommendations
        from src.recommendation import recommend_species_for_location
        recommendations = recommend_species_for_location(
            DF_GROWTH, DF_SPECIES, lat, lon, mat_c, map_mm, years, trees, top_n
        )
        
        # Format response
        result = []
        for rec in recommendations:
            from src.pollution import get_pollution_profile, calculate_project_cost, calculate_carbon_credit_value

            # Get pollution data (pollution dict uses 'PM2.5' keys)
            pollution = get_pollution_profile(rec['species_scientific'])

            # Get cost data (use keyword args to avoid positional mismatch)
            cost_data = calculate_project_cost(rec['species_scientific'], trees, include_maintenance=True, years=years)

            # Get carbon revenue
            carbon_revenue = calculate_carbon_credit_value(rec['co2_potential_tons'])

            # Calculate ROI
            net_profit = carbon_revenue['revenue_inr'] - cost_data['total_cost']
            roi_percentage = round((net_profit / cost_data['total_cost']) * 100, 1) if cost_data['total_cost'] > 0 else 0
            payback_years = round(cost_data['total_cost'] / carbon_revenue['revenue_inr'], 1) if carbon_revenue['revenue_inr'] > 0 else float('inf')

            # Normalize climate suitability and combined score (recommendation module already stores percentages)
            climate_pct = round(rec.get('climate_suitability', rec.get('climate_score_raw', 0)), 1)
            combined_pct = round(rec.get('combined_score', 0), 1)

            result.append({
                "rank": rec.get('rank', None),
                "common_name": rec.get('common_name'),
                "scientific_name": rec.get('species_scientific'),
                "native_region": rec.get('native_region', ''),
                "climate_suitability_percent": climate_pct,
                "co2_potential_tons": round(rec.get('co2_potential_tons', 0), 1),
                "combined_score_percent": combined_pct,
                "pollution_profile": {
                    "PM2_5": pollution.get('PM2.5', 0),
                    "PM10": pollution.get('PM10', 0),
                    "NO2": pollution.get('NO2', 0),
                    "SO2": pollution.get('SO2', 0),
                    "O3": pollution.get('O3', 0),
                    "notes": pollution.get('notes', '')
                },
                "cost_analysis": {
                    "sapling_cost_inr": round(cost_data.get('sapling_cost', 0), 0),
                    "maintenance_cost_inr": round(cost_data.get('maintenance_cost', 0), 0),
                    "water_cost_inr": round(cost_data.get('water_cost', 0), 0),
                    "labor_cost_inr": round(cost_data.get('labor_cost', 0), 0),
                    "total_cost_inr": round(cost_data.get('total_cost', 0), 0),
                    "cost_per_tree_inr": round(cost_data.get('cost_per_tree', 0), 0)
                },
                "carbon_revenue": {
                    "price_per_ton_usd": carbon_revenue.get('price_per_ton_usd', 0),
                    "revenue_inr": round(carbon_revenue.get('revenue_inr', 0), 0),
                    "revenue_range_low_inr": round(carbon_revenue.get('price_range_inr_low', 0), 0),
                    "revenue_range_high_inr": round(carbon_revenue.get('price_range_inr_high', 0), 0)
                },
                "roi": {
                    "net_profit_inr": round(net_profit, 0),
                    "roi_percentage": roi_percentage,
                    "payback_years": payback_years if payback_years != float('inf') else None,
                    "profitable": net_profit > 0
                }
            })
        
        return jsonify({
            "success": True,
            "location": {
                "latitude": lat,
                "longitude": lon,
                "climate": {
                    "mean_annual_temp_c": round(mat_c, 2),
                    "mean_annual_precipitation_mm": round(map_mm, 2)
                }
            },
            "parameters": {
                "years": years,
                "trees": trees,
                "top_n": top_n
            },
            "recommendations": result
        })
    except Exception as e:
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": str(e)
        }), 400

@app.route('/api/rankings', methods=['POST', 'OPTIONS'])
def api_get_rankings():
    """Get global top CO2 sequestrators"""
    if request.method == 'OPTIONS':
        response = jsonify({'status': 'ok'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        response.headers.add('Access-Control-Allow-Methods', 'POST, OPTIONS')
        return response
    
    try:
        data = request.get_json()
        years = int(data.get('years', 30))
        trees = int(data.get('trees', 1000))
        top_n = int(data.get('top_n', 5))
        
        print(f"[API/RANKINGS] Request: years={years}, trees={trees}, top_n={top_n}")
        
        from src.recommendation import get_top_co2_sequestrators
        rankings = get_top_co2_sequestrators(DF_GROWTH, DF_SPECIES, years, trees, top_n)
        
        print(f"[API/RANKINGS] Got {len(rankings)} rankings")
        
        result = []
        for rank in rankings:
            result.append({
                "rank": rank['rank'],
                "common_name": rank['common_name'],
                "scientific_name": rank['species_scientific'],
                "native_region": rank.get('native_region', rank.get('region', 'India')),
                "co2_potential_tons": round(rank['co2_total_tons'], 1)
            })
        
        return jsonify({
            "success": True,
            "parameters": {
                "years": years,
                "trees": trees,
                "top_n": top_n
            },
            "rankings": result
        })
    except Exception as e:
        print(f"[API/RANKINGS] Error: {e}")
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": str(e)
        }), 400

@app.route('/api/calculate', methods=['POST', 'OPTIONS'])
def api_calculate():
    """Calculate CO2 sequestration for specific species"""
    if request.method == 'OPTIONS':
        response = jsonify({'status': 'ok'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        response.headers.add('Access-Control-Allow-Methods', 'POST, OPTIONS')
        return response
    
    try:
        data = request.get_json()
        species = data.get('species')  # Can be common or scientific name
        years = int(data.get('years', 30))
        trees = int(data.get('trees', 1000))
        lat = data.get('latitude')
        lon = data.get('longitude')
        
        print(f"[API/CALCULATE] Request: species={species}, years={years}, trees={trees}")
        
        # Convert common to scientific if needed
        species_scientific = COMMON_TO_SCIENTIFIC.get(species, species)
        
        # Calculate
        df, err = compute_curve(species, years, trees, lat, lon)
        if err:
            print(f"[API/CALCULATE] Error for {species}: {err}")
            return jsonify({
                "success": False,
                "error": err
            }), 400
        
        # Get total CO2 (cumulative at final year)
        last_row = df.iloc[-1]
        co2_total_tons = float(last_row['CO2_cumulative_tons'])
        
        # Get cost data
        from src.pollution import calculate_project_cost, calculate_carbon_credit_value
        cost_data = calculate_project_cost(species_scientific, trees, include_maintenance=True, years=years)
        
        # Get carbon revenue
        carbon_revenue = calculate_carbon_credit_value(co2_total_tons)
        
        # Calculate ROI
        net_profit = carbon_revenue['revenue_inr'] - cost_data['total_cost']
        roi_percentage = round((net_profit / cost_data['total_cost']) * 100, 1) if cost_data['total_cost'] > 0 else 0
        
        # Format response for frontend calculator
        result = {
            "success": True,
            "species": {
                "common_name": SCIENTIFIC_TO_COMMON.get(species_scientific, species),
                "scientific_name": species_scientific
            },
            "parameters": {
                "years": years,
                "trees": trees
            },
            "co2_total_tons": round(co2_total_tons, 2),
            "cost": {
                "total_cost": round(cost_data['total_cost'], 0),
                "sapling_cost": round(cost_data['sapling_cost'], 0),
                "maintenance_cost": round(cost_data['maintenance_cost'], 0),
                "labor_cost": round(cost_data['labor_cost'], 0),
                "water_cost": round(cost_data['water_cost'], 0)
            },
            "revenue": {
                "carbon_revenue": round(carbon_revenue['revenue_inr'], 0),
                "net_profit": round(net_profit, 0),
                "roi_percentage": roi_percentage,
                "profitable": net_profit > 0
            },
            "data": []
        }
        
        if lat and lon:
            result["location"] = {
                "latitude": float(lat),
                "longitude": float(lon)
            }
            if hasattr(df, 'attrs') and 'climate_info' in df.attrs:
                result["climate"] = df.attrs['climate_info']
        
        for _, row in df.iterrows():
            result["data"].append({
                "age_years": int(row['age_years']),
                "trees_alive": round(row['trees_alive'], 0),
                "co2_tons_annual": round(row['CO2_tons'], 2),
                "co2_tons_cumulative": round(row['CO2_cumulative_tons'], 2)
            })
        
        return jsonify(result)
    except Exception as e:
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": str(e)
        }), 400

# Simpler endpoint for Next.js frontend
@app.route('/api/recommend', methods=['POST', 'OPTIONS'])
def api_recommend():
    """Simplified endpoint for frontend - matches Next.js expected format"""
    if request.method == 'OPTIONS':
        # Handle preflight request
        response = jsonify({'status': 'ok'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        response.headers.add('Access-Control-Allow-Methods', 'POST, OPTIONS')
        return response
    
    try:
        data = request.get_json()
        lat = float(data.get('lat'))
        lon = float(data.get('lon'))
        years = int(data.get('years', 20))
        trees = int(data.get('trees', 1000))
        
        # Get climate data
        mat_c, map_mm = climate_at_latlon(lat, lon)
        
        # Get recommendations
        from src.recommendation import recommend_species_for_location
        recommendations = recommend_species_for_location(
            DF_GROWTH, DF_SPECIES, lat, lon, mat_c, map_mm, years, trees, top_n=5
        )
        
        # Get first recommendation for detailed analysis
        top_rec = recommendations[0] if recommendations else None
        
        if not top_rec:
            return jsonify({"error": "No recommendations found"}), 404
        
        from src.pollution import get_pollution_profile, calculate_project_cost, calculate_carbon_credit_value
        
        # Get pollution data for top recommendation
        pollution = get_pollution_profile(top_rec['species_scientific'])
        
        # Pollution absorption rates (kg/year per mature tree at full capacity)
        # These are baseline values that get scaled by the 0-5 pollution score
        BASELINE_RATES = {
            'PM2.5': 10.0,  # kg/year for a mature tree with score 5
            'PM10': 25.0,   # kg/year for a mature tree with score 5
            'NO2': 2.0,     # kg/year for a mature tree with score 5
            'SO2': 1.5,     # kg/year for a mature tree with score 5
            'O3': 3.0       # kg/year for a mature tree with score 5
        }
        
        # Calculate pollution absorbed - note: keys use dots like "PM2.5"
        # Scale by score (0-5) and assume trees reach 60% of full absorption capacity on average over the years
        # (young trees absorb less, mature trees absorb more)
        capacity_factor = 0.6
        pm25_score = pollution.get('PM2.5', 0)
        pm10_score = pollution.get('PM10', 0)
        no2_score = pollution.get('NO2', 0)
        so2_score = pollution.get('SO2', 0)
        o3_score = pollution.get('O3', 0)
        
        pm25_total = BASELINE_RATES['PM2.5'] * (pm25_score / 5.0) * trees * years * capacity_factor
        pm10_total = BASELINE_RATES['PM10'] * (pm10_score / 5.0) * trees * years * capacity_factor
        no2_total = BASELINE_RATES['NO2'] * (no2_score / 5.0) * trees * years * capacity_factor
        so2_total = BASELINE_RATES['SO2'] * (so2_score / 5.0) * trees * years * capacity_factor
        o3_total = BASELINE_RATES['O3'] * (o3_score / 5.0) * trees * years * capacity_factor
        
        # Get cost data
        cost_data = calculate_project_cost(top_rec['species_scientific'], trees, include_maintenance=True, years=years)
        
        # Get carbon revenue
        carbon_revenue = calculate_carbon_credit_value(top_rec['co2_potential_tons'])
        
        # Calculate ROI
        net_profit = carbon_revenue['revenue_inr'] - cost_data['total_cost']
        roi_percentage = round((net_profit / cost_data['total_cost']) * 100, 1) if cost_data['total_cost'] > 0 else 0
        
        # Format recommendations for frontend
        rec_list = []
        for idx, rec in enumerate(recommendations[:5], 1):
            rec_list.append({
                "rank": idx,
                "species_scientific": rec['species_scientific'],
                "species_common": rec['common_name'],
                "score_pct": round(rec['combined_score'], 1),
                "climate_match_pct": round(rec['climate_suitability'], 1),
                "co2_total_t": round(rec['co2_potential_tons'], 1)
            })
        
        # Return simplified format for frontend
        return jsonify({
            "recommendations": rec_list,
            "pollution": {
                "PM25_absorbed_kg": round(pm25_total, 1),
                "PM10_absorbed_kg": round(pm10_total, 1),
                "NO2_absorbed_kg": round(no2_total, 1),
                "SO2_absorbed_kg": round(so2_total, 1),
                "O3_absorbed_kg": round(o3_total, 1),
                "air_quality_impact": pollution.get('notes', 'Moderate improvement')
            },
            "cost": {
                "sapling_cost": round(cost_data['sapling_cost'], 0),
                "planting_cost": round(cost_data['labor_cost'], 0),
                "maintenance_cost": round(cost_data['maintenance_cost'], 0),
                "total_cost": round(cost_data['total_cost'], 0)
            },
            "roi": {
                "carbon_revenue": round(carbon_revenue['revenue_inr'], 0),
                "net_profit": round(net_profit, 0),
                "roi_percentage": roi_percentage,
                "profitable": net_profit > 0
            }
        })
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 400

if __name__ == "__main__":
    print("Template folder:", os.path.abspath(app.template_folder or "templates"))
    print("Static folder  :", os.path.abspath(app.static_folder or "static"))
    print(f"Loaded {len(SPECIES_LIST)} species (common names)")
    print(f"Species name mapping: {len(SPECIES_NAME_MAP)} entries")
    app.run(debug=True, port=5050)
