"""
Create ZIP code to County and City mappings from existing data
"""

import pandas as pd
import os

print("="*80)
print("CREATING ZIP CODE MAPPINGS")
print("="*80)

# Read existing zip analysis to extract geographic info
zip_analysis_file = '../Output/zip_analysis/zip_analysis_results.csv'
print(f"Reading existing zip analysis: {zip_analysis_file}")

zip_df = pd.read_csv(zip_analysis_file)
print(f"Loaded {len(zip_df)} zip codes")

# Create ZIP to County mapping
print("\nCreating ZIP to County mapping...")
zip_to_county = zip_df[['Zip', 'County', 'State', 'Metro']].copy()
zip_to_county = zip_to_county.rename(columns={'Zip': 'ZIP'})
zip_to_county = zip_to_county.drop_duplicates(subset=['ZIP', 'County', 'State'])

# Handle zip codes that span multiple counties (keep all)
zip_to_county_file = '../Data/mappings/zip_to_county.csv'
zip_to_county.to_csv(zip_to_county_file, index=False)
print(f"  Saved to {zip_to_county_file}")
print(f"  Total mappings: {len(zip_to_county)}")
print(f"  Unique ZIPs: {len(zip_to_county['ZIP'].unique())}")
print(f"  Unique Counties: {len(zip_to_county['County'].unique())}")

# Create ZIP to City mapping
print("\nCreating ZIP to City mapping...")
zip_to_city = zip_df[['Zip', 'City', 'State', 'County', 'Metro']].copy()
zip_to_city = zip_to_city.rename(columns={'Zip': 'ZIP'})
zip_to_city = zip_to_city.drop_duplicates(subset=['ZIP', 'City', 'State'])

zip_to_city_file = '../Data/mappings/zip_to_city.csv'
zip_to_city.to_csv(zip_to_city_file, index=False)
print(f"  Saved to {zip_to_city_file}")
print(f"  Total mappings: {len(zip_to_city)}")
print(f"  Unique ZIPs: {len(zip_to_city['ZIP'].unique())}")
print(f"  Unique Cities: {len(zip_to_city['City'].unique())}")

# Create primary county mapping (for zip codes in multiple counties, use first)
print("\nCreating primary county mapping (one county per ZIP)...")
zip_primary_county = zip_to_county.groupby('ZIP').first().reset_index()
zip_primary_county_file = '../Data/mappings/zip_primary_county.csv'
zip_primary_county.to_csv(zip_primary_county_file, index=False)
print(f"  Saved to {zip_primary_county_file}")
print(f"  Unique ZIPs with primary county: {len(zip_primary_county)}")

print("\n" + "="*80)
print("MAPPING FILES CREATED")
print("="*80)
