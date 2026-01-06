# Rivian Price Scraper

A comprehensive web scraper to find the cheapest Rivian vehicles across multiple platforms. This tool automatically searches Carvana, Rivian Used, AutoTrader, and CarMax to find the best deals on Rivian R1T and R1S vehicles.

## Features

- 🚗 Searches across 4 major platforms simultaneously
- 💰 Automatically finds and ranks the cheapest vehicles (default: 20)
- 📊 Exports detailed data to CSV format
- 🎯 Includes VIN, mileage, price, location, and more
- 🔄 Demo mode for testing without live scraping
- ⚡ Parallel scraping for faster results
- 🤖 Optional Selenium support for JavaScript-heavy sites
- 🔍 Automatic deduplication and sorting by lowest price

## Supported Platforms

- **Carvana** - carvana.com
- **Rivian Used** - Official Rivian pre-owned
- **AutoTrader** - autotrader.com
- **CarMax** - carmax.com

## Installation

### Requirements
- Python 3.7 or higher
- pip package manager

### Setup

1. Clone or download this repository
2. Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

### Live Scraping Mode

To scrape live data from all platforms:

```bash
python main.py
```

**Note:** Web scraping can be unreliable due to:
- Website structure changes
- Rate limiting or anti-bot measures
- Network restrictions
- Dynamic content loading (JavaScript)

For production environments, consider:
- Using official APIs where available
- Implementing delays between requests
- Using Selenium for JavaScript-heavy sites
- Running from unrestricted network environments

### Demo Mode (Recommended for Testing)

To test the scraper with sample data:

```bash
python main.py --demo
```

This will use realistic sample data to demonstrate the output format without making actual web requests.

### Advanced Options

**Find a specific number of vehicles:**
```bash
python main.py --demo --top 10  # Find cheapest 10 vehicles
python main.py --top 50          # Find cheapest 50 vehicles (live scraping)
```

**Use Selenium for better JavaScript support:**
```bash
python main.py --selenium
```
Note: Requires Chrome/Chromium browser to be installed.

**Scrape sequentially instead of in parallel:**
```bash
python main.py --sequential
```

**View all options:**
```bash
python main.py --help
```

## Output

The scraper generates a timestamped CSV file (e.g., `cheapest_rivians_20260106_164500.csv`) containing:

| Column | Description |
|--------|-------------|
| **price** | Vehicle price (formatted) |
| **mileage** | Odometer reading in miles |
| **year** | Model year |
| **model** | R1T or R1S |
| **trim** | Trim level (Adventure, Explore, etc.) |
| **vin** | Vehicle Identification Number |
| **location** | City and state |
| **source** | Platform where vehicle was found |
| **url** | Direct link to listing |
| **color** | Exterior color |
| **battery** | Battery pack size |
| **drive_type** | Drive configuration |

### Sample Output

```
================================================================================
                            CHEAPEST RIVIAN VEHICLES
================================================================================

1. $57,800.00 - 2022 Rivian R1T Explore
   Mileage: 31,234 miles
   Source: AutoTrader
   Location: Phoenix, AZ
   VIN: 7FCVBBB27PE000138
   URL: https://www.autotrader.com/cars-for-sale/...

2. $58,900.00 - 2022 Rivian R1T Explore
   Mileage: 28,765 miles
   Source: AutoTrader
   Location: Miami, FL
   ...
```

## Project Structure

```
rivian-price-scraper/
├── main.py                    # Main entry point
├── demo_data.py              # Sample data for demo mode
├── requirements.txt          # Python dependencies
├── scrapers/                 # Scraper modules
│   ├── __init__.py
│   ├── base_scraper.py       # Base class for all scrapers
│   ├── carvana_scraper.py    # Carvana scraper
│   ├── rivian_used_scraper.py # Rivian Used scraper
│   ├── autotrader_scraper.py  # AutoTrader scraper
│   └── carmax_scraper.py     # CarMax scraper
└── README.md
```

## How It Works

1. **Scraping**: Each platform scraper attempts to extract vehicle data using:
   - API endpoints (where available)
   - JSON data embedded in pages
   - HTML parsing as fallback

2. **Data Normalization**: All vehicle data is standardized to a common format

3. **Filtering**: Invalid entries (missing price, $0 price) are removed

4. **Sorting**: Vehicles are sorted by price in ascending order

5. **Export**: Top 20 cheapest vehicles are exported to CSV

## Limitations

- Web scraping depends on website structure (which can change)
- Some sites may block automated requests
- JavaScript-rendered content may not be accessible
- Rate limiting may occur with frequent requests
- Real-time inventory may differ from scraped data

## Extending the Scraper

To add a new platform:

1. Create a new scraper in `scrapers/` inheriting from `BaseScraper`
2. Implement the `scrape()` method
3. Import and add to the scrapers list in `main.py`

Example:

```python
from .base_scraper import BaseScraper

class NewSiteScraper(BaseScraper):
    def __init__(self):
        super().__init__("NewSite")
        self.search_url = "https://example.com/rivian"

    def scrape(self):
        # Your scraping logic here
        return vehicles
```

## Legal and Ethical Considerations

- Always review and comply with websites' Terms of Service
- Respect robots.txt files
- Implement rate limiting to avoid overwhelming servers
- Consider using official APIs where available
- This tool is for educational and personal use only

## Troubleshooting

**No vehicles found:**
- Try demo mode first: `python main.py --demo`
- Check your internet connection
- Websites may be blocking requests
- Site structure may have changed

**Import errors:**
- Ensure all dependencies are installed: `pip install -r requirements.txt`
- Verify Python version: `python --version` (3.7+)

**Network errors:**
- Some networks block web scraping
- Try from a different network
- Consider using proxies or VPNs (with permission)

## License

This project is for educational purposes. Please use responsibly and in compliance with applicable laws and website terms of service.
