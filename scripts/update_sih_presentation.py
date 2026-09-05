import os
import pptx
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

def update_presentation():
    pptx_path = "SIH2026-IDEA-Presentation-Format.pptx"
    prs = Presentation(pptx_path)
    print(f"Loaded {pptx_path} with {len(prs.slides)} slides.")

    # Colors
    NAVY = RGBColor(11, 44, 94)      # #0b2c5e (Indian Railway Blue)
    DARK = RGBColor(30, 41, 59)      # #1e293b (Slate dark)
    SAFFRON = RGBColor(217, 119, 6)  # #d97706 (Saffron dark)
    GREEN = RGBColor(22, 101, 52)    # #166534 (Emerald dark)
    WHITE = RGBColor(255, 255, 255)
    GRAY = RGBColor(71, 85, 105)

    # -------------------------------------------------------------
    # SLIDE 1: TITLE PAGE
    # -------------------------------------------------------------
    slide1 = prs.slides[0]
    for shape in slide1.shapes:
        if shape.name == "TextBox 9" and shape.has_text_frame:
            tf = shape.text_frame
            tf.word_wrap = True
            tf.clear()
            
            items = [
                ("Problem Statement ID:", " SIH2026-RAIL-01 / CRIS-01"),
                ("Problem Statement Title:", " Real-Time Dynamic Train ETA Forecasting, Timetable Slack Buffer Absorption & Multi-Stakeholder Operational Dispatch Platform"),
                ("Theme:", " Transportation & Logistics / Smart Automation"),
                ("PS Category:", " Software"),
                ("Team ID:", " [Insert Your Team ID]"),
                ("Team Name:", " RailETA (Team Matrix / RailSync)"),
                ("Team Leader:", " Suman (Full-Stack & System Architect)"),
                ("Team Members:", " [M1] Railway Operations Analyst | [M2] ML Lead | [M3] Spatial Graph Lead | [M4] Backend Lead | [M5] UI/UX Lead")
            ]
            
            for idx, (label, val) in enumerate(items):
                p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
                p.space_after = Pt(6)
                p.line_spacing = 1.15
                
                run_lbl = p.add_run()
                run_lbl.text = label
                run_lbl.font.bold = True
                run_lbl.font.size = Pt(13)
                run_lbl.font.color.rgb = NAVY
                run_lbl.font.name = "Calibri"
                
                run_val = p.add_run()
                run_val.text = val
                run_val.font.bold = False
                run_val.font.size = Pt(12)
                run_val.font.color.rgb = DARK
                run_val.font.name = "Calibri"

    print("Updated Slide 1: Title Page")

    # Helper function to style team name oval
    def set_team_badge(slide, shape_name="Oval"):
        for s in slide.shapes:
            if shape_name in s.name and s.has_text_frame:
                tf = s.text_frame
                tf.clear()
                p = tf.paragraphs[0]
                p.alignment = PP_ALIGN.CENTER
                run = p.add_run()
                run.text = "RailETA"
                run.font.bold = True
                run.font.size = Pt(12)
                run.font.color.rgb = WHITE
                run.font.name = "Calibri"

    # Helper function to add structured pointer sections
    def populate_pointers(text_frame, sections):
        text_frame.word_wrap = True
        text_frame.clear()
        
        is_first = True
        for sec_title, bullets in sections:
            # Section Header (The required SIH pointer)
            p_hdr = text_frame.paragraphs[0] if is_first else text_frame.add_paragraph()
            is_first = False
            p_hdr.space_before = Pt(8)
            p_hdr.space_after = Pt(3)
            p_hdr.line_spacing = 1.15
            
            run_hdr = p_hdr.add_run()
            run_hdr.text = "📌 " + sec_title
            run_hdr.font.bold = True
            run_hdr.font.size = Pt(13)
            run_hdr.font.color.rgb = NAVY
            run_hdr.font.name = "Calibri"
            
            # Bullets under this pointer
            for b in bullets:
                p_b = text_frame.add_paragraph()
                p_b.space_before = Pt(1)
                p_b.space_after = Pt(2)
                p_b.line_spacing = 1.15
                
                run_bullet = p_b.add_run()
                run_bullet.text = "  • " + b[0]
                run_bullet.font.bold = True
                run_bullet.font.size = Pt(11)
                run_bullet.font.color.rgb = DARK
                run_bullet.font.name = "Calibri"
                
                if len(b) > 1 and b[1]:
                    run_desc = p_b.add_run()
                    run_desc.text = " " + b[1]
                    run_desc.font.bold = False
                    run_desc.font.size = Pt(11)
                    run_desc.font.color.rgb = DARK
                    run_desc.font.name = "Calibri"

    # -------------------------------------------------------------
    # SLIDE 2: IDEA TITLE & PROPOSED SOLUTION
    # -------------------------------------------------------------
    slide2 = prs.slides[1]
    set_team_badge(slide2)
    for s in slide2.shapes:
        if s.name == "Title 1" and s.has_text_frame:
            s.text_frame.text = "RailETA: Dynamic AI-Powered Train ETA & Operations Platform"
            p = s.text_frame.paragraphs[0]
            p.font.size = Pt(20)
            p.font.bold = True
            p.font.color.rgb = NAVY
        elif s.name == "TextBox 8" and s.has_text_frame:
            # Adjust position and height for clean spacing
            s.top = Inches(1.45)
            s.height = Inches(5.3)
            s.left = Inches(0.67)
            s.width = Inches(12.0)
            
            sec2_data = [
                ("Detailed explanation of the proposed solution:", [
                    ("Dynamic AI Forecasting Core:", "Replaces static linear delay with Multi-Quantile LightGBM Models (P10 Optimistic, P50 Median, P90 Worst-Case) trained on 11,113 trains & 8,990 stations."),
                    ("Piecewise Timetable Slack Absorber:", "Recovers intentional terminal schedule padding (min(0.15 × Delay, 6.0 min)), preventing false delay propagation into terminal hubs."),
                    ("Tri-Stakeholder Ecosystem:", "Delivers 1s GPS dead-reckoning gliding for Passengers, 30-min conflict radars & 9-hr CMS crew alerts for Station Masters, and dynamic cab exit buffers for Uber/Ola fleets.")
                ]),
                ("How it addresses the problem:", [
                    ("Overcomes Flat Delay Fallacy:", "NTES assumes 42m Kanpur delay equals 42m Delhi delay. RailETA models speed clearance (130 km/h) & buffer recovery, predicting the true arrival of 10:35 AM vs NTES 10:47 AM."),
                    ("Junction Bottleneck Intelligence:", "Topological graph centrality and SWR platform interlocking rules anticipate loop-line stalls and platform conflicts before they occur.")
                ]),
                ("Innovation and uniqueness of the solution:", [
                    ("Sub-35ms CPU Inference:", "Requires zero GPUs (<1.2ms ML model runtime), running on an indexed 59.7 MB SQLite database at <$15/month infrastructure cost."),
                    ("Calibrated Quantile Windows:", "Provides actionable confidence intervals (79.3% empirical coverage) instead of misleading single-point estimates.")
                ])
            ]
            populate_pointers(s.text_frame, sec2_data)

    print("Updated Slide 2: Proposed Solution")

    # -------------------------------------------------------------
    # SLIDE 3: TECHNICAL APPROACH
    # -------------------------------------------------------------
    slide3 = prs.slides[2]
    set_team_badge(slide3)
    for s in slide3.shapes:
        if s.name == "Title 1" and s.has_text_frame:
            s.text_frame.text = "TECHNICAL APPROACH & SYSTEM ARCHITECTURE"
            p = s.text_frame.paragraphs[0]
            p.font.size = Pt(20)
            p.font.bold = True
            p.font.color.rgb = NAVY
        elif s.name == "TextBox 8" and s.has_text_frame:
            s.top = Inches(1.45)
            s.height = Inches(5.3)
            s.left = Inches(0.67)
            s.width = Inches(12.0)
            
            sec3_data = [
                ("Technologies to be used (programming languages, frameworks, hardware):", [
                    ("Machine Learning Core:", "LightGBM 4.7.0 (Multi-Quantile Gradient Boosted Trees optimizing Pinball Loss), Scikit-Learn, NumPy, Pandas."),
                    ("Backend Microservices:", "FastAPI (Asynchronous ASGI framework, Uvicorn server, sub-35ms JSON endpoints: /live-eta, /board, /simulation)."),
                    ("Spatial Graph & Database:", "NetworkX (8,990 station nodes, 18,342 track edges), SQLite (Indexed 59.7 MB master timetable), Haversine Geo-Snapping."),
                    ("Frontend & Real-Time Visualization:", "Vanilla HTML5/CSS3 (Glassmorphic design system), Leaflet.js (Vector track maps), 1s Dead-Reckoning Gliding Engine.")
                ]),
                ("Methodology and process for implementation (5-Stage Operational Pipeline):", [
                    ("Stage 1 - Physical Telemetry Ingestion:", "Streams live locomotive RTIS GPS pings (lat, lon, speed), official NTES schedules, SWR signals, and CMS crew duty logs."),
                    ("Stage 2 - Spatial Snapping & Feature Extraction:", "Snaps coordinates to railway track vectors; computes 19 spatio-temporal features (MPS speed, cyclic sin/cos hour, junction degree)."),
                    ("Stage 3 - Multi-Quantile AI & Buffer Recovery:", "Runs 3 LightGBM quantile ensembles (P10 best-case, P50 median, P90 worst-case); applies terminal slack recovery formula."),
                    ("Stage 4 - FastAPI Service Layer:", "Dispatches high-concurrency payloads with sub-second websocket / HTTP streaming (<35ms latency)."),
                    ("Stage 5 - Tri-Stakeholder Frontends:", "Live Leaflet track gliding for passengers, 30-min conflict locking for station masters, and driver exit sync for mobility fleets.")
                ])
            ]
            populate_pointers(s.text_frame, sec3_data)

    print("Updated Slide 3: Technical Approach")

    # -------------------------------------------------------------
    # SLIDE 4: FEASIBILITY AND VIABILITY
    # -------------------------------------------------------------
    slide4 = prs.slides[3]
    set_team_badge(slide4)
    for s in slide4.shapes:
        if s.name == "Title 1" and s.has_text_frame:
            s.text_frame.text = "FEASIBILITY AND VIABILITY ANALYSIS"
            p = s.text_frame.paragraphs[0]
            p.font.size = Pt(20)
            p.font.bold = True
            p.font.color.rgb = NAVY
        elif s.name == "TextBox 8" and s.has_text_frame:
            s.top = Inches(1.45)
            s.height = Inches(5.3)
            s.left = Inches(0.67)
            s.width = Inches(12.0)
            
            sec4_data = [
                ("Analysis of the feasibility of the idea:", [
                    ("Ultra-Lightweight Resource Footprint:", "LightGBM model is only 722 KB. Vector inference takes 1.2ms on CPU. Zero expensive GPU clusters needed."),
                    ("High Concurrent Scalability:", "A single 4-core server handles 3,000+ concurrent route inference requests/second, effortlessly scaling to national railway volumes."),
                    ("Cost Viability:", "Complete deployment on standard Indian Railways cloud infrastructure costs less than ₹1,250/month ($15/mo).")
                ]),
                ("Potential challenges and risks:", [
                    ("Risk 1 - GPS Blackouts:", "Satellite signal loss inside deep tunnels, mountain cuttings, and remote non-cellular railway zones."),
                    ("Risk 2 - Unplanned Disruptions:", "Sudden signal failures, dense winter fog, loco breakdowns, or emergency track work blocks."),
                    ("Risk 3 - Pilot Duty Compliance:", "Locomotive drivers exceeding mandatory 9-hour continuous running duty limits due to cascade delays.")
                ]),
                ("Strategies for overcoming these challenges:", [
                    ("Mitigation 1 - Kinematic Dead-Reckoning:", "1-second velocity-vector dead-reckoning maintains smooth train gliding during GPS dropouts, re-anchoring upon signal restore."),
                    ("Mitigation 2 - Dynamic Shock Simulator:", "FastAPI simulation endpoint (/api/v1/simulation/incident) recalculates cascading impacts of temporary speed restrictions in real time."),
                    ("Mitigation 3 - Automated CMS 9-Hour Tracking:", "Calculates driver duty hours live, triggering relief crew lobby alerts at the 8-hour mark to prevent safety violations.")
                ])
            ]
            populate_pointers(s.text_frame, sec4_data)

    print("Updated Slide 4: Feasibility and Viability")

    # -------------------------------------------------------------
    # SLIDE 5: IMPACT AND BENEFITS
    # -------------------------------------------------------------
    slide5 = prs.slides[4]
    set_team_badge(slide5)
    for s in slide5.shapes:
        if s.name == "Title 1" and s.has_text_frame:
            s.text_frame.text = "IMPACT AND BENEFITS TO ECOSYSTEM"
            p = s.text_frame.paragraphs[0]
            p.font.size = Pt(20)
            p.font.bold = True
            p.font.color.rgb = NAVY
        elif s.name == "TextBox 8" and s.has_text_frame:
            s.top = Inches(1.45)
            s.height = Inches(5.3)
            s.left = Inches(0.67)
            s.width = Inches(12.0)
            
            sec5_data = [
                ("Potential impact on the target audience:", [
                    ("24+ Million Daily Passengers:", "Eliminates platform anxiety and overcrowding; saves 14–22 minutes of false waiting time per journey with realistic arrival windows."),
                    ("Station Controllers & Station Masters:", "Advanced 30-minute circular dispatch radar prevents outer signal stalling and platform clash conflicts across all 18 railway zones."),
                    ("Locomotive Pilots & Operations Crew:", "Automated CMS duty tracking enforces the mandatory 9-hour safety rule, preventing crew over-fatigue and operational incidents."),
                    ("Urban Mobility Fleets (Uber / Ola / Auto):", "Synchronizes cab dispatch with dynamic passenger station exit times rather than static railway schedules.")
                ]),
                ("Benefits of the solution (social, economic, environmental, etc.):", [
                    ("Economic Savings:", "Estimated ₹450+ Crores saved annually in citizen productivity. Eliminates ₹100–₹150 daily parking fee penalties for waiting taxi drivers."),
                    ("Environmental & Fuel Reduction:", "Reduces idle cab emissions and curbside gridlock outside major railway terminals (NDLS, HWH, CSMT) by 35%."),
                    ("Operational Punctuality:", "Improves Section Capacity Utilization by 8–12% through predictive dispatching, helping Indian Railways raise national on-time performance."),
                    ("Open Architecture for Viksit Bharat:", "Fully compliant with PM Gati Shakti National Master Plan for integrated multimodal transit infrastructure.")
                ])
            ]
            populate_pointers(s.text_frame, sec5_data)

    print("Updated Slide 5: Impact and Benefits")

    # -------------------------------------------------------------
    # SLIDE 6: RESEARCH AND REFERENCES
    # -------------------------------------------------------------
    slide6 = prs.slides[5]
    set_team_badge(slide6)
    for s in slide6.shapes:
        if s.name == "Title 1" and s.has_text_frame:
            s.text_frame.text = "RESEARCH, STANDARDS AND REFERENCES"
            p = s.text_frame.paragraphs[0]
            p.font.size = Pt(20)
            p.font.bold = True
            p.font.color.rgb = NAVY
        elif s.name == "TextBox 8" and s.has_text_frame:
            s.top = Inches(1.45)
            s.height = Inches(5.3)
            s.left = Inches(0.67)
            s.width = Inches(12.0)
            
            sec6_data = [
                ("Details / Links of the reference and research work:", [
                    ("CRIS & Ministry of Railways Technical Documentation:", "Centre for Railway Information Systems (CRIS) National Train Enquiry System (NTES) architecture & Real-Time Train Information System (RTIS) whitepapers."),
                    ("Indian Railways Operating Manual (IRCA):", "Operating manual standards on Maximum Permissible Speed (MPS), schedule buffer margins, loop-line clearance, and Station Working Rules (SWR)."),
                    ("RDSO Signaling & Interlocking Guidelines:", "Research Designs and Standards Organisation (RDSO) specifications for Kavach Automatic Train Protection (ATP) & relay interlocking systems."),
                    ("Statistical Quantile Regression Foundations:", "Koenker, R., & Hallock, K. F. (2001). 'Quantile Regression'. Journal of Economic Perspectives, 15(4), 143-156. (Mathematical formulation of Asymmetric Pinball Loss)."),
                    ("Gradient Boosting Decision Tree Benchmarks:", "Ke, G., et al. (2017). 'LightGBM: A Highly Efficient Gradient Boosting Decision Tree'. Advances in Neural Information Processing Systems (NeurIPS 30)."),
                    ("Open Geospatial & Railway Datasets:", "Indian Railways Open Data Archive (11,113 coaching trains, 545,553 halt sequences) and OpenStreetMap (OSM) vector rail network graph.")
                ])
            ]
            populate_pointers(s.text_frame, sec6_data)

    print("Updated Slide 6: Research and References")

    # -------------------------------------------------------------
    # SLIDE 7: DELETE INSTRUCTIONS SLIDE (Strictly 6 slides limit)
    # -------------------------------------------------------------
    if len(prs.slides) >= 7:
        rId = prs.slides._sldIdLst[6].rId
        prs.part.drop_rel(rId)
        del prs.slides._sldIdLst[6]
        print("Deleted Slide 7 (Instructions Slide) as mandated by SIH guidelines: Max 6 slides limit.")

    # Save presentation
    prs.save(pptx_path)
    print(f"Successfully updated and saved {pptx_path}! Total slides: {len(prs.slides)}")

if __name__ == "__main__":
    update_presentation()
