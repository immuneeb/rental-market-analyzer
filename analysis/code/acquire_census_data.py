"""
Phase 1: Acquire Census ACS Data
Pulls population, household income, poverty, and demographic data by zip code (ZCTA)
"""

import pandas as pd
import numpy as np
import os
import sys
from datetime import datetime

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import censusdis.data as ced
    import censusdis.maps as cem
except ImportError:
    print("ERROR: censusdis package not installed.")
    print("Please install it with: pip install censusdis")
    sys.exit(1)

# Configuration
CENSUS_API_KEY = os.getenv('CENSUS_API_KEY', '')
if not CENSUS_API_KEY:
    print("="*80)
    print("CENSUS API KEY REQUIRED")
    print("="*80)
    print("Please set your Census API key:")
    print("1. Get a free API key from: https://api.census.gov/data/key_signup.html")
    print("2. Set it as an environment variable:")
    print("   export CENSUS_API_KEY='your_key_here'")
    print("   OR")
    print("3. Edit this script and set CENSUS_API_KEY = 'your_key_here'")
    print("="*80)
    sys.exit(1)

# Output directory
OUTPUT_DIR = '../Data/census'
os.makedirs(OUTPUT_DIR, exist_ok=True)

print("="*80)
print("CENSUS DATA ACQUISITION")
print("="*80)
print(f"Output directory: {OUTPUT_DIR}")
print(f"API Key: {'*' * (len(CENSUS_API_KEY) - 4) + CENSUS_API_KEY[-4:]}")
print()

# Years to pull (ACS 5-Year estimates)
# Note: ZCTA available from 2020 onwards, earlier years may need different geography
YEARS = [2023, 2022, 2021, 2020]  # Start with years that support ZCTA
# Will add 2019-2014 if needed with alternative approach
DATASET = 'acs/acs5'  # 5-Year American Community Survey

# Variable definitions
VARIABLES = {
    # Population
    'B01001_001E': 'Total_Population',
    
    # Household Income
    'B19013_001E': 'Median_Household_Income',
    'B19001_001E': 'Total_Households',
    'B19001_014E': 'Households_100k_125k',
    'B19001_015E': 'Households_125k_150k',
    'B19001_016E': 'Households_150k_200k',
    'B19001_017E': 'Households_200k_plus',
    
    # Poverty
    'B17001_001E': 'Total_Population_For_Poverty',
    'B17001_002E': 'Population_In_Poverty',
    
    # Race/Ethnicity
    'B03002_001E': 'Total_Population_For_Race',
    'B03002_003E': 'White_Alone',
    'B03002_004E': 'Black_Alone',
    'B03002_006E': 'Asian_Alone',
    'B03002_012E': 'Hispanic_Or_Latino',
}

def pull_census_data(year, variables_dict):
    """Pull Census data for a given year"""
    print(f"Pulling Census data for year {year}...")
    
    try:
        # Download data for all ZCTAs
        # Use keyword arguments for geography
        variables_list = list(variables_dict.keys())
        
        # Download with zip code tabulation area geography
        df = ced.download(
            DATASET,
            year,
            download_variables=variables_list,
            zip_code_tabulation_area="*",
            api_key=CENSUS_API_KEY
        )
        
        # Rename variables
        rename_dict = {k: v for k, v in variables_dict.items()}
        df = df.rename(columns=rename_dict)
        
        # Rename zip code column (check for different possible names)
        zip_col_names = ['zip code tabulation area', 'ZIP_CODE_TABULATION_AREA', 'ZCTA']
        for col_name in zip_col_names:
            if col_name in df.columns:
                df = df.rename(columns={col_name: 'ZCTA'})
                break
        
        # If no ZCTA column found, check for any column that looks like zip codes
        if 'ZCTA' not in df.columns:
            # Look for columns that might contain zip codes
            for col in df.columns:
                if 'zip' in col.lower() or 'zcta' in col.lower():
                    df = df.rename(columns={col: 'ZCTA'})
                    break
        
        # Convert numeric columns
        numeric_cols = [v for v in variables_dict.values() if v != 'ZCTA']
        for col in numeric_cols:
            df[col] = pd.to_numeric(df[col], errors='coerce')
        
        print(f"  Retrieved {len(df)} ZCTAs")
        return df
        
    except Exception as e:
        print(f"  ERROR pulling data for {year}: {str(e)}")
        return None

def calculate_derived_metrics(df, year):
    """Calculate derived metrics from raw Census data"""
    df = df.copy()
    
    # Calculate % households with income > $100K
    income_cols = ['Households_100k_125k', 'Households_125k_150k', 
                   'Households_150k_200k', 'Households_200k_plus']
    if all(col in df.columns for col in income_cols):
        df['Households_Over_100K'] = df[income_cols].sum(axis=1)
        df['Pct_Households_Over_100K'] = (df['Households_Over_100K'] / df['Total_Households'] * 100).round(2)
    else:
        df['Pct_Households_Over_100K'] = np.nan
    
    # Calculate poverty rate
    if 'Population_In_Poverty' in df.columns and 'Total_Population_For_Poverty' in df.columns:
        df['Poverty_Rate'] = (df['Population_In_Poverty'] / df['Total_Population_For_Poverty'] * 100).round(2)
    else:
        df['Poverty_Rate'] = np.nan
    
    # Calculate demographic percentages
    if 'Total_Population_For_Race' in df.columns:
        total_pop = df['Total_Population_For_Race']
        
        if 'Hispanic_Or_Latino' in df.columns:
            df['Pct_Hispanic'] = (df['Hispanic_Or_Latino'] / total_pop * 100).round(2)
        else:
            df['Pct_Hispanic'] = np.nan
            
        if 'White_Alone' in df.columns:
            df['Pct_White'] = (df['White_Alone'] / total_pop * 100).round(2)
        else:
            df['Pct_White'] = np.nan
            
        if 'Black_Alone' in df.columns:
            df['Pct_Black'] = (df['Black_Alone'] / total_pop * 100).round(2)
        else:
            df['Pct_Black'] = np.nan
            
        if 'Asian_Alone' in df.columns:
            df['Pct_Asian'] = (df['Asian_Alone'] / total_pop * 100).round(2)
        else:
            df['Pct_Asian'] = np.nan
    else:
        df['Pct_Hispanic'] = np.nan
        df['Pct_White'] = np.nan
        df['Pct_Black'] = np.nan
        df['Pct_Asian'] = np.nan
    
    df['Year'] = year
    return df

# Main execution
print("Starting Census data acquisition...")
print()

all_data = []

for year in YEARS:
    df = pull_census_data(year, VARIABLES)
    if df is not None:
        df = calculate_derived_metrics(df, year)
        all_data.append(df)
        
        # Save individual year file
        output_file = f"{OUTPUT_DIR}/acs_{year}.csv"
        df.to_csv(output_file, index=False)
        print(f"  Saved to {output_file}")
    print()

# Combine all years
if all_data:
    combined_df = pd.concat(all_data, ignore_index=True)
    combined_file = f"{OUTPUT_DIR}/acs_combined.csv"
    combined_df.to_csv(combined_file, index=False)
    print(f"Combined data saved to {combined_file}")
    print(f"Total records: {len(combined_df)}")
    print(f"Years covered: {combined_df['Year'].min()} - {combined_df['Year'].max()}")
    
    # Calculate growth rates
    print("\nCalculating growth rates...")
    print(f"Processing {len(combined_df['ZCTA'].unique())} unique ZCTAs...")
    
    # Get unique ZCTAs
    zctas = combined_df['ZCTA'].unique()
    
    growth_data = []
    processed = 0
    
    for zcta in zctas:
        processed += 1
        if processed % 5000 == 0:
            print(f"  Processed {processed}/{len(zctas)} ZCTAs...")
        zcta_data = combined_df[combined_df['ZCTA'] == zcta].sort_values('Year')
        
        if len(zcta_data) < 2:
            continue
        
        # Get latest year (2023)
        latest = zcta_data[zcta_data['Year'] == 2023].iloc[0] if 2023 in zcta_data['Year'].values else None
        if latest is None:
            latest = zcta_data.iloc[-1]
        
        # Get 3 years ago (2020)
        three_years_ago = zcta_data[zcta_data['Year'] == 2020].iloc[0] if 2020 in zcta_data['Year'].values else None
        
        # Get 5 years ago (2018)
        five_years_ago = zcta_data[zcta_data['Year'] == 2018].iloc[0] if 2018 in zcta_data['Year'].values else None
        
        row = {
            'ZCTA': zcta,
            'Population_Latest': latest['Total_Population'] if pd.notna(latest['Total_Population']) else 'no data',
            'Population_3yr_Ago': three_years_ago['Total_Population'] if three_years_ago is not None and pd.notna(three_years_ago['Total_Population']) else 'no data',
            'Population_5yr_Ago': five_years_ago['Total_Population'] if five_years_ago is not None and pd.notna(five_years_ago['Total_Population']) else 'no data',
            'Population_3yr_Growth_%': 'no data',
            'Population_5yr_Growth_%': 'no data',
            'HHI_Latest': latest['Median_Household_Income'] if pd.notna(latest['Median_Household_Income']) else 'no data',
            'HHI_3yr_Ago': three_years_ago['Median_Household_Income'] if three_years_ago is not None and pd.notna(three_years_ago['Median_Household_Income']) else 'no data',
            'HHI_5yr_Ago': five_years_ago['Median_Household_Income'] if five_years_ago is not None and pd.notna(five_years_ago['Median_Household_Income']) else 'no data',
            'HHI_3yr_Growth_%': 'no data',
            'HHI_5yr_Growth_%': 'no data',
            'Pct_Households_Over_100K': latest['Pct_Households_Over_100K'] if pd.notna(latest['Pct_Households_Over_100K']) else 'no data',
            'Poverty_Rate': latest['Poverty_Rate'] if pd.notna(latest['Poverty_Rate']) else 'no data',
            'Pct_Hispanic': latest['Pct_Hispanic'] if pd.notna(latest['Pct_Hispanic']) else 'no data',
            'Pct_White': latest['Pct_White'] if pd.notna(latest['Pct_White']) else 'no data',
            'Pct_Black': latest['Pct_Black'] if pd.notna(latest['Pct_Black']) else 'no data',
            'Pct_Asian': latest['Pct_Asian'] if pd.notna(latest['Pct_Asian']) else 'no data',
        }
        
        # Calculate growth rates
        if row['Population_Latest'] != 'no data' and row['Population_3yr_Ago'] != 'no data':
            try:
                pop_latest = float(row['Population_Latest'])
                pop_3yr = float(row['Population_3yr_Ago'])
                if pop_3yr > 0:
                    row['Population_3yr_Growth_%'] = round(((pop_latest / pop_3yr) ** (1/3) - 1) * 100, 2)
            except:
                pass
        
        if row['Population_Latest'] != 'no data' and row['Population_5yr_Ago'] != 'no data':
            try:
                pop_latest = float(row['Population_Latest'])
                pop_5yr = float(row['Population_5yr_Ago'])
                if pop_5yr > 0:
                    row['Population_5yr_Growth_%'] = round(((pop_latest / pop_5yr) ** (1/5) - 1) * 100, 2)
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
        
        if row['HHI_Latest'] != 'no data' and row['HHI_5yr_Ago'] != 'no data':
            try:
                hhi_latest = float(row['HHI_Latest'])
                hhi_5yr = float(row['HHI_5yr_Ago'])
                if hhi_5yr > 0:
                    row['HHI_5yr_Growth_%'] = round(((hhi_latest / hhi_5yr) ** (1/5) - 1) * 100, 2)
            except:
                pass
        
        growth_data.append(row)
    
    growth_df = pd.DataFrame(growth_data)
    growth_file = f"{OUTPUT_DIR}/census_growth_metrics.csv"
    growth_df.to_csv(growth_file, index=False)
    print(f"Growth metrics saved to {growth_file}")
    print(f"ZCTAs processed: {len(growth_df)}")
else:
    print("ERROR: No data was successfully retrieved.")

print("\n" + "="*80)
print("CENSUS DATA ACQUISITION COMPLETE")
print("="*80)
