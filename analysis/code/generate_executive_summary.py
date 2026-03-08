import pandas as pd
import numpy as np

# Load results
df = pd.read_csv('rental_analysis_results.csv')

print("="*120)
print("EXECUTIVE SUMMARY: REAL ESTATE INVESTMENT OPPORTUNITIES")
print("="*120)
print(f"\nAnalysis Date: {pd.Timestamp.now().strftime('%Y-%m-%d')}")
print(f"Total Metros Analyzed: {len(df)}")

# Filter criteria analysis
print("\n" + "-"*120)
print("MARKET OVERVIEW")
print("-"*120)
print(f"Metros with >6% Cash Flow ROI: {len(df[df['Unlevered_Cash_Flow_ROI_%'] > 6])}")
print(f"Metros with >5% Cash Flow ROI: {len(df[df['Unlevered_Cash_Flow_ROI_%'] > 5])}")
print(f"Metros with Positive Appreciation: {len(df[df['Unlevered_Appreciation_ROI_%'] > 0])}")
print(f"Metros with Positive ZORDI CAGR: {len(df[df['ZORDI_3yr_CAGR_%'] > 0])}")
print(f"Metros with Positive Rental Prices CAGR: {len(df[df['Rental_Prices_3yr_CAGR_%'] > 0])}")

# Top markets by different criteria
print("\n" + "="*120)
print("TOP MARKETS BY UNLEVERED TOTAL ROI")
print("="*120)
top_total_roi = df.nlargest(15, 'Unlevered_Total_ROI_%')[
    ['Metro', 'State', 'Unlevered_Cash_Flow_ROI_%', 'Unlevered_Appreciation_ROI_%', 
     'Unlevered_Total_ROI_%', 'ZORDI_3yr_CAGR_%', 'Rental_Prices_3yr_CAGR_%']
]
print(top_total_roi.to_string(index=False))

# Markets with strong cash flow (>5%) and positive appreciation
print("\n" + "="*120)
print("MARKETS WITH STRONG CASH FLOW (>5%) AND POSITIVE APPRECIATION")
print("="*120)
strong_cash_flow = df[
    (df['Unlevered_Cash_Flow_ROI_%'] > 5) & 
    (df['Unlevered_Appreciation_ROI_%'] > 0)
].sort_values('Unlevered_Total_ROI_%', ascending=False)
print(strong_cash_flow[['Metro', 'State', 'Unlevered_Cash_Flow_ROI_%', 
                        'Unlevered_Appreciation_ROI_%', 'Unlevered_Total_ROI_%',
                        'ZORDI_3yr_CAGR_%', 'Rental_Prices_3yr_CAGR_%']].to_string(index=False))

# Markets with growing rental demand (positive ZORDI CAGR and rental prices CAGR)
print("\n" + "="*120)
print("MARKETS WITH GROWING RENTAL DEMAND")
print("(Positive ZORDI CAGR AND Positive Rental Prices CAGR)")
print("="*120)
growing_demand = df[
    (df['ZORDI_3yr_CAGR_%'] > 0) & 
    (df['Rental_Prices_3yr_CAGR_%'] > 0)
].sort_values('Unlevered_Total_ROI_%', ascending=False)
print(growing_demand.head(20)[['Metro', 'State', 'Unlevered_Cash_Flow_ROI_%', 
                               'Unlevered_Appreciation_ROI_%', 'Unlevered_Total_ROI_%',
                               'ZORDI_3yr_CAGR_%', 'Rental_Prices_3yr_CAGR_%']].to_string(index=False))

# Best balanced markets (relaxed criteria)
print("\n" + "="*120)
print("BEST BALANCED MARKETS FOR INVESTMENT")
print("Criteria: >4% Cash Flow ROI, >3% Appreciation ROI, Positive Rental Growth")
print("="*120)
balanced = df[
    (df['Unlevered_Cash_Flow_ROI_%'] > 4) & 
    (df['Unlevered_Appreciation_ROI_%'] > 3) &
    (df['Rental_Prices_3yr_CAGR_%'] > 0)
].sort_values('Unlevered_Total_ROI_%', ascending=False)
print(balanced[['Metro', 'State', 'Unlevered_Cash_Flow_ROI_%', 
                'Unlevered_Appreciation_ROI_%', 'Unlevered_Total_ROI_%',
                'ZORDI_3yr_CAGR_%', 'Rental_Prices_3yr_CAGR_%']].to_string(index=False))

# Executive recommendations
print("\n" + "="*120)
print("EXECUTIVE RECOMMENDATIONS")
print("="*120)

print("\n1. TOP MARKETS FOR STRONG APPRECIATION WITH GOOD CASH FLOW:")
print("-" * 120)
top_appreciation = df[
    (df['Unlevered_Appreciation_ROI_%'] > 5) & 
    (df['Unlevered_Cash_Flow_ROI_%'] > 3)
].sort_values('Unlevered_Total_ROI_%', ascending=False).head(10)
for idx, row in top_appreciation.iterrows():
    print(f"  • {row['Metro']}, {row['State']}: {row['Unlevered_Total_ROI_%']:.2f}% Total ROI "
          f"({row['Unlevered_Cash_Flow_ROI_%']:.2f}% Cash Flow, {row['Unlevered_Appreciation_ROI_%']:.2f}% Appreciation)")

print("\n2. MARKETS WITH STRONGEST RENTAL DEMAND GROWTH:")
print("-" * 120)
top_demand = df[
    (df['ZORDI_3yr_CAGR_%'] > 0) & 
    (df['Rental_Prices_3yr_CAGR_%'] > 5)
].sort_values('Rental_Prices_3yr_CAGR_%', ascending=False).head(10)
for idx, row in top_demand.iterrows():
    print(f"  • {row['Metro']}, {row['State']}: {row['Rental_Prices_3yr_CAGR_%']:.2f}% Rental Price Growth, "
          f"{row['ZORDI_3yr_CAGR_%']:.2f}% Demand Growth, {row['Unlevered_Total_ROI_%']:.2f}% Total ROI")

print("\n3. KEY INSIGHTS:")
print("-" * 120)
print(f"  • Average Cash Flow ROI across all metros: {df['Unlevered_Cash_Flow_ROI_%'].mean():.2f}%")
print(f"  • Average Appreciation ROI across all metros: {df['Unlevered_Appreciation_ROI_%'].mean():.2f}%")
print(f"  • Average Total ROI across all metros: {df['Unlevered_Total_ROI_%'].mean():.2f}%")
print(f"  • {len(df[df['Unlevered_Total_ROI_%'] > 8])} metros have >8% Total ROI")
print(f"  • {len(df[df['Unlevered_Total_ROI_%'] > 7])} metros have >7% Total ROI")

print("\n4. NOTE ON INVESTMENT CRITERIA:")
print("-" * 120)
print("  The strict criteria (>6% cash flow ROI, positive appreciation, positive ZORDI CAGR, positive rental prices CAGR)")
print("  resulted in 0 qualifying metros. This suggests:")
print("  • Current market conditions show lower cash flow yields than historical norms")
print("  • Many markets are experiencing declining rental demand (negative ZORDI CAGR)")
print("  • However, many markets still show strong appreciation potential")
print("  • Consider relaxing criteria or focusing on markets with highest total ROI")

print("\n" + "="*120)
