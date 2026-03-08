"""
Add Rental Liquidity Metrics:
1. Census ACS B25004 - Rental Vacancy Rate by ZCTA
2. ZORDI (Zillow Observed Rental Demand Index) mapped to ZIP via Metro
"""

import pandas as pd
import numpy as np
import os

try:
    import censusdis.data as ced
    CENSUSDIS_AVAILABLE = True
except ImportError:
    CENSUSDIS_AVAILABLE = False
    print("Warning: censusdis not available, will skip Census vacancy data")

# Paths
DATA_DIR = '../Data'
CENSUS_DIR = f'{DATA_DIR}/census'
os.makedirs(CENSUS_DIR, exist_ok=True)

# Census API Key
CENSUS_API_KEY = os.getenv('CENSUS_API_KEY', '')

print("="*80)
print("ADDING RENTAL LIQUIDITY METRICS")
print("="*80)

# Load master file
master_file = f'{DATA_DIR}/master_zip_data.csv'
master_df = pd.read_csv(master_file)
master_df['ZIP'] = master_df['ZIP'].astype(str).str.zfill(5)
print(f"\nLoaded master file: {len(master_df)} ZIP codes")

# ============================================================================
# PART 1: ZORDI - Map from Metro to ZIP
# ============================================================================
print("\n" + "="*80)
print("PART 1: ZORDI (Rental Demand Index) - Metro to ZIP mapping")
print("="*80)

zordi_file = f'{DATA_DIR}/Metro_zordi_uc_sfrcondomfr_month.csv'
zordi_df = pd.read_csv(zordi_file)

# Get date columns (all columns after StateName)
date_cols = [col for col in zordi_df.columns if col.startswith('20')]
print(f"ZORDI data spans: {date_cols[0]} to {date_cols[-1]}")

# Get latest ZORDI value and calculate trend
zordi_df['ZORDI_Latest'] = zordi_df[date_cols[-1]]

# Calculate 1-year change (if data available)
if len(date_cols) >= 12:
    zordi_df['ZORDI_1yr_Ago'] = zordi_df[date_cols[-12]]
    zordi_df['ZORDI_1yr_Change'] = zordi_df['ZORDI_Latest'] - zordi_df['ZORDI_1yr_Ago']
else:
    zordi_df['ZORDI_1yr_Change'] = np.nan

# Calculate 3-year average
recent_cols = date_cols[-36:] if len(date_cols) >= 36 else date_cols
zordi_df['ZORDI_3yr_Avg'] = zordi_df[recent_cols].mean(axis=1)

# Prepare for merge - clean metro name
zordi_metro = zordi_df[zordi_df['RegionType'] == 'msa'][['RegionName', 'ZORDI_Latest', 'ZORDI_1yr_Change', 'ZORDI_3yr_Avg']].copy()
zordi_metro = zordi_metro.rename(columns={'RegionName': 'Metro'})
print(f"ZORDI metros available: {len(zordi_metro)}")

# Check sample metro names from both sources
print("\nSample metro names in ZORDI:")
print(zordi_metro['Metro'].head(5).tolist())
print("\nSample metro names in master_df:")
print(master_df['Metro'].dropna().head(5).tolist())

# Merge ZORDI to master via Metro
master_df = master_df.merge(zordi_metro, on='Metro', how='left')

zordi_matched = master_df['ZORDI_Latest'].notna().sum()
print(f"\nZORDI matched: {zordi_matched} of {len(master_df)} ZIP codes ({100*zordi_matched/len(master_df):.1f}%)")

# ============================================================================
# PART 2: Census ACS Vacancy Rate
# ============================================================================
print("\n" + "="*80)
print("PART 2: Census ACS Vacancy Rate by ZCTA")
print("="*80)

vacancy_file = f'{CENSUS_DIR}/acs_vacancy_2023.csv'

if os.path.exists(vacancy_file):
    print(f"Loading cached vacancy data from {vacancy_file}")
    vacancy_df = pd.read_csv(vacancy_file)
else:
    if CENSUSDIS_AVAILABLE:
        print("Pulling Census ACS B25004 (Vacancy Status)...")
        
        # B25004 variables:
        # B25004_001E = Total vacant units
        # B25004_002E = For rent
        # B25004_003E = Rented, not occupied
        # B25004_004E = For sale only
        # B25004_005E = Sold, not occupied
        # B25004_006E = For seasonal, recreational, or occasional use
        # B25004_007E = For migrant workers
        # B25004_008E = Other vacant
        
        # Also need B25002 for total housing units
        # B25002_001E = Total
        # B25002_002E = Occupied
        # B25002_003E = Vacant
        
        variables = [
            'B25002_001E',  # Total housing units
            'B25002_002E',  # Occupied
            'B25002_003E',  # Vacant
            'B25004_001E',  # Total vacant
            'B25004_002E',  # For rent
            'B25004_003E',  # Rented, not occupied
        ]
        
        try:
            df = ced.download(
                'acs/acs5',
                2023,
                download_variables=variables,
                zip_code_tabulation_area='*',
                api_key=CENSUS_API_KEY
            )
            
            # Rename ZCTA column
            for col in df.columns:
                if 'zip' in col.lower() or 'zcta' in col.lower():
                    df = df.rename(columns={col: 'ZCTA'})
                    break
            
            # Calculate vacancy rates
            df['Total_Housing_Units'] = pd.to_numeric(df['B25002_001E'], errors='coerce')
            df['Vacant_Units'] = pd.to_numeric(df['B25002_003E'], errors='coerce')
            df['For_Rent_Vacant'] = pd.to_numeric(df['B25004_002E'], errors='coerce')
            df['Rented_Not_Occupied'] = pd.to_numeric(df['B25004_003E'], errors='coerce')
            
            # Overall vacancy rate
            df['Vacancy_Rate_%'] = (df['Vacant_Units'] / df['Total_Housing_Units'] * 100).round(2)
            
            # Rental vacancy rate (for rent units / total housing units)
            df['Rental_Vacancy_Rate_%'] = (df['For_Rent_Vacant'] / df['Total_Housing_Units'] * 100).round(2)
            
            vacancy_df = df[['ZCTA', 'Total_Housing_Units', 'Vacant_Units', 'For_Rent_Vacant', 
                            'Vacancy_Rate_%', 'Rental_Vacancy_Rate_%']].copy()
            
            vacancy_df.to_csv(vacancy_file, index=False)
            print(f"Saved vacancy data: {vacancy_file}")
            print(f"Records: {len(vacancy_df)}")
            
        except Exception as e:
            print(f"Error pulling Census data: {e}")
            vacancy_df = pd.DataFrame()
    else:
        print("censusdis not available - skipping Census vacancy data")
        vacancy_df = pd.DataFrame()

# Merge vacancy data to master
if len(vacancy_df) > 0:
    vacancy_df['ZCTA'] = vacancy_df['ZCTA'].astype(str).str.zfill(5)
    
    # Merge on ZIP = ZCTA
    vacancy_cols = ['ZCTA', 'Rental_Vacancy_Rate_%', 'Vacancy_Rate_%']
    vacancy_subset = vacancy_df[vacancy_cols].copy()
    vacancy_subset = vacancy_subset.rename(columns={'ZCTA': 'ZIP'})
    
    # Remove old columns if exist
    for col in ['Rental_Vacancy_Rate_%', 'Vacancy_Rate_%']:
        if col in master_df.columns:
            master_df = master_df.drop(columns=[col])
    
    master_df = master_df.merge(vacancy_subset, on='ZIP', how='left')
    
    vacancy_matched = master_df['Rental_Vacancy_Rate_%'].notna().sum()
    print(f"\nVacancy data matched: {vacancy_matched} of {len(master_df)} ZIP codes ({100*vacancy_matched/len(master_df):.1f}%)")

# ============================================================================
# Save updated master file
# ============================================================================
print("\n" + "="*80)
print("SAVING UPDATED MASTER FILE")
print("="*80)

master_df.to_csv(master_file, index=False)
print(f"Updated: {master_file}")
print(f"Total columns: {len(master_df.columns)}")

# Update US averages
print("\nUpdating US averages reference...")
avg_file = f'{DATA_DIR}/us_averages_reference.csv'
avg_df = pd.read_csv(avg_file)

new_metrics = ['ZORDI_Latest', 'ZORDI_3yr_Avg', 'Rental_Vacancy_Rate_%', 'Vacancy_Rate_%']
for metric in new_metrics:
    if metric in master_df.columns:
        numeric_col = pd.to_numeric(master_df[metric], errors='coerce')
        mean_val = round(numeric_col.mean(), 2)
        median_val = round(numeric_col.median(), 2)
        count = numeric_col.notna().sum()
        
        # Remove if exists
        avg_df = avg_df[avg_df['Metric'] != metric]
        
        # Add new row
        new_row = pd.DataFrame([{
            'Metric': metric,
            'US_Mean': mean_val,
            'US_Median': median_val,
            'Data_Points': count
        }])
        avg_df = pd.concat([avg_df, new_row], ignore_index=True)
        print(f"  {metric}: Mean={mean_val}, Median={median_val}")

avg_df.to_csv(avg_file, index=False)
print(f"Updated: {avg_file}")

# Summary
print("\n" + "="*80)
print("RENTAL LIQUIDITY METRICS SUMMARY")
print("="*80)

print("\nZORDI (Rental Demand Index):")
print(f"  - Higher ZORDI = Higher rental demand relative to supply")
print(f"  - ZORDI_Latest: Most recent month's value")
print(f"  - ZORDI_1yr_Change: Change from 1 year ago")
print(f"  - ZORDI_3yr_Avg: 3-year average")
if 'ZORDI_Latest' in master_df.columns:
    stats = master_df['ZORDI_Latest'].describe()
    print(f"  - Stats: Mean={stats['mean']:.1f}, Median={stats['50%']:.1f}, Min={stats['min']:.1f}, Max={stats['max']:.1f}")

print("\nVacancy Rates:")
print(f"  - Lower vacancy = Higher demand, faster rental absorption")
print(f"  - Rental_Vacancy_Rate_%: Units for rent as % of total housing")
print(f"  - Vacancy_Rate_%: All vacant units as % of total housing")
if 'Rental_Vacancy_Rate_%' in master_df.columns:
    stats = master_df['Rental_Vacancy_Rate_%'].describe()
    print(f"  - Rental Vacancy Stats: Mean={stats['mean']:.2f}%, Median={stats['50%']:.2f}%")

print("\n" + "="*80)
print("COMPLETE")
print("="*80)
