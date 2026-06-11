"""Weather client using Open-Meteo API."""
import requests
from dataclasses import dataclass
from typing import Optional, Tuple

@dataclass
class WeatherData:
    temperature_c: float
    humidity_pct: float
    windspeed_kmh: float
    rain_probability_pct: float
    uv_index: float
    weather_condition: str
    location_name: str

class WeatherClient:
    """Fetches weather from Open-Meteo API."""
    
    BASE_URL = "https://api.open-meteo.com/v1/forecast"
    
    def get_weather(self, lat: float, lon: float, location_name: str = "Location") -> Optional[WeatherData]:
        try:
            params = {
                'latitude': lat,
                'longitude': lon,
                'current_weather': 'true',
                'hourly': 'relativehumidity_2m,precipitation_probability,uv_index',
                'timezone': 'auto'
            }
            
            response = requests.get(self.BASE_URL, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            current = data.get('current_weather', {})
            hourly = data.get('hourly', {})
            
            return WeatherData(
                temperature_c=float(current.get('temperature', 25)),
                humidity_pct=float(hourly.get('relativehumidity_2m', [50])[0]),
                windspeed_kmh=float(current.get('windspeed', 0)),
                rain_probability_pct=float(hourly.get('precipitation_probability', [0])[0]),
                uv_index=float(hourly.get('uv_index', [0])[0]),
                weather_condition=self._get_condition(current.get('weathercode', 0)),
                location_name=location_name
            )
        except:
            return None
    
    def _get_condition(self, code: int) -> str:
        codes = {0: "Clear", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
                61: "Rain", 80: "Rain showers", 95: "Thunderstorm"}
        return codes.get(code, f"Code {code}")
    
    @staticmethod
    def get_coordinates_from_city(city: str) -> Optional[Tuple[float, float]]:
        try:
            url = "https://geocoding-api.open-meteo.com/v1/search"
            response = requests.get(url, params={'name': city, 'count': 1}, timeout=10)
            data = response.json()
            if 'results' in data and data['results']:
                r = data['results'][0]
                return r['latitude'], r['longitude']
        except:
            pass
        return None
