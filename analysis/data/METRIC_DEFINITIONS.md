# Metric Definitions

Complete definitions for all metrics in the master ZIP-level dataset.

---

## Geographic Identifiers

### ZIP
**Definition**: 5-digit USPS ZIP code  
**Source**: Zillow data files  
**URL**: https://www.zillow.com/research/data/

### City
**Definition**: Primary city name associated with the ZIP code  
**Source**: Zillow data files  
**URL**: https://www.zillow.com/research/data/

### State
**Definition**: Two-letter state abbreviation (e.g., CA, NY, TX)  
**Source**: Zillow data files  
**URL**: https://www.zillow.com/research/data/

### County
**Definition**: County name where the ZIP code is primarily located  
**Source**: Zillow data files  
**URL**: https://www.zillow.com/research/data/

### Metro
**Definition**: Metropolitan Statistical Area (MSA) name as defined by the Office of Management and Budget  
**Source**: Zillow data files  
**URL**: https://www.zillow.com/research/data/

---

## Real Estate Investment Metrics

### Unlevered_Cash_Flow_ROI_%
**Definition**: Annual cash flow return on investment assuming 100% cash purchase. Calculated as 50% margin on annual rental income (ZORI × 12 × 0.5) divided by property value (ZHVI), expressed as a percentage.  
**Formula**: (ZORI × 12 × 0.5) / ZHVI × 100  
**Source**: Calculated from Zillow ZORI and ZHVI  
**URL**: https://www.zillow.com/research/data/

### Unlevered_Appreciation_ROI_%
**Definition**: Expected annual property value appreciation. Weighted average of historical 3-year growth (50%/30%/20% weighted to recent years) and Zillow's 1-year forecast.  
**Formula**: (Historical weighted avg × 0.5) + (ZHVF forecast × 0.5)  
**Source**: Zillow ZHVI and ZHVF (Zillow Home Value Forecast)  
**URL**: https://www.zillow.com/research/data/

### Unlevered_Total_ROI_%
**Definition**: Total expected annual return combining cash flow and appreciation ROI.  
**Formula**: Unlevered_Cash_Flow_ROI_% + Unlevered_Appreciation_ROI_%  
**Source**: Calculated  

### Recent_ZHVI
**Definition**: Zillow Home Value Index - A smoothed, seasonally adjusted measure of the typical home value in the 35th to 65th percentile range. Represents the mid-tier single-family residence and condo market.  
**Source**: Zillow Research  
**URL**: https://www.zillow.com/research/data/  
**Methodology**: https://www.zillow.com/research/zhvi-methodology-2019-deep-26226/

### Recent_ZORI
**Definition**: Zillow Observed Rent Index - A smoothed measure of the typical observed market rate rent across a region. Weighted to the rental housing stock to ensure representativeness.  
**Source**: Zillow Research  
**URL**: https://www.zillow.com/research/data/  
**Methodology**: https://www.zillow.com/research/methodology-zori-repeat-rent-27092/

### Rental_Prices_3yr_Growth_%
**Definition**: Compound annual growth rate of rental prices over the past 3 years, based on ZORI data.  
**Source**: Calculated from Zillow ZORI  
**URL**: https://www.zillow.com/research/data/

### Appreciation_From_History_%
**Definition**: Historical property appreciation component. Weighted average of annual ZHVI growth over past 3 years with 50%/30%/20% weighting (more recent years weighted higher).  
**Source**: Calculated from Zillow ZHVI  
**URL**: https://www.zillow.com/research/data/

### Appreciation_From_Forecast_%
**Definition**: Zillow's 1-year home value forecast growth rate.  
**Source**: Zillow ZHVF (Zillow Home Value Forecast)  
**URL**: https://www.zillow.com/research/data/

---

## Rental Demand & Liquidity Metrics

### ZORDI_Latest
**Definition**: Zillow Observed Rental Demand Index - Most recent month's value. Measures rental demand relative to supply. Higher values indicate stronger rental demand. Index is normalized where 100 represents the baseline period.  
**Source**: Zillow Research  
**URL**: https://www.zillow.com/research/data/

### ZORDI_1yr_Change
**Definition**: Change in ZORDI value from 12 months ago to the latest month. Positive values indicate increasing rental demand.  
**Source**: Calculated from Zillow ZORDI  
**URL**: https://www.zillow.com/research/data/

### ZORDI_3yr_Avg
**Definition**: Average ZORDI value over the past 36 months. Smooths out seasonal and short-term fluctuations.  
**Source**: Calculated from Zillow ZORDI  
**URL**: https://www.zillow.com/research/data/

### Rental_Vacancy_Rate_%
**Definition**: Percentage of housing units that are vacant and for rent, relative to total housing units. Lower vacancy indicates higher rental demand and faster absorption.  
**Source**: U.S. Census Bureau, American Community Survey 5-Year Estimates, Table B25004  
**URL**: https://data.census.gov/table/ACSDT5Y2023.B25004

### Vacancy_Rate_%
**Definition**: Percentage of all housing units that are vacant (for any reason), relative to total housing units.  
**Source**: U.S. Census Bureau, American Community Survey 5-Year Estimates, Table B25002  
**URL**: https://data.census.gov/table/ACSDT5Y2023.B25002

---

## Population Metrics

### Population_Latest
**Definition**: Total population of the ZIP Code Tabulation Area (ZCTA) from the most recent American Community Survey.  
**Source**: U.S. Census Bureau, ACS 5-Year Estimates, Table B01003  
**URL**: https://data.census.gov/

### Population_3yr_Ago
**Definition**: Total population from 3 years prior to the latest data.  
**Source**: U.S. Census Bureau, ACS 5-Year Estimates  
**URL**: https://data.census.gov/

### Population_5yr_Ago
**Definition**: Total population from 5 years prior to the latest data. (May be unavailable for some ZCTAs)  
**Source**: U.S. Census Bureau, ACS 5-Year Estimates  
**URL**: https://data.census.gov/

### Population_3yr_Growth_%
**Definition**: Percentage change in population over 3 years. Positive values indicate population growth.  
**Formula**: ((Population_Latest - Population_3yr_Ago) / Population_3yr_Ago) × 100  
**Source**: Calculated from Census ACS  

### Population_5yr_Growth_%
**Definition**: Percentage change in population over 5 years. (May be unavailable)  
**Source**: Calculated from Census ACS  

---

## Income & Economic Metrics

### HHI_Latest
**Definition**: Median Household Income - The income level that divides households into two equal groups: half with income above and half below. Expressed in current dollars.  
**Source**: U.S. Census Bureau, ACS 5-Year Estimates, Table B19013  
**URL**: https://data.census.gov/table/ACSDT5Y2023.B19013

### HHI_3yr_Ago
**Definition**: Median Household Income from 3 years prior to the latest data.  
**Source**: U.S. Census Bureau, ACS 5-Year Estimates  
**URL**: https://data.census.gov/

### HHI_5yr_Ago
**Definition**: Median Household Income from 5 years prior. (May be unavailable)  
**Source**: U.S. Census Bureau, ACS 5-Year Estimates  
**URL**: https://data.census.gov/

### HHI_3yr_Growth_%
**Definition**: Percentage change in median household income over 3 years. Note: Not inflation-adjusted.  
**Formula**: ((HHI_Latest - HHI_3yr_Ago) / HHI_3yr_Ago) × 100  
**Source**: Calculated from Census ACS  

### HHI_5yr_Growth_%
**Definition**: Percentage change in median household income over 5 years. (May be unavailable)  
**Source**: Calculated from Census ACS  

### Pct_Households_Over_100K
**Definition**: Percentage of households with annual income of $100,000 or more. Indicates concentration of higher-income households.  
**Source**: U.S. Census Bureau, ACS 5-Year Estimates, Table B19001  
**URL**: https://data.census.gov/table/ACSDT5Y2023.B19001

### Poverty_Rate
**Definition**: Percentage of population living below the federal poverty line. The poverty threshold varies by household size and composition.  
**Source**: U.S. Census Bureau, ACS 5-Year Estimates, Table B17001  
**URL**: https://data.census.gov/table/ACSDT5Y2023.B17001  
**Reference**: https://www.census.gov/topics/income-poverty/poverty/guidance/poverty-measures.html

### County_Unemployment_Rate_%
**Definition**: Annual average unemployment rate for the county where the ZIP code is located. Represents the percentage of the labor force that is unemployed and actively seeking work.  
**Source**: USDA Economic Research Service, County-Level Data Sets (sourced from BLS LAUS)  
**URL**: https://www.ers.usda.gov/data-products/county-level-data-sets/  
**Reference**: https://www.bls.gov/lau/

---

## Demographics

### Pct_Hispanic
**Definition**: Percentage of population identifying as Hispanic or Latino (of any race).  
**Source**: U.S. Census Bureau, ACS 5-Year Estimates, Table B03003  
**URL**: https://data.census.gov/table/ACSDT5Y2023.B03003

### Pct_White
**Definition**: Percentage of population identifying as White alone (not Hispanic or Latino).  
**Source**: U.S. Census Bureau, ACS 5-Year Estimates, Table B02001  
**URL**: https://data.census.gov/table/ACSDT5Y2023.B02001

### Pct_Black
**Definition**: Percentage of population identifying as Black or African American alone.  
**Source**: U.S. Census Bureau, ACS 5-Year Estimates, Table B02001  
**URL**: https://data.census.gov/table/ACSDT5Y2023.B02001

### Pct_Asian
**Definition**: Percentage of population identifying as Asian alone.  
**Source**: U.S. Census Bureau, ACS 5-Year Estimates, Table B02001  
**URL**: https://data.census.gov/table/ACSDT5Y2023.B02001

### Pct_White_Asian
**Definition**: Combined percentage of population identifying as White alone or Asian alone. Calculated field.  
**Formula**: Pct_White + Pct_Asian  
**Source**: Calculated from Census ACS  

---

## Crime Metrics

### Violent_Crime_Rate_Per_100K
**Definition**: Number of violent crimes per 100,000 population. Violent crimes include murder, rape, robbery, and aggravated assault.  
**Source**: FBI Uniform Crime Reporting (UCR) Program, via DW Data compilation  
**URL**: https://github.com/dw-data/US-crime-rates-2024  
**Reference**: https://cde.ucr.cjis.gov/

### Property_Crime_Rate_Per_100K
**Definition**: Number of property crimes per 100,000 population. Property crimes include burglary, larceny-theft, and motor vehicle theft.  
**Source**: FBI Uniform Crime Reporting (UCR) Program, via DW Data compilation  
**URL**: https://github.com/dw-data/US-crime-rates-2024  
**Reference**: https://cde.ucr.cjis.gov/

### Total_Crime_Rate_Per_100K
**Definition**: Combined violent and property crime rate per 100,000 population.  
**Formula**: Violent_Crime_Rate_Per_100K + Property_Crime_Rate_Per_100K  
**Source**: Calculated from FBI UCR data  

### Crime_Trend
**Definition**: Direction of crime rate change over the past 3 years. Values: "declining" (>5% decrease), "stable" (within ±5%), "increasing" (>5% increase), "no data", or "insufficient data".  
**Source**: Calculated from FBI UCR data (2021-2024)  

### Crime_Pct_Change_3yr
**Definition**: Percentage change in total crime rate from the earliest available year to the latest year in the dataset.  
**Source**: Calculated from FBI UCR data  

---

## Comparison Metrics

### Unemployment_vs_US_Avg
**Definition**: Comparison of county unemployment rate to the US average (3.61%). Values: "below", "at", or "above".  
**Source**: Calculated  

### Crime_vs_US_Avg
**Definition**: Comparison of total crime rate to the US average (2,851 per 100K). Values: "below", "at", "above", or "no data".  
**Source**: Calculated  

### Poverty_vs_US_Avg
**Definition**: Comparison of poverty rate to the US average (12.63%). Values: "below", "at", or "above".  
**Source**: Calculated  

### HHI_vs_US_Avg
**Definition**: Comparison of median household income to the US average ($87,323). Values: "below", "at", "above", or "no data".  
**Source**: Calculated  

---

## Data Sources Summary

| Source | Metrics | URL |
|--------|---------|-----|
| Zillow Research | ZHVI, ZORI, ZORDI, ZHVF | https://www.zillow.com/research/data/ |
| U.S. Census Bureau ACS | Population, Income, Poverty, Demographics, Vacancy | https://data.census.gov/ |
| USDA ERS | County Unemployment | https://www.ers.usda.gov/data-products/county-level-data-sets/ |
| FBI UCR | Crime Rates | https://cde.ucr.cjis.gov/ |

---

**Last Updated**: December 2024
