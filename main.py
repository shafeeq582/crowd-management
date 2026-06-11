import cv2
import sys
from tkinter import filedialog
import tkinter as tk

from environment import SetupWizard, EnvironmentType
from core import VideoLoader, ROIDrawer  
from detection import PersonDetector, FireSmokeDetector, PoseDetector
from analytics import ZoneMapper, calculate_density_status, HazardAnalyzer
from analytics.alert_notifier import AlertNotificationSystem
from analytics.priority_logger import PriorityLogger
from visualization import render_heatmap
from utils.telegram_alert import TelegramAlerter


def select_video_file():
    """Let user select video file.""" 
    root = tk.Tk()
    root.withdraw()
    
    filepath = filedialog.askopenfilename(
        title="Select Video File",
        filetypes=[
            ("Video files", "*.mp4 *.avi *.mov *.mkv"),
            ("All files", "*.*")
        ]
    )
    
    root.destroy()
    return filepath if filepath else None


def calculate_adjustment_factor(env_data):
    """Calculate threshold adjustment factor from environment data."""
    factor = 1.0
    
    if 'weather_data' in env_data:
        w = env_data['weather_data']
        
        # High temperature
        if w['temperature_c'] > 32:
            factor *= 0.85
            print(f"   High temperature ({w['temperature_c']:.1f}°C) → tighten 15%")
        
        # High humidity  
        if w['humidity_pct'] > 80:
            factor *= 0.85
            print(f"  High humidity ({w['humidity_pct']:.0f}%) → tighten 15%")
        
        # Rain
        if w['rain_probability_pct'] > 60:
            factor *= 0.90
            print(f"  Rain likely ({w['rain_probability_pct']:.0f}%) → tighten 10%")
    
    elif 'ventilation_data' in env_data:
        v = env_data['ventilation_data']
        ach = v['ach']
        
        # Poor ventilation
        if ach < 3:
            factor *= 0.80
            print(f"   Poor ventilation ({ach:.1f} ACH) → tighten 20%")
        # Good ventilation
        elif ach > 8:
            factor *= 1.05
            print(f"  Good ventilation ({ach:.1f} ACH) → relax 5%")
    
    if factor != 1.0:
        print(f"\nFinal adjustment factor: {factor:.2f}x")
    else:
        print(f"\nNo adjustments needed - standard thresholds")
    
    return factor


# ---------------------------------------------------------------------------
# Pause overlay — professional 5-point UI design
# ---------------------------------------------------------------------------

_last_pause_ts = None   # module-level — tracks last time we paused

_PRIORITY_RANK = {'SAFE': 0, 'LOW': 1, 'WARNING': 2, 'MEDIUM': 3,
                  'HIGH': 4, 'CRITICAL': 5, 'DANGER': 6, 'HAZARD': 3}

# BGR colour palettes per severity
_P = {
    'WARNING':  {'hdr': (0, 100, 200), 'pill': (0, 130, 230), 'row': (0, 50, 110), 'txt': (0, 230, 255)},
    'CRITICAL': {'hdr': (0,  40, 210), 'pill': (0,  70, 230), 'row': (0, 20, 130), 'txt': (100, 140, 255)},
    'DANGER':   {'hdr': (0,   0, 160), 'pill': (0,  30, 180), 'row': (0,  0, 100), 'txt': (120, 100, 255)},
    'HAZARD':   {'hdr': (0,  30, 180), 'pill': (0,  60, 200), 'row': (0, 20, 110), 'txt': (100, 160, 255)},
}

_ACTIONS = {
    'WARNING':               'Alert on-site security & monitor zone closely',
    'CRITICAL':              'Redirect crowd immediately — activate crowd control',
    'DANGER':                'EVACUATE ZONE — call emergency services (999/112)',
    'FIRE DETECTED':         'Call fire services — initiate full evacuation NOW',
    'SMOKE DETECTED':        'Check for fire source — prepare emergency evacuation',
    'FIGHT / PANIC':      'Deploy security — clear surrounding crowd',
    'TRAMPLING RISK':        'Open all exits — halt entry — reduce density NOW',
    'CROWD SURGE':           'Halt incoming crowd — activate access control',
    'UNSUPERVISED CHILDREN': 'PA announcement — locate guardian — escort to safety',
    'EXIT BLOCKAGE':         'Inspect & clear exit — redirect to alternate routes',
    'MASS EVACUATION':       'Activate emergency plan — alert ALL services',
}

_STATUS_SEVERITY = {'SAFE': 0, 'WARNING': 1, 'CRITICAL': 2, 'DANGER': 3}


def _pill(img, text: str, x: int, y: int, bg: tuple, fg=(255,255,255),
          font=cv2.FONT_HERSHEY_SIMPLEX, scale=0.46, thickness=1):
    """Draw a filled rounded-rectangle pill label."""
    (tw, th), _ = cv2.getTextSize(text, font, scale, thickness)
    px, py = 8, 5
    cv2.rectangle(img, (x, y - th - py), (x + tw + 2*px, y + py), bg, -1)
    cv2.putText(img, text, (x + px, y), font, scale, fg, thickness)
    return x + tw + 2*px   # right edge


def _draw_pause_overlay(frame, zone_stats, alert_hazards):
    from datetime import datetime
    h, w = frame.shape[:2]

    # Dark veil
    veil = frame.copy()
    cv2.rectangle(veil, (0, 0), (w, h), (0, 0, 0), -1)
    cv2.addWeighted(veil, 0.72, frame, 0.28, 0, frame)

    # -- Build items
    items = []
    for zone_id, stats in zone_stats.items():
        s = stats['status']
        if s == 'SAFE':
            continue
        cap  = stats.get('safe_count', 0)
        cnt  = stats['count']
        dens = stats['density']
        over = max(0, cnt - cap)
        loc  = stats.get('zone_name', f'ZONE-{zone_id:02d}').upper().replace(' ', '-')
        items.append({
            'sev':      s,
            'priority': s,
            'event':    'CROWD DENSITY',
            'location': loc,
            'badge_top': loc,
            'badge_bot': f'ZONE-{zone_id:02d}',
            'data_row1': f'{cnt} PEOPLE',
            'data_row2': f'{dens:.2f} p/m2',
            'data_row3': f'+{over} OVER CAPACITY' if over else 'AT CAPACITY LIMIT',
            'log':       f'{cnt} detected  |  cap {cap}  |  {dens:.2f} p/m2',
            'action':    _ACTIONS.get(s, 'Take immediate action').upper(),
        })

    for hz in alert_hazards:
        loc = (hz.zone_name or 'AREA-01').upper().replace(' ', '-')
        items.append({
            'sev':      'HIGH' if hz.severity in ('HIGH', 'CRITICAL') else hz.severity,
            'priority': hz.severity,
            'event':    hz.hazard_type.upper(),
            'location': loc,
            'badge_top': hz.hazard_type.split('/')[0].strip().upper()[:14],
            'badge_bot': loc[:14],
            'data_row1': hz.severity,
            'data_row2': ('THERMAL_SENSING'
                          if 'FIRE' in hz.hazard_type or 'SMOKE' in hz.hazard_type
                          else 'BEHAVIORAL_ANALYSIS'),
            'data_row3': hz.description,
            'log':       hz.description,
            'action':    _ACTIONS.get(hz.hazard_type, 'Take immediate action').upper(),
        })

    if not items:
        return frame

    # -- Resolution-independent scale factor ---------------------------------
    scale = min(w / 1280.0, h / 720.0)
    scale = max(scale, 0.6)          # never shrink below 60%

    # -- Scaled font sizes ---------------------------------------------------
    font_scale_title = 0.78 * scale
    font_scale_body  = 0.52 * scale
    font_scale_small = 0.44 * scale

    # -- Common drawing params -----------------------------------------------
    thickness = max(1, int(2 * scale))
    lineType  = cv2.LINE_AA

    # -- Layout constants (all scaled) ---------------------------------------
    ts      = datetime.now().strftime('%H:%M:%S')
    pad     = int(18 * scale)
    bw      = min(w - int(48 * scale), int(1020 * scale))
    bx      = (w - bw) // 2
    BADGE_W = int(140 * scale)

    HDR_H    = int(46 * scale)
    TITLE_H  = int(68 * scale)
    GRID_H   = int(80 * scale)
    ACTION_H = int(40 * scale)
    ITEM_SEP = max(1, int(6 * scale))
    FOOTER_H = int(38 * scale)

    per_item = TITLE_H + GRID_H + ACTION_H + ITEM_SEP
    bh       = HDR_H + len(items) * per_item + FOOTER_H
    bh       = min(bh, h - int(36 * scale))
    by       = (h - bh) // 2

    # Red glow border
    for t, a in ((12, 0.15), (6, 0.30), (2, 0.70)):
        gl = frame.copy()
        cv2.rectangle(gl, (bx-t, by-t), (bx+bw+t, by+bh+t), (0, 0, 230), t)
        cv2.addWeighted(gl, a, frame, 1-a, 0, frame)

    # Box body
    cv2.rectangle(frame, (bx, by), (bx+bw, by+bh), (8, 8, 12), -1)

    # -- 1. HEADER BAR -------------------------------------------------------
    cv2.rectangle(frame, (bx, by), (bx+bw, by+HDR_H), (14, 14, 20), -1)
    cv2.line(frame, (bx, by+HDR_H), (bx+bw, by+HDR_H), (45, 45, 65), 1)
    hy = by + HDR_H//2 + max(1, int(7 * scale))   # vertical centre

    # Left: STATUS solid box
    box_right = bx + pad + int(76 * scale)
    cv2.rectangle(frame, (bx+pad-int(4*scale), by+int(8*scale)),
                  (box_right, by+HDR_H-int(8*scale)), (0, 0, 130), -1)
    cv2.putText(frame, 'PAUSED', (bx+pad, hy),
                cv2.FONT_HERSHEY_SIMPLEX, 0.50 * scale, (255, 255, 255),
                thickness, lineType)

    # Centre: X ACTIVE ALERTS -- bold
    ac = f'{len(items)} ACTIVE ALERT{"S" if len(items) != 1 else ""}' 
    (aw, _), _ = cv2.getTextSize(ac, cv2.FONT_HERSHEY_DUPLEX, 0.58 * scale, thickness)
    cv2.putText(frame, ac, (bx + (bw - aw)//2, hy),
                cv2.FONT_HERSHEY_DUPLEX, 0.58 * scale, (230, 230, 230),
                thickness, lineType)

    # Right: TIMESTAMP
    (tsw, _), _ = cv2.getTextSize(ts, cv2.FONT_HERSHEY_SIMPLEX, 0.50 * scale, 1)
    cv2.putText(frame, ts, (bx + bw - tsw - pad, hy),
                cv2.FONT_HERSHEY_SIMPLEX, 0.50 * scale, (130, 130, 150),
                1, lineType)

    cur_y = by + HDR_H

    for item in items:
        if cur_y + per_item + FOOTER_H > by + bh:
            break

        p = _P.get(item['sev'], _P['HAZARD'])

        # -- 2. ALERT TITLE --------------------------------------------------
        cv2.rectangle(frame, (bx, cur_y), (bx+bw, cur_y+TITLE_H), p['hdr'], -1)
        # Left accent strip
        cv2.rectangle(frame, (bx, cur_y), (bx+int(5*scale), cur_y+TITLE_H), (0, 0, 255), -1)
        # [!] icon
        cv2.putText(frame, '[!]', (bx+pad, cur_y+TITLE_H-int(14*scale)),
                    cv2.FONT_HERSHEY_DUPLEX, 1.05 * scale, (255, 255, 255),
                    thickness, lineType)
        # [PRIORITY]  [EVENT]  |  [LOCATION]
        title_str = f'{item["priority"]}  {item["event"]}  |  {item["location"]}'
        cv2.putText(frame, title_str,
                    (bx + pad + int(62 * scale), cur_y + TITLE_H - int(12 * scale)),
                    cv2.FONT_HERSHEY_DUPLEX, font_scale_title, (255, 255, 255),
                    thickness, lineType)

        # -- 5. BADGES -- right-aligned, identical width ---------------------
        badge_x   = bx + bw - BADGE_W
        badge_r   = bx + bw - int(4 * scale)
        badge_mid = cur_y + TITLE_H // 2

        # Top box: EVENT_TYPE
        cv2.rectangle(frame, (badge_x, cur_y+int(4*scale)),
                      (badge_r, badge_mid-int(2*scale)), p['pill'], -1)
        bt = item['badge_top']
        (btw, _), _ = cv2.getTextSize(bt, cv2.FONT_HERSHEY_SIMPLEX, 0.38 * scale, 1)
        cv2.putText(frame, bt,
                    (badge_x + (BADGE_W - btw)//2, badge_mid - int(8 * scale)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.38 * scale, (255, 255, 255),
                    1, lineType)

        # Bottom box: LOCATION_ID
        cv2.rectangle(frame, (badge_x, badge_mid),
                      (badge_r, cur_y+TITLE_H-int(4*scale)), (25, 25, 40), -1)
        bb = item['badge_bot']
        (bbw, _), _ = cv2.getTextSize(bb, cv2.FONT_HERSHEY_SIMPLEX, 0.38 * scale, 1)
        cv2.putText(frame, bb,
                    (badge_x + (BADGE_W - bbw)//2, cur_y + TITLE_H - int(10 * scale)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.38 * scale, (180, 180, 200),
                    1, lineType)

        cur_y += TITLE_H

        # -- 3. DATA GRID -- raw values, no sub-headings ---------------------
        cv2.rectangle(frame, (bx, cur_y), (bx+bw, cur_y+GRID_H), p['row'], -1)
        row_h   = GRID_H // 3
        max_ch  = (bw - 2*pad) // max(1, int(8 * scale))
        col2    = bx + bw // 3

        # Row 1: PRIORITY_LEVEL   EVENT_CATEGORY
        r1y = cur_y + row_h - int(8 * scale)
        cv2.putText(frame, item['data_row1'], (bx+pad, r1y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.54 * scale, (255, 255, 255),
                    thickness, lineType)
        cv2.putText(frame, item['data_row2'], (col2, r1y),
                    cv2.FONT_HERSHEY_SIMPLEX, font_scale_small, p['txt'],
                    1, lineType)
        cv2.line(frame, (bx+pad, cur_y+row_h), (bx+bw-pad, cur_y+row_h), (40, 40, 55), 1)

        # Row 2: over-capacity / description
        r2y = cur_y + 2*row_h - int(8 * scale)
        d2  = item['data_row3'][:max_ch]
        cv2.putText(frame, d2, (bx+pad, r2y),
                    cv2.FONT_HERSHEY_SIMPLEX, font_scale_small, (200, 200, 210),
                    1, lineType)
        cv2.line(frame, (bx+pad, cur_y+2*row_h), (bx+bw-pad, cur_y+2*row_h), (40, 40, 55), 1)

        # Row 3: detailed log string
        r3y = cur_y + 3*row_h - int(8 * scale)
        cv2.putText(frame, item['log'][:max_ch], (bx+pad, r3y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.40 * scale, (120, 120, 140),
                    1, lineType)

        cur_y += GRID_H

        # -- 4. ACTION STRIP -- solid black, bold green text -----------------
        cv2.rectangle(frame, (bx, cur_y), (bx+bw, cur_y+ACTION_H), (0, 0, 0), -1)
        cv2.rectangle(frame, (bx, cur_y), (bx+int(7*scale), cur_y+ACTION_H), (0, 0, 200), -1)
        cv2.putText(frame, f'>> {item["action"]}',
                    (bx + int(14 * scale), cur_y + int(27 * scale)),
                    cv2.FONT_HERSHEY_SIMPLEX, font_scale_body, (0, 220, 60),
                    thickness, lineType)

        cur_y += ACTION_H
        cv2.line(frame, (bx, cur_y), (bx+bw, cur_y), (50, 50, 68), 1)
        cur_y += ITEM_SEP

    # -- FOOTER --------------------------------------------------------------
    fy = by + bh - FOOTER_H
    cv2.rectangle(frame, (bx, fy), (bx+bw, by+bh), (10, 10, 16), -1)
    cv2.line(frame, (bx, fy), (bx+bw, fy), (45, 45, 65), 1)
    foot = 'SPACE / ANY KEY  resume    |    Q  quit'
    (fw, _), _ = cv2.getTextSize(foot, cv2.FONT_HERSHEY_SIMPLEX, 0.46 * scale, 1)
    cv2.putText(frame, foot, (bx + (bw-fw)//2, fy + int(26 * scale)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.46 * scale, (100, 100, 130),
                1, lineType)

    return frame


def main():
# Step 1: Environment Setup 
    print("\n[STEP 1/4] Environment Setup")
    print("─" * 70)
    
    wizard = SetupWizard()
    env_setup = wizard.show()
    
    if not env_setup:
        print("Setup cancelled")
        return
    
    print(f"\nEnvironment configured: {env_setup.env_type.value.upper()}")
    
    # Prepare environment data
    environment_data = {'type': env_setup.env_type.value}
    
    if env_setup.weather_data:
        environment_data['weather_data'] = env_setup.weather_data
        print(f"   Location: {env_setup.weather_data['location_name']}")
        print(f"   Temperature: {env_setup.weather_data['temperature_c']:.1f}°C")
        print(f"   Humidity: {env_setup.weather_data['humidity_pct']:.0f}%")
    
    elif env_setup.ventilation_data:
        environment_data['ventilation_data'] = env_setup.ventilation_data
        print(f"   ACH: {env_setup.ventilation_data['ach']:.1f}")
        print(f"   Rating: {env_setup.ventilation_data['rating']}")
    
    # Calculate adjustment factor
    print("\nCalculating threshold adjustments...")
    adjustment_factor = calculate_adjustment_factor(environment_data)
    
    # Step 2: Video Selection
    print("\n[STEP 2/4] Video Selection")
    print("─" * 70)
    
    video_path = select_video_file()
    
    if not video_path:
        print("No video selected")
        return
    
    print(f"Video selected: {video_path}")
    
    # Open video
    video_loader = VideoLoader(video_path)
    if not video_loader.open():
        print("Failed to open video")
        return
    
    # Read first frame
    ret, first_frame = video_loader.read()
    if not ret:
        print("Failed to read first frame")
        video_loader.release()
        return
    
    # Step 3: Zone Drawing (with area input per zone)
    print("\n[STEP 3/4] Zone Definition & Area Configuration")
    print("─" * 70)
    print("Draw zones and enter area (m²) for each zone immediately after completing")
    
    drawer = ROIDrawer(first_frame, max_zones=10)
    zones = drawer.draw_zones()
    
    if not zones:
        print("No zones defined")
        video_loader.release()
        return
    
    # Prepare zones for processing
    zone_configs = []
    for zone in zones:
        zone_configs.append({
            'zone_id': zone.zone_id,
            'zone_name': zone.zone_name,
            'points': zone.points,
            'area_m2': zone.real_area_m2,
            'color': zone.color
        })
    
    print(f"\n{len(zone_configs)} zones configured with areas")
    
    # Step 4: Live Monitoring
    print("\n[STEP 4/4] Starting Live Monitoring")
    print("─" * 70)
    
    # Initialize detector
    person_detector = PersonDetector(model_size='n', confidence_threshold=0.5)
    
    # Initialize hazard detectors (GPU-accelerated)
    print("\nInitializing hazard detection models...")
    fire_smoke_detector = FireSmokeDetector(confidence_threshold=0.25)   # lowered for sensitivity
    pose_detector = PoseDetector(confidence_threshold=0.40)
    
    zone_mapper = ZoneMapper()
    alert_system = AlertNotificationSystem()
    hazard_analyzer = HazardAnalyzer()
    priority_logger = PriorityLogger()   # priority-sorted warning log
    telegram_alerter = TelegramAlerter()  # Telegram emergency alerts
    
    print("\nMonitoring active. Press 'q' to quit.\n")
    
    # Reset video
    video_loader.release()
    video_loader.open()
    
    # Create window that fits screen
    window_name = 'Crowd Safety Monitoring System v2.0'
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    
    # Get video dimensions
    ret, test_frame = video_loader.read()
    if ret:
        video_height, video_width = test_frame.shape[:2]
        
        # Get screen dimensions (using tkinter)
        import tkinter as tk
        root = tk.Tk()
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        root.destroy()
        
        # Calculate window size (max 80% of screen)
        max_width = int(screen_width * 0.8)
        max_height = int(screen_height * 0.8)
        
        # Scale to fit
        width_scale = max_width / video_width
        height_scale = max_height / video_height
        scale_factor = min(width_scale, height_scale, 1.0)
        
        display_width = int(video_width * scale_factor)
        display_height = int(video_height * scale_factor)
        
        cv2.resizeWindow(window_name, display_width, display_height)
        print(f"Display window: {display_width}x{display_height} (scale: {scale_factor:.2f})")
        print(f"   Original video: {video_width}x{video_height}")
    
    # Reset to beginning
    video_loader.release()
    video_loader.open()
    
    frame_count = 0
    prev_zone_statuses = {}   # zone_id → last known status (for escalation detection)
    
    try:
        while True:
            ret, frame = video_loader.read()
            
            if not ret:
                print("✓ Video finished. Exiting program.")
                break
            
            frame_count += 1
            
            # Detect people
            detections, person_centers = person_detector.detect_with_centers(frame)
            
            # --- Hazard detection (GPU models) ---
            fire_smoke_dets = fire_smoke_detector.detect(frame)
            pose_dets = pose_detector.detect(frame)
            
            # Map to zones
            zone_counts = zone_mapper.map_people_to_zones(person_centers, zone_configs)
            
            # Calculate density status for each zone
            zone_stats = {}
            for zone_id, info in zone_counts.items():
                stats = calculate_density_status(
                    info['count'],
                    info['area_m2'],
                    adjustment_factor
                )
                stats['zone_name'] = info['zone_name']
                zone_stats[zone_id] = stats
                
                # Send alerts for WARNING, CRITICAL, or DANGER
                if stats['status'] in ['WARNING', 'CRITICAL', 'DANGER']:
                    alert_sent = alert_system.send_alert(
                        zone_id=zone_id,
                        zone_name=info['zone_name'],
                        status=stats['status'],
                        count=info['count'],
                        density=stats['density'],
                        capacity=stats['safe_count']
                    )
                    
                    # Console message (alerts show in popup)
                    if alert_sent and frame_count % 90 == 0:  # Every 3 seconds
                        print(f"{stats['status']}: {info['zone_name']} - "
                              f"{info['count']} people ({stats['density']:.2f} p/m²)")
                else:
                    # Zone is safe - clear any active alerts
                    alert_system.send_alert(
                        zone_id=zone_id,
                        zone_name=info['zone_name'],
                        status='SAFE',
                        count=info['count'],
                        density=stats['density'],
                        capacity=stats['safe_count']
                    )
            
            # --- Hazard analysis ---
            active_hazards = hazard_analyzer.analyze(
                detections=detections,
                person_centers=person_centers,
                zone_stats=zone_stats,
                zone_configs=zone_configs,
                fire_smoke_detections=fire_smoke_dets,
                pose_detections=pose_dets,
            )
            
            # Log new hazards to console (no popup)
            for hazard in hazard_analyzer.new_hazards:
                print(f"\n HAZARD: {hazard.icon} [{hazard.severity}] {hazard.hazard_type}")
                print(f"   {hazard.description}")
                # ── Send Telegram alert (non-blocking, 60-s cooldown per type)
                telegram_alerter.send_telegram_alert(frame, hazard)
            
            # Priority-sorted warning log (write every 15 frames to reduce I/O)
            if frame_count % 15 == 0:
                priority_logger.log(
                    zone_stats=zone_stats,
                    active_hazards=active_hazards,
                    new_hazards=hazard_analyzer.new_hazards,
                )
            
            output = render_heatmap(
                frame, zone_configs, zone_stats, environment_data,
                active_hazards=active_hazards,
                new_hazards=hazard_analyzer.new_hazards,
                fire_smoke_detections=fire_smoke_dets,
            )

            # ---- Dynamic UI Scaling (correct location) ----
            h, w = output.shape[:2]

            scale = w / 1280.0
            font_big = max(1.0, 1.4 * scale)
            font_medium = max(0.8, 1.1 * scale)
            font_small = 0.9 * scale

            thick_big = max(2, int(3 * scale))
            thick_med = max(1, int(2 * scale))
            # ----------------------------------------------

            # ── Top-left stats widget ──────────────────────────────────────
            # Stats: frame | people | active hazards (icon + number, no labels)
            total_people = sum(info['count'] for info in zone_counts.values())
            hazard_count = len(active_hazards)
            haz_color    = (0, 200, 0)  # green when clear
            if hazard_count > 0:
                worst = max(active_hazards,
                            key=lambda h: {'LOW':0,'MEDIUM':1,'HIGH':2,'CRITICAL':3}.get(h.severity, 0))
                haz_color = {'LOW':(0,200,255),'MEDIUM':(0,140,255),
                             'HIGH':(0,50,255),'CRITICAL':(0,0,200)}.get(worst.severity,(0,200,255))

            WIDGET_W = 200
            WIDGET_H = 80
            overlay_panel = output.copy()
            cv2.rectangle(overlay_panel, (0, 0), (WIDGET_W, WIDGET_H), (10,10,14), -1)
            cv2.addWeighted(overlay_panel, 0.68, output, 0.32, 0, output)

            # Row 1: frame icon + number
            cv2.putText(output, f'># {frame_count}',
                        (10, 26), cv2.FONT_HERSHEY_SIMPLEX,
                        0.52, (150,150,165), 1)
            # Row 2: people icon + count
            cv2.putText(output, f'>> {total_people}',
                        (10, 48), cv2.FONT_HERSHEY_SIMPLEX,
                        0.58, (0, 230, 255), 2)
            # Row 3: alerts icon + count
            hz_label = f'!! {hazard_count} ACTIVE' if hazard_count > 0 else '!! CLEAR'
            cv2.putText(output, hz_label,
                        (10, 70), cv2.FONT_HERSHEY_SIMPLEX,
                        0.52, haz_color, 2)

            
            # ── Bottom-right info widget ─────────────────────────────────────
            from datetime import datetime
            timestamp    = datetime.now().strftime("%H:%M:%S")
            det_count    = len(person_centers)
            fps_val      = f"{video_loader.fps:.0f}" if hasattr(video_loader, 'fps') else "30"

            DRECT_W = 240
            DRECT_H = 52
            dx = output.shape[1] - DRECT_W - 8
            dy = output.shape[0] - DRECT_H - 8

            dr_layer = output.copy()
            cv2.rectangle(dr_layer, (dx, dy), (dx+DRECT_W, dy+DRECT_H), (10,10,14), -1)
            cv2.addWeighted(dr_layer, 0.68, output, 0.32, 0, output)
            cv2.rectangle(output, (dx, dy), (dx+DRECT_W, dy+DRECT_H), (40,40,60), 1)

            # Line 1: people count + FPS
            cv2.putText(output, f'{det_count} PPL   {fps_val} FPS',
                        (dx+10, dy+22),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.48, (200,200,210), 1)
            # Line 2: monospace timestamp (fixed-width prevents jitter)
            cv2.putText(output, timestamp,
                        (dx+10, dy+44),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.62, (255,255,255), 2)

            
            # Draw detection boxes on people (make them visible)
            for x1, y1, x2, y2, conf in detections:
                # Draw bounding box
                cv2.rectangle(output, (x1, y1), (x2, y2), (0, 255, 0), 2)
                # Draw center point
                cx = (x1 + x2) // 2
                cy = (y1 + y2) // 2
                cv2.circle(output, (cx, cy), 5, (0, 255, 0), -1)
            
            new_hazards = hazard_analyzer.new_hazards

            # Detect zone-status escalations
            escalated_zones = []
            for zid, stats in zone_stats.items():
                prev = prev_zone_statuses.get(zid, 'SAFE')
                curr = stats['status']
                if _STATUS_SEVERITY.get(curr, 0) > _STATUS_SEVERITY.get(prev, 0):
                    escalated_zones.append(zid)
                prev_zone_statuses[zid] = curr

            # Re-pause if any active hazard is HIGH/CRITICAL and
            # cooldown since last pause has expired (every 30 s)
            persistent_hazards = [
                hz for hz in active_hazards
                if hz.severity in ('HIGH', 'CRITICAL', 'DANGER')
            ]
            global _last_pause_ts
            repause_due = (
                _last_pause_ts is not None and
                (datetime.now() - _last_pause_ts).total_seconds() > 30
            )
            should_pause = (
                bool(new_hazards) or
                bool(escalated_zones) or
                (bool(persistent_hazards) and repause_due)
            )

            # Combine new + still-active hazards for the overlay
            overlay_hazards = new_hazards or (persistent_hazards if repause_due else [])

            # Display frame
            cv2.imshow(window_name, output)

            if should_pause:
                _last_pause_ts = datetime.now()
                paused_frame = _draw_pause_overlay(output, zone_stats, overlay_hazards)
                cv2.imshow(window_name, paused_frame)
                print("\n⏸  VIDEO PAUSED — press any key to resume...")
                key = cv2.waitKey(0) & 0xFF
                if key == ord('q'):
                    break
            else:
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

    except KeyboardInterrupt:
        print("\n⚠ Interrupted by user")
    
    finally:
        print("\n" + "="*70)
        print("SESSION SUMMARY")
        print("="*70)
        print(f"Frames processed: {frame_count}")
        print(f"Zones monitored: {len(zone_configs)}")
        print(f"Total density alerts sent: {alert_system.alert_count}")
        print(f"Total hazard events detected: {hazard_analyzer.total_hazard_events}")
        print()
        
        # Alert summary
        print(alert_system.get_alert_summary())
        print()
        
        # Final status
        for zone_id, stats in zone_stats.items():
            symbol = {'SAFE': 'SAFE', 'WARNING': 'WARNING', 
                      
                     'CRITICAL': 'CRITICAL', 'DANGER': 'DANGER'}.get(stats['status'], '')
            print(f"{symbol} {stats['zone_name']}: {stats['count']} people "
                  f"({stats['density']:.2f} p/m²) - {stats['status']}")
        
        print("="*70 + "\n")
        
        video_loader.release()
        cv2.destroyAllWindows()
        print("System shutdown complete")


if __name__ == "__main__":
    main()
