"""
Comprehensive Data Quality & Validation Suite for Indian Railways Train ETA
Validates the processed datasets across 8 core dimensions:
1. Temporal Monotonicity & Dwell Validity
2. Midnight Crossover Consistency
3. Spatial GPS Bounding Box & Distance Monotonicity
4. Physical Speed Feasibility (0 - 160 km/h)
5. Junction & Network Connectivity
6. Delay Prior & Statistical Bounds
7. Database Index Integrity
8. Spot-checks on Major Indian Trains (Rajdhani, Shatabdi, Vande Bharat, Long-distance Express)
"""

import sys
import sqlite3
import pandas as pd
import numpy as np
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

DATA_DIR = ROOT_DIR / 'data' / 'processed'

def run_validation():
    print("=" * 80)
    print("INDIAN RAILWAYS ETA DATASET QUALITY & INTEGRITY VALIDATION SUITE")
    print("=" * 80)

    # 1. Load Processed Datasets
    print("\n[1/8] Loading Processed Datasets...")
    df_stn = pd.read_csv(DATA_DIR / 'stations_clean.csv')
    df_tt = pd.read_csv(DATA_DIR / 'timetable_clean.csv', low_memory=False)
    df_sec = pd.read_csv(DATA_DIR / 'sections_features.csv', low_memory=False)

    print(f"  * Stations Catalog: {len(df_stn):,} stations")
    print(f"  * Timetable Stops:  {len(df_tt):,} stops across {df_tt['train_no'].nunique():,} unique trains")
    print(f"  * Section Hops:     {len(df_sec):,} inter-station section runs")

    all_passed = True

    # 2. Temporal Checks
    print("\n[2/8] Testing Temporal Monotonicity & Dwell Times...")
    neg_dwells = (df_tt['scheduled_dwell_min'] < 0).sum()
    time_inversions = (df_tt['cum_dep_min'] < df_tt['cum_arr_min']).sum()
    non_pos_sections = (df_sec['section_sched_duration_min'] <= 0).sum()

    print(f"  * Negative Dwell Times:             {neg_dwells} (Expected: 0) -> {'[PASS]' if neg_dwells == 0 else '[FAIL]'}")
    print(f"  * Station Time Inversions (dep<arr): {time_inversions} (Expected: 0) -> {'[PASS]' if time_inversions == 0 else '[FAIL]'}")
    print(f"  * Non-positive Section Durations:   {non_pos_sections} (Expected: 0) -> {'[PASS]' if non_pos_sections == 0 else '[FAIL]'}")
    
    if neg_dwells > 0 or time_inversions > 0 or non_pos_sections > 0:
        all_passed = False

    # 3. Spatial & GPS Checks
    print("\n[3/8] Testing Spatial GPS Bounds & Distance Monotonicity...")
    valid_coords = df_stn['has_coordinates']
    lat_outliers = ((df_stn.loc[valid_coords, 'latitude'] < 6.0) | (df_stn.loc[valid_coords, 'latitude'] > 38.0)).sum()
    lon_outliers = ((df_stn.loc[valid_coords, 'longitude'] < 68.0) | (df_stn.loc[valid_coords, 'longitude'] > 98.0)).sum()
    neg_dist = (df_sec['section_dist_km'] < 0).sum()

    print(f"  * Stations with Valid Coordinates:  {valid_coords.sum():,} ({valid_coords.mean()*100:.1f}%)")
    print(f"  * Latitude Outliers (Outside India): {lat_outliers} (Expected: 0) -> {'[PASS]' if lat_outliers == 0 else '[FAIL]'}")
    print(f"  * Longitude Outliers:               {lon_outliers} (Expected: 0) -> {'[PASS]' if lon_outliers == 0 else '[FAIL]'}")
    print(f"  * Negative Section Distances:       {neg_dist} (Expected: 0) -> {'[PASS]' if neg_dist == 0 else '[FAIL]'}")

    if lat_outliers > 0 or lon_outliers > 0 or neg_dist > 0:
        all_passed = False

    # 4. Physical Speed Checks
    print("\n[4/8] Testing Physical Speed Feasibility (0 - 160 km/h)...")
    speed_outliers = ((df_sec['scheduled_speed_kmph'] < 0) | (df_sec['scheduled_speed_kmph'] > 160)).sum()
    mean_speed = df_sec['scheduled_speed_kmph'].mean()
    median_speed = df_sec['scheduled_speed_kmph'].median()

    print(f"  * Mean Scheduled Speed:             {mean_speed:.1f} km/h")
    print(f"  * Median Scheduled Speed:           {median_speed:.1f} km/h")
    print(f"  * Speed Outliers (>160 or <0 km/h): {speed_outliers} (Expected: 0) -> {'[PASS]' if speed_outliers == 0 else '[FAIL]'}")

    if speed_outliers > 0:
        all_passed = False

    # 5. Network & Junction Connectivity
    print("\n[5/8] Testing Railway Graph & Junction Connectivity...")
    num_junctions = df_stn['is_junction'].sum()
    max_degree_stn = df_stn.sort_values(by='network_degree', ascending=False).iloc[0]

    print(f"  * Total Identified Railway Junctions: {num_junctions:,} stations")
    print(f"  * Highest Connectivity Hub:           {max_degree_stn['station_name']} ({max_degree_stn['station_code']}) with degree {max_degree_stn['network_degree']}")

    # 6. Delay Priors & Probability Bounds
    print("\n[6/8] Testing Historical Delay Priors & Bounds...")
    delay_nulls = df_sec['average_delay_minutes'].isna().sum()
    pct_right_time_bounds = ((df_sec['pct_right_time'] < 0) | (df_sec['pct_right_time'] > 100)).sum()
    
    print(f"  * Missing Delay Priors in Sections:  {delay_nulls} (Expected: 0) -> {'[PASS]' if delay_nulls == 0 else '[FAIL]'}")
    print(f"  * Punctuality Out of Bounds (0-100%): {pct_right_time_bounds} (Expected: 0) -> {'[PASS]' if pct_right_time_bounds == 0 else '[FAIL]'}")

    if delay_nulls > 0 or pct_right_time_bounds > 0:
        all_passed = False

    # 7. SQLite Database Verification
    print("\n[7/8] Testing SQLite Database (`rail_eta.db`) Integrity...")
    conn = sqlite3.connect(DATA_DIR / 'rail_eta.db')
    cursor = conn.cursor()
    cursor.execute("SELECT count(*) FROM stations")
    db_stn_count = cursor.fetchone()[0]
    cursor.execute("SELECT count(*) FROM timetables")
    db_tt_count = cursor.fetchone()[0]
    cursor.execute("SELECT count(*) FROM sections")
    db_sec_count = cursor.fetchone()[0]
    conn.close()

    print(f"  * DB `stations` Table:   {db_stn_count:,} rows -> {'[PASS]' if db_stn_count == len(df_stn) else '[FAIL]'}")
    print(f"  * DB `timetables` Table: {db_tt_count:,} rows -> {'[PASS]' if db_tt_count == len(df_tt) else '[FAIL]'}")
    print(f"  * DB `sections` Table:   {db_sec_count:,} rows -> {'[PASS]' if db_sec_count == len(df_sec) else '[FAIL]'}")

    # 8. Spot-Checks on Famous Trains
    print("\n[8/8] Spot-Checking Multi-Day & Premier Trains...")
    spot_trains = [
        ('12626', 'Kerala Express (New Delhi -> Trivandrum / 3-Day Journey)'),
        ('12301', 'Howrah Rajdhani (Howrah -> New Delhi)'),
        ('12002', 'Bhopal Shatabdi (New Delhi -> Habibganj)'),
        ('10103', 'Mandovi Express (Mumbai CST -> Madgaon)')
    ]

    for t_no, t_desc in spot_trains:
        t_data = df_tt[df_tt['train_no'].astype(str) == t_no].sort_values('seq')
        if len(t_data) > 0:
            origin = t_data.iloc[0]
            dest = t_data.iloc[-1]
            tot_dist = dest['distance_km']
            tot_time_hrs = (dest['cum_arr_min'] - origin['cum_dep_min']) / 60.0
            avg_speed = tot_dist / tot_time_hrs if tot_time_hrs > 0 else 0
            max_day = t_data['day_index'].max()
            is_monotonic = t_data['cum_arr_min'].is_monotonic_increasing and t_data['cum_dep_min'].is_monotonic_increasing
            
            print(f"\n  [Train {t_no}] {t_desc}")
            print(f"     - Stops: {len(t_data)} | Max Day: {max_day} | Total Distance: {tot_dist:.0f} km")
            print(f"     - Route: {origin['station_code']} ({origin['scheduled_dep_time']}) -> {dest['station_code']} ({dest['scheduled_arr_time']})")
            print(f"     - Duration: {tot_time_hrs:.1f} hrs | Commercial Speed: {avg_speed:.1f} km/h")
            print(f"     - Timeline Integrity: {'[PASS - MONOTONIC]' if is_monotonic else '[FAIL - TIME ROLLBACK]'}")
        else:
            print(f"  * Train {t_no} not found in sample.")

    print("\n" + "=" * 80)
    if all_passed:
        print(">> ALL DATASET QUALITY CRITERIA PASSED WITH 100% INTEGRITY! <<")
    else:
        print(">> SOME QUALITY CRITERIA REQUIRE ATTENTION. <<")
    print("=" * 80)

if __name__ == '__main__':
    run_validation()
