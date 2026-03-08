"""
Process FBI Crime Data and Map to ZIP Codes
Downloads city-level crime data from FBI UCR and maps to ZIP codes
"""

import pandas as pd
import numpy as np
import os

# Paths
DATA_DIR = '../Data'
CRIME_DIR = f'{DATA_DIR}/crime'
MAPPING_DIR = f'{DATA_DIR}/mappings'
OUTPUT_DIR = f'{DATA_DIR}/crime'

print("="*80)
print("FBI CRIME DATA PROCESSING")
print("="*80)

# Load all years of crime data
print("\nStep 1: Loading FBI crime data files...")
crime_years = {}
for year in [2021, 2022, 2023, 2024]:
    file_path = f'{CRIME_DIR}/FBI_crimedata-{year}.csv'
    if os.path.exists(file_path):
        # These files use semicolon as delimiter
        df = pd.read_csv(file_path, sep=';')
        df['Year'] = year
        crime_years[year] = df
        print(f"  Loaded {year}: {len(df)} cities")
    else:
        print(f"  Warning: {file_path} not found")

# Combine all years
all_crime = pd.concat(crime_years.values(), ignore_index=True)
print(f"\nTotal records across all years: {len(all_crime)}")

# Standardize column names and state names
print("\nStep 2: Standardizing data...")
all_crime['State'] = all_crime['State'].str.upper().str.strip()
all_crime['City'] = all_crime['City'].str.strip()

# Create a standardized city name for matching (lowercase, no special chars)
def standardize_city(city):
    if pd.isna(city):
        return ''
    city = str(city).lower().strip()
    # Remove common suffixes
    for suffix in [' city', ' town', ' village', ' metro', ' metropolitan', ' township']:
        city = city.replace(suffix, '')
    # Standardize saint/st
    city = city.replace('saint ', 'st ')
    city = city.replace('st. ', 'st ')
    return city

all_crime['City_Std'] = all_crime['City'].apply(standardize_city)

# Calculate crime rates per 100K population
print("\nStep 3: Calculating crime rates per 100K population...")
all_crime['Population'] = pd.to_numeric(all_crime['Population'], errors='coerce')

# Crime rate calculations (per 100K)
for col in ['Violent_crime', 'Property_crime']:
    if col in all_crime.columns:
        all_crime[col] = pd.to_numeric(all_crime[col], errors='coerce')
        rate_col = col.replace('_crime', '_Crime_Rate_Per_100K')
        all_crime[rate_col] = (all_crime[col] / all_crime['Population']) * 100000
        all_crime[rate_col] = all_crime[rate_col].round(1)

# Total crime rate
all_crime['Total_Crime_Rate_Per_100K'] = (
    all_crime['Violent_Crime_Rate_Per_100K'].fillna(0) + 
    all_crime['Property_Crime_Rate_Per_100K'].fillna(0)
).round(1)

# Get latest year crime rates and trends
print("\nStep 4: Calculating crime trends (3-year change)...")

# State abbreviation mapping
state_abbrev = {
    'ALABAMA': 'AL', 'ALASKA': 'AK', 'ARIZONA': 'AZ', 'ARKANSAS': 'AR', 'CALIFORNIA': 'CA',
    'COLORADO': 'CO', 'CONNECTICUT': 'CT', 'DELAWARE': 'DE', 'FLORIDA': 'FL', 'GEORGIA': 'GA',
    'HAWAII': 'HI', 'IDAHO': 'ID', 'ILLINOIS': 'IL', 'INDIANA': 'IN', 'IOWA': 'IA',
    'KANSAS': 'KS', 'KENTUCKY': 'KY', 'LOUISIANA': 'LA', 'MAINE': 'ME', 'MARYLAND': 'MD',
    'MASSACHUSETTS': 'MA', 'MICHIGAN': 'MI', 'MINNESOTA': 'MN', 'MISSISSIPPI': 'MS', 'MISSOURI': 'MO',
    'MONTANA': 'MT', 'NEBRASKA': 'NE', 'NEVADA': 'NV', 'NEW HAMPSHIRE': 'NH', 'NEW JERSEY': 'NJ',
    'NEW MEXICO': 'NM', 'NEW YORK': 'NY', 'NORTH CAROLINA': 'NC', 'NORTH DAKOTA': 'ND', 'OHIO': 'OH',
    'OKLAHOMA': 'OK', 'OREGON': 'OR', 'PENNSYLVANIA': 'PA', 'RHODE ISLAND': 'RI', 'SOUTH CAROLINA': 'SC',
    'SOUTH DAKOTA': 'SD', 'TENNESSEE': 'TN', 'TEXAS': 'TX', 'UTAH': 'UT', 'VERMONT': 'VT',
    'VIRGINIA': 'VA', 'WASHINGTON': 'WA', 'WEST VIRGINIA': 'WV', 'WISCONSIN': 'WI', 'WYOMING': 'WY',
    'DISTRICT OF COLUMBIA': 'DC'
}
all_crime['State_Abbrev'] = all_crime['State'].map(state_abbrev)

# Create city-level summary with latest data and trends
city_crime_summary = []

for (state, city_std), group in all_crime.groupby(['State_Abbrev', 'City_Std']):
    if pd.isna(state) or not city_std:
        continue
    
    group_sorted = group.sort_values('Year')
    latest = group_sorted.iloc[-1]
    
    # Get trend (compare earliest to latest)
    if len(group_sorted) >= 2:
        earliest = group_sorted.iloc[0]
        if earliest['Total_Crime_Rate_Per_100K'] > 0:
            pct_change = ((latest['Total_Crime_Rate_Per_100K'] - earliest['Total_Crime_Rate_Per_100K']) 
                         / earliest['Total_Crime_Rate_Per_100K'] * 100)
            if pct_change < -5:
                trend = 'declining'
            elif pct_change > 5:
                trend = 'increasing'
            else:
                trend = 'stable'
        else:
            trend = 'no data'
            pct_change = np.nan
    else:
        trend = 'insufficient data'
        pct_change = np.nan
    
    city_crime_summary.append({
        'State': state,
        'City': latest['City'],
        'City_Std': city_std,
        'Population': latest['Population'],
        'Violent_Crime_Rate_Per_100K': latest['Violent_Crime_Rate_Per_100K'],
        'Property_Crime_Rate_Per_100K': latest['Property_Crime_Rate_Per_100K'],
        'Total_Crime_Rate_Per_100K': latest['Total_Crime_Rate_Per_100K'],
        'Crime_Trend': trend,
        'Crime_Pct_Change_3yr': round(pct_change, 1) if not pd.isna(pct_change) else np.nan,
        'Data_Year': int(latest['Year'])
    })

city_crime_df = pd.DataFrame(city_crime_summary)
print(f"  Processed {len(city_crime_df)} unique city-state combinations")

# Save city-level crime summary
city_crime_file = f'{OUTPUT_DIR}/city_crime_summary.csv'
city_crime_df.to_csv(city_crime_file, index=False)
print(f"  Saved city crime summary: {city_crime_file}")

# Load ZIP to City mapping
print("\nStep 5: Mapping crime data to ZIP codes...")
zip_to_city = pd.read_csv(f'{MAPPING_DIR}/zip_to_city.csv')
print(f"  Loaded {len(zip_to_city)} ZIP-to-City mappings")

# Standardize city names in mapping
zip_to_city['City_Std'] = zip_to_city['City'].apply(standardize_city)

# Merge crime data to ZIP codes
zip_crime = zip_to_city.merge(
    city_crime_df[['State', 'City_Std', 'Violent_Crime_Rate_Per_100K', 
                   'Property_Crime_Rate_Per_100K', 'Total_Crime_Rate_Per_100K',
                   'Crime_Trend', 'Crime_Pct_Change_3yr', 'Data_Year']],
    on=['State', 'City_Std'],
    how='left'
)

# Count matches
matched = zip_crime['Total_Crime_Rate_Per_100K'].notna().sum()
print(f"  Matched {matched} of {len(zip_crime)} ZIP codes ({100*matched/len(zip_crime):.1f}%)")

# Mark unmatched as 'no data'
zip_crime['Crime_Trend'] = zip_crime['Crime_Trend'].fillna('no data')

# Save ZIP-level crime data
zip_crime_file = f'{OUTPUT_DIR}/zip_crime_data.csv'
zip_crime.to_csv(zip_crime_file, index=False)
print(f"  Saved ZIP crime data: {zip_crime_file}")

# Update master ZIP data
print("\nStep 6: Updating master ZIP data file...")
master_file = f'{DATA_DIR}/master_zip_data.csv'
if os.path.exists(master_file):
    master_df = pd.read_csv(master_file)
    
    # Ensure ZIP column is string type for matching
    master_df['ZIP'] = master_df['ZIP'].astype(str).str.zfill(5)
    zip_crime['ZIP'] = zip_crime['ZIP'].astype(str).str.zfill(5)
    
    # Remove old crime columns if they exist
    crime_cols_to_remove = [col for col in master_df.columns if 'Crime' in col and col != 'ZIP']
    if crime_cols_to_remove:
        master_df = master_df.drop(columns=crime_cols_to_remove)
    
    # Merge new crime data
    crime_cols_to_add = ['ZIP', 'Violent_Crime_Rate_Per_100K', 'Property_Crime_Rate_Per_100K',
                         'Total_Crime_Rate_Per_100K', 'Crime_Trend', 'Crime_Pct_Change_3yr']
    zip_crime_subset = zip_crime[crime_cols_to_add].copy()
    
    master_df = master_df.merge(zip_crime_subset, on='ZIP', how='left')
    
    # Fill missing crime data with 'no data' string for trend, NaN for rates
    master_df['Crime_Trend'] = master_df['Crime_Trend'].fillna('no data')
    
    # Save updated master file
    master_df.to_csv(master_file, index=False)
    print(f"  Updated master file: {master_file}")
    print(f"  Total records: {len(master_df)}")
    
    # Show summary stats
    print("\n" + "="*80)
    print("CRIME DATA SUMMARY")
    print("="*80)
    crime_matched = master_df['Total_Crime_Rate_Per_100K'].notna().sum()
    print(f"ZIP codes with crime data: {crime_matched} ({100*crime_matched/len(master_df):.1f}%)")
    
    print("\nCrime trend distribution:")
    print(master_df['Crime_Trend'].value_counts())
    
    print("\nCrime rate statistics (per 100K population):")
    for col in ['Violent_Crime_Rate_Per_100K', 'Property_Crime_Rate_Per_100K', 'Total_Crime_Rate_Per_100K']:
        if col in master_df.columns:
            stats = master_df[col].describe()
            print(f"  {col}:")
            print(f"    Mean: {stats['mean']:.1f}, Median: {stats['50%']:.1f}")
            print(f"    Min: {stats['min']:.1f}, Max: {stats['max']:.1f}")
else:
    print(f"  Warning: Master file not found at {master_file}")

print("\n" + "="*80)
print("CRIME DATA PROCESSING COMPLETE")
print("="*80)
