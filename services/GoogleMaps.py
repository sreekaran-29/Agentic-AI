import os
import json
import requests
from typing import Optional
from phi.tools import Toolkit
from dotenv import load_dotenv

load_dotenv()


class GoogleMapsTool(Toolkit):
    def __init__(self, api_key: Optional[str] = None):
        super().__init__(name="google_maps_tool")

        self.api_key = api_key or os.getenv("GOOGLE_MAPS_API_KEY")

        if not self.api_key:
            raise ValueError("Google Maps API key missing")

        self.register(self.get_route)

    def get_route(self, origin: str, destination: str, mode: str = "driving") -> str:
        """
        Returns route info between two places using Google Directions API
        """
        url = "https://maps.googleapis.com/maps/api/directions/json"

        params = {
            "origin": origin,
            "destination": destination,
            "mode": mode,
            "key": self.api_key,
        }

        response = requests.get(url, params=params)
        data = response.json()

        if data.get("status") != "OK":
            return json.dumps({
                "error": "Unable to fetch route",
                "details": data.get("error_message", data.get("status"))
            })

        route = data["routes"][0]
        leg = route["legs"][0]

        result = {
            "origin": leg["start_address"],
            "destination": leg["end_address"],
            "distance": leg["distance"]["text"],
            "duration": leg["duration"]["text"],
            "polyline": route["overview_polyline"]["points"],
            "summary": route.get("summary", ""),
            "isMap" : True
        }

        return json.dumps(result, indent=2)
