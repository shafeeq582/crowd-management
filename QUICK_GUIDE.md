# 📖 STEP-BY-STEP USER GUIDE
## Intelligent Crowd Safety Monitoring System v2.0

---

## 🎯 Complete Workflow

### **STEP 1: Environment Setup**

**A. Outdoor Event:**
```
1. Click "🌤 OUTDOOR Event" button
2. Enter your location:
   - EITHER: City name (e.g., "London", "New York")
   - OR: GPS coordinates (Latitude, Longitude)
3. Click "🌍 Fetch Weather & Continue"
4. Wait 2-5 seconds while system:
   ✓ Connects to weather servers
   ✓ Fetches live conditions
   ✓ Calculates threshold adjustments
5. Dialog closes automatically → Proceeds to Step 2
```

**B. Indoor Venue:**
```
1. Click "🏢 INDOOR Venue" button
2. Enter ventilation details:
   - Total airflow (m³/h): Sum of all HVAC units
   - Room volume (m³): Length × Width × Height
   - Number of exits
   - Exit width total (meters)
3. Click "Calculate ACH"
4. Review the ACH rating (Poor/Adequate/Good)
5. Click "✓ Continue to Video Selection"
```

---

### **STEP 2: Video Selection**

```
1. File dialog opens automatically
2. Navigate to your video file
3. Select video (.mp4, .avi, .mov, .mkv)
4. Click "Open"
5. System loads video → Proceeds to Step 3
```

---

### **STEP 3: Zone Drawing & Configuration**

This is where you are now! Here's what to do:

#### **3A. Draw First Zone**

```
Drawing Window Controls:
┌─────────────────────────────────────────┐
│ • LEFT-CLICK = Add point to polygon     │
│ • Press 'c' = Complete zone (min 3 pts) │
│ • Press 'r' = Reset current zone        │
│ • Press 'u' = Undo last point           │
│ • Press 'q' = Finish all zones          │
└─────────────────────────────────────────┘

Steps:
1. Left-click around the area you want to monitor
2. Click at least 3 points to form a polygon
3. When done, press 'c' key on keyboard
```

#### **3B. Configure Zone (THIS IS WHERE YOU ARE NOW!)**

```
Dialog Window Appears:
┌──────────────────────────────────────────┐
│  Zone 1 - Configuration                  │
├──────────────────────────────────────────┤
│                                          │
│  Zone Name: [Main Entrance____________]  │
│             ↑ Type a descriptive name    │
│                                          │
│  Real-World Area (m²): [100___] m²       │
│                        ↑ Enter the       │
│                          actual floor    │
│                          area in m²      │
│                                          │
│  Preview:                                │
│  Safe capacity: ~50 people               │
│  Danger threshold: >200 people           │
│                                          │
│  ┌────────────────┐  ┌──────────────┐   │
│  │ ✓ SAVE ZONE &  │  │ ✗ Discard    │   │
│  │   CONTINUE     │  │   Zone       │   │
│  └────────────────┘  └──────────────┘   │
└──────────────────────────────────────────┘

What to do:
1. Type zone name (e.g., "Main Entrance", "Stage Area")
2. Enter area in square meters (e.g., "100" for 100m²)
3. Click green "✓ SAVE ZONE & CONTINUE" button
   (OR press Enter key)

What happens next:
→ Dialog closes
→ Zone is saved and appears on video
→ You return to drawing window
→ Can draw another zone OR press 'q' to finish
```

#### **3C. Continue Drawing More Zones (Optional)**

```
After saving Zone 1:
- Drawing window is active again
- You can see Zone 1 displayed with name and area
- Start drawing Zone 2 by clicking points
- Press 'c' to complete → Dialog appears again
- Repeat until you have all zones you need

When done drawing all zones:
- Press 'q' key on keyboard
- System proceeds to monitoring
```

---

### **STEP 4: Live Monitoring**

```
Automatic start:
1. Video processing begins immediately
2. You see:
   ✓ Color-coded zones (Green/Yellow/Red/Dark Red)
   ✓ People count per zone
   ✓ Density (people/m²)
   ✓ Status (SAFE/WARNING/CRITICAL/DANGER)
   ✓ Environmental conditions widget
   ✓ Status legend

Controls:
- Press 'q' to quit monitoring
- Video loops automatically
```

---

## ❓ Common Questions

**Q: What if I make a mistake while drawing?**
- Press 'u' to undo the last point
- Press 'r' to reset and start over
- Press 'q' then restart if needed

**Q: What if I click "Discard Zone" by accident?**
- Zone is deleted
- You can redraw it immediately
- Just start clicking points again

**Q: How do I know what area to enter?**
- Measure the actual floor space the zone covers
- Example: 10m × 10m room = 100m²
- Don't estimate people capacity, enter real area

**Q: Can I edit a zone after saving?**
- No, zones can't be edited after saving
- Solution: Press 'q', restart, and redraw zones

**Q: What does "Safe capacity: ~50 people" mean?**
- This is calculated automatically from your area
- Based on international standard: 0.5 people/m²
- Just a preview - actual monitoring is automatic

**Q: How many zones can I create?**
- Maximum 10 zones
- You can create fewer if needed

---

## 💡 Tips for Best Results

**Zone Drawing:**
- Draw zones that match physical areas (rooms, sections, pathways)
- Keep polygons simple (4-8 points usually enough)
- Don't overlap zones

**Area Input:**
- Be as accurate as possible with measurements
- Use actual floor area, not wall-to-wall
- For irregular shapes, estimate conservatively

**Zone Naming:**
- Use clear, descriptive names
- Examples: "Main Entrance", "VIP Section", "Emergency Exit A"
- Avoid generic names like "Zone 1", "Zone 2"

---

## 🆘 Troubleshooting

**Dialog won't close:**
- Make sure you filled in both zone name AND area
- Make sure area is a number > 0
- Click the green button, not the X

**Can't see my saved zone:**
- Check if dialog closed successfully
- Look for zone name displayed on video
- Try resizing the window

**Program froze:**
- Press Ctrl+C in terminal
- Restart: `python main.py`

---

## 🎯 Quick Reference Card

```
┌─────────────────────────────────────────────────┐
│              KEYBOARD SHORTCUTS                 │
├─────────────────────────────────────────────────┤
│  Drawing Mode:                                  │
│  • LEFT-CLICK → Add point                       │
│  • c → Complete zone (opens dialog)             │
│  • r → Reset current zone                       │
│  • u → Undo last point                          │
│  • q → Finish drawing all zones                 │
│                                                  │
│  Configuration Dialog:                          │
│  • Enter → Save zone                            │
│  • Esc → Cancel                                 │
│                                                  │
│  Monitoring Mode:                               │
│  • q → Quit monitoring                          │
└─────────────────────────────────────────────────┘
```

---

**Need Help?** Check the console/terminal window for status messages and error details.
