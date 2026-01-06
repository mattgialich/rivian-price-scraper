import requests
from bs4 import BeautifulSoup
from typing import List, Dict
from .base_scraper import BaseScraper
from .selenium_scraper import SeleniumScraper
import json
import re
import time

class CarvanaScraper(BaseScraper):
    """Enhanced scraper for Carvana.com"""

    def __init__(self, use_selenium: bool = False):
        super().__init__("Carvana")
        self.use_selenium = use_selenium
        # Carvana's actual search API endpoint
        self.api_url = "https://www.carvana.com/api/vehicle/search/results"
        self.search_url = "https://www.carvana.com/cars/rivian"

    def scrape(self) -> List[Dict]:
        """Scrape Rivian vehicles from Carvana"""
        print(f"Scraping {self.source_name}...")
        vehicles = []

        try:
            # Try API first
            vehicles = self._scrape_from_api()

            # If API fails, try Selenium
            if not vehicles and self.use_selenium:
                vehicles = self._scrape_with_selenium()

            # Last resort: basic requests
            if not vehicles:
                vehicles = self._scrape_from_web()

            print(f"Found {len(vehicles)} vehicles on {self.source_name}")

        except Exception as e:
            print(f"Error scraping {self.source_name}: {e}")

        return [self.normalize_vehicle_data(v) for v in vehicles]

    def _scrape_from_api(self) -> List[Dict]:
        """Try to scrape from Carvana's API"""
        vehicles = []

        try:
            # Carvana API request payload
            payload = {
                "make": ["RIVIAN"],
                "page": 1,
                "resultsPerPage": 100,
                "sortBy": "price",
                "sortDirection": "ASC"
            }

            headers = {
                **self.headers,
                'Accept': 'application/json',
                'Content-Type': 'application/json',
                'Origin': 'https://www.carvana.com',
                'Referer': self.search_url
            }

            response = requests.post(self.api_url, json=payload, headers=headers, timeout=30)

            if response.status_code == 200:
                data = response.json()

                results = data.get('results', [])
                inventory = data.get('inventory', [])
                vehicle_list = results or inventory

                for vehicle in vehicle_list:
                    if isinstance(vehicle, dict):
                        vehicles.append({
                            'vin': vehicle.get('vin', ''),
                            'price': vehicle.get('price', vehicle.get('displayPrice', 0)),
                            'mileage': vehicle.get('mileage', vehicle.get('displayMileage', 0)),
                            'year': vehicle.get('year', ''),
                            'model': vehicle.get('model', ''),
                            'trim': vehicle.get('trim', ''),
                            'location': f"{vehicle.get('city', '')}, {vehicle.get('state', '')}",
                            'url': f"https://www.carvana.com/vehicle/{vehicle.get('id', '')}",
                            'color': vehicle.get('exteriorColor', ''),
                        })

        except Exception as e:
            print(f"  API method failed: {e}")

        return vehicles

    def _scrape_with_selenium(self) -> List[Dict]:
        """Use Selenium to scrape the page"""
        vehicles = []

        try:
            with SeleniumScraper(headless=True) as scraper:
                html = scraper.get_page(self.search_url, wait_seconds=8)

                if html:
                    soup = BeautifulSoup(html, 'html.parser')

                    # Extract from script tags
                    script_tags = soup.find_all('script')
                    for script in script_tags:
                        if script.string and 'vehicle' in script.string.lower():
                            vehicles.extend(self._extract_from_script(script.string))

        except Exception as e:
            print(f"  Selenium method failed: {e}")

        return vehicles

    def _scrape_from_web(self) -> List[Dict]:
        """Basic web scraping"""
        vehicles = []

        try:
            response = requests.get(self.search_url, headers=self.headers, timeout=30)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            script_tags = soup.find_all('script')
            for script in script_tags:
                if script.string:
                    vehicles.extend(self._extract_from_script(script.string))

        except Exception as e:
            print(f"  Web scraping failed: {e}")

        return vehicles

    def _extract_from_script(self, script_content: str) -> List[Dict]:
        """Extract vehicle data from script content"""
        vehicles = []

        # Look for JSON data in the script
        try:
            # Find JSON objects that look like vehicle data
            json_matches = re.findall(r'\{[^{}]*"vin"[^{}]*\}', script_content)

            for match in json_matches:
                try:
                    vehicle_data = json.loads(match)
                    if vehicle_data.get('vin'):
                        vehicles.append(vehicle_data)
                except json.JSONDecodeError:
                    continue

        except Exception:
            pass

        return vehicles
