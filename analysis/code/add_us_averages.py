"""
Add US Averages to Master Data and Create Reference Table
Removes redundant nationwide average columns
"""

import pandas as pd
import numpy as np
import os

# Paths
DATA_DIR = '../Data'

print("="*80)
print("ADDING US AVERAGES TO MASTER DATA")
print("="*80)

# Load master file
master_file = f'{DATA_DIR}/master_zip_data.csv'
df = pd.read_csv(master_file)
print(f"\nLoaded {len(df)} ZIP codes")

# Define metrics to calculate US averages for
numeric_metrics = [
    'Unlevered_Cash_Flow_ROI_%',
    'Unlevered_Appreciation_ROI_%',
    'Unlevered_Total_ROI_%',
    'Recent_ZHVI',
    'Recent_ZORI',
    'Rental_Prices_3yr_Growth_%',
    'Appreciation_From_History_%',
    'Appreciation_From_Forecast_%',
    'Population_3yr_Growth_%',
    'HHI_3yr_Growth_%',
    'HHI_Latest',
    'Pct_Households_Over_100K',
    'Poverty_Rate',
    'County_Unemployment_Rate_%',
    'Pct_Hispanic',
    'Pct_White',
    'Pct_Black',
    'Pct_Asian',
    'Violent_Crime_Rate_Per_100K',
    'Property_Crime_Rate_Per_100K',
    'Total_Crime_Rate_Per_100K',
    'Crime_Pct_Change_3yr'
]

# Calculate US averages
print("\nCalculating US averages...")
us_averages = {}
for col in numeric_metrics:
    if col in df.columns:
        # Convert to numeric, coercing errors
        numeric_col = pd.to_numeric(df[col], errors='coerce')
        avg = numeric_col.mean()
        median = numeric_col.median()
        us_averages[col] = {
            'mean': round(avg, 2) if not pd.isna(avg) else None,
            'median': round(median, 2) if not pd.isna(median) else None,
            'count': numeric_col.notna().sum()
        }
        print(f"  {col}: Mean={us_averages[col]['mean']}, Median={us_averages[col]['median']}")

# Create US averages reference table
print("\nCreating US averages reference table...")
averages_data = []
for metric, values in us_averages.items():
    averages_data.append({
        'Metric': metric,
        'US_Mean': values['mean'],
        'US_Median': values['median'],
        'Data_Points': values['count']
    })

averages_df = pd.DataFrame(averages_data)
averages_file = f'{DATA_DIR}/us_averages_reference.csv'
averages_df.to_csv(averages_file, index=False)
print(f"  Saved: {averages_file}")

# Remove redundant nationwide average columns
print("\nRemoving redundant nationwide columns...")
cols_to_remove = ['National_Unemployment_Rate_%', 'Unemployment_vs_National']
for col in cols_to_remove:
    if col in df.columns:
        df = df.drop(columns=[col])
        print(f"  Removed: {col}")

# Add comparison columns using US averages
print("\nAdding comparison columns...")

# Unemployment comparison (using calculated average)
if 'County_Unemployment_Rate_%' in df.columns:
    us_unemp_avg = us_averages['County_Unemployment_Rate_%']['mean']
    df['County_Unemployment_Rate_%'] = pd.to_numeric(df['County_Unemployment_Rate_%'], errors='coerce')
    df['Unemployment_vs_US_Avg'] = df['County_Unemployment_Rate_%'].apply(
        lambda x: 'below' if x < us_unemp_avg else ('above' if x > us_unemp_avg else 'at')
        if pd.notna(x) else 'no data'
    )
    print(f"  Added Unemployment_vs_US_Avg (avg: {us_unemp_avg}%)")

# Crime comparison
if 'Total_Crime_Rate_Per_100K' in df.columns:
    us_crime_avg = us_averages['Total_Crime_Rate_Per_100K']['mean']
    df['Total_Crime_Rate_Per_100K'] = pd.to_numeric(df['Total_Crime_Rate_Per_100K'], errors='coerce')
    df['Crime_vs_US_Avg'] = df['Total_Crime_Rate_Per_100K'].apply(
        lambda x: 'below' if x < us_crime_avg else ('above' if x > us_crime_avg else 'at')
        if pd.notna(x) else 'no data'
    )
    print(f"  Added Crime_vs_US_Avg (avg: {us_crime_avg} per 100K)")

# Poverty comparison
if 'Poverty_Rate' in df.columns:
    us_poverty_avg = us_averages['Poverty_Rate']['mean']
    df['Poverty_Rate'] = pd.to_numeric(df['Poverty_Rate'], errors='coerce')
    df['Poverty_vs_US_Avg'] = df['Poverty_Rate'].apply(
        lambda x: 'below' if x < us_poverty_avg else ('above' if x > us_poverty_avg else 'at')
        if pd.notna(x) else 'no data'
    )
    print(f"  Added Poverty_vs_US_Avg (avg: {us_poverty_avg}%)")

# HHI comparison
if 'HHI_Latest' in df.columns:
    us_hhi_avg = us_averages['HHI_Latest']['mean']
    df['HHI_Latest'] = pd.to_numeric(df['HHI_Latest'], errors='coerce')
    df['HHI_vs_US_Avg'] = df['HHI_Latest'].apply(
        lambda x: 'above' if x > us_hhi_avg else ('below' if x < us_hhi_avg else 'at')
        if pd.notna(x) else 'no data'
    )
    print(f"  Added HHI_vs_US_Avg (avg: ${us_hhi_avg:,.0f})")

# Save updated master file
df.to_csv(master_file, index=False)
print(f"\nUpdated master file: {master_file}")
print(f"Total columns: {len(df.columns)}")

# Print summary
print("\n" + "="*80)
print("US AVERAGES REFERENCE TABLE")
print("="*80)
print(averages_df.to_string(index=False))

print("\n" + "="*80)
print("COMPARISON COLUMNS DISTRIBUTION")
print("="*80)
for col in ['Unemployment_vs_US_Avg', 'Crime_vs_US_Avg', 'Poverty_vs_US_Avg', 'HHI_vs_US_Avg']:
    if col in df.columns:
        print(f"\n{col}:")
        print(df[col].value_counts().to_string())

print("\n" + "="*80)
print("COMPLETE")
print("="*80)
