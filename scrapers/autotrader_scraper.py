import requests
from bs4 import BeautifulSoup
from typing import List, Dict
from .base_scraper import BaseScraper
import json
import re

class AutoTraderScraper(BaseScraper):
    """Scraper for AutoTrader.com"""

    def __init__(self):
        super().__init__("AutoTrader")
        self.search_url = "https://www.autotrader.com/cars-for-sale/all-cars/rivian"
        self.api_url = "https://www.autotrader.com/rest/searchresults/base"

    def scrape(self) -> List[Dict]:
        """Scrape Rivian vehicles from AutoTrader"""
        print(f"Scraping {self.source_name}...")
        vehicles = []

        try:
            # Try API endpoint first
            vehicles = self._scrape_from_api()

            # If API fails, try web scraping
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
            params = {
                'makeCodeList': 'RIVIAN',
                'searchRadius': '0',  # Nationwide
                'zip': '10001',
                'marketExtension': 'true',
                'numRecords': '100',
                'sortBy': 'relevance',
                'firstRecord': '0'
            }

            headers = {
                **self.headers,
                'Accept': 'application/json',
            }

            response = requests.get(self.api_url, params=params, headers=headers, timeout=30)

            if response.status_code == 200:
                data = response.json()

                # Extract listings
                listings = []
                if isinstance(data, dict):
                    listings = (data.get('listings') or
                              data.get('results') or
                              data.get('data', {}).get('listings') or
                              [])

                for listing in listings:
                    if isinstance(listing, dict):
                        vehicle = {
                            'vin': listing.get('vin', ''),
                            'price': listing.get('pricingDetail', {}).get('primary', 0),
                            'mileage': listing.get('mileage', 0),
                            'year': listing.get('year', ''),
                            'model': listing.get('model', ''),
                            'trim': listing.get('trim', ''),
                            'location': f"{listing.get('city', '')}, {listing.get('state', '')}",
                            'url': f"https://www.autotrader.com{listing.get('vdpUrl', '')}",
                            'color': listing.get('exteriorColor', ''),
                        }
                        vehicles.append(vehicle)

        except Exception as e:
            print(f"AutoTrader API scraping failed: {e}")

        return vehicles

    def _scrape_from_web(self) -> List[Dict]:
        """Scrape from web page"""
        vehicles = []

        try:
            response = requests.get(self.search_url, headers=self.headers, timeout=30)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # Look for JSON data in script tags
            script_tags = soup.find_all('script', type='application/ld+json')
            for script in script_tags:
                try:
                    data = json.loads(script.string)
                    extracted = self._extract_vehicles_from_json(data)
                    if extracted:
                        vehicles.extend(extracted)
                except (json.JSONDecodeError, AttributeError):
                    continue

            # Also check for other script tags with data
            all_scripts = soup.find_all('script')
            for script in all_scripts:
                if script.string and 'listings' in script.string:
                    try:
                        # Try to extract JSON from JavaScript
                        matches = re.findall(r'(\{[^{}]*"vin"[^{}]*\})', script.string)
                        for match in matches:
                            try:
                                vehicle_data = json.loads(match)
                                if vehicle_data.get('vin'):
                                    vehicles.append(vehicle_data)
                            except json.JSONDecodeError:
                                continue
                    except Exception:
                        continue

            # Fallback: parse HTML structure
            if not vehicles:
                vehicle_cards = soup.find_all(['div', 'article'], attrs={'data-vin': True})
                for card in vehicle_cards:
                    try:
                        vin = card.get('data-vin', '')
                        price_elem = card.find(text=re.compile(r'\$[\d,]+'))
                        mileage_elem = card.find(text=re.compile(r'[\d,]+\s*mi', re.I))

                        vehicle = {
                            'vin': vin,
                            'price': price_elem.strip() if price_elem else '0',
                            'mileage': mileage_elem.strip() if mileage_elem else '0',
                            'url': self.search_url
                        }
                        vehicles.append(vehicle)

                    except Exception:
                        continue

        except Exception as e:
            print(f"AutoTrader web scraping failed: {e}")

        return vehicles

    def _extract_vehicles_from_json(self, data) -> List[Dict]:
        """Extract vehicles from JSON-LD or other JSON data"""
        vehicles = []

        if isinstance(data, dict):
            # Check if it's a vehicle listing
            if data.get('@type') == 'Car' or 'vin' in data:
                vehicle = {
                    'vin': data.get('vin', data.get('vehicleIdentificationNumber', '')),
                    'price': data.get('offers', {}).get('price', 0),
                    'mileage': data.get('mileageFromOdometer', {}).get('value', 0),
                    'year': data.get('vehicleModelDate', data.get('modelYear', '')),
                    'model': data.get('model', ''),
                    'url': data.get('url', self.search_url)
                }
                vehicles.append(vehicle)

            # Recurse
            for value in data.values():
                if isinstance(value, (dict, list)):
                    vehicles.extend(self._extract_vehicles_from_json(value))

        elif isinstance(data, list):
            for item in data:
                vehicles.extend(self._extract_vehicles_from_json(item))

        return vehicles
