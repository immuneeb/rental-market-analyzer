"""
Fix Data Gaps and Improve Data Quality
1. Fill ZORDI gaps using Metro match, then US national average as fallback
2. Fill crime data gaps using county-level data
3. Add missing metrics to US averages (ZORDI, Vacancy)
4. Ensure Crime_Pct_Change_3yr is used as the quantitative metric
"""

import pandas as pd
import numpy as np
import os

# Paths
DATA_DIR = '../Data'

print("="*80)
print("FIXING DATA GAPS AND IMPROVING DATA QUALITY")
print("="*80)

# Load master file
master_file = f'{DATA_DIR}/master_zip_data.csv'
df = pd.read_csv(master_file)
df['ZIP'] = df['ZIP'].astype(str).str.zfill(5)
print(f"\nLoaded master file: {len(df)} ZIP codes")

# =============================================================================
# PART 1: FIX ZORDI - Fill gaps with US national average
# =============================================================================
print("\n" + "="*80)
print("PART 1: FIXING ZORDI GAPS")
print("="*80)

# Load ZORDI source to get US national values
zordi_file = f'{DATA_DIR}/Metro_zordi_uc_sfrcondomfr_month.csv'
zordi_df = pd.read_csv(zordi_file)

# Get date columns
date_cols = [col for col in zordi_df.columns if col.startswith('20')]

# Get US national row
us_row = zordi_df[zordi_df['RegionType'] == 'country']
if len(us_row) > 0:
    us_zordi_latest = us_row[date_cols[-1]].values[0]
    us_zordi_1yr_ago = us_row[date_cols[-12]].values[0] if len(date_cols) >= 12 else np.nan
    us_zordi_1yr_change = us_zordi_latest - us_zordi_1yr_ago if not pd.isna(us_zordi_1yr_ago) else np.nan
    us_zordi_3yr_avg = us_row[date_cols[-36:]].mean(axis=1).values[0] if len(date_cols) >= 36 else us_row[date_cols].mean(axis=1).values[0]
    
    print(f"US National ZORDI Latest: {us_zordi_latest}")
    print(f"US National ZORDI 1yr Change: {us_zordi_1yr_change}")
    print(f"US National ZORDI 3yr Avg: {us_zordi_3yr_avg:.1f}")
else:
    print("WARNING: US national ZORDI not found!")
    us_zordi_latest = np.nan
    us_zordi_1yr_change = np.nan
    us_zordi_3yr_avg = np.nan

# Check current ZORDI coverage
zordi_before = df['ZORDI_Latest'].notna().sum()
print(f"\nZORDI before fix: {zordi_before}/{len(df)} ({100*zordi_before/len(df):.1f}%)")

# Fill missing ZORDI with US national average
df['ZORDI_Latest'] = df['ZORDI_Latest'].fillna(us_zordi_latest)
df['ZORDI_1yr_Change'] = df['ZORDI_1yr_Change'].fillna(us_zordi_1yr_change)
df['ZORDI_3yr_Avg'] = df['ZORDI_3yr_Avg'].fillna(us_zordi_3yr_avg)

zordi_after = df['ZORDI_Latest'].notna().sum()
print(f"ZORDI after fix: {zordi_after}/{len(df)} ({100*zordi_after/len(df):.1f}%)")

# =============================================================================
# PART 2: FIX CRIME DATA - Fill gaps with county/state averages
# =============================================================================
print("\n" + "="*80)
print("PART 2: FIXING CRIME DATA GAPS")
print("="*80)

crime_before = df['Total_Crime_Rate_Per_100K'].notna().sum()
crime_pct_before = df['Crime_Pct_Change_3yr'].notna().sum()
print(f"Total_Crime_Rate_Per_100K before: {crime_before}/{len(df)} ({100*crime_before/len(df):.1f}%)")
print(f"Crime_Pct_Change_3yr before: {crime_pct_before}/{len(df)} ({100*crime_pct_before/len(df):.1f}%)")

# Calculate county-level crime averages from existing ZIP data
print("\nCalculating county-level crime averages from ZIP data...")
county_crime = df.groupby('County').agg({
    'Violent_Crime_Rate_Per_100K': 'mean',
    'Property_Crime_Rate_Per_100K': 'mean',
    'Total_Crime_Rate_Per_100K': 'mean',
    'Crime_Pct_Change_3yr': 'mean'
}).reset_index()
county_crime.columns = ['County', 'County_Violent_Crime', 'County_Property_Crime', 
                         'County_Total_Crime', 'County_Crime_Pct_Change']

print(f"County averages calculated for {len(county_crime)} counties")

# Calculate state-level crime averages as secondary fallback
state_crime = df.groupby('State').agg({
    'Violent_Crime_Rate_Per_100K': 'mean',
    'Property_Crime_Rate_Per_100K': 'mean',
    'Total_Crime_Rate_Per_100K': 'mean',
    'Crime_Pct_Change_3yr': 'mean'
}).reset_index()
state_crime.columns = ['State', 'State_Violent_Crime', 'State_Property_Crime',
                        'State_Total_Crime', 'State_Crime_Pct_Change']

print(f"State averages calculated for {len(state_crime)} states")

# Merge county averages
df = df.merge(county_crime, on='County', how='left')

# Merge state averages
df = df.merge(state_crime, on='State', how='left')

# Fill missing crime data: prefer county, then state
df['Violent_Crime_Rate_Per_100K'] = df['Violent_Crime_Rate_Per_100K'].fillna(df['County_Violent_Crime'])
df['Violent_Crime_Rate_Per_100K'] = df['Violent_Crime_Rate_Per_100K'].fillna(df['State_Violent_Crime'])

df['Property_Crime_Rate_Per_100K'] = df['Property_Crime_Rate_Per_100K'].fillna(df['County_Property_Crime'])
df['Property_Crime_Rate_Per_100K'] = df['Property_Crime_Rate_Per_100K'].fillna(df['State_Property_Crime'])

df['Total_Crime_Rate_Per_100K'] = df['Total_Crime_Rate_Per_100K'].fillna(df['County_Total_Crime'])
df['Total_Crime_Rate_Per_100K'] = df['Total_Crime_Rate_Per_100K'].fillna(df['State_Total_Crime'])

df['Crime_Pct_Change_3yr'] = df['Crime_Pct_Change_3yr'].fillna(df['County_Crime_Pct_Change'])
df['Crime_Pct_Change_3yr'] = df['Crime_Pct_Change_3yr'].fillna(df['State_Crime_Pct_Change'])

# Drop temp columns
df = df.drop(columns=['County_Violent_Crime', 'County_Property_Crime', 'County_Total_Crime', 
                      'County_Crime_Pct_Change', 'State_Violent_Crime', 'State_Property_Crime',
                      'State_Total_Crime', 'State_Crime_Pct_Change'])

crime_after = df['Total_Crime_Rate_Per_100K'].notna().sum()
crime_pct_after = df['Crime_Pct_Change_3yr'].notna().sum()
print(f"\nTotal_Crime_Rate_Per_100K after: {crime_after}/{len(df)} ({100*crime_after/len(df):.1f}%)")
print(f"Crime_Pct_Change_3yr after: {crime_pct_after}/{len(df)} ({100*crime_pct_after/len(df):.1f}%)")

# =============================================================================
# PART 3: UPDATE CRIME TREND TO QUANTITATIVE
# =============================================================================
print("\n" + "="*80)
print("PART 3: ENSURING CRIME_PCT_CHANGE_3YR IS PRIMARY METRIC")
print("="*80)

# The Crime_Trend column is categorical, but we already have Crime_Pct_Change_3yr
# Make sure Crime_vs_US_Avg is calculated based on the quantitative metric
us_crime_avg = df['Total_Crime_Rate_Per_100K'].mean()
print(f"US Average Total Crime Rate: {us_crime_avg:.1f} per 100K")

# Recalculate Crime_vs_US_Avg based on actual crime rates
df['Crime_vs_US_Avg'] = df['Total_Crime_Rate_Per_100K'].apply(
    lambda x: 'below' if pd.notna(x) and x < us_crime_avg else ('above' if pd.notna(x) else '')
)

# =============================================================================
# PART 4: FILL VACANCY RATE GAPS IF ANY
# =============================================================================
print("\n" + "="*80)
print("PART 4: CHECKING VACANCY RATE DATA")
print("="*80)

vacancy_filled = df['Rental_Vacancy_Rate_%'].notna().sum()
print(f"Rental_Vacancy_Rate_% coverage: {vacancy_filled}/{len(df)} ({100*vacancy_filled/len(df):.1f}%)")

# If any gaps, fill with county/state averages
if vacancy_filled < len(df):
    print("Filling vacancy rate gaps with county averages...")
    county_vacancy = df.groupby('County')['Rental_Vacancy_Rate_%'].mean().reset_index()
    county_vacancy.columns = ['County', 'County_Vacancy']
    df = df.merge(county_vacancy, on='County', how='left')
    df['Rental_Vacancy_Rate_%'] = df['Rental_Vacancy_Rate_%'].fillna(df['County_Vacancy'])
    df = df.drop(columns=['County_Vacancy'])
    print(f"After fix: {df['Rental_Vacancy_Rate_%'].notna().sum()}/{len(df)}")

# =============================================================================
# PART 5: UPDATE US AVERAGES REFERENCE
# =============================================================================
print("\n" + "="*80)
print("PART 5: UPDATING US AVERAGES REFERENCE")
print("="*80)

# Calculate new averages including ZORDI and Vacancy
metrics_to_add = [
    'ZORDI_Latest',
    'ZORDI_1yr_Change', 
    'ZORDI_3yr_Avg',
    'Rental_Vacancy_Rate_%',
    'Vacancy_Rate_%'
]

# Load existing US averages
us_avg_file = f'{DATA_DIR}/us_averages_reference.csv'
us_avg_df = pd.read_csv(us_avg_file)
print(f"Current US averages: {len(us_avg_df)} metrics")

# Add new metrics
new_rows = []
for metric in metrics_to_add:
    if metric in df.columns and metric not in us_avg_df['Metric'].values:
        values = pd.to_numeric(df[metric], errors='coerce').dropna()
        if len(values) > 0:
            new_rows.append({
                'Metric': metric,
                'US_Mean': values.mean(),
                'US_Median': values.median(),
                'Data_Points': len(values)
            })
            print(f"  Added: {metric} (mean={values.mean():.2f}, median={values.median():.2f})")

if new_rows:
    us_avg_df = pd.concat([us_avg_df, pd.DataFrame(new_rows)], ignore_index=True)
    
# Update existing metrics with new data
for idx, row in us_avg_df.iterrows():
    metric = row['Metric']
    if metric in df.columns:
        values = pd.to_numeric(df[metric], errors='coerce').dropna()
        if len(values) > 0:
            us_avg_df.loc[idx, 'US_Mean'] = values.mean()
            us_avg_df.loc[idx, 'US_Median'] = values.median()
            us_avg_df.loc[idx, 'Data_Points'] = len(values)

us_avg_df.to_csv(us_avg_file, index=False)
print(f"\nUS averages updated: {len(us_avg_df)} metrics")

# =============================================================================
# SAVE UPDATED MASTER FILE
# =============================================================================
print("\n" + "="*80)
print("SAVING UPDATED MASTER FILE")
print("="*80)

df.to_csv(master_file, index=False)
print(f"Saved: {master_file}")

# Final summary
print("\n" + "="*80)
print("SUMMARY")
print("="*80)
print(f"ZORDI_Latest: {df['ZORDI_Latest'].notna().sum()}/{len(df)} ({100*df['ZORDI_Latest'].notna().sum()/len(df):.1f}%)")
print(f"Total_Crime_Rate_Per_100K: {df['Total_Crime_Rate_Per_100K'].notna().sum()}/{len(df)} ({100*df['Total_Crime_Rate_Per_100K'].notna().sum()/len(df):.1f}%)")
print(f"Crime_Pct_Change_3yr: {df['Crime_Pct_Change_3yr'].notna().sum()}/{len(df)} ({100*df['Crime_Pct_Change_3yr'].notna().sum()/len(df):.1f}%)")
print(f"Rental_Vacancy_Rate_%: {df['Rental_Vacancy_Rate_%'].notna().sum()}/{len(df)} ({100*df['Rental_Vacancy_Rate_%'].notna().sum()/len(df):.1f}%)")

print("\n✅ Data quality improvements complete!")
