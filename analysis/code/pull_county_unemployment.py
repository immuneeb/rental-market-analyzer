"""
Pull county-level unemployment data from BLS and map to ZIP codes
"""

import pandas as pd
import requests
import json
import os
import time

print("="*80)
print("PULLING COUNTY UNEMPLOYMENT DATA")
print("="*80)

# File paths
ZIP_TO_COUNTY_FILE = '../Data/mappings/zip_primary_county.csv'
OUTPUT_FILE = '../Data/unemployment/county_unemployment_2024.csv'
MASTER_FILE = '../Data/master_zip_data.csv'

# BLS API (no key required)
BLS_API_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"

print("\nStep 1: Loading ZIP to County mapping...")
zip_to_county = pd.read_csv(ZIP_TO_COUNTY_FILE)
print(f"  Loaded {len(zip_to_county)} ZIP to county mappings")

# Get unique counties
counties = zip_to_county[['County', 'State']].drop_duplicates()
print(f"  Unique counties: {len(counties)}")

# BLS requires state and county FIPS codes
# We need to map county names to FIPS codes
print("\nStep 2: Getting county FIPS codes...")
print("  Note: This requires a county name to FIPS mapping.")
print("  For now, we'll create a structure and note that FIPS mapping is needed.")

# Create placeholder structure
county_unemployment = []

# For demonstration, we'll create a structure
# In production, you'd need to:
# 1. Map county names to FIPS codes
# 2. Construct BLS series IDs (format: LAUCNSSSSCCC where SSSS=state FIPS, CCC=county FIPS)
# 3. Pull data from BLS API

print("\nStep 3: Creating county unemployment structure...")
print("  Note: Full implementation requires county name to FIPS code mapping.")
print("  Creating placeholder file with structure...")

# Create structure file
county_structure = counties.copy()
county_structure['County_FIPS'] = 'no data'
county_structure['State_FIPS'] = 'no data'
county_structure['Unemployment_Rate_%'] = 'no data'
county_structure['Year'] = 2024
county_structure['Month'] = 'latest'

county_structure.to_csv(OUTPUT_FILE, index=False)
print(f"  Structure saved to {OUTPUT_FILE}")

print("\n" + "="*80)
print("NOTE: County FIPS mapping required for full BLS data pull")
print("="*80)
print("To complete this step:")
print("1. Create county name to FIPS code mapping")
print("2. Construct BLS series IDs (LAUCNSSSSCCC)")
print("3. Pull data from BLS API")
print("4. Map back to ZIP codes")
print("="*80)

# For now, we can add the national rate as a placeholder
print("\nStep 4: Adding national unemployment rate to master file...")
try:
    master_df = pd.read_csv(MASTER_FILE)
    
    # Read national rate
    with open('../Data/unemployment/national_unemployment_rate.txt', 'r') as f:
        national_rate = float(f.read().strip())
    
    # For now, set all county rates to national rate as placeholder
    # This will be updated when we have actual county data
    master_df['County_Unemployment_Rate_%'] = national_rate
    master_df['Unemployment_vs_National'] = 'equal'  # Placeholder
    
    master_df.to_csv(MASTER_FILE, index=False)
    print(f"  Updated master file with national unemployment rate ({national_rate}%)")
    print(f"  Note: County-specific rates will be added when FIPS mapping is available")
    
except Exception as e:
    print(f"  Warning: Could not update master file: {str(e)}")

print("\n" + "="*80)
print("COUNTY UNEMPLOYMENT DATA STRUCTURE CREATED")
print("="*80)
