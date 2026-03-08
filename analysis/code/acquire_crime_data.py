"""
Phase 3: Acquire FBI UCR Crime Data
Pulls city/county-level crime data and maps to zip codes
"""

import pandas as pd
import numpy as np
import os
import sys
import requests
import json
from datetime import datetime

# Output directory
OUTPUT_DIR = '../Data/crime'
MAPPING_DIR = '../Data/mappings'
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(MAPPING_DIR, exist_ok=True)

print("="*80)
print("FBI UCR CRIME DATA ACQUISITION")
print("="*80)
print(f"Output directory: {OUTPUT_DIR}")
print()

# FBI Crime Data Explorer API
FBI_API_KEY = os.getenv('FBI_API_KEY', '')
FBI_API_BASE = "https://api.usa.gov/crime/fbi/sapi"

if not FBI_API_KEY:
    print("="*80)
    print("FBI API KEY REQUIRED")
    print("="*80)
    print("Please set your FBI API key:")
    print("1. Get a free API key from: https://api.data.gov/signup/")
    print("2. Set it as an environment variable:")
    print("   export FBI_API_KEY='your_key_here'")
    print("   OR")
    print("3. Edit this script and set FBI_API_KEY = 'your_key_here'")
    print("="*80)
    sys.exit(1)

print(f"API Key: {'*' * (len(FBI_API_KEY) - 4) + FBI_API_KEY[-4:]}")
print()

def get_fbi_crime_data():
    """Get FBI UCR crime data at city/county level"""
    print("Pulling FBI UCR crime data...")
    print("Note: FBI data is at city/county level, not zip code level.")
    print("We'll need to map cities/counties to zip codes.")
    
    # FBI API endpoints
    # Documentation: https://cde.ucr.cjis.gov/LATEST/webapp/#/pages/docApi
    
    print("\nStep 1: Getting available data structure...")
    
    try:
        # Get national summary first
        # FBI API uses 'api_key' as query parameter (lowercase)
        url = f"{FBI_API_BASE}/api/summarized/national/2020/2023"
        params = {'api_key': FBI_API_KEY}
        
        response = requests.get(url, params=params)
        
        if response.status_code == 200:
            data = response.json()
            print(f"  Successfully connected to FBI API")
            print(f"  Data structure: {list(data.keys()) if isinstance(data, dict) else 'Array'}")
        else:
            print(f"  Warning: API call returned status {response.status_code}")
            print(f"  Response: {response.text[:200]}")
    except Exception as e:
        print(f"  Error connecting to FBI API: {str(e)}")
        print("  Continuing with placeholder structure...")
    
    print("\nStep 2: City/county-level data requires geographic mapping.")
    print("  We'll pull this data in the integration step after creating city/county-to-zip mapping.")
    print("  For now, creating placeholder structure...")
    
    # Create placeholder file
    placeholder_df = pd.DataFrame({
        'ZCTA': [],
        'City': [],
        'County': [],
        'State': [],
        'Violent_Crime_Rate_Per_100K': [],
        'Property_Crime_Rate_Per_100K': [],
        'Total_Crime_Rate_Per_100K': [],
        'Year': [],
        'Crime_Trend': []  # stable/declining/increasing
    })
    
    placeholder_file = f"{OUTPUT_DIR}/fbi_crime_placeholder.csv"
    placeholder_df.to_csv(placeholder_file, index=False)
    print(f"  Placeholder file created: {placeholder_file}")
    
    print("\n" + "="*80)
    print("NOTE: City/county-to-zip mapping required for full implementation")
    print("This will be completed in the integration step.")
    print("="*80)

if __name__ == "__main__":
    get_fbi_crime_data()
