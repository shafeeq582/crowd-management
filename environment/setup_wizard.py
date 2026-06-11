"""Improved setup wizard with automatic weather connection and indoor ventilation."""

import tkinter as tk
from tkinter import ttk, messagebox
from enum import Enum
from typing import Optional, Dict, Tuple
from dataclasses import dataclass
import threading


class EnvironmentType(Enum):
    """Environment type enumeration."""
    OUTDOOR = "outdoor"
    INDOOR = "indoor"


@dataclass
class EnvironmentSetup:
    """Environment setup result."""
    env_type: EnvironmentType
    location_name: str = ""
    latitude: float = 0.0
    longitude: float = 0.0
    weather_data: Optional[Dict] = None
    ventilation_data: Optional[Dict] = None


class ManualWeatherDialog:
    """Manual weather input dialog for demo purposes."""
    
    def __init__(self, parent=None):
        """Initialize dialog."""
        self.root = tk.Toplevel(parent) if parent else tk.Tk()
        self.root.title("Outdoor Event - Weather Conditions")
        self.root.geometry("600x650")
        self.root.resizable(False, False)
        
        # Center on screen
        self.root.update_idletasks()
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width - 600) // 2
        y = (screen_height - 650) // 2
        self.root.geometry(f"600x650+{x}+{y}")

        
        self.result = None
        self._create_widgets()
        
    def _create_widgets(self):
        """Create dialog widgets."""
        # Header
        header = tk.Frame(self.root, bg='#3498db', height=80)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        tk.Label(header, text="🌤 Outdoor Event - Weather Setup",
                font=('Arial', 18, 'bold'), bg='#3498db', fg='white').pack(pady=25)
        
        # Content
        content = tk.Frame(self.root, padx=30, pady=25)
        content.pack(fill='both', expand=True)
        
        tk.Label(content, text="Enter current weather conditions manually:",
                font=('Arial', 11, 'bold')).pack(pady=(0, 20))
        
        # Location
        tk.Label(content, text="Location Name:", font=('Arial', 10, 'bold')).pack(anchor='w', pady=(0, 5))
        self.location_var = tk.StringVar(value="Event Location")
        tk.Entry(content, textvariable=self.location_var, font=('Arial', 11), width=40).pack(fill='x', pady=(0, 15))
        
        # Temperature
        temp_frame = tk.Frame(content)
        temp_frame.pack(fill='x', pady=(0, 15))
        tk.Label(temp_frame, text="Temperature:", font=('Arial', 10, 'bold'), width=15).pack(side='left')
        self.temp_var = tk.StringVar(value="30")
        tk.Entry(temp_frame, textvariable=self.temp_var, font=('Arial', 11), width=10).pack(side='left', padx=10)
        tk.Label(temp_frame, text="°C", font=('Arial', 11)).pack(side='left')
        
        # Humidity
        humidity_frame = tk.Frame(content)
        humidity_frame.pack(fill='x', pady=(0, 15))
        tk.Label(humidity_frame, text="Humidity:", font=('Arial', 10, 'bold'), width=15).pack(side='left')
        self.humidity_var = tk.StringVar(value="65")
        tk.Entry(humidity_frame, textvariable=self.humidity_var, font=('Arial', 11), width=10).pack(side='left', padx=10)
        tk.Label(humidity_frame, text="%", font=('Arial', 11)).pack(side='left')
        
        # Wind Speed
        wind_frame = tk.Frame(content)
        wind_frame.pack(fill='x', pady=(0, 15))
        tk.Label(wind_frame, text="Wind Speed:", font=('Arial', 10, 'bold'), width=15).pack(side='left')
        self.wind_var = tk.StringVar(value="15")
        tk.Entry(wind_frame, textvariable=self.wind_var, font=('Arial', 11), width=10).pack(side='left', padx=10)
        tk.Label(wind_frame, text="km/h", font=('Arial', 11)).pack(side='left')
        
        # Rain Probability
        rain_frame = tk.Frame(content)
        rain_frame.pack(fill='x', pady=(0, 15))
        tk.Label(rain_frame, text="Rain Probability:", font=('Arial', 10, 'bold'), width=15).pack(side='left')
        self.rain_var = tk.StringVar(value="20")
        tk.Entry(rain_frame, textvariable=self.rain_var, font=('Arial', 11), width=10).pack(side='left', padx=10)
        tk.Label(rain_frame, text="%", font=('Arial', 11)).pack(side='left')
        
        # Info box
        info_frame = tk.Frame(content, bg='#fff3cd', relief='solid', borderwidth=1)
        info_frame.pack(fill='x', pady=(20, 20))
        
        info_text = """💡 Demo Mode: Enter weather conditions manually
System will adjust thresholds based on these values"""
        
        tk.Label(info_frame, text=info_text, font=('Arial', 9),
                bg='#fff3cd', fg='#856404', justify='left').pack(padx=15, pady=15)
        
        # Buttons
        button_frame = tk.Frame(content)
        button_frame.pack(fill='x', pady=(10, 0))
        
        tk.Button(button_frame, text="✓ CONTINUE",
                 command=self._continue, bg='#27ae60', fg='white',
                 font=('Arial', 13, 'bold'), padx=40, pady=15,
                 cursor='hand2', relief='raised', bd=4).pack(fill='x', pady=(0, 10))
        
        tk.Button(button_frame, text="Cancel", command=self._cancel,
                 bg='#95a5a6', fg='white', font=('Arial', 11),
                 padx=20, pady=10).pack(fill='x')
    
    def _continue(self):
        """Save and continue."""
        try:
            temp = float(self.temp_var.get())
            humidity = float(self.humidity_var.get())
            wind = float(self.wind_var.get())
            rain = float(self.rain_var.get())
            location = self.location_var.get().strip()
            
            if not location:
                messagebox.showerror("Error", "Please enter a location name")
                return
            
            self.result = EnvironmentSetup(
                env_type=EnvironmentType.OUTDOOR,
                location_name=location,
                weather_data={
                    'temperature_c': temp,
                    'humidity_pct': humidity,
                    'windspeed_kmh': wind,
                    'rain_probability_pct': rain,
                    'uv_index': 0,
                    'weather_condition': 'Manual Input',
                    'location_name': location
                }
            )
            
            self.root.quit()
            self.root.destroy()
            
        except ValueError:
            messagebox.showerror("Error", "Please enter valid numbers")
    
    def _cancel(self):
        """Cancel dialog."""
        self.result = None
        self.root.quit()
        self.root.destroy()
    
    def show(self) -> Optional[EnvironmentSetup]:
        """Show dialog and return result."""
        self.root.mainloop()
        return self.result


class AutoWeatherDialog:
    """Automatic weather fetching dialog."""
    
    def __init__(self, parent=None):
        """Initialize dialog."""
        self.root = tk.Toplevel(parent) if parent else tk.Tk()
        self.root.title("Outdoor Event - Weather Data")
        self.root.geometry("500x400")
        self.root.resizable(False, False)
        
        self.result = None
        self._create_widgets()
        
    def _create_widgets(self):
        """Create dialog widgets."""
        # Header
        header = tk.Frame(self.root, bg='#3498db', height=70)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        tk.Label(header, text="🌤 Outdoor Event Weather Setup",
                font=('Arial', 16, 'bold'), bg='#3498db', fg='white').pack(pady=20)
        
        # Content
        content = tk.Frame(self.root, padx=30, pady=20)
        content.pack(fill='both', expand=True)
        
        tk.Label(content, text="Enter location for live weather conditions:",
                font=('Arial', 11)).pack(pady=(0, 15))
        
        # Location input
        input_frame = tk.LabelFrame(content, text="Location", font=('Arial', 10, 'bold'), padx=15, pady=15)
        input_frame.pack(fill='x', pady=(0, 10))
        
        # City option
        tk.Label(input_frame, text="City Name:", font=('Arial', 9)).grid(row=0, column=0, sticky='w', pady=5)
        self.city_var = tk.StringVar(value="London")
        city_entry = tk.Entry(input_frame, textvariable=self.city_var, font=('Arial', 10), width=25)
        city_entry.grid(row=0, column=1, padx=10, pady=5)
        
        tk.Label(input_frame, text="Examples: London, New York, Tokyo", 
                font=('Arial', 8), fg='gray').grid(row=1, column=0, columnspan=2, sticky='w')
        
        # OR separator
        tk.Label(input_frame, text="─── OR ───", font=('Arial', 9), fg='gray').grid(row=2, column=0, columnspan=2, pady=10)
        
        # GPS option
        tk.Label(input_frame, text="GPS Coordinates:", font=('Arial', 9)).grid(row=3, column=0, sticky='w', pady=5)
        
        gps_frame = tk.Frame(input_frame)
        gps_frame.grid(row=3, column=1, padx=10, pady=5)
        
        tk.Label(gps_frame, text="Lat:", font=('Arial', 9)).pack(side='left')
        self.lat_var = tk.StringVar()
        tk.Entry(gps_frame, textvariable=self.lat_var, width=10, font=('Arial', 9)).pack(side='left', padx=2)
        
        tk.Label(gps_frame, text="Lon:", font=('Arial', 9)).pack(side='left', padx=(10, 0))
        self.lon_var = tk.StringVar()
        tk.Entry(gps_frame, textvariable=self.lon_var, width=10, font=('Arial', 9)).pack(side='left', padx=2)
        
        # Status area
        self.status_frame = tk.LabelFrame(content, text="Status", font=('Arial', 10, 'bold'), padx=15, pady=15)
        self.status_frame.pack(fill='both', expand=True, pady=(10, 0))
        
        self.status_label = tk.Label(self.status_frame, text="Ready to fetch weather data...",
                                     font=('Arial', 9), fg='#7f8c8d', justify='left', anchor='w')
        self.status_label.pack(fill='both', expand=True)
        
        # Buttons
        button_frame = tk.Frame(content)
        button_frame.pack(fill='x', pady=(15, 0))
        
        self.fetch_btn = tk.Button(button_frame, text="🌍 FETCH WEATHER & CONTINUE",
                                   command=self._fetch_weather, bg='#27ae60', fg='white',
                                   font=('Arial', 13, 'bold'), padx=30, pady=15, cursor='hand2',
                                   relief='raised', bd=4)
        self.fetch_btn.pack(side='left', expand=True, fill='x', padx=(0, 5))
        
        tk.Button(button_frame, text="Cancel", command=self._cancel,
                 bg='#95a5a6', fg='white', font=('Arial', 11), padx=20, pady=15,
                 relief='raised', bd=3).pack(side='right', padx=(5, 0))
    
    def _fetch_weather(self):
        """Fetch weather data."""
        city = self.city_var.get().strip()
        lat_str = self.lat_var.get().strip()
        lon_str = self.lon_var.get().strip()
        
        # Disable button
        self.fetch_btn.config(state='disabled', text='Fetching...')
        self.status_label.config(text="⏳ Connecting to weather service...", fg='#f39c12')
        
        def fetch_thread():
            try:
                from environment.weather_client import WeatherClient
                client = WeatherClient()
                
                # Determine coordinates
                if city:
                    self.status_label.config(text=f"🔍 Looking up '{city}'...")
                    self.root.update()
                    
                    coords = client.get_coordinates_from_city(city)
                    if not coords:
                        self.root.after(0, lambda: messagebox.showerror("Error", f"Could not find location: {city}"))
                        self.root.after(0, lambda: self.fetch_btn.config(state='normal', text='🌍 Fetch Weather & Continue'))
                        self.root.after(0, lambda: self.status_label.config(text="❌ Location not found", fg='#e74c3c'))
                        return
                    
                    lat, lon = coords
                    location_name = city
                
                elif lat_str and lon_str:
                    try:
                        lat = float(lat_str)
                        lon = float(lon_str)
                        location_name = f"{lat:.2f}, {lon:.2f}"
                    except ValueError:
                        self.root.after(0, lambda: messagebox.showerror("Error", "Invalid GPS coordinates"))
                        self.root.after(0, lambda: self.fetch_btn.config(state='normal', text='🌍 Fetch Weather & Continue'))
                        return
                else:
                    self.root.after(0, lambda: messagebox.showwarning("Input Required", "Enter city name or GPS coordinates"))
                    self.root.after(0, lambda: self.fetch_btn.config(state='normal', text='🌍 Fetch Weather & Continue'))
                    return
                
                # Fetch weather
                self.root.after(0, lambda: self.status_label.config(text=f"🌡 Fetching weather for {location_name}...", fg='#3498db'))
                self.root.update()
                
                weather = client.get_weather(lat, lon, location_name)
                
                if weather:
                    # Success
                    status_text = f"""✅ Weather data received!

Location: {weather.location_name}
Temperature: {weather.temperature_c:.1f}°C
Humidity: {weather.humidity_pct:.0f}%
Condition: {weather.weather_condition}
Rain Probability: {weather.rain_probability_pct:.0f}%
Wind: {weather.windspeed_kmh:.1f} km/h

System will adjust thresholds based on these conditions."""
                    
                    self.root.after(0, lambda: self.status_label.config(text=status_text, fg='#27ae60'))
                    
                    self.result = EnvironmentSetup(
                        env_type=EnvironmentType.OUTDOOR,
                        location_name=location_name,
                        latitude=lat,
                        longitude=lon,
                        weather_data={
                            'temperature_c': weather.temperature_c,
                            'humidity_pct': weather.humidity_pct,
                            'windspeed_kmh': weather.windspeed_kmh,
                            'rain_probability_pct': weather.rain_probability_pct,
                            'uv_index': weather.uv_index,
                            'weather_condition': weather.weather_condition,
                            'location_name': weather.location_name
                        }
                    )
                    
                    # Auto close after 2 seconds
                    self.root.after(2000, self._close)
                    
                else:
                    self.root.after(0, lambda: messagebox.showerror("Error", "Failed to fetch weather data"))
                    self.root.after(0, lambda: self.fetch_btn.config(state='normal', text='🌍 Fetch Weather & Continue'))
                    self.root.after(0, lambda: self.status_label.config(text="❌ Weather fetch failed", fg='#e74c3c'))
                    
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", f"Error: {str(e)}"))
                self.root.after(0, lambda: self.fetch_btn.config(state='normal', text='🌍 Fetch Weather & Continue'))
                self.root.after(0, lambda: self.status_label.config(text=f"❌ Error: {str(e)}", fg='#e74c3c'))
        
        # Run in thread
        thread = threading.Thread(target=fetch_thread, daemon=True)
        thread.start()
    
    def _close(self):
        """Close dialog."""
        self.root.quit()
        self.root.destroy()
    
    def _cancel(self):
        """Cancel dialog."""
        self.result = None
        self._close()
    
    def show(self) -> Optional[EnvironmentSetup]:
        """Show dialog and return result."""
        self.root.mainloop()
        return self.result


class IndoorVentilationDialog:
    """Indoor ventilation configuration dialog."""
    
    def __init__(self, parent=None):
        """Initialize dialog."""
        self.root = tk.Toplevel(parent) if parent else tk.Tk()
        self.root.title("Indoor Venue - Ventilation & Safety")
        self.root.geometry("550x650")
        self.root.resizable(False, False)
        
        self.result = None
        self._create_widgets()
    
    def _create_widgets(self):
        """Create dialog widgets."""
        # Header
        header = tk.Frame(self.root, bg='#27ae60', height=70)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        tk.Label(header, text="🏢 Indoor Venue Safety Setup",
                font=('Arial', 16, 'bold'), bg='#27ae60', fg='white').pack(pady=20)
        
        # Scrollable content
        canvas = tk.Canvas(self.root)
        scrollbar = ttk.Scrollbar(self.root, orient='vertical', command=canvas.yview)
        content = tk.Frame(canvas, padx=20, pady=20)
        
        content.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.create_window((0, 0), window=content, anchor='nw')
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Ventilation section
        vent_frame = tk.LabelFrame(content, text="Ventilation System", font=('Arial', 10, 'bold'), padx=15, pady=10)
        vent_frame.pack(fill='x', pady=(0, 10))
        
        tk.Label(vent_frame, text="Total airflow (m³/h):", font=('Arial', 9)).grid(row=0, column=0, sticky='w', pady=5)
        self.airflow_var = tk.StringVar(value="12000")
        tk.Entry(vent_frame, textvariable=self.airflow_var, width=15).grid(row=0, column=1, padx=10, pady=5)
        tk.Label(vent_frame, text="Sum of all HVAC units", font=('Arial', 8), fg='gray').grid(row=0, column=2, sticky='w')
        
        tk.Label(vent_frame, text="Room volume (m³):", font=('Arial', 9)).grid(row=1, column=0, sticky='w', pady=5)
        self.volume_var = tk.StringVar(value="5000")
        tk.Entry(vent_frame, textvariable=self.volume_var, width=15).grid(row=1, column=1, padx=10, pady=5)
        tk.Label(vent_frame, text="Length × Width × Height", font=('Arial', 8), fg='gray').grid(row=1, column=2, sticky='w')
        
        # Emergency exits section
        exit_frame = tk.LabelFrame(content, text="Emergency Exits", font=('Arial', 10, 'bold'), padx=15, pady=10)
        exit_frame.pack(fill='x', pady=(0, 10))
        
        tk.Label(exit_frame, text="Number of exits:", font=('Arial', 9)).grid(row=0, column=0, sticky='w', pady=5)
        self.exits_var = tk.StringVar(value="4")
        tk.Entry(exit_frame, textvariable=self.exits_var, width=15).grid(row=0, column=1, padx=10, pady=5)
        
        tk.Label(exit_frame, text="Exit width total (m):", font=('Arial', 9)).grid(row=1, column=0, sticky='w', pady=5)
        self.exit_width_var = tk.StringVar(value="8.0")
        tk.Entry(exit_frame, textvariable=self.exit_width_var, width=15).grid(row=1, column=1, padx=10, pady=5)
        tk.Label(exit_frame, text="Sum of all exit widths", font=('Arial', 8), fg='gray').grid(row=1, column=2, sticky='w')
        
        # ACH calculation
        calc_frame = tk.LabelFrame(content, text="ACH Analysis", font=('Arial', 10, 'bold'), padx=15, pady=10)
        calc_frame.pack(fill='x', pady=(0, 10))
        
        self.ach_label = tk.Label(calc_frame, text="Click 'Calculate ACH' to analyze", font=('Arial', 9), fg='gray')
        self.ach_label.pack(pady=10)
        
        tk.Button(calc_frame, text="Calculate ACH", command=self._calculate_ach,
                 bg='#3498db', fg='white', font=('Arial', 9, 'bold'), padx=15, pady=5).pack()
        
        # Info
        info_frame = tk.Frame(content, bg='#e8f5e9', relief='solid', borderwidth=1)
        info_frame.pack(fill='x', pady=(10, 10))
        
        info_text = """ℹ️ ACH (Air Changes per Hour):
• ACH < 3: Poor → Tighten thresholds 20%
• 3 ≤ ACH < 8: Adequate → Standard thresholds  
• ACH ≥ 8: Good → Relax thresholds 5%"""
        
        tk.Label(info_frame, text=info_text, font=('Arial', 8), bg='#e8f5e9', 
                fg='#2e7d32', justify='left').pack(padx=10, pady=10)
        
        # Buttons
        button_frame = tk.Frame(content)
        button_frame.pack(fill='x', pady=(10, 0))
        
        self.continue_btn = tk.Button(button_frame, text="✓ CONTINUE TO VIDEO SELECTION",
                                      command=self._continue, bg='#27ae60', fg='white',
                                      font=('Arial', 13, 'bold'), padx=30, pady=15,
                                      state='disabled', cursor='hand2', relief='raised', bd=4)
        self.continue_btn.pack(side='left', expand=True, fill='x', padx=(0, 5))
        
        tk.Button(button_frame, text="Cancel", command=self._cancel,
                 bg='#95a5a6', fg='white', font=('Arial', 11), padx=20, pady=15,
                 relief='raised', bd=3).pack(side='right', padx=(5, 0))
    
    def _calculate_ach(self):
        """Calculate ACH and enable continue."""
        try:
            airflow = float(self.airflow_var.get())
            volume = float(self.volume_var.get())
            
            if airflow <= 0 or volume <= 0:
                messagebox.showerror("Error", "Values must be greater than 0")
                return
            
            ach = airflow / volume
            
            if ach < 3:
                rating = "Poor 🔴"
                color = '#e74c3c'
            elif ach < 8:
                rating = "Adequate 🟡"
                color = '#f39c12'
            else:
                rating = "Good 🟢"
                color = '#27ae60'
            
            self.ach_label.config(
                text=f"ACH: {ach:.2f}\nRating: {rating}",
                fg=color,
                font=('Arial', 11, 'bold')
            )
            
            self.calculated_ach = ach
            self.calculated_rating = rating.split()[0]
            self.continue_btn.config(state='normal')
            
        except ValueError:
            messagebox.showerror("Error", "Please enter valid numbers")
    
    def _continue(self):
        """Save and continue."""
        try:
            self.result = EnvironmentSetup(
                env_type=EnvironmentType.INDOOR,
                ventilation_data={
                    'total_airflow_m3h': float(self.airflow_var.get()),
                    'room_volume_m3': float(self.volume_var.get()),
                    'ach': self.calculated_ach,
                    'rating': self.calculated_rating,
                    'num_exits': int(self.exits_var.get()),
                    'exit_width_total_m': float(self.exit_width_var.get())
                }
            )
            self.root.quit()
            self.root.destroy()
        except:
            messagebox.showerror("Error", "Please calculate ACH first")
    
    def _cancel(self):
        """Cancel dialog."""
        self.result = None
        self.root.quit()
        self.root.destroy()
    
    def show(self) -> Optional[EnvironmentSetup]:
        """Show dialog and return result."""
        self.root.mainloop()
        return self.result


class SetupWizard:
    """Main setup wizard."""
    
    def __init__(self):
        """Initialize wizard."""
        self.root = tk.Tk()
        self.root.title("Crowd Safety System - Setup")
        self.root.geometry("600x480")
        self.root.resizable(False, False)
        self.root.configure(bg="#F5F7FA")

        # Center on screen
        self.root.update_idletasks()
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width - 600) // 2
        y = (screen_height - 480) // 2
        self.root.geometry(f"600x480+{x}+{y}")

        self.result = None
        self._create_widgets()
    
    def _create_widgets(self):
        """Create wizard widgets with a modern, clean UI."""

        # ── Header bar ──────────────────────────────────────────────────────────
        header = tk.Frame(self.root, bg="#2C3E50", height=110)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text="Environment Setup",
            font=("Segoe UI", 22, "bold"),
            bg="#2C3E50",
            fg="white",
        ).pack(pady=(20, 4))

        tk.Label(
            header,
            text="Configure monitoring settings for your event",
            font=("Segoe UI", 11),
            bg="#2C3E50",
            fg="#BDC3C7",
        ).pack()

        # ── Main content area ────────────────────────────────────────────────────
        content = tk.Frame(self.root, bg="#F5F7FA", padx=60, pady=30)
        content.pack(fill="both", expand=True)

        tk.Label(
            content,
            text="Select your event type:",
            font=("Segoe UI", 12),
            bg="#F5F7FA",
            fg="#555E6C",
        ).pack(pady=(0, 20))

        # ── Outdoor card button ──────────────────────────────────────────────────
        outdoor_btn = tk.Button(
            content,
            text="🌤  Outdoor Event",
            command=self._select_outdoor,
            bg="#3A8DFF",
            fg="white",
            font=("Segoe UI", 13, "bold"),
            width=40,
            height=2,
            bd=0,
            relief="flat",
            highlightthickness=0,
            cursor="hand2",
            padx=20,
            pady=14,
            activebackground="#2F74D0",
            activeforeground="white",
        )
        outdoor_btn.pack(pady=10)

        # ── Indoor card button ───────────────────────────────────────────────────
        indoor_btn = tk.Button(
            content,
            text="🏢  Indoor Venue",
            command=self._select_indoor,
            bg="#2EB872",
            fg="white",
            font=("Segoe UI", 13, "bold"),
            width=40,
            height=2,
            bd=0,
            relief="flat",
            highlightthickness=0,
            cursor="hand2",
            padx=20,
            pady=14,
            activebackground="#249A5E",
            activeforeground="white",
        )
        indoor_btn.pack(pady=10)

        # ── Hover effects ────────────────────────────────────────────────────────
        def _on_enter_outdoor(e):
            outdoor_btn.config(bg="#2F74D0")

        def _on_leave_outdoor(e):
            outdoor_btn.config(bg="#3A8DFF")

        def _on_enter_indoor(e):
            indoor_btn.config(bg="#249A5E")

        def _on_leave_indoor(e):
            indoor_btn.config(bg="#2EB872")

        outdoor_btn.bind("<Enter>", _on_enter_outdoor)
        outdoor_btn.bind("<Leave>", _on_leave_outdoor)
        indoor_btn.bind("<Enter>", _on_enter_indoor)
        indoor_btn.bind("<Leave>", _on_leave_indoor)
    
    def _select_outdoor(self):
        """Handle outdoor selection."""
        self.root.withdraw()
        dialog = ManualWeatherDialog(self.root)
        self.result = dialog.show()
        self.root.quit()
        self.root.destroy()
    
    def _select_indoor(self):
        """Handle indoor selection."""
        self.root.withdraw()
        dialog = IndoorVentilationDialog(self.root)
        self.result = dialog.show()
        self.root.quit()
        self.root.destroy()
    
    def show(self) -> Optional[EnvironmentSetup]:
        """Show wizard and return result."""
        self.root.mainloop()
        return self.result
