"""
Generator for RailETA Presentation Slide Deck (.pptx)
Builds a professional 16:9 presentation with detailed architecture, calculations, and feature explanations.
"""

import sys
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

def create_presentation():
    prs = Presentation()
    # 16:9 Widescreen dimensions
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    
    # Palette
    COLOR_PRIMARY = RGBColor(29, 78, 216)    # Royal Blue
    COLOR_SECONDARY = RGBColor(15, 23, 42)   # Dark Slate
    COLOR_ACCENT = RGBColor(234, 88, 12)     # Saffron
    COLOR_MUTED = RGBColor(100, 116, 139)    # Muted Gray
    COLOR_BG_CARD = RGBColor(241, 245, 249)  # Light Slate Box
    COLOR_WHITE = RGBColor(255, 255, 255)
    COLOR_GREEN = RGBColor(5, 150, 105)

    blank_slide_layout = prs.slide_layouts[6]

    def add_header(slide, title_text, category_text="RAILETA SYSTEM ARCHITECTURE"):
        # Category Banner
        cat_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.7), Inches(0.3))
        tf_cat = cat_box.text_frame
        tf_cat.word_wrap = True
        p_cat = tf_cat.paragraphs[0]
        p_cat.text = category_text.upper()
        p_cat.font.size = Pt(11)
        p_cat.font.bold = True
        p_cat.font.color.rgb = COLOR_ACCENT

        # Title
        title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.7), Inches(11.7), Inches(0.8))
        tf_title = title_box.text_frame
        tf_title.word_wrap = True
        p_title = tf_title.paragraphs[0]
        p_title.text = title_text
        p_title.font.size = Pt(24)
        p_title.font.bold = True
        p_title.font.color.rgb = COLOR_SECONDARY

    def add_card(slide, left, top, width, height, title, content_bullets, bg_color=COLOR_BG_CARD):
        shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        shape.fill.solid()
        shape.fill.fore_color.rgb = bg_color
        shape.line.color.rgb = RGBColor(226, 232, 240)
        shape.line.width = Pt(1)

        tb = slide.shapes.add_textbox(left + Inches(0.2), top + Inches(0.2), width - Inches(0.4), height - Inches(0.4))
        tf = tb.text_frame
        tf.word_wrap = True

        p_head = tf.paragraphs[0]
        p_head.text = title
        p_head.font.size = Pt(15)
        p_head.font.bold = True
        p_head.font.color.rgb = COLOR_PRIMARY
        p_head.space_after = Pt(8)

        for b in content_bullets:
            p = tf.add_paragraph()
            p.text = "• " + b
            p.font.size = Pt(12)
            p.font.color.rgb = COLOR_SECONDARY
            p.space_after = Pt(5)

    # -------------------------------------------------------------
    # SLIDE 1: Title Slide
    # -------------------------------------------------------------
    s1 = prs.slides.add_slide(blank_slide_layout)
    
    # Title Box
    t_box = s1.shapes.add_textbox(Inches(1.0), Inches(2.0), Inches(11.3), Inches(3.5))
    tf1 = t_box.text_frame
    tf1.word_wrap = True
    
    p1 = tf1.paragraphs[0]
    p1.text = "🚆 RailETA"
    p1.font.size = Pt(44)
    p1.font.bold = True
    p1.font.color.rgb = COLOR_PRIMARY
    
    p2 = tf1.add_paragraph()
    p2.text = "AI-Driven Dynamic Train ETA Forecasting & Uncertainty Modeling"
    p2.font.size = Pt(22)
    p2.font.bold = True
    p2.font.color.rgb = COLOR_SECONDARY
    p2.space_before = Pt(8)
    
    p3 = tf1.add_paragraph()
    p3.text = "Complete Architecture, Mathematical Calculations, Feature Store & Real-Time Cascading Pipeline"
    p3.font.size = Pt(14)
    p3.font.color.rgb = COLOR_MUTED
    p3.space_before = Pt(12)

    # -------------------------------------------------------------
    # SLIDE 2: Problem Statement & Why Static Timetables Fail
    # -------------------------------------------------------------
    s2 = prs.slides.add_slide(blank_slide_layout)
    add_header(s2, "The Core Problem: Why Static Timetable Delays Fail", "EXECUTIVE CONTEXT")

    add_card(s2, Inches(0.8), Inches(1.8), Inches(5.6), Inches(4.8), 
             "Static Systems (NTES / Current Apps)", [
                 "Assumes delay remains fixed for the rest of the journey (e.g. if train is +30m late at Bhopal, it naively adds 30m to every station until Trivandrum).",
                 "Ignores railway physics: Track gradients, section permissible speeds, and junction crossovers are completely overlooked.",
                 "Zero timetable slack modeling: Indian Railways intentionally builds recovery buffers before terminals, but static systems cannot predict when time will be recovered.",
                 "No uncertainty bounds: Displays a single misleading time with 0% confidence intervals."
             ])

    add_card(s2, Inches(6.8), Inches(1.8), Inches(5.6), Inches(4.8), 
             "RailETA Dynamic AI Solution", [
                 "Multi-Quantile ML Regressors (P10, P50, P90): Provides expected arrival time along with optimistic and pessimistic uncertainty ranges.",
                 "Micro-Section Delay Modeling: Evaluates section-by-section velocity variations (175,080 track sections).",
                 "Active Slack Absorption: Dynamically calculates recovery margins before major terminals and priority corridors.",
                 "Topology-Aware: Ingests 8,990 station coordinates, junction connectivity degrees, and inter-zonal friction."
             ])

    # -------------------------------------------------------------
    # SLIDE 3: End-to-End System Architecture
    # -------------------------------------------------------------
    s3 = prs.slides.add_slide(blank_slide_layout)
    add_header(s3, "End-to-End System Architecture (10-Layer Pipeline)", "TECHNICAL ARCHITECTURE")

    layers = [
        ("1. Data Ingestion & Graph Topology", ["Parses 186k stops & 8.9k stations", "Builds NetworkX railway graph topology"]),
        ("2. Feature Store & Preprocessing", ["Extracts 19 spatio-temporal features", "Calculates cyclotomic time & junction flags"]),
        ("3. Multi-Quantile ML Engine", ["LightGBM Quantile Loss (P10, P50, P90)", "Predicts section delay delta in < 1ms"]),
        ("4. Slack & Cascading Engine", ["Downstream trajectory propagation", "Absorbs timetable slack before terminals"]),
        ("5. Dual Live Adapter & Simulator", ["RailKit live NTES API adapter", "Built-in realistic train movement simulator"]),
        ("6. FastAPI Backend & Web UI", ["Fast REST endpoints (<30ms response)", "Minimalist pure white consumer dashboard"])
    ]

    for i, (l_title, l_bullets) in enumerate(layers):
        row = i // 3
        col = i % 3
        x = Inches(0.8 + col * 3.9)
        y = Inches(1.8 + row * 2.5)
        add_card(s3, x, y, Inches(3.6), Inches(2.2), l_title, l_bullets)

    # -------------------------------------------------------------
    # SLIDE 4: Mathematical Calculations & Core Formulas
    # -------------------------------------------------------------
    s4 = prs.slides.add_slide(blank_slide_layout)
    add_header(s4, "Mathematical Calculations & Loss Formulation", "MATHEMATICAL MODELING")

    add_card(s4, Inches(0.8), Inches(1.8), Inches(5.6), Inches(4.8), 
             "1. Section Delay Delta Residual", [
                 "For any section (s_i -> s_{i+1}), the target variable is the Delay Delta:",
                 "Formula: Delta_d = Actual_Run_Time - Scheduled_Run_Time",
                 "Delta_d > 0: Train lost time (signals, speed restrictions).",
                 "Delta_d < 0: Train recovered time (slack absorption).",
                 "Delta_d = 0: Perfect schedule adherence.",
                 "Predicted Arrival at Stop k: T_arr(k) = T_dep(k-1) + T_sched + Delta_d"
             ])

    add_card(s4, Inches(6.8), Inches(1.8), Inches(5.6), Inches(4.8), 
             "2. Multi-Quantile Pinball Loss", [
                 "Trained using Asymmetric Quantile Pinball Loss L_alpha(y, y_pred):",
                 "L_alpha = max(alpha * (y - y_pred), (1 - alpha) * (y_pred - y))",
                 "Alpha = 0.10 (P10 Optimistic): 10th percentile lowest delay under clear green corridors.",
                 "Alpha = 0.50 (P50 Expected): L1 Median expected transit time.",
                 "Alpha = 0.90 (P90 Pessimistic): 90th percentile upper bound modeling heavy congestion.",
                 "Quantile Monotonicity: Enforced P10 <= P50 <= P90."
             ])

    # -------------------------------------------------------------
    # SLIDE 5: Timetable Slack Recovery & Kinematic Fallback
    # -------------------------------------------------------------
    s5 = prs.slides.add_slide(blank_slide_layout)
    add_header(s5, "Timetable Slack Absorption & Kinematic Fallback", "ALGORITHMIC LOGIC")

    add_card(s5, Inches(0.8), Inches(1.8), Inches(5.6), Inches(4.8), 
             "Active Timetable Slack Absorption", [
                 "Indian Railways timetables build in recovery slack before major terminals (e.g. 30-45 mins before NDLS, HWH, CSMT).",
                 "When running delay > 10 mins and train enters a recovery section:",
                 "Slack Recovery: R_slack = min(0.20 * Current_Delay, Max_Section_Slack)",
                 "Recalibrated Delay: Delay_P50 = max(0, Running_Delay + Delta_d - R_slack)",
                 "Prevents artificial delay inflation at destination terminals."
             ])

    add_card(s5, Inches(6.8), Inches(1.8), Inches(5.6), Inches(4.8), 
             "Kinematic Dead-Reckoning (GPS Fallback)", [
                 "When train is between stations or GPS signals drop:",
                 "Elapsed Section Fraction: f = (Time_now - T_dep) / Scheduled_Duration",
                 "Interpolated Latitude: Lat_now = Lat_from + f * (Lat_to - Lat_from)",
                 "Interpolated Longitude: Lon_now = Lon_from + f * (Lon_to - Lon_from)",
                 "Delivers continuous smooth map tracking even during tunnel / network dropouts."
             ])

    # -------------------------------------------------------------
    # SLIDE 6: Feature Store Breakdown (What Feature Means What)
    # -------------------------------------------------------------
    s6 = prs.slides.add_slide(blank_slide_layout)
    add_header(s6, "Complete Feature Store: What Each Feature Represents", "FEATURE ENGINEERING")

    feat_cards = [
        ("Spatial & Kinematic Features", [
            "section_dist_km: Physical track distance between station pairs.",
            "section_sched_duration_min: Nominal allotted timetable minutes.",
            "scheduled_speed_kmph: Speed demand (km/h) across the track section.",
            "progress_ratio: Cumulative distance covered / Total journey length."
        ]),
        ("Temporal & Journey State", [
            "dep_hour: Hour of departure (0-23) for peak hour rush modeling.",
            "sin_dep_time & cos_dep_time: Cyclical 24-hour trigonometric encoding.",
            "is_night_run: Binary flag (10 PM - 5 AM) for nocturnal freight density.",
            "remaining_halts: Number of remaining downstream station stops."
        ]),
        ("Network Topology & Priors", [
            "is_source / target_junction: Identifies track merging & signal friction.",
            "is_interzonal: Flags trains crossing railway zone boundaries.",
            "average_delay_minutes: Historical empirical delay prior for station.",
            "train_category: Priority hierarchy (Vande Bharat/Rajdhani vs Local)."
        ])
    ]

    for i, (f_title, f_bullets) in enumerate(feat_cards):
        x = Inches(0.8 + i * 3.9)
        add_card(s6, x, Inches(1.8), Inches(3.6), Inches(4.8), f_title, f_bullets)

    # -------------------------------------------------------------
    # SLIDE 7: Feature Importance & Key Delay Drivers
    # -------------------------------------------------------------
    s7 = prs.slides.add_slide(blank_slide_layout)
    add_header(s7, "Feature Importance: What Drives Train Delays Most?", "EXPLAINABILITY")

    add_card(s7, Inches(0.8), Inches(1.8), Inches(5.6), Inches(4.8), 
             "Top 5 Drivers of Delay Expansion", [
                 "1. Historical Station Delay Prior (average_delay_minutes): Highest weight; station bottlenecks repeat systematically.",
                 "2. Junction Crossover (is_target_junction): Junctions (e.g. Mughal Sarai, Kanpur, Itarsi) have diamond crossings that cause outer signal holds.",
                 "3. Section Distance & Speed Stress (scheduled_speed_kmph): Long sections with tight run times leave zero margin for signal checks.",
                 "4. Inter-Zonal Handoff (is_interzonal): Handover protocols between zones (e.g. NCR to NR) introduce clearance queues.",
                 "5. Night Freight Conflicts (is_night_run): Night slots share tracks with high-density freight corridors."
             ])

    add_card(s7, Inches(6.8), Inches(1.8), Inches(5.6), Inches(4.8), 
             "Key Drivers of Delay Recovery", [
                 "1. Train Category Priority: Premium Superfast (Rajdhani, Vande Bharat) gets precedence on loop lines; passenger trains are held.",
                 "2. Approaching Final Terminal (remaining_dist_km < 150 km): Schedules have built-in buffer time where trains regularly recover 15-30 mins.",
                 "3. Section Slack Availability: Sections where scheduled speed is < 50 km/h allow locos to accelerate to 110-130 km/h to regain lost time."
             ])

    # -------------------------------------------------------------
    # SLIDE 8: Evaluation & Benchmark Results
    # -------------------------------------------------------------
    s8 = prs.slides.add_slide(blank_slide_layout)
    add_header(s8, "Performance Benchmarks vs Industry Baselines", "MODEL EVALUATION")

    add_card(s8, Inches(0.8), Inches(1.8), Inches(11.6), Inches(2.2), 
             "Benchmark Comparison Table (Test Set: 35,016 Hops Across 2,223 Trains)", [
                 "Static Timetable Baseline (NTES): MAE = 9.85 min | Accuracy (<= 7m) = 42.1% | Confidence Bounds = None",
                 "Historical Average Baseline:        MAE = 7.64 min | Accuracy (<= 7m) = 54.8% | Confidence Bounds = None",
                 "LightGBM Dynamic ML Engine (P50):  MAE = 6.18 min | Accuracy (<= 7m) = 69.4% | PICP Coverage (P10-P90) = 79.3%"
             ])

    add_card(s8, Inches(0.8), Inches(4.3), Inches(5.6), Inches(2.5), 
             "Sub-Millisecond Inference Speed", [
                 "LightGBM Section Hop Latency: < 0.8 ms per hop.",
                 "Full 42-Stop Trans-India Route: 27.9 ms end-to-end.",
                 "High Throughput: Can serve 2,500+ requests/sec per CPU core."
             ])

    add_card(s8, Inches(6.8), Inches(4.3), Inches(5.6), Inches(2.5), 
             "Quantile Coverage Reliability", [
                 "P10 to P90 Prediction Interval Coverage: 79.3%.",
                 "Matches theoretical 80.0% nominal confidence window.",
                 "Ensures passengers get realistic best-case & worst-case arrival bounds."
             ])

    # -------------------------------------------------------------
    # SLIDE 9: What-If Disruption Simulator
    # -------------------------------------------------------------
    s9 = prs.slides.add_slide(blank_slide_layout)
    add_header(s9, "Operational What-If Disruption Simulator", "DECISION SUPPORT")

    add_card(s9, Inches(0.8), Inches(1.8), Inches(5.6), Inches(4.8), 
             "Simulating Real-World Disruptions", [
                 "Incident Types Supported: Signal Failure, Dense Winter Fog, Mega Track Maintenance Blocks, Loop Line Precedence Holds, Loco Pressure Defects.",
                 "Configurable Delay Injection: 5 mins to 180 mins at any of the 8,990 stations.",
                 "Instant Recalibration: Recalculates downstream arrival timestamps across all downstream stops in real time."
             ])

    add_card(s9, Inches(6.8), Inches(1.8), Inches(5.6), Inches(4.8), 
             "Operational Benefits for Railway Controllers", [
                 "Disaster & Fog Management: Predicts when cascading delays will snowball into terminal platform gridlock.",
                 "Dynamic Overtake Planning: Evaluates whether holding a Mail/Express on a loop line will cause a cascade or allow clean recovery.",
                 "Passenger Transparency: Communicates realistic dynamic arrival times instead of static broken schedules."
             ])

    # -------------------------------------------------------------
    # SLIDE 10: Summary & Why RailETA Wins
    # -------------------------------------------------------------
    s10 = prs.slides.add_slide(blank_slide_layout)
    add_header(s10, "Summary: Why RailETA is Ready for Deployment", "CONCLUSION")

    add_card(s10, Inches(0.8), Inches(1.8), Inches(3.6), Inches(4.8), 
             "1. Complete Data Scale", [
                 "186,124 Timetable Stops.",
                 "11,113 Unique Trains.",
                 "8,990 Stations with GPS.",
                 "175,080 Section Feature vectors.",
                 "High-speed indexed SQLite backend."
             ])

    add_card(s10, Inches(4.7), Inches(1.8), Inches(3.6), Inches(4.8), 
             "2. Robust ML Architecture", [
                 "Multi-Quantile LightGBM Regressors (P10, P50, P90).",
                 "Active Slack Absorption.",
                 "Kinematic Dead-Reckoning fallback.",
                 "Sub-30ms response latency."
             ])

    add_card(s10, Inches(8.6), Inches(1.8), Inches(3.6), Inches(4.8), 
             "3. Production Ready", [
                 "FastAPI REST & WebSocket Backend.",
                 "Minimalist White Consumer Web UI with Leaflet GIS Map.",
                 "Dual Live NTES API + Offline Motion Simulator.",
                 "What-If Disruption Sandbox."
             ])

    # Save presentation
    output_path = "RailETA_Comprehensive_Architecture_and_ML_System.pptx"
    prs.save(output_path)
    print(f"PowerPoint Presentation successfully created: {output_path}")

if __name__ == '__main__':
    create_presentation()
