"""
Acquire County-Level Unemployment Data from BLS LAUS
Maps unemployment rates to ZIP codes via county mapping
"""

import pandas as pd
import numpy as np
import os
import sys
import json
import time
import requests

# Paths
DATA_DIR = '../Data'
MAPPING_DIR = f'{DATA_DIR}/mappings'
OUTPUT_DIR = f'{DATA_DIR}/unemployment'
os.makedirs(OUTPUT_DIR, exist_ok=True)

print("="*80)
print("BLS COUNTY UNEMPLOYMENT DATA ACQUISITION")
print("="*80)

# BLS API settings
BLS_API_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
MAX_SERIES_PER_REQUEST = 25  # BLS limit without registration
RATE_LIMIT_DELAY = 2  # seconds between requests

# Load county FIPS codes
print("\nStep 1: Loading county FIPS codes...")
fips_df = pd.read_csv(f'{MAPPING_DIR}/county_fips.csv')
# Filter to only county-level (5-digit FIPS, not state or national)
fips_df = fips_df[fips_df['fips'].astype(str).str.len() >= 4].copy()
fips_df = fips_df[fips_df['state'].notna()].copy()
fips_df['fips'] = fips_df['fips'].astype(str).str.zfill(5)
print(f"  Loaded {len(fips_df)} county FIPS codes")

# Standardize county names for matching
def standardize_county(county):
    if pd.isna(county):
        return ''
    county = str(county).lower().strip()
    # Remove common suffixes for matching
    for suffix in [' county', ' parish', ' borough', ' census area', ' municipality', ' city and borough', ' city']:
        county = county.replace(suffix, '')
    return county

fips_df['county_std'] = fips_df['name'].apply(standardize_county)

# Load ZIP to county mapping
print("\nStep 2: Loading ZIP to county mapping...")
zip_county = pd.read_csv(f'{MAPPING_DIR}/zip_primary_county.csv')
zip_county['county_std'] = zip_county['County'].apply(standardize_county)
print(f"  Loaded {len(zip_county)} ZIP-to-county mappings")

# Get unique counties from our ZIP mapping
unique_counties = zip_county[['County', 'State', 'county_std']].drop_duplicates()
print(f"  Unique counties in our data: {len(unique_counties)}")

# Match counties to FIPS codes
print("\nStep 3: Matching counties to FIPS codes...")
county_fips_match = unique_counties.merge(
    fips_df[['fips', 'county_std', 'state']].rename(columns={'state': 'State_FIPS'}),
    on='county_std',
    how='left'
)

# Filter to matching states
county_fips_match = county_fips_match[
    county_fips_match['State'] == county_fips_match['State_FIPS']
].copy()

matched = county_fips_match['fips'].notna().sum()
print(f"  Matched {matched} of {len(unique_counties)} counties ({100*matched/len(unique_counties):.1f}%)")

# Handle unmatched counties with fuzzy matching for common variations
unmatched = unique_counties[~unique_counties['county_std'].isin(county_fips_match['county_std'])]
if len(unmatched) > 0:
    print(f"  Note: {len(unmatched)} counties unmatched (will be marked as 'no data')")

# Create BLS series IDs for matched counties
# Format: LAUCN + 5-digit FIPS + 0000000003 (unemployment rate)
county_fips_match = county_fips_match.dropna(subset=['fips'])
county_fips_match['bls_series'] = 'LAUCN' + county_fips_match['fips'].str.zfill(5) + '0000000003'

print(f"\nStep 4: Querying BLS API for {len(county_fips_match)} counties...")
print(f"  (This may take a few minutes due to rate limiting)")

# Query BLS API in batches
all_series = county_fips_match['bls_series'].tolist()
unemployment_data = {}
batch_num = 0
total_batches = (len(all_series) + MAX_SERIES_PER_REQUEST - 1) // MAX_SERIES_PER_REQUEST

for i in range(0, len(all_series), MAX_SERIES_PER_REQUEST):
    batch = all_series[i:i + MAX_SERIES_PER_REQUEST]
    batch_num += 1
    
    if batch_num % 10 == 1:
        print(f"  Processing batch {batch_num}/{total_batches}...")
    
    payload = {
        "seriesid": batch,
        "startyear": "2024",
        "endyear": "2024"
    }
    
    try:
        response = requests.post(
            BLS_API_URL,
            headers={"Content-Type": "application/json"},
            json=payload
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 'REQUEST_SUCCEEDED':
                for series in data.get('Results', {}).get('series', []):
                    series_id = series.get('seriesID')
                    series_data = series.get('data', [])
                    
                    # Get most recent annual average or latest month
                    if series_data:
                        # Try to get annual average first, otherwise use latest month
                        annual = [d for d in series_data if d.get('period') == 'M13']
                        if annual:
                            unemployment_data[series_id] = float(annual[0]['value'])
                        else:
                            # Use latest month
                            latest = series_data[0]
                            unemployment_data[series_id] = float(latest['value'])
            else:
                print(f"  Warning: Batch {batch_num} failed - {data.get('message', 'Unknown error')}")
        else:
            print(f"  Warning: Batch {batch_num} returned status {response.status_code}")
            
    except Exception as e:
        print(f"  Error in batch {batch_num}: {str(e)}")
    
    # Rate limit
    time.sleep(RATE_LIMIT_DELAY)

print(f"\n  Retrieved data for {len(unemployment_data)} counties")

# Map unemployment data back to counties
print("\nStep 5: Mapping unemployment data to counties...")
county_fips_match['Unemployment_Rate_%'] = county_fips_match['bls_series'].map(unemployment_data)

# Get national unemployment rate for comparison
print("  Getting national unemployment rate...")
national_payload = {
    "seriesid": ["LNS14000000"],  # National unemployment rate
    "startyear": "2024",
    "endyear": "2024"
}
try:
    response = requests.post(
        BLS_API_URL,
        headers={"Content-Type": "application/json"},
        json=national_payload
    )
    if response.status_code == 200:
        data = response.json()
        if data.get('status') == 'REQUEST_SUCCEEDED':
            series_data = data.get('Results', {}).get('series', [{}])[0].get('data', [])
            if series_data:
                national_rate = float(series_data[0]['value'])
                print(f"  National unemployment rate: {national_rate}%")
except Exception as e:
    national_rate = 4.1  # Fallback
    print(f"  Warning: Could not get national rate, using {national_rate}%")

# Create county unemployment summary
county_unemp = county_fips_match[['County', 'State', 'fips', 'Unemployment_Rate_%']].copy()
county_unemp['National_Rate'] = national_rate
county_unemp['Unemployment_vs_National'] = county_unemp.apply(
    lambda row: 'below' if row['Unemployment_Rate_%'] < national_rate 
    else ('above' if row['Unemployment_Rate_%'] > national_rate else 'at')
    if pd.notna(row['Unemployment_Rate_%']) else 'no data',
    axis=1
)

# Save county unemployment data
county_unemp_file = f'{OUTPUT_DIR}/county_unemployment_rates.csv'
county_unemp.to_csv(county_unemp_file, index=False)
print(f"\n  Saved county unemployment data: {county_unemp_file}")

# Map to ZIP codes
print("\nStep 6: Mapping unemployment data to ZIP codes...")
zip_unemp = zip_county.merge(
    county_unemp[['County', 'State', 'Unemployment_Rate_%', 'Unemployment_vs_National']],
    on=['County', 'State'],
    how='left'
)

# Save ZIP unemployment data
zip_unemp_file = f'{OUTPUT_DIR}/zip_unemployment_data.csv'
zip_unemp[['ZIP', 'County', 'State', 'Unemployment_Rate_%', 'Unemployment_vs_National']].to_csv(
    zip_unemp_file, index=False
)
print(f"  Saved ZIP unemployment data: {zip_unemp_file}")

# Update master file
print("\nStep 7: Updating master ZIP data file...")
master_file = f'{DATA_DIR}/master_zip_data.csv'
if os.path.exists(master_file):
    master_df = pd.read_csv(master_file)
    
    # Ensure ZIP is string for matching
    master_df['ZIP'] = master_df['ZIP'].astype(str).str.zfill(5)
    zip_unemp['ZIP'] = zip_unemp['ZIP'].astype(str).str.zfill(5)
    
    # Update unemployment columns
    master_df['National_Unemployment_Rate_%'] = national_rate
    
    # Merge county unemployment
    unemp_cols = zip_unemp[['ZIP', 'Unemployment_Rate_%', 'Unemployment_vs_National']].copy()
    unemp_cols = unemp_cols.rename(columns={'Unemployment_Rate_%': 'County_Unemployment_Rate_%'})
    
    # Remove old columns if they exist and have no data
    if 'County_Unemployment_Rate_%' in master_df.columns:
        master_df = master_df.drop(columns=['County_Unemployment_Rate_%'])
    if 'Unemployment_vs_National' in master_df.columns:
        master_df = master_df.drop(columns=['Unemployment_vs_National'])
    
    master_df = master_df.merge(unemp_cols, on='ZIP', how='left')
    
    # Fill missing with 'no data'
    master_df['Unemployment_vs_National'] = master_df['Unemployment_vs_National'].fillna('no data')
    
    master_df.to_csv(master_file, index=False)
    print(f"  Updated master file: {master_file}")
    
    # Summary stats
    has_unemp = master_df['County_Unemployment_Rate_%'].notna().sum()
    print(f"\n  ZIP codes with unemployment data: {has_unemp} ({100*has_unemp/len(master_df):.1f}%)")

print("\n" + "="*80)
print("UNEMPLOYMENT DATA SUMMARY")
print("="*80)
print(f"National unemployment rate: {national_rate}%")
print(f"\nUnemployment vs National distribution:")
print(zip_unemp['Unemployment_vs_National'].value_counts())

if 'Unemployment_Rate_%' in zip_unemp.columns:
    stats = zip_unemp['Unemployment_Rate_%'].describe()
    print(f"\nCounty unemployment rate statistics:")
    print(f"  Mean: {stats['mean']:.1f}%")
    print(f"  Median: {stats['50%']:.1f}%")
    print(f"  Min: {stats['min']:.1f}%")
    print(f"  Max: {stats['max']:.1f}%")

print("\n" + "="*80)
print("UNEMPLOYMENT DATA ACQUISITION COMPLETE")
print("="*80)
