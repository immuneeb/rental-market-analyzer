"""
Calculate growth metrics from existing Census data files
This is faster than recalculating from scratch
"""

import pandas as pd
import numpy as np
import os

# Input/Output
INPUT_FILE = '../Data/census/acs_combined.csv'
OUTPUT_FILE = '../Data/census/census_growth_metrics.csv'

print("="*80)
print("CALCULATING GROWTH METRICS")
print("="*80)
print(f"Reading from: {INPUT_FILE}")

# Read combined data
df = pd.read_csv(INPUT_FILE)
print(f"Loaded {len(df)} records")
print(f"Years: {df['Year'].min()} - {df['Year'].max()}")
print(f"Unique ZCTAs: {len(df['ZCTA'].unique())}")

# Get unique ZCTAs
zctas = df['ZCTA'].unique()
print(f"\nProcessing {len(zctas)} ZCTAs...")

growth_data = []
processed = 0

for zcta in zctas:
    processed += 1
    if processed % 5000 == 0:
        print(f"  Processed {processed}/{len(zctas)} ZCTAs...")
    
    zcta_data = df[df['ZCTA'] == zcta].sort_values('Year')
    
    if len(zcta_data) < 2:
        continue
    
    # Get latest year (2023)
    latest = zcta_data[zcta_data['Year'] == 2023].iloc[0] if 2023 in zcta_data['Year'].values else None
    if latest is None:
        latest = zcta_data.iloc[-1]
    
    # Get 3 years ago (2020)
    three_years_ago = zcta_data[zcta_data['Year'] == 2020].iloc[0] if 2020 in zcta_data['Year'].values else None
    
    # Get 5 years ago (2018) - but we only have 2020-2023, so use 2020 as 5yr baseline
    # Actually, for 5yr we'd need 2018, but we don't have it. Use 2020 as baseline.
    five_years_ago = None  # Will be 'no data' since we don't have 2018
    
    row = {
        'ZCTA': zcta,
        'Population_Latest': latest['Total_Population'] if pd.notna(latest['Total_Population']) else 'no data',
        'Population_3yr_Ago': three_years_ago['Total_Population'] if three_years_ago is not None and pd.notna(three_years_ago['Total_Population']) else 'no data',
        'Population_5yr_Ago': 'no data',  # Don't have 2018 data
        'Population_3yr_Growth_%': 'no data',
        'Population_5yr_Growth_%': 'no data',
        'HHI_Latest': latest['Median_Household_Income'] if pd.notna(latest['Median_Household_Income']) else 'no data',
        'HHI_3yr_Ago': three_years_ago['Median_Household_Income'] if three_years_ago is not None and pd.notna(three_years_ago['Median_Household_Income']) else 'no data',
        'HHI_5yr_Ago': 'no data',  # Don't have 2018 data
        'HHI_3yr_Growth_%': 'no data',
        'HHI_5yr_Growth_%': 'no data',
        'Pct_Households_Over_100K': latest['Pct_Households_Over_100K'] if pd.notna(latest['Pct_Households_Over_100K']) else 'no data',
        'Poverty_Rate': latest['Poverty_Rate'] if pd.notna(latest['Poverty_Rate']) else 'no data',
        'Pct_Hispanic': latest['Pct_Hispanic'] if pd.notna(latest['Pct_Hispanic']) else 'no data',
        'Pct_White': latest['Pct_White'] if pd.notna(latest['Pct_White']) else 'no data',
        'Pct_Black': latest['Pct_Black'] if pd.notna(latest['Pct_Black']) else 'no data',
        'Pct_Asian': latest['Pct_Asian'] if pd.notna(latest['Pct_Asian']) else 'no data',
    }
    
    # Calculate 3-year growth rates
    if row['Population_Latest'] != 'no data' and row['Population_3yr_Ago'] != 'no data':
        try:
            pop_latest = float(row['Population_Latest'])
            pop_3yr = float(row['Population_3yr_Ago'])
            if pop_3yr > 0:
                row['Population_3yr_Growth_%'] = round(((pop_latest / pop_3yr) ** (1/3) - 1) * 100, 2)
        except:
            pass
    
    if row['HHI_Latest'] != 'no data' and row['HHI_3yr_Ago'] != 'no data':
        try:
            hhi_latest = float(row['HHI_Latest'])
            hhi_3yr = float(row['HHI_3yr_Ago'])
            if hhi_3yr > 0:
                row['HHI_3yr_Growth_%'] = round(((hhi_latest / hhi_3yr) ** (1/3) - 1) * 100, 2)
        except:
            pass
    
    growth_data.append(row)

growth_df = pd.DataFrame(growth_data)
growth_df.to_csv(OUTPUT_FILE, index=False)
print(f"\nGrowth metrics saved to {OUTPUT_FILE}")
print(f"ZCTAs processed: {len(growth_df)}")
print("="*80)
print("COMPLETE")
print("="*80)
