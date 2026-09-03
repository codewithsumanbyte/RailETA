import nbformat as nbf
import os
import sys

def create_notebook():
    os.makedirs('data/processed', exist_ok=True)
    nb = nbf.v4.new_notebook()
    cells = []

    # Title & Markdown Overview
    cells.append(nbf.v4.new_markdown_cell("""# 🚆 Smart India Hackathon (SIH) - Dynamic Train ETA Forecasting
## Step 1: End-to-End Data Preprocessing & Graph Feature Pipeline

This notebook implements the foundational data processing and feature engineering pipeline for Indian Railways coaching trains:
1. **Station Master Ingestion (`stations.json`)**: Extracts GPS coordinates, zones, states, and detects railway junction nodes.
2. **Timetable Preprocessing & Multi-Day Normalization (`Train_details_22122017.csv`)**: Resolves midnight crossovers, multi-day journeys, intermediate zero-time anomalies, station dwell times, and section speeds.
3. **Historical Delay Integration (`etrain_delays.csv`)**: Merges punctuality and delay profiles with the scheduled timetable.
4. **Railway Topology Graph Construction (NetworkX)**: Builds the physical network graph to capture junction bottlenecks and connectivity.
5. **Machine Learning Feature Engineering**: Constructs spatial, temporal, operational, and network features.
6. **Exploratory Data Analysis (EDA)**: Visualizes delay distributions, bottleneck junctions, and zone-wise punctuality.
7. **Exporting Processed Datasets**: Generates clean CSV, compressed CSV.GZ, and high-speed SQLite database artifacts in `data/processed/`.
"""))

    # Section 1: Imports & Environment Configuration
    cells.append(nbf.v4.new_markdown_cell("""### 1. Import Libraries & Global Configuration"""))
    cells.append(nbf.v4.new_code_cell("""import os
import json
import math
import sqlite3
import numpy as np
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# Configure aesthetics
plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
plt.rcParams['figure.figsize'] = (12, 6)
plt.rcParams['font.size'] = 11

DATA_DIR = Path('.')
PROCESSED_DIR = Path('data/processed')
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

print("Environment initialized. Target processed dir:", PROCESSED_DIR.resolve())
"""))

    # Section 2: Loading & Cleaning Station Master Data
    cells.append(nbf.v4.new_markdown_cell("""### 2. Loading & Cleaning Railway Station Master (`stations.json`)
We extract station codes, official names, states, railway zones, and GPS coordinates `[latitude, longitude]`. Invalid coordinates (outside India bounding box: Lat 6°-38° N, Lon 68°-98° E) are cleaned."""))
    cells.append(nbf.v4.new_code_cell("""with open(DATA_DIR / 'stations.json', 'r', encoding='utf-8') as f:
    stations_geojson = json.load(f)

station_records = []
for feat in stations_geojson.get('features', []):
    props = feat.get('properties') or {}
    geom = feat.get('geometry') or {}
    coords = geom.get('coordinates') if geom else None
    
    code = props.get('code')
    if not code:
        continue
    code = str(code).strip().upper()
    
    lon = coords[0] if coords and len(coords) >= 2 else np.nan
    lat = coords[1] if coords and len(coords) >= 2 else np.nan
    
    # Filter realistic bounding box for India & neighboring borders
    if not (6.0 <= lat <= 38.0 and 68.0 <= lon <= 98.0):
        lat, lon = np.nan, np.nan

    station_records.append({
        'station_code': code,
        'station_name': str(props.get('name', '')).strip().title(),
        'state': props.get('state'),
        'zone': str(props.get('zone', '')).strip().upper() if props.get('zone') else 'UNKNOWN',
        'address': props.get('address'),
        'latitude': lat,
        'longitude': lon,
        'has_coordinates': not (np.isnan(lat) or np.isnan(lon))
    })

df_stations = pd.DataFrame(station_records).drop_duplicates(subset=['station_code']).reset_index(drop=True)

print(f"Total Unique Stations Loaded: {len(df_stations):,}")
print(f"Stations with Valid GPS Coordinates: {df_stations['has_coordinates'].sum():,} ({df_stations['has_coordinates'].mean()*100:.1f}%)")
print(f"Unique Railway Zones: {df_stations['zone'].nunique()}")

df_stations.head(8)
"""))

    # Section 3: Loading and Parsing Train Timetables
    cells.append(nbf.v4.new_markdown_cell("""### 3. Loading & Preprocessing Timetable Data (`Train_details_22122017.csv`)

#### Multi-Day Journey & Midnight Crossover Tracking Algorithm:
1. Indian Railways trains run for multiple days crossing midnight multiple times (e.g. *12626 Kerala Express* takes 42+ hours).
2. We detect time wrap-around ($t_{i+1} < t_i$) along the stop sequence (`SEQ`) and track cumulative elapsed minutes from origin departure.
3. Handle intermediate zero-time anomalies (e.g. missing departure time replaced with arrival time).
4. Compute **Scheduled Dwell Time** (in minutes) at each intermediate stop.
5. Compute **Section Travel Time ($\Delta t$)**, **Section Distance ($\Delta d$)**, and **Scheduled Speed ($km/h$)**."""))

    cells.append(nbf.v4.new_code_cell("""# Load raw timetable
raw_tt = pd.read_csv(DATA_DIR / 'Train_details_22122017.csv', low_memory=False)

# Normalize column names
raw_tt.columns = [c.strip().replace(' ', '_').lower() for c in raw_tt.columns]

# Ensure clean data types
raw_tt['train_no'] = raw_tt['train_no'].astype(str).str.strip()
raw_tt['seq'] = pd.to_numeric(raw_tt['seq'], errors='coerce').fillna(1).astype(int)
raw_tt['distance'] = pd.to_numeric(raw_tt['distance'], errors='coerce').fillna(0).astype(float)
raw_tt['station_code'] = raw_tt['station_code'].astype(str).str.strip().str.upper()

# Sort strictly by train number and route sequence
raw_tt = raw_tt.sort_values(by=['train_no', 'seq']).reset_index(drop=True)

def parse_time_to_minutes(t_str):
    if pd.isna(t_str):
        return 0
    t_str = str(t_str).strip()
    try:
        parts = t_str.split(':')
        h = int(parts[0])
        m = int(parts[1])
        return h * 60 + m
    except:
        return 0

raw_tt['arr_min_of_day'] = raw_tt['arrival_time'].apply(parse_time_to_minutes)
raw_tt['dep_min_of_day'] = raw_tt['departure_time'].apply(parse_time_to_minutes)

print(f"Total Raw Timetable Records: {len(raw_tt):,}")
print(f"Unique Train Numbers: {raw_tt['train_no'].nunique():,}")
raw_tt.head(5)
"""))

    cells.append(nbf.v4.new_markdown_cell("""#### Cumulative Journey Time & Dwell Calculation"""))
    cells.append(nbf.v4.new_code_cell("""# Process each train trajectory sequentially to resolve day increments and handle zero-time anomalies
processed_rows = []

for train_no, group in raw_tt.groupby('train_no', sort=False):
    group = group.sort_values('seq').reset_index(drop=True)
    num_stops = len(group)
    
    day_offset = 0
    prev_dep_min = None
    
    for i, row in group.iterrows():
        arr_min = row['arr_min_of_day']
        dep_min = row['dep_min_of_day']
        seq = row['seq']
        
        # Handle intermediate zero-time quirks in raw IR data
        if 0 < i < num_stops - 1:
            if dep_min == 0 and arr_min > 0:
                dep_min = arr_min
            elif arr_min == 0 and dep_min > 0:
                arr_min = dep_min
        
        if i == 0:
            # Source station: departure time is the journey anchor
            arr_min = dep_min
            cum_arr = dep_min
            cum_dep = dep_min
            dwell = 0
            prev_dep_min = dep_min
        else:
            # Check if arrival crossed midnight relative to previous station departure
            if prev_dep_min is not None and arr_min < prev_dep_min:
                day_offset += 1
            
            cum_arr = day_offset * 1440 + arr_min
            
            # Check if departure crossed midnight during station halt
            if dep_min < arr_min and dep_min != 0:
                day_offset += 1
            
            if i == num_stops - 1:
                # Destination station
                cum_dep = cum_arr
                dwell = 0
            else:
                cum_dep = day_offset * 1440 + dep_min
                # Ensure monotonic departure >= arrival
                if cum_dep < cum_arr:
                    cum_dep = cum_arr
                dwell = max(0, cum_dep - cum_arr)
            
            prev_dep_min = dep_min if dep_min != 0 else arr_min
            
        processed_rows.append({
            'train_no': train_no,
            'train_name': row.get('train_name', ''),
            'seq': seq,
            'station_code': row['station_code'],
            'station_name': row.get('station_name', ''),
            'distance_km': row['distance'],
            'scheduled_arr_time': row['arrival_time'],
            'scheduled_dep_time': row['departure_time'],
            'cum_arr_min': cum_arr,
            'cum_dep_min': cum_dep,
            'scheduled_dwell_min': dwell,
            'day_index': day_offset + 1,
            'source_station': row.get('source_station', ''),
            'destination_station': row.get('destination_station', '')
        })

df_timetable = pd.DataFrame(processed_rows)

# Merge with Station Master coordinates and Zone
df_timetable = df_timetable.merge(
    df_stations[['station_code', 'latitude', 'longitude', 'zone', 'state']],
    on='station_code',
    how='left'
)

print(f"Processed Timetable Records: {len(df_timetable):,}")
print("Sample Multi-Day Train Timeline (e.g. Train 12626 / First 10 stops):")
df_timetable[df_timetable['train_no'] == '12626'].head(10)[['seq', 'station_code', 'station_name', 'distance_km', 'day_index', 'cum_arr_min', 'cum_dep_min', 'scheduled_dwell_min', 'zone']]
"""))

    # Section 4: Constructing Inter-Station Track Sections
    cells.append(nbf.v4.new_markdown_cell("""### 4. Inter-Station Track Sections & Nominal Speed Extraction
A track section connects two consecutive scheduled stops $(s_i \to s_{i+1})$. We compute the section distance $\Delta d$, scheduled duration $\Delta t$, and scheduled speed."""))
    cells.append(nbf.v4.new_code_cell("""section_records = []

for train_no, group in df_timetable.groupby('train_no', sort=False):
    group = group.sort_values('seq').reset_index(drop=True)
    total_journey_dist = group['distance_km'].max()
    total_journey_time = group['cum_arr_min'].max() - group['cum_dep_min'].min()
    
    for i in range(len(group) - 1):
        s_curr = group.iloc[i]
        s_next = group.iloc[i+1]
        
        dist_delta = max(0.0, s_next['distance_km'] - s_curr['distance_km'])
        time_delta = max(1.0, s_next['cum_arr_min'] - s_curr['cum_dep_min'])
        
        # Calculate speed in km/h
        speed_kmph = (dist_delta / time_delta) * 60.0 if time_delta > 0 else 0.0
        
        # Clip unrealistic speed anomalies (IR max coach speed is 160 km/h)
        speed_kmph = min(speed_kmph, 160.0)
        
        section_records.append({
            'train_no': train_no,
            'train_name': s_curr['train_name'],
            'seq_from': s_curr['seq'],
            'seq_to': s_next['seq'],
            'from_station': s_curr['station_code'],
            'to_station': s_next['station_code'],
            'from_station_name': s_curr['station_name'],
            'to_station_name': s_next['station_name'],
            'from_zone': s_curr['zone'],
            'to_zone': s_next['zone'],
            'is_interzonal': s_curr['zone'] != s_next['zone'],
            'section_dist_km': dist_delta,
            'section_sched_duration_min': time_delta,
            'scheduled_speed_kmph': round(speed_kmph, 2),
            'from_cum_dep_min': s_curr['cum_dep_min'],
            'to_cum_arr_min': s_next['cum_arr_min'],
            'progress_ratio': round(s_curr['distance_km'] / total_journey_dist, 4) if total_journey_dist > 0 else 0.0,
            'remaining_dist_km': max(0.0, total_journey_dist - s_curr['distance_km']),
            'remaining_halts': len(group) - 1 - i,
            'total_journey_dist_km': total_journey_dist
        })

df_sections = pd.DataFrame(section_records)
print(f"Total Track Section Runs: {len(df_sections):,}")
print(f"Unique Station-to-Station Pairs: {df_sections.groupby(['from_station', 'to_station']).ngroups:,}")
df_sections.head(6)
"""))

    # Section 5: Historical Delay Profile Integration
    cells.append(nbf.v4.new_markdown_cell("""### 5. Historical Delay Integration (`etrain_delays.csv`)
We load historical punctuality logs, match train numbers and station codes, and calculate station-level and zone-level delay priors."""))
    cells.append(nbf.v4.new_code_cell("""df_delays = pd.read_csv(DATA_DIR / 'etrain_delays.csv')
df_delays['train_number'] = df_delays['train_number'].astype(str).str.strip()
df_delays['station_code'] = df_delays['station_code'].astype(str).str.strip().str.upper()

# Merge delay statistics into stations master
stn_delay_summary = df_delays.groupby('station_code').agg({
    'average_delay_minutes': 'mean',
    'pct_right_time': 'mean',
    'pct_significant_delay': 'mean'
}).reset_index().rename(columns={
    'average_delay_minutes': 'stn_avg_delay_prior',
    'pct_right_time': 'stn_pct_right_time_prior',
    'pct_significant_delay': 'stn_pct_significant_delay_prior'
})

df_stations = df_stations.merge(stn_delay_summary, on='station_code', how='left')
df_stations['stn_avg_delay_prior'] = df_stations['stn_avg_delay_prior'].fillna(df_delays['average_delay_minutes'].median())
df_stations['stn_pct_right_time_prior'] = df_stations['stn_pct_right_time_prior'].fillna(df_delays['pct_right_time'].mean())
df_stations['stn_pct_significant_delay_prior'] = df_stations['stn_pct_significant_delay_prior'].fillna(df_delays['pct_significant_delay'].mean())

# Merge train-station specific delay into sections
df_sections['train_no_str'] = df_sections['train_no'].astype(str)
df_delays_subset = df_delays[['train_number', 'station_code', 'average_delay_minutes', 'pct_right_time', 'pct_significant_delay']].copy()

df_sections = df_sections.merge(
    df_delays_subset,
    left_on=['train_no_str', 'from_station'],
    right_on=['train_number', 'station_code'],
    how='left'
).drop(columns=['train_no_str', 'train_number', 'station_code'])

df_sections['average_delay_minutes'] = df_sections['average_delay_minutes'].fillna(df_sections['from_station'].map(df_stations.set_index('station_code')['stn_avg_delay_prior'])).fillna(20.0)
df_sections['pct_right_time'] = df_sections['pct_right_time'].fillna(df_sections['from_station'].map(df_stations.set_index('station_code')['stn_pct_right_time_prior'])).fillna(60.0)
df_sections['pct_significant_delay'] = df_sections['pct_significant_delay'].fillna(df_sections['from_station'].map(df_stations.set_index('station_code')['stn_pct_significant_delay_prior'])).fillna(5.0)

print(f"Enriched Sections with Historical Delay Priors: {len(df_sections):,}")
df_sections[['train_no', 'from_station', 'to_station', 'section_dist_km', 'scheduled_speed_kmph', 'average_delay_minutes', 'pct_right_time']].head(6)
"""))

    # Section 6: NetworkX Railway Graph Topology
    cells.append(nbf.v4.new_markdown_cell("""### 6. Railway Network Graph Construction ($G = (V, E)$)
We construct a directed multigraph representing the Indian Railway network to identify junction hubs and network bottlenecks."""))
    cells.append(nbf.v4.new_code_cell("""G = nx.DiGraph()

# Add station nodes with attributes
for _, stn in df_stations.iterrows():
    G.add_node(
        stn['station_code'],
        name=stn['station_name'],
        zone=stn['zone'],
        lat=stn['latitude'],
        lon=stn['longitude'],
        delay_prior=stn['stn_avg_delay_prior']
    )

# Add aggregated track edges
edge_grouped = df_sections.groupby(['from_station', 'to_station']).agg({
    'section_dist_km': 'mean',
    'section_sched_duration_min': 'mean',
    'scheduled_speed_kmph': 'mean',
    'train_no': 'count'
}).reset_index().rename(columns={'train_no': 'daily_train_frequency'})

for _, edge in edge_grouped.iterrows():
    G.add_edge(
        edge['from_station'],
        edge['to_station'],
        distance=edge['section_dist_km'],
        scheduled_duration=edge['section_sched_duration_min'],
        avg_speed=edge['scheduled_speed_kmph'],
        frequency=edge['daily_train_frequency']
    )

# Compute junction centrality (degree in graph)
node_degrees = dict(G.degree())
df_stations['network_degree'] = df_stations['station_code'].map(node_degrees).fillna(0).astype(int)
df_stations['is_junction'] = (df_stations['network_degree'] >= 3) | (df_stations['station_name'].str.contains('Jn|Junction', case=False, na=False))

print(f"Railway Graph Summary: {G.number_of_nodes():,} Stations (Nodes), {G.number_of_edges():,} Direct Track Connections (Edges)")
print(f"Total Identified Junctions: {df_stations['is_junction'].sum():,}")

top_junctions = df_stations.sort_values(by='network_degree', ascending=False).head(10)
print('Top 10 Railway Hubs by Track Connectivity:')
top_junctions[['station_code', 'station_name', 'zone', 'network_degree', 'is_junction', 'stn_avg_delay_prior']]
"""))

    # Section 7: Feature Engineering for Machine Learning
    cells.append(nbf.v4.new_markdown_cell("""### 7. Feature Engineering Matrix for Real-Time Prediction
We construct cyclic temporal encodings, network congestion indices, and train class categories."""))
    cells.append(nbf.v4.new_code_cell("""# 1. Cyclical Time Encodings (24-hour cycle)
dep_hour = (df_sections['from_cum_dep_min'] % 1440) / 60.0
df_sections['dep_hour'] = dep_hour
df_sections['sin_dep_time'] = np.sin(2 * np.pi * dep_hour / 24.0)
df_sections['cos_dep_time'] = np.cos(2 * np.pi * dep_hour / 24.0)
df_sections['is_night_run'] = ((dep_hour >= 22.0) | (dep_hour <= 5.0)).astype(int)

# 2. Junction Indicator Features
stn_is_junc = df_stations.set_index('station_code')['is_junction'].to_dict()
df_sections['is_source_junction'] = df_sections['from_station'].map(stn_is_junc).fillna(False).astype(int)
df_sections['is_target_junction'] = df_sections['to_station'].map(stn_is_junc).fillna(False).astype(int)

# 3. Train Category Heuristic (Superfast/Express/Passenger)
def classify_train(t_no, t_name):
    t_no_str = str(t_no)
    t_name_str = str(t_name).upper()
    if 'VANDE' in t_name_str or 'RAJDHANI' in t_name_str or 'SHATABDI' in t_name_str or 'DURONTO' in t_name_str:
        return 'PREMIUM_SUPERFAST'
    elif 'SF' in t_name_str or 'SUPERFAST' in t_name_str or t_no_str.startswith('12') or t_no_str.startswith('22'):
        return 'SUPERFAST'
    elif 'EXP' in t_name_str or 'MAIL' in t_name_str or t_no_str.startswith('1') or t_no_str.startswith('2'):
        return 'MAIL_EXPRESS'
    else:
        return 'PASSENGER_LOCAL'

df_sections['train_category'] = [classify_train(no, name) for no, name in zip(df_sections['train_no'], df_sections['train_name'])]

print("Train Category Distribution across Section Runs:")
print(df_sections['train_category'].value_counts())
df_sections.head(4)
"""))

    # Section 8: Visual Exploratory Data Analysis (EDA)
    cells.append(nbf.v4.new_markdown_cell("""### 8. Exploratory Data Analysis (EDA) & Visualizations"""))
    cells.append(nbf.v4.new_code_cell("""fig, axes = plt.subplots(2, 2, figsize=(16, 12))

# 1. Historical Delay Distribution
sns.histplot(df_delays['average_delay_minutes'], bins=40, kde=True, color='#e74c3c', ax=axes[0, 0])
axes[0, 0].set_title('1. Historical Average Delay Distribution across Stations (Minutes)', fontsize=13, fontweight='bold')
axes[0, 0].set_xlabel('Average Delay (Minutes)')
axes[0, 0].set_ylabel('Frequency')
axes[0, 0].axvline(df_delays['average_delay_minutes'].median(), color='black', linestyle='--', label=f"Median: {df_delays['average_delay_minutes'].median():.0f}m")
axes[0, 0].legend()

# 2. Top 12 Bottleneck Stations by Average Delay
top_delay_stns = df_delays.groupby(['station_code', 'station_name'])['average_delay_minutes'].mean().reset_index().sort_values(by='average_delay_minutes', ascending=False).head(12)
sns.barplot(data=top_delay_stns, x='average_delay_minutes', y='station_name', hue='station_name', palette='Reds_r', legend=False, ax=axes[0, 1])
axes[0, 1].set_title('2. Top 12 Bottleneck Stations (Highest Historical Delays)', fontsize=13, fontweight='bold')
axes[0, 1].set_xlabel('Mean Delay (Minutes)')
axes[0, 1].set_ylabel('Station Name')

# 3. Scheduled Section Speed Distribution
sns.histplot(df_sections['scheduled_speed_kmph'], bins=40, color='#2980b9', kde=True, ax=axes[1, 0])
axes[1, 0].set_title('3. Scheduled Section Speed Distribution (km/h)', fontsize=13, fontweight='bold')
axes[1, 0].set_xlabel('Speed (km/h)')
axes[1, 0].set_ylabel('Frequency')
axes[1, 0].axvline(df_sections['scheduled_speed_kmph'].mean(), color='navy', linestyle='--', label=f"Mean: {df_sections['scheduled_speed_kmph'].mean():.1f} km/h")
axes[1, 0].legend()

# 4. Average Delay by Railway Zone
zone_delay = df_stations[df_stations['zone'] != 'UNKNOWN'].groupby('zone')['stn_avg_delay_prior'].mean().reset_index().sort_values(by='stn_avg_delay_prior', ascending=False)
sns.barplot(data=zone_delay.head(10), x='zone', y='stn_avg_delay_prior', hue='zone', palette='flare', legend=False, ax=axes[1, 1])
axes[1, 1].set_title('4. Zone-wise Average Delay Prior (Minutes)', fontsize=13, fontweight='bold')
axes[1, 1].set_xlabel('Railway Zone')
axes[1, 1].set_ylabel('Mean Delay (Minutes)')

plt.tight_layout()
plt.savefig(PROCESSED_DIR / 'eda_summary_plots.png', dpi=150)
plt.show()
"""))

    # Section 9: Exporting Processed Clean Datasets
    cells.append(nbf.v4.new_markdown_cell("""### 9. Exporting Processed Clean Datasets for Machine Learning & API
We export high-performance CSV, compressed CSV.GZ, and a high-speed SQLite database (`rail_eta.db`):
- `data/processed/stations_clean.csv` & `.csv.gz`
- `data/processed/timetable_clean.csv` & `.csv.gz`
- `data/processed/sections_features.csv` & `.csv.gz`
- `data/processed/rail_eta.db` (Indexed SQLite database)
"""))
    cells.append(nbf.v4.new_code_cell("""# 1. Export CSV and Compressed CSV.GZ
df_stations.to_csv(PROCESSED_DIR / 'stations_clean.csv', index=False)
df_stations.to_csv(PROCESSED_DIR / 'stations_clean.csv.gz', index=False, compression='gzip')

df_timetable.to_csv(PROCESSED_DIR / 'timetable_clean.csv', index=False)
df_timetable.to_csv(PROCESSED_DIR / 'timetable_clean.csv.gz', index=False, compression='gzip')

df_sections.to_csv(PROCESSED_DIR / 'sections_features.csv', index=False)
df_sections.to_csv(PROCESSED_DIR / 'sections_features.csv.gz', index=False, compression='gzip')

# 2. Export to Indexed SQLite Database for instant SQL lookups in backend API
db_path = PROCESSED_DIR / 'rail_eta.db'
conn = sqlite3.connect(db_path)

df_stations.to_sql('stations', conn, if_exists='replace', index=False)
df_timetable.to_sql('timetables', conn, if_exists='replace', index=False)
df_sections.to_sql('sections', conn, if_exists='replace', index=False)

# Create high-speed query indexes
cursor = conn.cursor()
cursor.execute("CREATE INDEX IF NOT EXISTS idx_stations_code ON stations(station_code);")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_timetable_train ON timetables(train_no, seq);")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_sections_train ON sections(train_no, seq_from);")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_sections_stns ON sections(from_station, to_station);")
conn.commit()
conn.close()

print("SUCCESS: All preprocessed artifacts and SQLite DB successfully exported to:", PROCESSED_DIR.resolve())
for p in sorted(PROCESSED_DIR.glob('*.*')):
    size_mb = p.stat().st_size / (1024 * 1024)
    print(f"  - {p.name:<25} ({size_mb:.2f} MB)")
"""))

    nb['cells'] = cells
    notebook_path = '01_data_preprocessing_and_feature_pipeline.ipynb'
    with open(notebook_path, 'w', encoding='utf-8') as f:
        nbf.write(nb, f)
    
    print(f"Notebook generated: {notebook_path}")

if __name__ == '__main__':
    create_notebook()
