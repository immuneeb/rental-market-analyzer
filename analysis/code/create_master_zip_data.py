"""
Create Master ZIP-level Data File
Combines all available data sources into a single comprehensive dataset
"""

import pandas as pd
import numpy as np
import os
import sys

print("="*80)
print("CREATING MASTER ZIP-LEVEL DATA FILE")
print("="*80)

# File paths
ZIP_ANALYSIS_FILE = '../Output/zip_analysis/zip_analysis_results.csv'
CENSUS_METRICS_FILE = '../Data/census/census_growth_metrics.csv'
ZIP_TO_COUNTY_FILE = '../Data/mappings/zip_primary_county.csv'
UNEMPLOYMENT_NATIONAL_FILE = '../Data/unemployment/national_unemployment_rate.txt'

print("\nStep 1: Loading existing ZIP analysis data...")
zip_analysis = pd.read_csv(ZIP_ANALYSIS_FILE)
print(f"  Loaded {len(zip_analysis)} zip codes from analysis")

# Convert Zip to string and pad with zeros if needed
zip_analysis['Zip'] = zip_analysis['Zip'].astype(str).str.zfill(5)

print("\nStep 2: Loading Census demographic data...")
census_data = pd.read_csv(CENSUS_METRICS_FILE)
print(f"  Loaded {len(census_data)} ZCTAs from Census")

# Convert ZCTA to string and pad with zeros
census_data['ZCTA'] = census_data['ZCTA'].astype(str).str.replace('.0', '', regex=False)
census_data['ZCTA'] = census_data['ZCTA'].str.zfill(5)

print("\nStep 3: Loading geographic mappings...")
zip_to_county = pd.read_csv(ZIP_TO_COUNTY_FILE)
zip_to_county['ZIP'] = zip_to_county['ZIP'].astype(str).str.zfill(5)
print(f"  Loaded {len(zip_to_county)} ZIP to county mappings")

# Read national unemployment rate
try:
    with open(UNEMPLOYMENT_NATIONAL_FILE, 'r') as f:
        national_unemployment = float(f.read().strip())
    print(f"  National unemployment rate: {national_unemployment}%")
except:
    national_unemployment = 4.1  # Default if file not found
    print(f"  Using default national unemployment rate: {national_unemployment}%")

print("\nStep 4: Merging data...")

# Start with zip analysis as base
master_df = zip_analysis.copy()
master_df = master_df.rename(columns={'Zip': 'ZIP'})

# Merge Census data on ZIP/ZCTA
print("  Merging Census data...")
master_df = master_df.merge(
    census_data,
    left_on='ZIP',
    right_on='ZCTA',
    how='left',
    suffixes=('', '_census')
)

# Drop the ZCTA column (we have ZIP)
if 'ZCTA' in master_df.columns:
    master_df = master_df.drop(columns=['ZCTA'])

# Merge county mapping
print("  Merging county mapping...")
master_df = master_df.merge(
    zip_to_county[['ZIP', 'County', 'State', 'Metro']],
    on='ZIP',
    how='left',
    suffixes=('', '_map')
)

# Use mapped county if original is missing
if 'County_map' in master_df.columns:
    master_df['County'] = master_df['County'].fillna(master_df['County_map'])
    master_df = master_df.drop(columns=['County_map'])

# Clean up any duplicate columns from merges
if 'State_map' in master_df.columns:
    master_df = master_df.drop(columns=['State_map'])
if 'Metro_map' in master_df.columns:
    master_df = master_df.drop(columns=['Metro_map'])

# Add national unemployment rate for comparison
master_df['National_Unemployment_Rate_%'] = national_unemployment

# For now, set county unemployment as "no data" (will be filled when we pull county data)
master_df['County_Unemployment_Rate_%'] = 'no data'
master_df['Unemployment_vs_National'] = 'no data'

# Crime data columns (will be added when available)
master_df['Violent_Crime_Rate_Per_100K'] = 'no data'
master_df['Property_Crime_Rate_Per_100K'] = 'no data'
master_df['Total_Crime_Rate_Per_100K'] = 'no data'
master_df['Crime_Trend'] = 'no data'

# Reorder columns for better organization
column_order = [
    'ZIP', 'City', 'State', 'County', 'Metro',
    # Real Estate Metrics
    'Unlevered_Cash_Flow_ROI_%', 'Unlevered_Appreciation_ROI_%', 'Unlevered_Total_ROI_%',
    'Recent_ZHVI', 'Recent_ZORI', 'Rental_Prices_3yr_Growth_%',
    'Appreciation_From_History_%', 'Appreciation_From_Forecast_%',
    # Population Metrics
    'Population_Latest', 'Population_3yr_Ago', 'Population_5yr_Ago',
    'Population_3yr_Growth_%', 'Population_5yr_Growth_%',
    # Income Metrics
    'HHI_Latest', 'HHI_3yr_Ago', 'HHI_5yr_Ago',
    'HHI_3yr_Growth_%', 'HHI_5yr_Growth_%',
    'Pct_Households_Over_100K',
    # Economic Metrics
    'Poverty_Rate',
    'National_Unemployment_Rate_%', 'County_Unemployment_Rate_%', 'Unemployment_vs_National',
    # Crime Metrics
    'Violent_Crime_Rate_Per_100K', 'Property_Crime_Rate_Per_100K', 'Total_Crime_Rate_Per_100K', 'Crime_Trend',
    # Demographics
    'Pct_Hispanic', 'Pct_White', 'Pct_Black', 'Pct_Asian'
]

# Get columns that exist in master_df
existing_columns = [col for col in column_order if col in master_df.columns]
# Add any remaining columns
remaining_columns = [col for col in master_df.columns if col not in existing_columns]
final_column_order = existing_columns + remaining_columns

master_df = master_df[final_column_order]

print("\nStep 5: Data quality check...")
print(f"  Total ZIP codes in master file: {len(master_df)}")
print(f"  ZIP codes with Census data: {len(master_df[master_df['Population_Latest'] != 'no data'])}")
print(f"  ZIP codes with county mapping: {len(master_df[master_df['County'].notna()])}")

# Save master file
output_file = '../Data/master_zip_data.csv'
master_df.to_csv(output_file, index=False)
print(f"\n✅ Master ZIP-level data file created: {output_file}")
print(f"   Total records: {len(master_df)}")
print(f"   Total columns: {len(master_df.columns)}")

# Create summary
print("\n" + "="*80)
print("DATA COVERAGE SUMMARY")
print("="*80)
print(f"Real Estate Metrics: {len(master_df[master_df['Unlevered_Cash_Flow_ROI_%'].notna()])} ZIPs")
print(f"Population Growth (3yr): {len(master_df[master_df['Population_3yr_Growth_%'] != 'no data'])} ZIPs")
print(f"HHI Growth (3yr): {len(master_df[master_df['HHI_3yr_Growth_%'] != 'no data'])} ZIPs")
print(f"Income >$100K: {len(master_df[master_df['Pct_Households_Over_100K'] != 'no data'])} ZIPs")
print(f"Poverty Rate: {len(master_df[master_df['Poverty_Rate'] != 'no data'])} ZIPs")
print(f"Demographics: {len(master_df[master_df['Pct_White'] != 'no data'])} ZIPs")
print(f"Unemployment: {len(master_df[master_df['County_Unemployment_Rate_%'] != 'no data'])} ZIPs (pending)")
print(f"Crime: {len(master_df[master_df['Total_Crime_Rate_Per_100K'] != 'no data'])} ZIPs (pending)")
print("="*80)
