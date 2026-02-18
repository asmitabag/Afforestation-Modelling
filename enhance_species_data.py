import pandas as pd

# Load existing data
df = pd.read_csv('data/species_master_filled_v2.csv')

# Define soil compatibility (multiple types allowed, separated by |)
# Based on botanical research for Indian tree species
soil_compatibility = {
    'Tectona grandis': 'loamy|clay',
    'Shorea robusta': 'loamy|clay',
    'Dalbergia sissoo': 'alluvial|loamy|sandy',
    'Azadirachta indica': 'sandy|loamy|clay',  # Very adaptable
    'Mangifera indica': 'loamy|sandy',
    'Ficus benghalensis': 'loamy|clay|rocky',  # Very adaptable
    'Ficus religiosa': 'loamy|clay|rocky',  # Very adaptable
    'Syzygium cumini': 'loamy|clay|alluvial',
    'Terminalia arjuna': 'alluvial|loamy|clay',
    'Terminalia catappa': 'sandy|coastal|loamy',
    'Delonix regia': 'sandy|loamy',
    'Samanea saman': 'loamy|clay',
    'Grevillea robusta': 'loamy|sandy',
    'Eucalyptus tereticornis': 'clay|loamy|sandy',  # Very adaptable
    'Casuarina equisetifolia': 'sandy|coastal|saline',
    'Acacia nilotica': 'sandy|loamy|clay',  # Very adaptable
    'Leucaena leucocephala': 'sandy|loamy',
    'Pongamia pinnata': 'sandy|loamy|saline',
    'Prosopis juliflora': 'sandy|arid|poor',  # Extremely hardy
    'Madhuca longifolia': 'loamy|clay',
    'Tamarindus indica': 'sandy|loamy|clay',
    'Polyalthia longifolia': 'loamy|clay',
    'Swietenia macrophylla': 'loamy|clay',
    'Dalbergia latifolia': 'loamy|clay',
    'Acacia auriculiformis': 'sandy|loamy|poor',
    'Melia dubia': 'loamy|sandy',
    'Gmelina arborea': 'loamy|clay',
    'Dendrocalamus strictus': 'loamy|clay',
    'Bambusa bambos': 'loamy|alluvial',
    'Cedrus deodara': 'loamy|mountain',
    'Pinus roxburghii': 'sandy|loamy|mountain',
    'Grevillea pteridifolia': 'sandy|loamy',
    'Artocarpus heterophyllus': 'loamy|clay',
    'Phyllanthus emblica': 'sandy|loamy|clay',
    'Erythrina variegata': 'loamy|sandy',
    'Ficus microcarpa': 'loamy|clay',
    'Cassia fistula': 'loamy|sandy',
    'Albizia lebbeck': 'sandy|loamy|clay',
    'Ziziphus mauritiana': 'sandy|loamy|arid',
    'Cassia siamea': 'sandy|loamy',
    'Anthocephalus cadamba': 'loamy|alluvial',
    'Peltophorum pterocarpum': 'sandy|loamy',
    'Saraca asoca': 'loamy|clay',
    'Cocos nucifera': 'sandy|coastal',
    'Areca catechu': 'loamy|coastal',
    'Hevea brasiliensis': 'loamy|clay',
    'Albizia saman': 'loamy|clay',
    'Terminalia bellirica': 'loamy|clay',
    'Sterculia foetida': 'loamy|sandy'
}

# Pollution absorption ratings (1-5 scale for each pollutant)
# PM2.5/PM10, NO2, O3, SO2
# Based on research on pollution absorption capabilities
pollution_data = {
    'Tectona grandis': {'pm25': 3, 'no2': 3, 'o3': 2, 'so2': 2},
    'Shorea robusta': {'pm25': 4, 'no2': 3, 'o3': 3, 'so2': 3},
    'Dalbergia sissoo': {'pm25': 4, 'no2': 4, 'o3': 3, 'so2': 3},
    'Azadirachta indica': {'pm25': 5, 'no2': 4, 'o3': 4, 'so2': 4},  # Excellent!
    'Mangifera indica': {'pm25': 3, 'no2': 3, 'o3': 3, 'so2': 2},
    'Ficus benghalensis': {'pm25': 5, 'no2': 4, 'o3': 4, 'so2': 4},  # Excellent!
    'Ficus religiosa': {'pm25': 5, 'no2': 5, 'o3': 5, 'so2': 4},  # Best!
    'Syzygium cumini': {'pm25': 4, 'no2': 3, 'o3': 3, 'so2': 3},
    'Terminalia arjuna': {'pm25': 4, 'no2': 4, 'o3': 3, 'so2': 3},
    'Terminalia catappa': {'pm25': 3, 'no2': 3, 'o3': 2, 'so2': 2},
    'Delonix regia': {'pm25': 3, 'no2': 3, 'o3': 3, 'so2': 2},
    'Samanea saman': {'pm25': 4, 'no2': 3, 'o3': 3, 'so2': 3},
    'Grevillea robusta': {'pm25': 3, 'no2': 3, 'o3': 2, 'so2': 2},
    'Eucalyptus tereticornis': {'pm25': 4, 'no2': 4, 'o3': 3, 'so2': 3},
    'Casuarina equisetifolia': {'pm25': 4, 'no2': 3, 'o3': 3, 'so2': 4},
    'Acacia nilotica': {'pm25': 3, 'no2': 3, 'o3': 2, 'so2': 2},
    'Leucaena leucocephala': {'pm25': 3, 'no2': 3, 'o3': 2, 'so2': 2},
    'Pongamia pinnata': {'pm25': 4, 'no2': 4, 'o3': 3, 'so2': 3},
    'Prosopis juliflora': {'pm25': 3, 'no2': 2, 'o3': 2, 'so2': 2},
    'Madhuca longifolia': {'pm25': 3, 'no2': 3, 'o3': 2, 'so2': 2},
    'Tamarindus indica': {'pm25': 3, 'no2': 3, 'o3': 3, 'so2': 2},
    'Polyalthia longifolia': {'pm25': 4, 'no2': 4, 'o3': 3, 'so2': 3},
    'Swietenia macrophylla': {'pm25': 3, 'no2': 3, 'o3': 3, 'so2': 3},
    'Dalbergia latifolia': {'pm25': 4, 'no2': 3, 'o3': 3, 'so2': 3},
    'Acacia auriculiformis': {'pm25': 3, 'no2': 3, 'o3': 2, 'so2': 2},
    'Melia dubia': {'pm25': 3, 'no2': 3, 'o3': 2, 'so2': 2},
    'Gmelina arborea': {'pm25': 3, 'no2': 3, 'o3': 2, 'so2': 2},
    'Dendrocalamus strictus': {'pm25': 4, 'no2': 3, 'o3': 3, 'so2': 3},
    'Bambusa bambos': {'pm25': 4, 'no2': 3, 'o3': 3, 'so2': 3},
    'Cedrus deodara': {'pm25': 3, 'no2': 3, 'o3': 3, 'so2': 2},
    'Pinus roxburghii': {'pm25': 3, 'no2': 3, 'o3': 3, 'so2': 2},
    'Grevillea pteridifolia': {'pm25': 3, 'no2': 3, 'o3': 2, 'so2': 2},
    'Artocarpus heterophyllus': {'pm25': 3, 'no2': 3, 'o3': 2, 'so2': 2},
    'Phyllanthus emblica': {'pm25': 3, 'no2': 3, 'o3': 2, 'so2': 2},
    'Erythrina variegata': {'pm25': 2, 'no2': 2, 'o3': 2, 'so2': 2},
    'Ficus microcarpa': {'pm25': 4, 'no2': 4, 'o3': 3, 'so2': 3},
    'Cassia fistula': {'pm25': 3, 'no2': 3, 'o3': 2, 'so2': 2},
    'Albizia lebbeck': {'pm25': 4, 'no2': 3, 'o3': 3, 'so2': 3},
    'Ziziphus mauritiana': {'pm25': 2, 'no2': 2, 'o3': 2, 'so2': 2},
    'Cassia siamea': {'pm25': 3, 'no2': 3, 'o3': 2, 'so2': 2},
    'Anthocephalus cadamba': {'pm25': 3, 'no2': 3, 'o3': 2, 'so2': 2},
    'Peltophorum pterocarpum': {'pm25': 3, 'no2': 3, 'o3': 2, 'so2': 2},
    'Saraca asoca': {'pm25': 3, 'no2': 3, 'o3': 2, 'so2': 2},
    'Cocos nucifera': {'pm25': 2, 'no2': 2, 'o3': 2, 'so2': 1},
    'Areca catechu': {'pm25': 2, 'no2': 2, 'o3': 2, 'so2': 1},
    'Hevea brasiliensis': {'pm25': 3, 'no2': 3, 'o3': 3, 'so2': 2},
    'Albizia saman': {'pm25': 4, 'no2': 3, 'o3': 3, 'so2': 3},
    'Terminalia bellirica': {'pm25': 4, 'no2': 3, 'o3': 3, 'so2': 3},
    'Sterculia foetida': {'pm25': 3, 'no2': 2, 'o3': 2, 'so2': 2}
}

# Cost per sapling (INR) - realistic Indian market prices
cost_per_sapling = {
    'Tectona grandis': 150,
    'Shorea robusta': 80,
    'Dalbergia sissoo': 60,
    'Azadirachta indica': 30,
    'Mangifera indica': 250,
    'Ficus benghalensis': 120,
    'Ficus religiosa': 40,
    'Syzygium cumini': 100,
    'Terminalia arjuna': 50,
    'Terminalia catappa': 60,
    'Delonix regia': 80,
    'Samanea saman': 100,
    'Grevillea robusta': 70,
    'Eucalyptus tereticornis': 25,
    'Casuarina equisetifolia': 30,
    'Acacia nilotica': 20,
    'Leucaena leucocephala': 15,
    'Pongamia pinnata': 40,
    'Prosopis juliflora': 10,
    'Madhuca longifolia': 80,
    'Tamarindus indica': 150,
    'Polyalthia longifolia': 50,
    'Swietenia macrophylla': 200,
    'Dalbergia latifolia': 180,
    'Acacia auriculiformis': 25,
    'Melia dubia': 30,
    'Gmelina arborea': 40,
    'Dendrocalamus strictus': 100,
    'Bambusa bambos': 80,
    'Cedrus deodara': 150,
    'Pinus roxburghii': 60,
    'Grevillea pteridifolia': 70,
    'Artocarpus heterophyllus': 200,
    'Phyllanthus emblica': 120,
    'Erythrina variegata': 60,
    'Ficus microcarpa': 80,
    'Cassia fistula': 50,
    'Albizia lebbeck': 40,
    'Ziziphus mauritiana': 100,
    'Cassia siamea': 40,
    'Anthocephalus cadamba': 60,
    'Peltophorum pterocarpum': 50,
    'Saraca asoca': 100,
    'Cocos nucifera': 300,
    'Areca catechu': 250,
    'Hevea brasiliensis': 150,
    'Albizia saman': 100,
    'Terminalia bellirica': 60,
    'Sterculia foetida': 50
}

# Water requirement (liters/day/tree) - average annual need
water_requirement = {
    'Tectona grandis': 40,
    'Shorea robusta': 35,
    'Dalbergia sissoo': 30,
    'Azadirachta indica': 20,  # Drought tolerant
    'Mangifera indica': 50,
    'Ficus benghalensis': 60,
    'Ficus religiosa': 40,
    'Syzygium cumini': 35,
    'Terminalia arjuna': 40,
    'Terminalia catappa': 45,
    'Delonix regia': 30,
    'Samanea saman': 40,
    'Grevillea robusta': 30,
    'Eucalyptus tereticornis': 50,  # High water need
    'Casuarina equisetifolia': 25,
    'Acacia nilotica': 20,  # Drought tolerant
    'Leucaena leucocephala': 25,
    'Pongamia pinnata': 30,
    'Prosopis juliflora': 15,  # Very drought tolerant
    'Madhuca longifolia': 35,
    'Tamarindus indica': 30,
    'Polyalthia longifolia': 35,
    'Swietenia macrophylla': 45,
    'Dalbergia latifolia': 40,
    'Acacia auriculiformis': 25,
    'Melia dubia': 30,
    'Gmelina arborea': 35,
    'Dendrocalamus strictus': 40,
    'Bambusa bambos': 45,
    'Cedrus deodara': 35,
    'Pinus roxburghii': 30,
    'Grevillea pteridifolia': 30,
    'Artocarpus heterophyllus': 50,
    'Phyllanthus emblica': 30,
    'Erythrina variegata': 30,
    'Ficus microcarpa': 40,
    'Cassia fistula': 25,
    'Albizia lebbeck': 30,
    'Ziziphus mauritiana': 20,  # Drought tolerant
    'Cassia siamea': 30,
    'Anthocephalus cadamba': 45,
    'Peltophorum pterocarpum': 30,
    'Saraca asoca': 40,
    'Cocos nucifera': 80,  # High water need
    'Areca catechu': 70,  # High water need
    'Hevea brasiliensis': 50,
    'Albizia saman': 40,
    'Terminalia bellirica': 35,
    'Sterculia foetida': 30
}

# Add new columns
df['soil_types'] = df['species_scientific'].map(soil_compatibility)
df['pm25_absorption'] = df['species_scientific'].map(lambda x: pollution_data.get(x, {}).get('pm25', 3))
df['no2_absorption'] = df['species_scientific'].map(lambda x: pollution_data.get(x, {}).get('no2', 3))
df['o3_absorption'] = df['species_scientific'].map(lambda x: pollution_data.get(x, {}).get('o3', 2))
df['so2_absorption'] = df['species_scientific'].map(lambda x: pollution_data.get(x, {}).get('so2', 2))
df['cost_per_sapling_inr'] = df['species_scientific'].map(cost_per_sapling)
df['water_requirement_liters_day'] = df['species_scientific'].map(water_requirement)

# Save enhanced CSV
df.to_csv('data/species_master_filled_v2.csv', index=False)
print("✅ Enhanced CSV saved with new columns:")
print("   - soil_types")
print("   - pm25_absorption, no2_absorption, o3_absorption, so2_absorption (1-5 scale)")
print("   - cost_per_sapling_inr")
print("   - water_requirement_liters_day")
print(f"\nTotal species: {len(df)}")
print(f"Columns: {len(df.columns)}")
