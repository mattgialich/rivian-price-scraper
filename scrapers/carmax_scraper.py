import requests
from bs4 import BeautifulSoup
from typing import List, Dict
from .base_scraper import BaseScraper
import json
import re

class CarMaxScraper(BaseScraper):
    """Scraper for CarMax.com"""

    def __init__(self):
        super().__init__("CarMax")
        self.search_url = "https://www.carmax.com/cars/rivian"
        self.api_url = "https://www.carmax.com/car-search-api/search"

    def scrape(self) -> List[Dict]:
        """Scrape Rivian vehicles from CarMax"""
        print(f"Scraping {self.source_name}...")
        vehicles = []

        try:
            # Try API first
            vehicles = self._scrape_from_api()

            # Fallback to web scraping
            if not vehicles:
                vehicles = self._scrape_from_web()

            print(f"Found {len(vehicles)} vehicles on {self.source_name}")

        except requests.RequestException as e:
            print(f"Error scraping {self.source_name}: {e}")

        return [self.normalize_vehicle_data(v) for v in vehicles]

    def _scrape_from_api(self) -> List[Dict]:
        """Try to scrape from API"""
        vehicles = []

        try:
            # CarMax API structure
            params = {
                'make': 'rivian',
                'radius': 'all',
                'zip': '10001',
                'page': '1',
                'pageSize': '100',
                'sortBy': 'default'
            }

            headers = {
                **self.headers,
                'Accept': 'application/json',
                'Content-Type': 'application/json'
            }

            # Try GET request
            response = requests.get(self.api_url, params=params, headers=headers, timeout=30)

            if response.status_code == 200:
                data = response.json()

                # Extract vehicles from response
                results = []
                if isinstance(data, dict):
                    results = (data.get('results') or
                             data.get('vehicles') or
                             data.get('data') or
                             data.get('searchResults', {}).get('results') or
                             [])

                for result in results:
                    if isinstance(result, dict):
                        vehicle = {
                            'vin': result.get('vin', ''),
                            'price': result.get('price', result.get('onlinePrice', 0)),
                            'mileage': result.get('mileage', result.get('miles', 0)),
                            'year': result.get('year', result.get('modelYear', '')),
                            'model': result.get('model', ''),
                            'trim': result.get('trim', ''),
                            'location': result.get('location', result.get('storeCity', '')),
                            'url': f"https://www.carmax.com/car/{result.get('stockNumber', '')}",
                            'color': result.get('exteriorColor', ''),
                        }
                        vehicles.append(vehicle)

            # Also try POST request with JSON body (some APIs prefer this)
            if not vehicles:
                body = {
                    'make': ['rivian'],
                    'radius': 'all',
                    'zip': '10001'
                }
                response = requests.post(self.api_url, json=body, headers=headers, timeout=30)

                if response.status_code == 200:
                    data = response.json()
                    results = []
                    if isinstance(data, dict):
                        results = (data.get('results') or
                                 data.get('vehicles') or
                                 data.get('data') or
                                 [])

                    for result in results:
                        if isinstance(result, dict):
                            vehicle = {
                                'vin': result.get('vin', ''),
                                'price': result.get('price', 0),
                                'mileage': result.get('mileage', 0),
                                'year': result.get('year', ''),
                                'model': result.get('model', ''),
                                'trim': result.get('trim', ''),
                                'location': result.get('location', ''),
                                'url': f"https://www.carmax.com/car/{result.get('id', '')}",
                                'color': result.get('color', ''),
                            }
                            vehicles.append(vehicle)

        except Exception as e:
            print(f"CarMax API scraping failed: {e}")

        return vehicles

    def _scrape_from_web(self) -> List[Dict]:
        """Scrape from web page"""
        vehicles = []

        try:
            response = requests.get(self.search_url, headers=self.headers, timeout=30)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # Look for Next.js data
            next_data = soup.find('script', id='__NEXT_DATA__')
            if next_data:
                try:
                    data = json.loads(next_data.string)
                    extracted = self._extract_vehicles_from_json(data)
                    if extracted:
                        vehicles.extend(extracted)
                except (json.JSONDecodeError, AttributeError):
                    pass

            # Look for other JSON in script tags
            script_tags = soup.find_all('script', type='application/json')
            for script in script_tags:
                try:
                    data = json.loads(script.string)
                    extracted = self._extract_vehicles_from_json(data)
                    if extracted:
                        vehicles.extend(extracted)
                except (json.JSONDecodeError, AttributeError):
                    continue

            # Parse regular script tags
            all_scripts = soup.find_all('script')
            for script in all_scripts:
                if script.string and ('vin' in script.string.lower() or 'vehicle' in script.string.lower()):
                    try:
                        # Extract JSON objects
                        matches = re.findall(r'\{[^{}]*"vin"[^{}]*\}', script.string)
                        for match in matches:
                            try:
                                vehicle_data = json.loads(match)
                                if vehicle_data.get('vin'):
                                    vehicles.append(vehicle_data)
                            except json.JSONDecodeError:
                                continue
                    except Exception:
                        continue

            # HTML fallback
            if not vehicles:
                vehicle_cards = soup.find_all(['div', 'article', 'li'], class_=re.compile(r'vehicle|car|result', re.I))
                for card in vehicle_cards:
                    try:
                        text = card.get_text()
                        if 'rivian' not in text.lower():
                            continue

                        price_elem = card.find(text=re.compile(r'\$[\d,]+'))
                        mileage_elem = card.find(text=re.compile(r'[\d,]+\s*mi', re.I))

                        vehicle = {
                            'price': price_elem.strip() if price_elem else '0',
                            'mileage': mileage_elem.strip() if mileage_elem else '0',
                            'url': self.search_url
                        }
                        vehicles.append(vehicle)

                    except Exception:
                        continue

        except Exception as e:
            print(f"CarMax web scraping failed: {e}")

        return vehicles

    def _extract_vehicles_from_json(self, data) -> List[Dict]:
        """Recursively extract vehicles from JSON"""
        vehicles = []

        def search_dict(obj):
            if isinstance(obj, dict):
                if 'vin' in obj and obj.get('vin'):
                    vehicle = {
                        'vin': obj.get('vin', ''),
                        'price': obj.get('price', obj.get('onlinePrice', 0)),
                        'mileage': obj.get('mileage', obj.get('miles', 0)),
                        'year': obj.get('year', obj.get('modelYear', '')),
                        'model': obj.get('model', ''),
                        'trim': obj.get('trim', ''),
                        'location': obj.get('location', ''),
                        'url': obj.get('url', self.search_url),
                        'color': obj.get('exteriorColor', obj.get('color', '')),
                    }
                    vehicles.append(vehicle)

                for value in obj.values():
                    search_dict(value)

            elif isinstance(obj, list):
                for item in obj:
                    search_dict(item)

        search_dict(data)
        return vehicles
