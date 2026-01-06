#!/usr/bin/env python3
"""
Rivian Price Scraper
Scrapes multiple platforms to find the cheapest Rivian vehicles
"""

import pandas as pd
from typing import List, Dict
import sys
import argparse
from datetime import datetime

from scrapers import (
    CarvanaScraper,
    RivianUsedScraper,
    AutoTraderScraper,
    CarMaxScraper
)
from demo_data import get_demo_vehicles


def scrape_all_platforms() -> List[Dict]:
    """Scrape all platforms and combine results"""
    all_vehicles = []

    # Initialize all scrapers
    scrapers = [
        CarvanaScraper(),
        RivianUsedScraper(),
        AutoTraderScraper(),
        CarMaxScraper()
    ]

    # Scrape each platform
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

    # Sort by price (ascending)
    sorted_vehicles = sorted(valid_vehicles, key=lambda x: x.get('price', float('inf')))

    # Return top N cheapest
    return sorted_vehicles[:top_n]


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


def print_summary(vehicles: List[Dict]):
    """Print a summary of the results"""
    if not vehicles:
        print("\nNo vehicles found!")
        return

    print("\n" + "=" * 80)
    print(f"{'CHEAPEST RIVIAN VEHICLES':^80}")
    print("=" * 80)

    for i, vehicle in enumerate(vehicles[:20], 1):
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

    print("\n" + "=" * 80)


def main():
    """Main execution function"""
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Scrape Rivian prices from multiple platforms')
    parser.add_argument('--demo', action='store_true',
                       help='Run in demo mode with sample data (useful for testing)')
    args = parser.parse_args()

    print("=" * 80)
    print(f"{'RIVIAN PRICE SCRAPER':^80}")
    print(f"{'Finding the cheapest Rivian vehicles across multiple platforms':^80}")
    print("=" * 80)

    if args.demo:
        print(f"{'*** DEMO MODE - Using Sample Data ***':^80}")

    print()

    # Scrape all platforms or use demo data
    if args.demo:
        print("Loading demo data...")
        all_vehicles = get_demo_vehicles()
        print(f"✓ Loaded {len(all_vehicles)} demo vehicles")
    else:
        print("Scraping platforms...")
        all_vehicles = scrape_all_platforms()

    print(f"\nTotal vehicles found: {len(all_vehicles)}")

    # Filter and sort
    top_20 = filter_and_sort_vehicles(all_vehicles, top_n=20)

    if not top_20:
        print("\n⚠ No valid vehicles found. This could be due to:")
        print("  - Website structure changes")
        print("  - Rate limiting or blocking")
        print("  - No Rivian vehicles currently listed")
        print("\nNote: Web scraping can be unreliable as websites frequently change.")
        print("For production use, consider using official APIs where available.")
        sys.exit(1)

    # Print summary
    print_summary(top_20)

    # Export to CSV
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"cheapest_rivians_{timestamp}.csv"
    export_to_csv(top_20, filename)

    print(f"\n✓ Done! Check {filename} for full details.")


if __name__ == "__main__":
    main()
