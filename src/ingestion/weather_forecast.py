"""
Live Meteorological Ingestion Service
Fetches real-time and 72-hour rolling gridded rainfall across Upper Bhima & Ujani.
"""

import httpx
from datetime import datetime
from typing import Dict, Any
from src.config import UJANI_CONFIG, API_ENDPOINTS

class WeatherForecastService:
    def __init__(self):
        self.endpoint = API_ENDPOINTS["open_meteo_forecast"]
        self.lat = UJANI_CONFIG["coordinates"]["lat"]
        self.lon = UJANI_CONFIG["coordinates"]["lon"]

    def fetch_72h_precipitation(self) -> Dict[str, Any]:
        """
        Queries Open-Meteo GFS/ECMWF numerical weather prediction model
        for hourly precipitation depth (mm) and rain probability over 72 hours.
        """
        params = {
            "latitude": self.lat,
            "longitude": self.lon,
            "hourly": "precipitation,rain,weather_code",
            "forecast_days": 3,
            "timezone": "Asia/Kolkata"
        }
        
        try:
            with httpx.Client(timeout=15.0) as client:
                response = client.get(self.endpoint, params=params)
                response.raise_for_status()
                payload = response.json()
                
                hourly = payload.get("hourly", {})
                timestamps = hourly.get("time", [])
                precip = hourly.get("precipitation", [])
                
                total_72h_volume = sum(precip)
                peak_hourly_intensity = max(precip) if precip else 0.0
                
                return {
                    "status": "success",
                    "fetched_at": datetime.now().isoformat(),
                    "total_72h_precipitation_mm": round(total_72h_volume, 2),
                    "peak_hourly_intensity_mm": round(peak_hourly_intensity, 2),
                    "time_series": [
                        {"timestamp": t, "precip_mm": p}
                        for t, p in zip(timestamps, precip)
                    ]
                }
        except Exception as e:
            return {
                "status": "error",
                "message": f"Failed to ingest meteorological data: {str(e)}",
                "total_72h_precipitation_mm": 0.0,
                "time_series": []
            }

if __name__ == "__main__":
    service = WeatherForecastService()
    result = service.fetch_72h_precipitation()
    print(f"Status: {result['status']}")
    print(f"Total 72h Forecast Precipitation: {result['total_72h_precipitation_mm']} mm")
    print(f"Peak Hourly Intensity: {result['peak_hourly_intensity_mm']} mm/hr")