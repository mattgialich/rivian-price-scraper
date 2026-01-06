from abc import ABC, abstractmethod
from typing import List, Dict
import time
import random

class BaseScraper(ABC):
    """Base class for all scrapers"""

    def __init__(self, source_name: str):
        self.source_name = source_name
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }

    @abstractmethod
    def scrape(self) -> List[Dict]:
        """Scrape vehicles from the platform"""
        pass

    def sleep_random(self, min_seconds: float = 1.0, max_seconds: float = 3.0):
        """Sleep for a random amount of time to avoid rate limiting"""
        time.sleep(random.uniform(min_seconds, max_seconds))

    def normalize_vehicle_data(self, data: Dict) -> Dict:
        """Normalize vehicle data to a consistent format"""
        return {
            'vin': data.get('vin', ''),
            'price': self._parse_price(data.get('price', 0)),
            'mileage': self._parse_mileage(data.get('mileage', 0)),
            'year': data.get('year', ''),
            'make': 'Rivian',
            'model': data.get('model', ''),
            'trim': data.get('trim', ''),
            'location': data.get('location', ''),
            'url': data.get('url', ''),
            'source': self.source_name,
            'color': data.get('color', ''),
            'battery': data.get('battery', ''),
            'drive_type': data.get('drive_type', '')
        }

    def _parse_price(self, price) -> float:
        """Parse price to float"""
        if isinstance(price, (int, float)):
            return float(price)
        if isinstance(price, str):
            # Remove $, commas, and other non-numeric characters
            price = price.replace('$', '').replace(',', '').strip()
            try:
                return float(price)
            except ValueError:
                return 0.0
        return 0.0

    def _parse_mileage(self, mileage) -> int:
        """Parse mileage to int"""
        if isinstance(mileage, int):
            return mileage
        if isinstance(mileage, str):
            # Remove commas and extract numbers
            mileage = mileage.replace(',', '').replace('mi', '').replace('miles', '').strip()
            try:
                return int(float(mileage))
            except ValueError:
                return 0
        return 0
