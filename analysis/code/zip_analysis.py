import pandas as pd
import numpy as np
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Load zip-level data files
print("Loading zip-level data files...")
zhvi_df = pd.read_csv('../Data/Zip_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv')
zori_df = pd.read_csv('../Data/Zip_zori_uc_sfrcondomfr_sm_month.csv')
zhvf_growth_df = pd.read_csv('../Data/Zip_zhvf_growth_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv')

print("Data loaded successfully!")
print(f"ZHVI zips: {len(zhvi_df)}")
print(f"ZORI zips: {len(zori_df)}")
print(f"ZHVF growth zips: {len(zhvf_growth_df)}")

# Helper function to extract date columns
def get_date_columns(df):
    """Extract date columns from dataframe"""
    date_cols = [col for col in df.columns if col not in ['RegionID', 'SizeRank', 'RegionName', 'RegionType', 
                                                           'StateName', 'State', 'City', 'Metro', 'CountyName', 'BaseDate']]
    return sorted(date_cols)

# Helper function to get last N years of data
def get_last_n_years_data(df, n_years=3):
    """Get data for the last N years"""
    date_cols = get_date_columns(df)
    if len(date_cols) < n_years * 12:
        return date_cols
    return date_cols[-n_years*12:]

# Helper function to calculate annual growth from monthly data
def calculate_annual_growth(values):
    """Calculate annual growth rate from monthly values"""
    if len(values) < 12 or any(pd.isna(values)):
        return np.nan
    start_val = values[0]
    end_val = values[-1]
    if start_val <= 0 or pd.isna(start_val) or pd.isna(end_val):
        return np.nan
    return ((end_val / start_val) ** (12 / len(values)) - 1) * 100

# Helper function to calculate CAGR
def calculate_cagr(start_val, end_val, n_years):
    """Calculate Compound Annual Growth Rate"""
    if start_val <= 0 or pd.isna(start_val) or pd.isna(end_val) or n_years <= 0:
        return np.nan
    return ((end_val / start_val) ** (1 / n_years) - 1) * 100

# Initialize results list
results = []

print("\nProcessing zip codes...")

# Process each zip code that has both ZHVI and ZORI data
zhvi_region_ids = set(zhvi_df['RegionID'].unique())
zori_region_ids = set(zori_df['RegionID'].unique())
common_region_ids = zhvi_region_ids.intersection(zori_region_ids)

print(f"Zips with both ZHVI and ZORI data: {len(common_region_ids)}")

processed = 0
for region_id in common_region_ids:
    try:
        # Get corresponding rows from dataframes
        zhvi_row = zhvi_df[zhvi_df['RegionID'] == region_id]
        zori_row = zori_df[zori_df['RegionID'] == region_id]
        zhvf_row = zhvf_growth_df[zhvf_growth_df['RegionID'] == region_id]
        
        if len(zhvi_row) == 0 or len(zori_row) == 0:
            continue
        
        zhvi_row = zhvi_row.iloc[0]
        zori_row = zori_row.iloc[0]
        
        # Get zip code info
        zip_code = zhvi_row['RegionName']
        city = zhvi_row.get('City', '')
        state = zhvi_row.get('State', zhvi_row.get('StateName', ''))
        metro = zhvi_row.get('Metro', '')
        county = zhvi_row.get('CountyName', '')
        
        # Get date columns
        zhvi_dates = get_date_columns(zhvi_df)
        zori_dates = get_date_columns(zori_df)
        
        # Get most recent data
        recent_zhvi = zhvi_dates[-1] if zhvi_dates else None
        recent_zori = zori_dates[-1] if zori_dates else None
        
        if not recent_zhvi or not recent_zori:
            continue
        
        # Get most recent values
        recent_zhvi_value = zhvi_row[recent_zhvi]
        recent_zori_rent = zori_row[recent_zori]
        
        if pd.isna(recent_zhvi_value) or pd.isna(recent_zori_rent) or recent_zhvi_value <= 0 or recent_zori_rent <= 0:
            continue
        
        # ===== (a) Unlevered Cash Flow ROI =====
        # Use simple 50% margin on rental inflows
        annual_rent = recent_zori_rent * 12
        cash_flow = annual_rent * 0.5
        
        # Cash flow ROI as % of purchase value (ZHVI)
        unlevered_cash_flow_roi = (cash_flow / recent_zhvi_value) * 100 if recent_zhvi_value > 0 else np.nan
        
        # ===== (b) Unlevered Appreciation ROI =====
        # Part 1: Weighted average of last 3 years growth (50%/30%/20%)
        last_3_years_dates = get_last_n_years_data(zhvi_df, 3)
        
        appreciation_from_history = np.nan
        if len(last_3_years_dates) >= 36:
            # Get values for last 3 years
            year1_dates = last_3_years_dates[:12]
            year2_dates = last_3_years_dates[12:24]
            year3_dates = last_3_years_dates[24:36]
            
            year1_values = [zhvi_row[date] for date in year1_dates if date in zhvi_row.index]
            year2_values = [zhvi_row[date] for date in year2_dates if date in zhvi_row.index]
            year3_values = [zhvi_row[date] for date in year3_dates if date in zhvi_row.index]
            
            # Calculate annual growth for each year
            year1_growth = calculate_annual_growth(year1_values) if len(year1_values) == 12 else np.nan
            year2_growth = calculate_annual_growth(year2_values) if len(year2_values) == 12 else np.nan
            year3_growth = calculate_annual_growth(year3_values) if len(year3_values) == 12 else np.nan
            
            # Weighted average: 50% / 30% / 20% (most recent year gets highest weight)
            if not all(pd.isna([year1_growth, year2_growth, year3_growth])):
                valid_growths = []
                valid_weights = []
                if not pd.isna(year3_growth):
                    valid_growths.append(year3_growth)
                    valid_weights.append(0.5)
                if not pd.isna(year2_growth):
                    valid_growths.append(year2_growth)
                    valid_weights.append(0.3)
                if not pd.isna(year1_growth):
                    valid_growths.append(year1_growth)
                    valid_weights.append(0.2)
                
                if valid_growths:
                    # Normalize weights
                    total_weight = sum(valid_weights)
                    normalized_weights = [w / total_weight for w in valid_weights]
                    appreciation_from_history = np.average(valid_growths, weights=normalized_weights)
        
        # Part 2: ZHVF forecast for 1 year out
        appreciation_from_forecast = np.nan
        if len(zhvf_row) > 0:
            zhvf_row = zhvf_row.iloc[0]
            # Get 1-year forecast (2026-10-31 if BaseDate is 2025-10-31)
            forecast_col = '2026-10-31'
            if forecast_col in zhvf_row.index:
                appreciation_from_forecast = zhvf_row[forecast_col]
                if pd.isna(appreciation_from_forecast):
                    appreciation_from_forecast = np.nan
        
        # Combine historical and forecast appreciation
        # Use forecast if available, otherwise use historical
        if not pd.isna(appreciation_from_forecast):
            unlevered_appreciation_roi = appreciation_from_forecast
        elif not pd.isna(appreciation_from_history):
            unlevered_appreciation_roi = appreciation_from_history
        else:
            unlevered_appreciation_roi = np.nan
        
        # ===== (c) Unlevered Total ROI =====
        if not pd.isna(unlevered_cash_flow_roi) and not pd.isna(unlevered_appreciation_roi):
            unlevered_total_roi = unlevered_cash_flow_roi + unlevered_appreciation_roi
        else:
            unlevered_total_roi = np.nan
        
        # ===== (d) Rental Market Demand =====
        # Calculate rental prices 3-yr growth rate
        last_3_years_zori_dates = get_last_n_years_data(zori_df, 3)
        rental_prices_3yr_growth = np.nan
        if len(last_3_years_zori_dates) >= 36:
            zori_start = zori_row[last_3_years_zori_dates[0]] if last_3_years_zori_dates[0] in zori_row.index else np.nan
            zori_end = zori_row[last_3_years_zori_dates[-1]] if last_3_years_zori_dates[-1] in zori_row.index else np.nan
            rental_prices_3yr_growth = calculate_cagr(zori_start, zori_end, 3) if not pd.isna(zori_start) and not pd.isna(zori_end) else np.nan
        
        # Store results
        results.append({
            'Zip': zip_code,
            'City': city,
            'State': state,
            'Metro': metro,
            'County': county,
            'Unlevered_Cash_Flow_ROI_%': unlevered_cash_flow_roi,
            'Unlevered_Appreciation_ROI_%': unlevered_appreciation_roi,
            'Unlevered_Total_ROI_%': unlevered_total_roi,
            'Rental_Prices_3yr_Growth_%': rental_prices_3yr_growth,
            'Recent_ZHVI': recent_zhvi_value,
            'Recent_ZORI': recent_zori_rent,
            'Appreciation_From_History_%': appreciation_from_history,
            'Appreciation_From_Forecast_%': appreciation_from_forecast
        })
        
        processed += 1
        if processed % 1000 == 0:
            print(f"  Processed {processed} zip codes...")
        
    except Exception as e:
        continue

# Create results dataframe
results_df = pd.DataFrame(results)

# Remove rows with too many NaN values
results_df = results_df.dropna(subset=['Unlevered_Cash_Flow_ROI_%', 'Unlevered_Appreciation_ROI_%'])

# Sort by Unlevered Total ROI descending
results_df = results_df.sort_values('Unlevered_Total_ROI_%', ascending=False, na_position='last')

# Save results to CSV
output_dir = '../Output/zip_analysis'
import os
os.makedirs(output_dir, exist_ok=True)

results_df.to_csv(f'{output_dir}/zip_analysis_results.csv', index=False)
print(f"\nResults saved to {output_dir}/zip_analysis_results.csv")
print(f"Total zip codes analyzed: {len(results_df)}")

# Display top 20 zip codes
print("\n" + "="*120)
print("TOP 20 ZIP CODES BY UNLEVERED TOTAL ROI")
print("="*120)
display_cols = ['Zip', 'City', 'State', 'Metro', 'Unlevered_Cash_Flow_ROI_%', 'Unlevered_Appreciation_ROI_%', 
                'Unlevered_Total_ROI_%', 'Rental_Prices_3yr_Growth_%']
print(results_df.head(20)[display_cols].to_string(index=False))

# Filter for top markets: >7% unlevered cash flow ROI, sorted by appreciation
print("\n" + "="*120)
print("FILTERING FOR TOP MARKETS BY APPRECIATION:")
print("- >7% unlevered cash flow ROI")
print("- Sorted by recent property value appreciation (descending)")
print("="*120)

top_markets_by_appreciation_df = results_df[
    (results_df['Unlevered_Cash_Flow_ROI_%'] > 7)
].copy()

# Sort by appreciation ROI descending, then by total ROI descending
top_markets_by_appreciation_df = top_markets_by_appreciation_df.sort_values(
    ['Unlevered_Appreciation_ROI_%', 'Unlevered_Total_ROI_%'], 
    ascending=[False, False], 
    na_position='last'
)

# Get top 20
top_20_by_appreciation = top_markets_by_appreciation_df.head(20).copy()

# Save top 20 markets
top_20_by_appreciation.to_csv(f'{output_dir}/zip_top_20_by_appreciation.csv', index=False)

print(f"\nZip codes with >7% cash flow ROI: {len(top_markets_by_appreciation_df)}")
print(f"Top 20 by appreciation saved to zip_top_20_by_appreciation.csv")

if len(top_20_by_appreciation) > 0:
    print("\n" + "="*120)
    print("TOP 20 MARKETS FOR REAL ESTATE INVESTMENT")
    print("(>7% Cash Flow ROI, Sorted by Appreciation)")
    print("="*120)
    print(top_20_by_appreciation[display_cols].to_string(index=False))
    
    # Generate detailed summary
    print("\n" + "="*120)
    print("DETAILED TOP 20 MARKETS")
    print("="*120)
    for idx, row in top_20_by_appreciation.iterrows():
        print(f"\n{row['Zip']} - {row['City']}, {row['State']}")
        print(f"  Metro: {row['Metro']}")
        print(f"  • Unlevered Cash Flow ROI: {row['Unlevered_Cash_Flow_ROI_%']:.2f}%")
        print(f"  • Unlevered Appreciation ROI: {row['Unlevered_Appreciation_ROI_%']:.2f}%")
        print(f"  • Unlevered Total ROI: {row['Unlevered_Total_ROI_%']:.2f}%")
        print(f"  • Rental Prices 3-Year Growth: {row['Rental_Prices_3yr_Growth_%']:.2f}%")
        print(f"  • Average Home Value (ZHVI): ${row['Recent_ZHVI']:,.0f}")
        print(f"  • Average Monthly Rent (ZORI): ${row['Recent_ZORI']:,.0f}")

# Also keep the original filter for >6% with growing rental prices
print("\n" + "="*120)
print("FILTERING FOR TOP MARKETS (ORIGINAL CRITERIA):")
print("- >6% unlevered cash flow ROI")
print("- Growing rental prices (positive 3-yr growth)")
print("="*120)

top_markets_df = results_df[
    (results_df['Unlevered_Cash_Flow_ROI_%'] > 6) &
    (results_df['Rental_Prices_3yr_Growth_%'] > 0)
].copy()

top_markets_df = top_markets_df.sort_values('Unlevered_Total_ROI_%', ascending=False)

# Save top markets
top_markets_df.to_csv(f'{output_dir}/zip_top_markets.csv', index=False)

print(f"\nZip codes meeting original criteria: {len(top_markets_df)}")

print("\n" + "="*120)
print("ANALYSIS COMPLETE")
print("="*120)
print(f"Total zip codes analyzed: {len(results_df)}")
print(f"Zip codes with >7% cash flow ROI: {len(results_df[results_df['Unlevered_Cash_Flow_ROI_%'] > 7])}")
print(f"Zip codes with >6% cash flow ROI: {len(results_df[results_df['Unlevered_Cash_Flow_ROI_%'] > 6])}")
print(f"Zip codes with positive appreciation: {len(results_df[results_df['Unlevered_Appreciation_ROI_%'] > 0])}")
print(f"Zip codes with growing rental prices: {len(results_df[results_df['Rental_Prices_3yr_Growth_%'] > 0])}")
print("="*120)
