"""Manual weather input dialog for demo purposes."""

import tkinter as tk
from tkinter import messagebox
from typing import Optional


class ManualWeatherDialog:
    """Dialog for manual weather input (demo mode)."""
    
    def __init__(self, parent=None):
        self.root = tk.Toplevel(parent) if parent else tk.Tk()
        self.root.title("Outdoor Event - Manual Weather Input")

        self.root.resizable(False, False)

        # Let Tk determine required size automatically
        self.root.update_idletasks()

        # Center safely
        window_width = self.root.winfo_reqwidth()
        window_height = self.root.winfo_reqheight()

        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()

        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2

        self.root.geometry(f"+{x}+{y}")

    
    def _create_widgets(self):
        """Create dialog widgets."""
        # Header
        header = tk.Frame(self.root, bg='#3498db', height=70)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        tk.Label(
            header,
            text="🌤 Outdoor Event - Weather Conditions",
            font=('Arial', 16, 'bold'),
            bg='#3498db',
            fg='white'
        ).pack(pady=18)
        
        # Content
        content = tk.Frame(self.root, padx=30, pady=20)
        content.pack(fill='both', expand=True)
        
        tk.Label(
            content,
            text="Enter weather conditions for outdoor event:",
            font=('Arial', 11, 'bold')
        ).pack(pady=(0, 15))
        
        # Location
        tk.Label(content, text="Location Name:", font=('Arial', 10, 'bold')).pack(anchor='w', pady=(0, 5))
        self.location_var = tk.StringVar(value="Demo Location")
        tk.Entry(content, textvariable=self.location_var, font=('Arial', 11), width=40).pack(fill='x', pady=(0, 12))
        
        # Temperature
        tk.Label(content, text="Temperature (°C):", font=('Arial', 10, 'bold')).pack(anchor='w', pady=(0, 5))
        temp_frame = tk.Frame(content)
        temp_frame.pack(fill='x', pady=(0, 12))
        self.temp_var = tk.StringVar(value="25")
        tk.Entry(temp_frame, textvariable=self.temp_var, font=('Arial', 12), width=15).pack(side='left')
        tk.Label(temp_frame, text="°C", font=('Arial', 12)).pack(side='left', padx=10)
        tk.Label(temp_frame, text="(Normal: 15-30°C, Hot: >32°C)", font=('Arial', 8), fg='gray').pack(side='left')
        
        # Humidity
        tk.Label(content, text="Humidity (%):", font=('Arial', 10, 'bold')).pack(anchor='w', pady=(0, 5))
        humid_frame = tk.Frame(content)
        humid_frame.pack(fill='x', pady=(0, 12))
        self.humid_var = tk.StringVar(value="60")
        tk.Entry(humid_frame, textvariable=self.humid_var, font=('Arial', 12), width=15).pack(side='left')
        tk.Label(humid_frame, text="%", font=('Arial', 12)).pack(side='left', padx=10)
        tk.Label(humid_frame, text="(Normal: 40-70%, High: >80%)", font=('Arial', 8), fg='gray').pack(side='left')
        
        # Rain probability
        tk.Label(content, text="Rain Probability (%):", font=('Arial', 10, 'bold')).pack(anchor='w', pady=(0, 5))
        rain_frame = tk.Frame(content)
        rain_frame.pack(fill='x', pady=(0, 12))
        self.rain_var = tk.StringVar(value="10")
        tk.Entry(rain_frame, textvariable=self.rain_var, font=('Arial', 12), width=15).pack(side='left')
        tk.Label(rain_frame, text="%", font=('Arial', 12)).pack(side='left', padx=10)
        tk.Label(rain_frame, text="(Low: <30%, High: >60%)", font=('Arial', 8), fg='gray').pack(side='left')
        
        # Wind speed
        tk.Label(content, text="Wind Speed (km/h):", font=('Arial', 10, 'bold')).pack(anchor='w', pady=(0, 5))
        wind_frame = tk.Frame(content)
        wind_frame.pack(fill='x', pady=(0, 15))
        self.wind_var = tk.StringVar(value="10")
        tk.Entry(wind_frame, textvariable=self.wind_var, font=('Arial', 12), width=15).pack(side='left')
        tk.Label(wind_frame, text="km/h", font=('Arial', 12)).pack(side='left', padx=10)
        tk.Label(wind_frame, text="(Calm: <20, Strong: >40)", font=('Arial', 8), fg='gray').pack(side='left')
        
        # Info
        info_frame = tk.Frame(content, bg='#e8f5e9', relief='solid', borderwidth=2)
        info_frame.pack(fill='x', pady=(0, 20))
        
        info_text = """💡 Demo Mode: Manual Input
These values will be used to adjust crowd density thresholds.
High temperature, humidity, or rain will tighten safety limits."""
        
        tk.Label(
            info_frame,
            text=info_text,
            font=('Arial', 10),
            bg='#e8f5e9',
            fg='#2e7d32',
            justify='left'
        ).pack(padx=15, pady=15)
        
        tk.Label(
            content,
            text="Click the green button below to continue →",
            font=('Arial', 11, 'italic'),
            fg='#3498db'
        ).pack(pady=(0, 12))
        
        # Buttons (slightly reduced but still prominent)
        button_frame = tk.Frame(content)
        button_frame.pack(fill='x', pady=(0, 10))
        
        save_btn = tk.Button(
            button_frame,
            text="✓  SAVE & CONTINUE TO VIDEO SELECTION  ✓",
            command=self._save,
            bg='#27ae60',
            fg='white',
            font=('Arial', 13, 'bold'),
            padx=30,
            pady=15,
            cursor='hand2',
            relief='raised',
            bd=4,
            activebackground='#229954'
        )
        save_btn.pack(fill='x', pady=(0, 10))
        
        cancel_btn = tk.Button(
            button_frame,
            text="Cancel",
            command=self._cancel,
            bg='#95a5a6',
            fg='white',
            font=('Arial', 11),
            padx=20,
            pady=10,
            cursor='hand2',
            relief='raised',
            bd=3
        )
        cancel_btn.pack(fill='x')
    
    def _save(self):
        try:
            temp = float(self.temp_var.get())
            humid = float(self.humid_var.get())
            rain = float(self.rain_var.get())
            wind = float(self.wind_var.get())
            location = self.location_var.get().strip()
            
            if not location:
                messagebox.showerror("Error", "Please enter location name")
                return
            
            if not (0 <= humid <= 100):
                messagebox.showerror("Error", "Humidity must be between 0-100%")
                return
            
            if not (0 <= rain <= 100):
                messagebox.showerror("Error", "Rain probability must be between 0-100%")
                return
            
            from environment.setup_wizard import EnvironmentSetup, EnvironmentType
            
            self.result = EnvironmentSetup(
                env_type=EnvironmentType.OUTDOOR,
                location_name=location,
                weather_data={
                    'temperature_c': temp,
                    'humidity_pct': humid,
                    'rain_probability_pct': rain,
                    'windspeed_kmh': wind,
                    'weather_condition': self._get_condition(temp, rain),
                    'location_name': location,
                    'uv_index': 5.0
                }
            )
            
            self.root.quit()
            self.root.destroy()
            
        except ValueError:
            messagebox.showerror("Error", "Please enter valid numbers")
    
    def _get_condition(self, temp: float, rain: float) -> str:
        if rain > 60:
            return "Rainy"
        elif temp > 32:
            return "Hot"
        elif temp < 10:
            return "Cold"
        else:
            return "Clear"
    
    def _cancel(self):
        self.result = None
        self.root.quit()
        self.root.destroy()
    
    def show(self):
        self.root.mainloop()
        return self.result
