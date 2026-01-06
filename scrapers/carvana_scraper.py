import requests
from bs4 import BeautifulSoup
from typing import List, Dict
from .base_scraper import BaseScraper
import json
import re

class CarvanaScraper(BaseScraper):
    """Scraper for Carvana.com"""

    def __init__(self):
        super().__init__("Carvana")
        self.search_url = "https://www.carvana.com/cars/rivian"

    def scrape(self) -> List[Dict]:
        """Scrape Rivian vehicles from Carvana"""
        print(f"Scraping {self.source_name}...")
        vehicles = []

        try:
            response = requests.get(self.search_url, headers=self.headers, timeout=30)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # Carvana often loads data via JavaScript/API
            # Try to find the data in script tags
            script_tags = soup.find_all('script', type='application/json')

            for script in script_tags:
                try:
                    data = json.loads(script.string)
                    # Look for vehicle data in the JSON
                    vehicles_data = self._extract_vehicles_from_json(data)
                    if vehicles_data:
                        vehicles.extend(vehicles_data)
                except (json.JSONDecodeError, AttributeError):
                    continue

            # Fallback: try to parse HTML directly
            if not vehicles:
                vehicles = self._scrape_from_html(soup)

            print(f"Found {len(vehicles)} vehicles on {self.source_name}")

        except requests.RequestException as e:
            print(f"Error scraping {self.source_name}: {e}")

        return [self.normalize_vehicle_data(v) for v in vehicles]

    def _extract_vehicles_from_json(self, data) -> List[Dict]:
        """Extract vehicle data from JSON"""
        vehicles = []

        # Recursively search for vehicle-like data
        def search_dict(obj, path=""):
            if isinstance(obj, dict):
                # Check if this looks like a vehicle object
                if 'vin' in obj or ('make' in obj and 'model' in obj):
                    if obj.get('make', '').lower() == 'rivian' or 'rivian' in str(obj).lower():
                        vehicles.append({
                            'vin': obj.get('vin', ''),
                            'price': obj.get('price', obj.get('listPrice', 0)),
                            'mileage': obj.get('mileage', obj.get('odometer', 0)),
                            'year': obj.get('year', ''),
                            'model': obj.get('model', ''),
                            'trim': obj.get('trim', ''),
                            'location': obj.get('location', obj.get('city', '')),
                            'url': f"https://www.carvana.com/vehicle/{obj.get('stockNumber', '')}",
                            'color': obj.get('exteriorColor', ''),
                            'battery': obj.get('batterySize', ''),
                        })

                # Recurse into nested objects
                for key, value in obj.items():
                    search_dict(value, f"{path}.{key}")

            elif isinstance(obj, list):
                for item in obj:
                    search_dict(item, path)

        search_dict(data)
        return vehicles

    def _scrape_from_html(self, soup: BeautifulSoup) -> List[Dict]:
        """Fallback HTML scraping method"""
        vehicles = []

        # Look for vehicle cards/tiles
        vehicle_cards = soup.find_all(['div', 'article'], class_=re.compile(r'vehicle|car|result|inventory', re.I))

        for card in vehicle_cards:
            try:
                # Extract whatever data we can find
                text = card.get_text()
                if 'rivian' not in text.lower():
                    continue

                price_elem = card.find(text=re.compile(r'\$[\d,]+'))
                mileage_elem = card.find(text=re.compile(r'[\d,]+\s*(mi|miles)', re.I))

                vehicle = {
                    'price': price_elem.strip() if price_elem else '0',
                    'mileage': mileage_elem.strip() if mileage_elem else '0',
                    'url': self.search_url
                }

                vehicles.append(vehicle)

            except Exception:
                continue

        return vehicles
