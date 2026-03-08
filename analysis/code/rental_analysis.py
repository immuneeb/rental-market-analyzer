import pandas as pd
import numpy as np
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Load data files
print("Loading data files...")
mortgage_df = pd.read_csv('Data/Metro_mortgage_payment_downpayment_0.20_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv')
zhvi_df = pd.read_csv('Data/Metro_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv')
zori_df = pd.read_csv('Data/Metro_zori_uc_sfrcondomfr_sm_month.csv')
zordi_df = pd.read_csv('Data/Metro_zordi_uc_sfrcondomfr_month.csv')
zhvf_growth_df = pd.read_csv('Data/Metro_zhvf_growth_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv')

print("Data loaded successfully!")

# Helper function to extract date columns
def get_date_columns(df):
    """Extract date columns from dataframe"""
    date_cols = [col for col in df.columns if col not in ['RegionID', 'SizeRank', 'RegionName', 'RegionType', 'StateName', 'BaseDate']]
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

print("\nProcessing metros...")

# Process each metro
for idx, row in mortgage_df.iterrows():
    metro_name = row['RegionName']
    region_id = row['RegionID']
    
    # Skip country-level data
    if metro_name == 'United States':
        continue
    
    try:
        # Get corresponding rows from other dataframes
        zhvi_row = zhvi_df[zhvi_df['RegionID'] == region_id]
        zori_row = zori_df[zori_df['RegionID'] == region_id]
        zordi_row = zordi_df[zordi_df['RegionID'] == region_id]
        zhvf_row = zhvf_growth_df[zhvf_growth_df['RegionID'] == region_id]
        
        if len(zhvi_row) == 0 or len(zori_row) == 0 or len(zordi_row) == 0:
            continue
        
        zhvi_row = zhvi_row.iloc[0]
        zori_row = zori_row.iloc[0]
        zordi_row = zordi_row.iloc[0]
        
        # Get date columns
        mortgage_dates = get_date_columns(mortgage_df)
        zhvi_dates = get_date_columns(zhvi_df)
        zori_dates = get_date_columns(zori_df)
        zordi_dates = get_date_columns(zordi_df)
        
        # Get most recent data (last available month)
        recent_mortgage = mortgage_dates[-1] if mortgage_dates else None
        recent_zhvi = zhvi_dates[-1] if zhvi_dates else None
        recent_zori = zori_dates[-1] if zori_dates else None
        recent_zordi = zordi_dates[-1] if zordi_dates else None
        
        if not all([recent_mortgage, recent_zhvi, recent_zori, recent_zordi]):
            continue
        
        # Get most recent values
        recent_mortgage_payment = row[recent_mortgage]
        recent_zhvi_value = zhvi_row[recent_zhvi]
        recent_zori_rent = zori_row[recent_zori]
        
        if pd.isna(recent_mortgage_payment) or pd.isna(recent_zhvi_value) or pd.isna(recent_zori_rent):
            continue
        
        # Calculate annual values
        annual_mortgage = recent_mortgage_payment * 12
        annual_rent = recent_zori_rent * 12
        
        # ===== (a) Unlevered Cash Flow ROI =====
        # Method 1: Rental income - monthly payments
        method1_cash_flow = annual_rent - annual_mortgage
        
        # Method 2: 50% margin on rental inflows
        method2_cash_flow = annual_rent * 0.5
        
        # Average of both methods
        avg_cash_flow = (method1_cash_flow + method2_cash_flow) / 2
        
        # Cash flow ROI as % of purchase value (ZHVI)
        unlevered_cash_flow_roi = (avg_cash_flow / recent_zhvi_value) * 100 if recent_zhvi_value > 0 else np.nan
        
        # ===== (b) Unlevered Appreciation ROI =====
        # Get last 3 years of ZHVI data
        last_3_years_dates = get_last_n_years_data(zhvi_df, 3)
        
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
                    unlevered_appreciation_roi = np.average(valid_growths, weights=normalized_weights)
                else:
                    unlevered_appreciation_roi = np.nan
            else:
                unlevered_appreciation_roi = np.nan
        else:
            unlevered_appreciation_roi = np.nan
        
        # ===== (c) Unlevered Total ROI =====
        if not pd.isna(unlevered_cash_flow_roi) and not pd.isna(unlevered_appreciation_roi):
            unlevered_total_roi = unlevered_cash_flow_roi + unlevered_appreciation_roi
        else:
            unlevered_total_roi = np.nan
        
        # ===== (d) Rental Market Demand =====
        # Get last 3 years of ZORDI data
        last_3_years_zordi_dates = get_last_n_years_data(zordi_df, 3)
        
        if len(last_3_years_zordi_dates) >= 36:
            # (i) 50/30/20 weighted ZORDI for last 3 years
            year1_zordi_dates = last_3_years_zordi_dates[:12]
            year2_zordi_dates = last_3_years_zordi_dates[12:24]
            year3_zordi_dates = last_3_years_zordi_dates[24:36]
            
            year1_zordi_avg = np.nanmean([zordi_row[date] for date in year1_zordi_dates if date in zordi_row.index])
            year2_zordi_avg = np.nanmean([zordi_row[date] for date in year2_zordi_dates if date in zordi_row.index])
            year3_zordi_avg = np.nanmean([zordi_row[date] for date in year3_zordi_dates if date in zordi_row.index])
            
            if not all(pd.isna([year1_zordi_avg, year2_zordi_avg, year3_zordi_avg])):
                weighted_zordi = (year1_zordi_avg * 0.2 + year2_zordi_avg * 0.3 + year3_zordi_avg * 0.5)
            else:
                weighted_zordi = np.nan
            
            # (ii) ZORDI 3-yr CAGR
            zordi_start = zordi_row[last_3_years_zordi_dates[0]] if last_3_years_zordi_dates[0] in zordi_row.index else np.nan
            zordi_end = zordi_row[last_3_years_zordi_dates[-1]] if last_3_years_zordi_dates[-1] in zordi_row.index else np.nan
            zordi_cagr = calculate_cagr(zordi_start, zordi_end, 3) if not pd.isna(zordi_start) and not pd.isna(zordi_end) else np.nan
        else:
            weighted_zordi = np.nan
            zordi_cagr = np.nan
        
        # (iii) Rental prices 3-yr CAGR (ZORI)
        last_3_years_zori_dates = get_last_n_years_data(zori_df, 3)
        if len(last_3_years_zori_dates) >= 36:
            zori_start = zori_row[last_3_years_zori_dates[0]] if last_3_years_zori_dates[0] in zori_row.index else np.nan
            zori_end = zori_row[last_3_years_zori_dates[-1]] if last_3_years_zori_dates[-1] in zori_row.index else np.nan
            rental_prices_cagr = calculate_cagr(zori_start, zori_end, 3) if not pd.isna(zori_start) and not pd.isna(zori_end) else np.nan
        else:
            rental_prices_cagr = np.nan
        
        # Store results
        results.append({
            'Metro': metro_name,
            'State': row.get('StateName', ''),
            'Unlevered_Cash_Flow_ROI_%': unlevered_cash_flow_roi,
            'Unlevered_Appreciation_ROI_%': unlevered_appreciation_roi,
            'Unlevered_Total_ROI_%': unlevered_total_roi,
            'Weighted_ZORDI_3yr': weighted_zordi,
            'ZORDI_3yr_CAGR_%': zordi_cagr,
            'Rental_Prices_3yr_CAGR_%': rental_prices_cagr,
            'Recent_ZHVI': recent_zhvi_value,
            'Recent_ZORI': recent_zori_rent,
            'Recent_Mortgage_Payment': recent_mortgage_payment
        })
        
    except Exception as e:
        print(f"Error processing {metro_name}: {str(e)}")
        continue

# Create results dataframe
results_df = pd.DataFrame(results)

# Remove rows with too many NaN values
results_df = results_df.dropna(subset=['Unlevered_Cash_Flow_ROI_%', 'Unlevered_Appreciation_ROI_%'])

# Sort by Unlevered Total ROI descending
results_df = results_df.sort_values('Unlevered_Total_ROI_%', ascending=False, na_position='last')

# Save results to CSV
results_df.to_csv('rental_analysis_results.csv', index=False)
print(f"\nResults saved to rental_analysis_results.csv")
print(f"Total metros analyzed: {len(results_df)}")

# Display top 20 metros
print("\n" + "="*120)
print("TOP 20 METROS BY UNLEVERED TOTAL ROI")
print("="*120)
print(results_df.head(20).to_string(index=False))

# Filter for executive summary criteria:
# - >6% unlevered cash flow ROI
# - Strong appreciation (positive)
# - Growing rental demand (positive ZORDI CAGR and rental prices CAGR)
print("\n" + "="*120)
print("FILTERING FOR EXECUTIVE SUMMARY CRITERIA:")
print("- >6% unlevered cash flow ROI")
print("- Positive appreciation ROI")
print("- Positive ZORDI CAGR")
print("- Positive rental prices CAGR")
print("="*120)

executive_summary_df = results_df[
    (results_df['Unlevered_Cash_Flow_ROI_%'] > 6) &
    (results_df['Unlevered_Appreciation_ROI_%'] > 0) &
    (results_df['ZORDI_3yr_CAGR_%'] > 0) &
    (results_df['Rental_Prices_3yr_CAGR_%'] > 0)
].copy()

executive_summary_df = executive_summary_df.sort_values('Unlevered_Total_ROI_%', ascending=False)

# Save executive summary
executive_summary_df.to_csv('executive_summary.csv', index=False)

print(f"\nMetros meeting all criteria: {len(executive_summary_df)}")
print("\n" + "="*120)
print("EXECUTIVE SUMMARY - TOP MARKETS")
print("="*120)
print(executive_summary_df.to_string(index=False))

# Generate executive summary text
print("\n" + "="*120)
print("EXECUTIVE SUMMARY REPORT")
print("="*120)
print(f"\nAnalysis Date: {datetime.now().strftime('%Y-%m-%d')}")
print(f"Total Metros Analyzed: {len(results_df)}")
print(f"Metros Meeting Investment Criteria: {len(executive_summary_df)}")

if len(executive_summary_df) > 0:
    print("\nTOP MARKETS FOR REAL ESTATE INVESTMENT:")
    print("-" * 120)
    for idx, row in executive_summary_df.head(10).iterrows():
        print(f"\n{row['Metro']}, {row['State']}")
        print(f"  • Unlevered Cash Flow ROI: {row['Unlevered_Cash_Flow_ROI_%']:.2f}%")
        print(f"  • Unlevered Appreciation ROI: {row['Unlevered_Appreciation_ROI_%']:.2f}%")
        print(f"  • Unlevered Total ROI: {row['Unlevered_Total_ROI_%']:.2f}%")
        print(f"  • ZORDI 3-Year CAGR: {row['ZORDI_3yr_CAGR_%']:.2f}%")
        print(f"  • Rental Prices 3-Year CAGR: {row['Rental_Prices_3yr_CAGR_%']:.2f}%")
        print(f"  • Average Home Value (ZHVI): ${row['Recent_ZHVI']:,.0f}")
        print(f"  • Average Monthly Rent (ZORI): ${row['Recent_ZORI']:,.0f}")
else:
    print("\nNo metros meet all the strict investment criteria.")
    print("Consider relaxing criteria or reviewing top performers by total ROI.")

print("\n" + "="*120)
