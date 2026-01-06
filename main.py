#!/usr/bin/env python3
"""
Rivian Price Scraper - Improved Version
Scrapes multiple platforms to find the cheapest Rivian vehicles
"""

import pandas as pd
from typing import List, Dict
import sys
import argparse
from datetime import datetime
import concurrent.futures

# Try importing Selenium scrapers
try:
    from scrapers.selenium_scraper import SeleniumScraper
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False
    print("⚠ Selenium not available. Install with: pip install selenium webdriver-manager")

from scrapers.carvana_scraper_enhanced import CarvanaScraper
from scrapers import (
    RivianUsedScraper,
    AutoTraderScraper,
    CarMaxScraper
)
from demo_data import get_demo_vehicles


def scrape_all_platforms(use_selenium: bool = False, parallel: bool = True) -> List[Dict]:
    """Scrape all platforms and combine results"""
    all_vehicles = []

    # Initialize all scrapers
    scrapers = [
        CarvanaScraper(use_selenium=use_selenium),
        RivianUsedScraper(),
        AutoTraderScraper(),
        CarMaxScraper()
    ]

    if parallel and len(scrapers) > 1:
        # Scrape in parallel for better performance
        print("Scraping platforms in parallel...")
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            future_to_scraper = {executor.submit(scraper.scrape): scraper for scraper in scrapers}

            for future in concurrent.futures.as_completed(future_to_scraper):
                scraper = future_to_scraper[future]
                try:
                    vehicles = future.result()
                    all_vehicles.extend(vehicles)
                    print(f"✓ {scraper.source_name}: {len(vehicles)} vehicles found")
                except Exception as e:
                    print(f"✗ {scraper.source_name}: Error - {e}")
    else:
        # Scrape sequentially
        print("Scraping platforms...")
        for scraper in scrapers:
            try:
                vehicles = scraper.scrape()
                all_vehicles.extend(vehicles)
                print(f"✓ {scraper.source_name}: {len(vehicles)} vehicles found")
            except Exception as e:
                print(f"✗ {scraper.source_name}: Error - {e}")

    return all_vehicles


def filter_and_sort_vehicles(vehicles: List[Dict], top_n: int = 20) -> List[Dict]:
    """Filter out invalid entries and sort by price"""

    # Filter out vehicles without valid price or with price of 0
    valid_vehicles = [v for v in vehicles if v.get('price', 0) > 0]

    print(f"\nFiltering: {len(valid_vehicles)} valid vehicles (with price > $0)")

    # Remove duplicates based on VIN
    seen_vins = set()
    unique_vehicles = []

    for vehicle in valid_vehicles:
        vin = vehicle.get('vin', '')
        if vin and vin in seen_vins:
            continue
        if vin:
            seen_vins.add(vin)
        unique_vehicles.append(vehicle)

    print(f"After deduplication: {len(unique_vehicles)} unique vehicles")

    # Sort by price (ascending - cheapest first)
    sorted_vehicles = sorted(unique_vehicles, key=lambda x: x.get('price', float('inf')))

    # Return top N cheapest
    result = sorted_vehicles[:top_n]
    print(f"Returning top {len(result)} cheapest vehicles")

    return result


def export_to_csv(vehicles: List[Dict], filename: str = 'cheapest_rivians.csv'):
    """Export vehicles to CSV file"""

    if not vehicles:
        print("No vehicles to export!")
        return

    # Convert to DataFrame
    df = pd.DataFrame(vehicles)

    # Reorder columns for better readability
    column_order = [
        'price', 'mileage', 'year', 'model', 'trim',
        'vin', 'location', 'source', 'url',
        'color', 'battery', 'drive_type'
    ]

    # Only include columns that exist
    existing_columns = [col for col in column_order if col in df.columns]
    df = df[existing_columns]

    # Format price and mileage
    df['price'] = df['price'].apply(lambda x: f"${x:,.2f}" if x > 0 else "N/A")
    df['mileage'] = df['mileage'].apply(lambda x: f"{x:,}" if x > 0 else "N/A")

    # Export to CSV
    df.to_csv(filename, index=False)
    print(f"\n✓ Exported {len(vehicles)} vehicles to {filename}")


def print_summary(vehicles: List[Dict], num_to_show: int = None):
    """Print a summary of the results"""
    if not vehicles:
        print("\nNo vehicles found!")
        return

    if num_to_show is None:
        num_to_show = len(vehicles)

    print("\n" + "=" * 80)
    print(f"{'CHEAPEST RIVIAN VEHICLES':^80}")
    print(f"{'Showing cheapest {0} of {1} found':^80}".format(min(num_to_show, len(vehicles)), len(vehicles)))
    print("=" * 80)

    for i, vehicle in enumerate(vehicles[:num_to_show], 1):
        price = vehicle.get('price', 0)
        mileage = vehicle.get('mileage', 0)
        year = vehicle.get('year', 'N/A')
        model = vehicle.get('model', 'Unknown')
        trim = vehicle.get('trim', '')
        source = vehicle.get('source', 'Unknown')

        print(f"\n{i}. ${price:,.2f} - {year} Rivian {model} {trim}")
        print(f"   Mileage: {mileage:,} miles")
        print(f"   Source: {source}")
        if vehicle.get('location'):
            print(f"   Location: {vehicle.get('location')}")
        if vehicle.get('vin'):
            print(f"   VIN: {vehicle.get('vin')}")
        if vehicle.get('url'):
            print(f"   URL: {vehicle.get('url')}")

    if len(vehicles) > num_to_show:
        print(f"\n... and {len(vehicles) - num_to_show} more vehicles (see CSV file for complete list)")

    print("\n" + "=" * 80)


def main():
    """Main execution function"""
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Scrape Rivian prices from multiple platforms')
    parser.add_argument('--demo', action='store_true',
                       help='Run in demo mode with sample data (useful for testing)')
    parser.add_argument('--selenium', action='store_true',
                       help='Use Selenium for JavaScript-heavy sites (slower but more reliable)')
    parser.add_argument('--top', type=int, default=20,
                       help='Number of cheapest vehicles to find (default: 20)')
    parser.add_argument('--sequential', action='store_true',
                       help='Scrape platforms sequentially instead of in parallel')
    args = parser.parse_args()

    print("=" * 80)
    print(f"{'RIVIAN PRICE SCRAPER':^80}")
    print(f"{'Finding the cheapest Rivian vehicles across multiple platforms':^80}")
    print("=" * 80)

    if args.demo:
        print(f"{'*** DEMO MODE - Using Sample Data ***':^80}")

    if args.selenium and SELENIUM_AVAILABLE:
        print(f"{'Using Selenium for enhanced scraping':^80}")
    elif args.selenium and not SELENIUM_AVAILABLE:
        print("⚠ Selenium requested but not available. Using standard scraping.")

    print()

    # Scrape all platforms or use demo data
    if args.demo:
        print("Loading demo data...")
        all_vehicles = get_demo_vehicles()
        print(f"✓ Loaded {len(all_vehicles)} demo vehicles")
    else:
        all_vehicles = scrape_all_platforms(
            use_selenium=args.selenium and SELENIUM_AVAILABLE,
            parallel=not args.sequential
        )

    print(f"\nTotal vehicles found: {len(all_vehicles)}")

    # Filter and sort
    top_vehicles = filter_and_sort_vehicles(all_vehicles, top_n=args.top)

    if not top_vehicles:
        print("\n⚠ No valid vehicles found. This could be due to:")
        print("  - Website structure changes")
        print("  - Rate limiting or blocking")
        print("  - No Rivian vehicles currently listed")
        print("  - Network restrictions")
        print("\nTry running in demo mode to see expected output:")
        print("  python main_improved.py --demo")
        print("\nOr try with Selenium for better JavaScript support:")
        print("  python main_improved.py --selenium")
        sys.exit(1)

    # Print summary (show all vehicles found)
    print_summary(top_vehicles, num_to_show=len(top_vehicles))

    # Export to CSV
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"cheapest_rivians_{timestamp}.csv"
    export_to_csv(top_vehicles, filename)

    print(f"\n✓ Done! Found {len(top_vehicles)} vehicles.")
    print(f"✓ Full details saved to: {filename}")


if __name__ == "__main__":
    main()
