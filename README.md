# Intelligent Crowd Safety Monitoring System v2.0

**Automatic Environmental Analysis + Area-Based Crowd Density Monitoring**

A streamlined crowd safety monitoring system that automatically analyzes environmental conditions and uses real-world area measurements for accurate density monitoring.

## ✨ Key Features

### 🌤️ **Automatic Weather Integration** (Outdoor Events)
- Select "Outdoor" → System immediately connects to weather servers
- Fetches live temperature, humidity, rain probability, and wind data
- **No manual configuration needed** - just enter location
- Automatically adjusts safety thresholds based on conditions

### 🏢 **Ventilation Analysis** (Indoor Venues)
- Select "Indoor" → Configure ventilation properties
- Calculates Air Changes per Hour (ACH) rating
- Includes emergency exit tracking
- Adjusts thresholds based on air quality

### 🎯 **Streamlined Workflow**
1. **Choose Environment Type** → Auto-fetches weather OR asks for ventilation
2. **Select Video File** → Choose your monitoring footage
3. **Draw Zones** → Draw polygons, enter area (m²) immediately for each
4. **Monitor Live** → System analyzes and displays results automatically

### 📊 **Real-Time Density Analysis**
- International standards: 0.5 (safe), 1.0 (warning), 2.0 (critical), >2.0 (danger) people/m²
- 4-level color-coded heatmap overlay
- Automatic threshold adjustment based on environment
- Live person detection with GPU acceleration

## 🚀 Quick Start

### Installation

```bash
# Extract the project
unzip crowd_safety_system.zip
cd crowd_safety_system

# Install dependencies
pip install -r requirements.txt
```

### Run the System

```bash
python main.py
```

## 📖 User Guide

### Step-by-Step Usage

#### 1. Environment Setup

**Option A: Outdoor Event**
- Click "OUTDOOR Event"
- Enter city name (e.g., "London") OR GPS coordinates
- Click "Fetch Weather & Continue"
- System automatically:
  - Connects to weather service
  - Fetches current conditions
  - Calculates threshold adjustments
  - Proceeds to next step

**Option B: Indoor Venue**
- Click "INDOOR Venue"
- Enter ventilation details:
  - Total airflow (m³/h)
  - Room volume (m³)
  - Number of exits
  - Exit width (meters)
- Click "Calculate ACH"
- System rates ventilation (Poor/Adequate/Good)
- Click "Continue"

#### 2. Video Selection
- Dialog opens automatically
- Select your video file (.mp4, .avi, .mov, .mkv)

#### 3. Zone Drawing & Area Input

**Drawing Interface:**
- Left-click to add polygon points
- Press 'c' to complete zone
  - **Dialog appears immediately** asking for:
    - Zone name (e.g., "Main Entrance")
    - Real-world area in m² (e.g., "100")
  - Shows capacity preview
  - Click "Save Zone"
- Continue drawing more zones or press 'q' to finish

**Controls:**
- `Left-click` = Add point to polygon
- `c` = Complete current zone (min 3 points)
- `r` = Reset current zone
- `u` = Undo last point
- `q` = Finish drawing all zones

#### 4. Live Monitoring
- System processes video automatically
- Shows:
  - Color-coded risk heatmap per zone
  - People count and density
  - Environmental conditions
  - Status legend
- Press 'q' to quit

## 🎨 Risk Levels

| Status | Color | Density | Action |
|--------|-------|---------|--------|
| 🟢 SAFE | Green | < 0.5 p/m² | Normal operations |
| 🟡 WARNING | Yellow | 0.5-1.0 p/m² | Monitor closely |
| 🔴 CRITICAL | Red | 1.0-2.0 p/m² | Take action |
| ⚫ DANGER | Dark Red | > 2.0 p/m² | Evacuate immediately |

## 🌡️ Automatic Threshold Adjustments

### Outdoor (Weather-Based)
- **Temperature > 32°C** → Tighten 15%
- **Humidity > 80%** → Tighten 15%
- **Rain > 60% probability** → Tighten 10%
- Multiple factors stack (multiply)

### Indoor (Ventilation-Based)
- **ACH < 3 (Poor)** → Tighten 20%
- **3 ≤ ACH < 8 (Adequate)** → Standard thresholds
- **ACH ≥ 8 (Good)** → Relax 5%

## 📁 Project Structure

```
crowd_safety_system/
├── main.py                    # Main application
├── requirements.txt           # Dependencies
├── core/                      # Video input, zone drawing
├── environment/               # Weather & ventilation
├── detection/                 # YOLOv8 person detection
├── analytics/                 # Density calculation
└── visualization/             # Heatmap rendering
```

## ⚙️ Configuration

### Adjust Detection Sensitivity
Edit `main.py`:
```python
person_detector = PersonDetector(
    model_size='n',           # n/s/m/l/x (larger=accurate, slower)
    confidence_threshold=0.5   # 0.0-1.0
)
```

### Change Density Thresholds
Edit `analytics/density_calculator.py`:
```python
safe_density = 0.5      # people per m²
warning_density = 1.0   # people per m²
critical_density = 2.0  # people per m²
```

## 🔍 Troubleshooting

### "Weather fetch failed"
- Check internet connection
- Try different city name or use GPS coordinates
- System will continue with standard thresholds

### "GPU not detected"
- System automatically falls back to CPU
- Will work but slower
- Check CUDA installation if GPU available

### "Video not opening"
- Verify video file format (.mp4, .avi, .mov, .mkv)
- Try different video file
- Check file permissions

### Zone dialog not appearing
- Make sure you have at least 3 points before pressing 'c'
- Check that Tkinter is installed properly

## 💡 Tips

- **Outdoor events**: Enter accurate location for best weather data
- **Indoor venues**: Measure room dimensions carefully for ACH calculation
- **Area input**: Use actual floor area in m², not estimated headcount
- **Zone drawing**: Draw zones that match physical boundaries
- **Multiple zones**: Monitor different areas with different capacities

## 📊 Example Use Cases

### Outdoor
- Music festivals → Auto-fetches weather, adjusts for heat/humidity
- Parades → Monitor crowd density along route
- Sports events → Track spectator areas

### Indoor
- Concert halls → Analyze ventilation quality
- Shopping malls → Monitor multiple floors/zones
- Conference centers → Track room capacities
- Emergency exits → Ensure safe evacuation routes

## 🔐 Privacy

- No facial recognition
- No data stored externally
- All processing local
- Privacy-preserving person detection

## 📝 Requirements

- Python ≥ 3.8
- OpenCV
- PyTorch
- YOLOv8 (via Ultralytics)
- Internet connection (for weather data)
- GPU recommended (optional)

## 🆘 Support

If issues occur:
1. Check internet connection (for weather)
2. Verify all dependencies installed
3. Try different video file
4. Check console output for errors

## 📄 License

Educational and demonstration purposes.

---

**Version**: 2.0  
**Status**: Production Ready  
**Last Updated**: 2024
