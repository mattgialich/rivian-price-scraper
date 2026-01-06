import requests
from bs4 import BeautifulSoup
from typing import List, Dict
from .base_scraper import BaseScraper
import json

class RivianUsedScraper(BaseScraper):
    """Scraper for official Rivian used vehicles"""

    def __init__(self):
        super().__init__("Rivian Used")
        # Rivian's official used vehicle search
        self.search_url = "https://rivian.com/configurations/list"
        self.api_url = "https://rivian.com/api/v1/inventory/vehicles"

    def scrape(self) -> List[Dict]:
        """Scrape used Rivian vehicles from official Rivian site"""
        print(f"Scraping {self.source_name}...")
        vehicles = []

        try:
            # Try the API endpoint first
            vehicles = self._scrape_from_api()

            # If API fails, try the web page
            if not vehicles:
                vehicles = self._scrape_from_web()

            print(f"Found {len(vehicles)} vehicles on {self.source_name}")

        except requests.RequestException as e:
            print(f"Error scraping {self.source_name}: {e}")

        return [self.normalize_vehicle_data(v) for v in vehicles]

    def _scrape_from_api(self) -> List[Dict]:
        """Try to scrape from API endpoint"""
        vehicles = []

        try:
            # Try different possible API endpoints
            api_endpoints = [
                "https://rivian.com/api/v1/inventory/vehicles",
                "https://www.rivian.com/api/inventory",
                "https://www.rivian.com/api/vehicles/used"
            ]

            for endpoint in api_endpoints:
                try:
                    params = {
                        'type': 'preowned',
                        'status': 'available'
                    }
                    response = requests.get(endpoint, headers=self.headers, params=params, timeout=30)

                    if response.status_code == 200:
                        data = response.json()

                        # Extract vehicles from various possible response structures
                        vehicle_list = data
                        if isinstance(data, dict):
                            vehicle_list = (data.get('data') or
                                          data.get('vehicles') or
                                          data.get('results') or
                                          data.get('items') or
                                          [])

                        for vehicle in vehicle_list:
                            if isinstance(vehicle, dict):
                                vehicles.append({
                                    'vin': vehicle.get('vin', ''),
                                    'price': vehicle.get('price', vehicle.get('listPrice', 0)),
                                    'mileage': vehicle.get('mileage', vehicle.get('odometer', 0)),
                                    'year': vehicle.get('year', vehicle.get('modelYear', '')),
                                    'model': vehicle.get('model', vehicle.get('modelName', '')),
                                    'trim': vehicle.get('trim', vehicle.get('configuration', '')),
                                    'location': vehicle.get('location', ''),
                                    'url': vehicle.get('url', f"https://rivian.com/configurations/{vehicle.get('id', '')}"),
                                    'color': vehicle.get('exteriorColor', vehicle.get('color', '')),
                                    'battery': vehicle.get('batteryPack', ''),
                                    'drive_type': vehicle.get('driveType', '')
                                })

                        if vehicles:
                            break

                except (requests.RequestException, json.JSONDecodeError):
                    continue

        except Exception as e:
            print(f"API scraping failed: {e}")

        return vehicles

    def _scrape_from_web(self) -> List[Dict]:
        """Scrape from web page"""
        vehicles = []

        try:
            # Try the main used vehicles page
            urls_to_try = [
                "https://rivian.com/configurations/list",
                "https://www.rivian.com/preowned",
                "https://www.rivian.com/used"
            ]

            for url in urls_to_try:
                try:
                    response = requests.get(url, headers=self.headers, timeout=30)

                    if response.status_code != 200:
                        continue

                    soup = BeautifulSoup(response.content, 'html.parser')

                    # Look for script tags with data
                    script_tags = soup.find_all('script', type='application/json')
                    for script in script_tags:
                        try:
                            data = json.loads(script.string)
                            extracted = self._extract_vehicles_from_json(data)
                            if extracted:
                                vehicles.extend(extracted)
                        except (json.JSONDecodeError, AttributeError):
                            continue

                    # Also look for __NEXT_DATA__ which Next.js apps use
                    next_data = soup.find('script', id='__NEXT_DATA__')
                    if next_data:
                        try:
                            data = json.loads(next_data.string)
                            extracted = self._extract_vehicles_from_json(data)
                            if extracted:
                                vehicles.extend(extracted)
                        except (json.JSONDecodeError, AttributeError):
                            pass

                    if vehicles:
                        break

                except requests.RequestException:
                    continue

        except Exception as e:
            print(f"Web scraping failed: {e}")

        return vehicles

    def _extract_vehicles_from_json(self, data) -> List[Dict]:
        """Recursively extract vehicle data from JSON"""
        vehicles = []

        def search_dict(obj):
            if isinstance(obj, dict):
                # Check if this is a vehicle object
                if 'vin' in obj and obj.get('vin'):
                    vehicles.append({
                        'vin': obj.get('vin', ''),
                        'price': obj.get('price', obj.get('listPrice', 0)),
                        'mileage': obj.get('mileage', obj.get('odometer', 0)),
                        'year': obj.get('year', obj.get('modelYear', '')),
                        'model': obj.get('model', obj.get('modelName', '')),
                        'trim': obj.get('trim', obj.get('configuration', '')),
                        'location': obj.get('location', ''),
                        'url': obj.get('url', 'https://rivian.com/preowned'),
                        'color': obj.get('exteriorColor', ''),
                        'battery': obj.get('batteryPack', ''),
                        'drive_type': obj.get('driveType', '')
                    })

                for value in obj.values():
                    search_dict(value)

            elif isinstance(obj, list):
                for item in obj:
                    search_dict(item)

        search_dict(data)
        return vehicles
