"""
Process USDA ERS County Unemployment Data
Maps unemployment rates to ZIP codes
"""

import pandas as pd
import numpy as np
import os

# Paths
DATA_DIR = '../Data'
MAPPING_DIR = f'{DATA_DIR}/mappings'
OUTPUT_DIR = f'{DATA_DIR}/unemployment'

print("="*80)
print("USDA COUNTY UNEMPLOYMENT DATA PROCESSING")
print("="*80)

# Load USDA unemployment data
print("\nStep 1: Loading USDA unemployment data...")
usda_df = pd.read_csv(f'{OUTPUT_DIR}/usda_unemployment_2023.csv')
print(f"  Loaded {len(usda_df)} rows")

# Get unique attributes
print(f"  Attributes: {usda_df['Attribute'].unique()[:10]}")

# Filter to unemployment rate for 2023 (latest year)
print("\nStep 2: Extracting 2023 unemployment rates...")
unemp_2023 = usda_df[usda_df['Attribute'] == 'Unemployment_rate_2023'].copy()
print(f"  Found {len(unemp_2023)} records with 2023 unemployment rate")

# Get national rate
national = unemp_2023[unemp_2023['FIPS_Code'] == 0]
if len(national) > 0:
    national_rate = float(national['Value'].iloc[0])
    print(f"  National unemployment rate (2023): {national_rate}%")
else:
    national_rate = 3.6  # Fallback 2023 annual average
    print(f"  Using fallback national rate: {national_rate}%")

# Filter to county-level only (5-digit FIPS)
unemp_2023 = unemp_2023[unemp_2023['FIPS_Code'] > 1000].copy()
unemp_2023['FIPS_Code'] = unemp_2023['FIPS_Code'].astype(str).str.zfill(5)
unemp_2023['Unemployment_Rate_%'] = pd.to_numeric(unemp_2023['Value'], errors='coerce')
print(f"  County-level records: {len(unemp_2023)}")

# Create clean county unemployment DataFrame
county_unemp = unemp_2023[['FIPS_Code', 'State', 'Area_Name', 'Unemployment_Rate_%']].copy()
county_unemp = county_unemp.rename(columns={'Area_Name': 'County_Full'})

# Standardize county name for matching
def standardize_county(county):
    if pd.isna(county):
        return ''
    county = str(county).lower().strip()
    # Remove common suffixes
    for suffix in [' county', ' parish', ' borough', ' census area', ' municipality', 
                   ' city and borough', ' city', ', al', ', ak', ', az', ', ar', ', ca',
                   ', co', ', ct', ', de', ', fl', ', ga', ', hi', ', id', ', il', ', in',
                   ', ia', ', ks', ', ky', ', la', ', me', ', md', ', ma', ', mi', ', mn',
                   ', ms', ', mo', ', mt', ', ne', ', nv', ', nh', ', nj', ', nm', ', ny',
                   ', nc', ', nd', ', oh', ', ok', ', or', ', pa', ', ri', ', sc', ', sd',
                   ', tn', ', tx', ', ut', ', vt', ', va', ', wa', ', wv', ', wi', ', wy', ', dc']:
        county = county.replace(suffix, '')
    return county

county_unemp['county_std'] = county_unemp['County_Full'].apply(standardize_county)

# Calculate comparison to national
county_unemp['Unemployment_vs_National'] = county_unemp['Unemployment_Rate_%'].apply(
    lambda x: 'below' if x < national_rate else ('above' if x > national_rate else 'at')
    if pd.notna(x) else 'no data'
)

# Save county unemployment summary
county_file = f'{OUTPUT_DIR}/county_unemployment_rates.csv'
county_unemp.to_csv(county_file, index=False)
print(f"\nStep 3: Saved county unemployment data: {county_file}")

# Load FIPS mapping
print("\nStep 4: Loading FIPS codes for mapping...")
fips_df = pd.read_csv(f'{MAPPING_DIR}/county_fips.csv')
fips_df = fips_df[fips_df['fips'].astype(str).str.len() >= 4].copy()
fips_df = fips_df[fips_df['state'].notna()].copy()
fips_df['fips'] = fips_df['fips'].astype(str).str.zfill(5)
fips_df['county_std'] = fips_df['name'].apply(standardize_county)
print(f"  Loaded {len(fips_df)} FIPS codes")

# Load ZIP to county mapping
print("\nStep 5: Loading ZIP to county mapping...")
zip_county = pd.read_csv(f'{MAPPING_DIR}/zip_primary_county.csv')
zip_county['county_std'] = zip_county['County'].apply(standardize_county)
print(f"  Loaded {len(zip_county)} ZIP-to-county mappings")

# Match FIPS to our ZIP county mapping
print("\nStep 6: Matching ZIP counties to FIPS codes...")
zip_fips = zip_county.merge(
    fips_df[['fips', 'county_std', 'state']].rename(columns={'state': 'State_FIPS'}),
    on='county_std',
    how='left'
)
# Filter to matching states
zip_fips = zip_fips[zip_fips['State'] == zip_fips['State_FIPS']].copy()

# Now merge with unemployment data
print("\nStep 7: Merging unemployment data to ZIP codes...")
zip_unemp = zip_fips.merge(
    county_unemp[['FIPS_Code', 'Unemployment_Rate_%', 'Unemployment_vs_National']],
    left_on='fips',
    right_on='FIPS_Code',
    how='left'
)

matched = zip_unemp['Unemployment_Rate_%'].notna().sum()
print(f"  Matched {matched} of {len(zip_county)} ZIP codes ({100*matched/len(zip_county):.1f}%)")

# Handle unmatched - try alternate matching by county name + state
unmatched_zips = zip_county[~zip_county['ZIP'].isin(zip_unemp[zip_unemp['Unemployment_Rate_%'].notna()]['ZIP'])]
print(f"  Attempting to match {len(unmatched_zips)} unmatched ZIP codes...")

# Direct county name matching for unmatched
additional_matches = unmatched_zips.merge(
    county_unemp[['county_std', 'State', 'Unemployment_Rate_%', 'Unemployment_vs_National']],
    on=['county_std'],
    how='left'
)
additional_matched = additional_matches['Unemployment_Rate_%'].notna().sum()
print(f"  Additional matches via county name: {additional_matched}")

# Combine matches - use matched ZIPs from first merge
zip_unemp_matched = zip_unemp[zip_unemp['Unemployment_Rate_%'].notna()][['ZIP', 'County', 'State', 'Unemployment_Rate_%', 'Unemployment_vs_National']].copy()

# For additional matches, keep only valid columns
additional_valid = additional_matches[additional_matches['Unemployment_Rate_%'].notna()].copy()
if len(additional_valid) > 0:
    additional_valid = additional_valid[['ZIP', 'County', 'Unemployment_Rate_%', 'Unemployment_vs_National']].copy()
    # Get State from original zip_county
    additional_valid = additional_valid.merge(zip_county[['ZIP', 'State']], on='ZIP', how='left')
    zip_unemp_matched = pd.concat([zip_unemp_matched, additional_valid]).drop_duplicates(subset=['ZIP'])

zip_unemp_final = zip_unemp_matched

# Add unmatched ZIPs back
all_zips = zip_county[['ZIP', 'County', 'State']].copy()
zip_unemp_final = all_zips.merge(
    zip_unemp_final[['ZIP', 'Unemployment_Rate_%', 'Unemployment_vs_National']],
    on='ZIP',
    how='left'
)
zip_unemp_final['Unemployment_vs_National'] = zip_unemp_final['Unemployment_vs_National'].fillna('no data')

final_matched = zip_unemp_final['Unemployment_Rate_%'].notna().sum()
print(f"\nFinal coverage: {final_matched} of {len(zip_unemp_final)} ZIP codes ({100*final_matched/len(zip_unemp_final):.1f}%)")

# Save ZIP unemployment data
zip_unemp_file = f'{OUTPUT_DIR}/zip_unemployment_data.csv'
zip_unemp_final.to_csv(zip_unemp_file, index=False)
print(f"Saved: {zip_unemp_file}")

# Update master file
print("\nStep 8: Updating master ZIP data file...")
master_file = f'{DATA_DIR}/master_zip_data.csv'
if os.path.exists(master_file):
    master_df = pd.read_csv(master_file)
    
    # Ensure ZIP is string for matching
    master_df['ZIP'] = master_df['ZIP'].astype(str).str.zfill(5)
    zip_unemp_final['ZIP'] = zip_unemp_final['ZIP'].astype(str).str.zfill(5)
    
    # Update national rate
    master_df['National_Unemployment_Rate_%'] = national_rate
    
    # Remove old columns
    cols_to_remove = ['County_Unemployment_Rate_%', 'Unemployment_vs_National']
    for col in cols_to_remove:
        if col in master_df.columns:
            master_df = master_df.drop(columns=[col])
    
    # Merge new unemployment data
    unemp_cols = zip_unemp_final[['ZIP', 'Unemployment_Rate_%', 'Unemployment_vs_National']].copy()
    unemp_cols = unemp_cols.rename(columns={'Unemployment_Rate_%': 'County_Unemployment_Rate_%'})
    
    master_df = master_df.merge(unemp_cols, on='ZIP', how='left')
    master_df['Unemployment_vs_National'] = master_df['Unemployment_vs_National'].fillna('no data')
    
    master_df.to_csv(master_file, index=False)
    print(f"  Updated master file: {master_file}")
    
    has_unemp = master_df['County_Unemployment_Rate_%'].notna().sum()
    print(f"  ZIP codes with unemployment data: {has_unemp} ({100*has_unemp/len(master_df):.1f}%)")

print("\n" + "="*80)
print("UNEMPLOYMENT DATA SUMMARY")
print("="*80)
print(f"National unemployment rate (2023): {national_rate}%")

print("\nUnemployment vs National distribution:")
print(zip_unemp_final['Unemployment_vs_National'].value_counts())

stats = zip_unemp_final['Unemployment_Rate_%'].describe()
print(f"\nCounty unemployment rate statistics:")
print(f"  Mean: {stats['mean']:.2f}%")
print(f"  Median: {stats['50%']:.2f}%")
print(f"  Min: {stats['min']:.2f}%")
print(f"  Max: {stats['max']:.2f}%")

print("\n" + "="*80)
print("UNEMPLOYMENT DATA PROCESSING COMPLETE")
print("="*80)
