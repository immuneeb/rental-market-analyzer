"""
ZIP Code AI Analysis
Evaluates ZIP codes using OpenAI GPT-5.2 Pro API with parallel processing
"""

import pandas as pd
import numpy as np
import os
import json
import time
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# Configuration - OpenAI API
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
OPENAI_API_URL = "https://api.openai.com/v1/responses"
MODEL = "gpt-5.2-2025-12-11"

# Prompt versioning
PROMPT_VERSION = "2.0"

# Paths
DATA_DIR = '../Data'
OUTPUT_DIR = '../Data/gemini_analysis'
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Parallel processing - optimized for OpenAI API
# With 15,000 RPM limit and 3 calls per ZIP, theoretical max is ~80 ZIPs/min
# But connection pooling limits concurrent TCP connections
MAX_WORKERS = 10  # Concurrent API calls (limited by connection pool, not rate limit)
DELAY_BETWEEN_CALLS = 0.2  # seconds between calls
MAX_RETRIES = 5  # Increased retries with exponential backoff

# =============================================================================
# PREDEFINED NEIGHBORHOOD SETS
# =============================================================================
NEIGHBORHOOD_SETS = {
    'la': {
        'name': 'Los Angeles Neighborhoods',
        'zips': [
            # Culver City
            '90230', '90232',
            # Santa Monica
            '90401', '90402', '90403', '90404', '90405',
            # West LA
            '90025', '90064',
            # Playa Del Rey
            '90293',
            # Westwood / Brentwood
            '90024', '90049',
            # Pasadena
            '91101', '91103', '91104', '91105', '91106', '91107',
        ]
    },
    'sf': {
        'name': 'San Francisco (All Neighborhoods)',
        'zips': [
            '94102', '94103', '94105', '94107', '94108', '94109', '94110', '94111',
            '94112', '94114', '94115', '94116', '94117', '94118', '94121', '94122',
            '94123', '94124', '94127', '94129', '94131', '94132', '94133', '94158',
        ]
    },
    'nyc': {
        'name': 'NYC Area (Manhattan core, Brooklyn, LIC, Astoria, Jersey City)',
        'zips': [
            # Manhattan: Wall St to Upper East/Upper West (excluding Harlem/Washington Heights)
            '10001', '10002', '10003', '10004', '10005', '10006', '10007', '10009',
            '10010', '10011', '10012', '10013', '10014', '10016', '10017', '10018',
            '10019', '10021', '10022', '10023', '10024', '10025', '10028', '10036',
            '10044', '10065', '10069', '10075', '10128', '10280', '10282',
            # Brooklyn (all)
            '11201', '11203', '11204', '11205', '11206', '11207', '11208', '11209',
            '11210', '11211', '11212', '11213', '11214', '11215', '11216', '11217',
            '11218', '11219', '11220', '11221', '11222', '11223', '11224', '11225',
            '11226', '11228', '11229', '11230', '11231', '11232', '11233', '11234',
            '11235', '11236', '11237', '11238', '11249',
            # Long Island City & Astoria
            '11101', '11102', '11103', '11104', '11105', '11106',
            # Jersey City
            '07302', '07304', '07305', '07306', '07307', '07310',
        ]
    },
}

def get_neighborhood_zips(keys):
    """Get combined zip codes for specified neighborhood keys"""
    zips = []
    for key in keys:
        if key in NEIGHBORHOOD_SETS:
            zips.extend(NEIGHBORHOOD_SETS[key]['zips'])
    return list(set(zips))  # Remove duplicates

# Progress tracking
from datetime import datetime
progress_lock = threading.Lock()
progress_stats = {'completed': 0, 'total': 0, 'start_time': None}

# Thread-safe print
print_lock = threading.Lock()
def safe_print(msg):
    with print_lock:
        print(msg)

# Investment theses for context
INVESTMENT_THESES = """
MUNEEB'S INVESTMENT THESES:
1) Targeting 12-18% annualized levered total return, via minimally either:
   (a) Positive cash flow with moderate appreciation, or
   (b) Strong appreciation with neutral (or very slightly negative) cash flow.
2) In either case, looking for strong fundamentals:
   - Population growth & household income growth
   - Low crime & unemployment
   - Low vacancies / high rental demand liquidity
   - No single employer concentration >20%
   - Ideally recession-resistant employers (education, healthcare)
3) Guardrails:
   - If taking a mortgage, downpayment of >= 20% should be less than <$250,000
   - If buying cash, total house value should be less than <$750,000
   - Low to moderate risk appetite, so no high operating or principal risk markets.
   - No need for extensive hands-on work/management post-stabilizing
   - Investor prefers not to need to renevote for business case to pencil, so note if that is the case.
   - Investor is based in NYC.
4) Note: We are in a 6.25-6.5% mortgage environment, which will be relevant for evaluating role of leverage in goals above.
"""

# Create a session with connection pooling
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

def create_session():
    """Create a requests session with connection pooling and retry logic"""
    session = requests.Session()
    # Configure connection pool
    adapter = HTTPAdapter(
        pool_connections=20,  # Number of connection pools
        pool_maxsize=20,      # Max connections per pool
        max_retries=Retry(
            total=0,  # We handle retries manually for better control
            backoff_factor=0
        )
    )
    session.mount('https://', adapter)
    return session

# Global session for connection reuse
_session = None

def get_session():
    global _session
    if _session is None:
        _session = create_session()
    return _session

def call_llm(prompt, max_retries=MAX_RETRIES):
    """Call OpenAI API with exponential backoff retry logic"""
    session = get_session()
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {OPENAI_API_KEY}"
    }
    payload = {
        "model": MODEL,
        "input": prompt,
        "reasoning": {"effort": "high"}
    }
    
    for attempt in range(max_retries):
        try:
            response = session.post(
                OPENAI_API_URL,
                headers=headers,
                json=payload,
                timeout=180  # Increased timeout for high-effort reasoning
            )
            
            if response.status_code == 200:
                data = response.json()
                # Extract text from OpenAI response format
                if 'output' in data and len(data['output']) > 0:
                    for item in data['output']:
                        if item.get('type') == 'message' and 'content' in item:
                            for content in item['content']:
                                if content.get('type') == 'output_text':
                                    return content.get('text', '')
                return "Error: No response generated"
            elif response.status_code == 429:
                # Exponential backoff: 2^attempt * base_wait
                wait_time = min(2 ** attempt * 5, 120)  # Cap at 2 minutes
                safe_print(f"  Rate limited (429), backoff {wait_time}s...")
                time.sleep(wait_time)
            elif response.status_code in [502, 503, 504]:
                # Server errors - exponential backoff
                wait_time = min(2 ** attempt * 3, 60)
                safe_print(f"  Server error ({response.status_code}), backoff {wait_time}s...")
                time.sleep(wait_time)
            else:
                safe_print(f"  API error {response.status_code}: {response.text[:100]}")
                time.sleep(5)
        except requests.exceptions.ConnectionError as e:
            # Connection pool exhausted or network issue
            wait_time = min(2 ** attempt * 2, 30)
            safe_print(f"  Connection error, backoff {wait_time}s...")
            time.sleep(wait_time)
        except requests.exceptions.Timeout:
            safe_print(f"  Timeout, retrying...")
            time.sleep(5)
        except Exception as e:
            safe_print(f"  Error: {str(e)[:50]}")
            time.sleep(5)
    
    return "Error: Failed after retries"


def safe_float(val, default=0):
    """Safely convert to float"""
    try:
        if pd.isna(val):
            return None
        return float(val)
    except:
        return None


def sanitize_for_csv(text):
    """Convert newlines to <br> tags for CSV storage while preserving formatting"""
    if not text or pd.isna(text):
        return text
    # Normalize line endings and convert to <br> tags
    return (str(text)
            .replace('\r\n', '\n')
            .replace('\n\n', '<br><br>')
            .replace('\n', '<br>'))


def format_data_summary(row):
    """Format all data columns for Gemini"""
    parts = []
    
    cf_roi = safe_float(row.get('Unlevered_Cash_Flow_ROI_%'))
    parts.append(f"Unlevered Cash Flow ROI: {cf_roi:.1f}% (US avg: 3.1%)" if cf_roi else "Cash Flow ROI: N/A")
    
    total_roi = safe_float(row.get('Unlevered_Total_ROI_%'))
    parts.append(f"Unlevered Total ROI: {total_roi:.1f}% (US avg: 3.9%)" if total_roi else "Total ROI: N/A")
    
    zhvi = safe_float(row.get('Recent_ZHVI'))
    parts.append(f"Typical Home Value: ${zhvi:,.0f} (US avg: $486K)" if zhvi else "Home Value: N/A")
    
    zori = safe_float(row.get('Recent_ZORI'))
    parts.append(f"Typical Rent: ${zori:,.0f}/mo (US avg: $2,074)" if zori else "Rent: N/A")
    
    pop_growth = safe_float(row.get('Population_3yr_Growth_%'))
    parts.append(f"Population 3yr Growth: {pop_growth:.1f}% (US avg: 0.8%)" if pop_growth is not None else "Population Growth: N/A")
    
    hhi_growth = safe_float(row.get('HHI_3yr_Growth_%'))
    parts.append(f"HHI 3yr Growth: {hhi_growth:.1f}% (US avg: 6.4%)" if hhi_growth is not None else "HHI Growth: N/A")
    
    hhi = safe_float(row.get('HHI_Latest'))
    parts.append(f"Median HHI: ${hhi:,.0f} (US avg: $87K)" if hhi else "Median HHI: N/A")
    
    hh_100k = safe_float(row.get('Pct_Households_Over_100K'))
    parts.append(f"Households >$100K: {hh_100k:.1f}% (US avg: 41%)" if hh_100k is not None else "Households >$100K: N/A")
    
    poverty = safe_float(row.get('Poverty_Rate'))
    parts.append(f"Poverty Rate: {poverty:.1f}% (US avg: 12.6%)" if poverty is not None else "Poverty Rate: N/A")
    
    unemp = safe_float(row.get('County_Unemployment_Rate_%'))
    parts.append(f"Unemployment Rate: {unemp:.1f}% (US avg: 3.6%)" if unemp is not None else "Unemployment: N/A")
    
    crime_rate = safe_float(row.get('Total_Crime_Rate_Per_100K'))
    parts.append(f"Crime Rate: {crime_rate:,.0f}/100K (US avg: 2,851)" if crime_rate else "Crime Rate: N/A")
    parts.append(f"Crime Trend: {row.get('Crime_Trend', 'N/A')}")
    
    zordi = safe_float(row.get('ZORDI_Latest'))
    parts.append(f"Rental Demand (ZORDI): {zordi:.0f} (US avg: 36)" if zordi else "ZORDI: N/A")
    
    vacancy = safe_float(row.get('Rental_Vacancy_Rate_%'))
    parts.append(f"Rental Vacancy: {vacancy:.1f}% (US avg: 2.0%)" if vacancy is not None else "Vacancy: N/A")
    
    white = safe_float(row.get('Pct_White')) or 0
    asian = safe_float(row.get('Pct_Asian')) or 0
    hispanic = safe_float(row.get('Pct_Hispanic')) or 0
    black = safe_float(row.get('Pct_Black')) or 0
    parts.append(f"Demographics: {white:.0f}% White, {asian:.0f}% Asian, {hispanic:.0f}% Hispanic, {black:.0f}% Black")
    
    return "\n".join(parts)


def evaluate_zip(row, idx, total):
    """Evaluate a single ZIP code - runs in parallel"""
    zip_code = str(row['ZIP']).zfill(5)
    city = row['City']
    state = row['State']
    metro = row.get('Metro', 'N/A')
    
    safe_print(f"[{idx+1}/{total}] Evaluating {zip_code} ({city}, {state})...")
    
    # Step 1: Qualitative analysis (without our data) - "Fintech PM" style
    qual_prompt = f"""SYSTEM: You are an expert real estate investment advisor specializing in {city}, {state} and broader {metro} markets. 
    Your job is to offer due diligence input that high level ZIP code data might miss to help the investor identify alpha plays & locality-specific risks.  
    Your client is a sophisticated investor (but newer to real estate) who values cash flow, appreciation, and low to moderate risk. Investor prefers not to need to renevote for business case to pencil, so note if that is the case.
    Investor is based in NYC but willing to invest out of state.

YOUR TONE:
- Pithy & High-Signal: No fluff. 
- Conversational but Professional: Use industry terms (NOI, Cap Rate, LTV, 1% Rule) without over-explaining.
- Structure: Use bold headers, bullet points, and tables. Avoid walls of text.

---

Evaluate this zip code based on your deep local expertise using the following framework    :

ZIP Code: {zip_code}
City: {city}
State: {state}
Metro Area: {metro}

Provide your analysis in this EXACT structure:

## 1. Summary
    - One "Tweet-length" thesis sentence that describes the overall nature of the play.
    - Cash flow opportunity: High, Medium, Low. Include specific ranges you'd expect for unlevered NOI %. 
    - Appreciation opportunity: High, Medium, Low. Include specific ranges you'd expect for unlevered appreciation %.

## 2. Local Market Overview.
    - Renter segments: Are there different segments in the market that would perform differently for the investor's business case than what the zip-code wide averages would suggest, or is it a relatively homogeneous market? 
    Only call out meainingful segment differences that would be material to the investor's business case (multi-modal stuff), not typical zip code variations (e.g. single modal stuff with variation around it).
    - If segments exist, % split of each segment by renters & profit pool: What is the approximate % split of each segment in the market? Is one segment growing faster than the others?
    - Segment needs: What are the top 3-5 renting criteria / needs for each segment in this ZIP?
    - Neighborhood segments: Are there specific neighborhoods that would perform differently than what the zip-code wide averages would suggest?
    - Local regulations: Are there any non-standard local regulations or tax implications that would impact the investor's business case?
    - Local economic trends: Any major recent or upcoming changes in the local economy that change how we underwrite the market?
    - Any other local risks or opportunities that would impact the investor's business case?


## 2. The Alpha Play:
Describe a cohesive, and minimally viable, strategy for generating strong value that is specific to this ZIP. Be specific on target renter segment, neighborhoods, property types, and other key details.

## 3. The Traps:
Focus on top factors that would hurt investor's goals. Be specific, and rate how mitigateable each trap is (i.e., mitigable in diligence, mitigable post closing, mitigable with ongoing management, or not mitigable at all).

## 4. Invest if...
2-3 things that need to be true to get achieve the investment goals within this zip code."""

    qualitative = call_llm(qual_prompt)
    time.sleep(DELAY_BETWEEN_CALLS)
    
    # Step 2: Synthesis - Combine qualitative + quantitative
    data_summary = format_data_summary(row)
    synth_prompt = f"""You are an expert real estate analyst helping your sophisticated investor client achieve their goals described below. 
    You have been asked to shortlist zip codes that are aligned with the investor's goals. Shortlisted zip codes will be inputs into another future diligence effort.
    Synthesize the quant data and advice from the local market expert into a shortlist verdict from the list below.

{INVESTMENT_THESES}

ZIP CODE: {zip_code} ({city}, {state})

QUANTITATIVE DATA (from Zillow/Census):
{data_summary}

QUALITATIVE ANALYSIS (a local market expert analyst's prior assessment):
{qualitative}

Provide a FINAL SYNTHESIS in this format:

**VERDICT**: [Shortlist - appreciation play / Shortlist - cash flow play / Close, but not quite / Eliminated] - One sentence thesis.
    - "Shortlist - appreciation play" - likely meets 1 or more goals, , AND almost all guardrails.
    - "Shortlist - cash flow play" - likely meets 1 or more goals, AND almost all guardrails.
    - "Close, but not quite" - likely meets 1 or more goals, and most (but not all) guardrails.
    - "Eliminated" - likely doesn't meet either goal, or runs afoul of most guardrails.

**Key Numbers** (cite the 4-5 metrics that matter most, with US avg comparison)

**Rationale for recommendation**: 3 bullets on why it is or is not a good investment for the investor.

**The Play**: Only if it's on the shortlist or close, what are the 2-3 elements investor should include the investment or operating strategy to achieve the goals & mitigate the biggest risks?


Be pithy. No fluff. Reference specific numbers."""

    synthesis = call_llm(synth_prompt)
    time.sleep(DELAY_BETWEEN_CALLS)
    
    # Step 3: Extract Recommendation from synthesis
    rec_prompt = f"""Based on this analysis, what was the VERDICT? Extract exactly one of these:

    - "Shortlist - appreciation play"
    - "Shortlist - cash flow play"
    - "Close, but not quite"
    - "Eliminated"

Analysis:
{synthesis}

Respond with ONLY the verdict phrase, nothing else."""

    recommendation = call_llm(rec_prompt)
    recommendation = recommendation.strip().strip('"').strip("'").strip('*')
    
    # Normalize - handle various phrasings (v2.0 categories)
    rec_lower = recommendation.lower()
    if 'shortlist' in rec_lower and 'appreciation' in rec_lower:
        matched = "Shortlist - appreciation play"
    elif 'shortlist' in rec_lower and 'cash' in rec_lower:
        matched = "Shortlist - cash flow play"
    elif 'shortlist' in rec_lower:
        matched = "Shortlist - cash flow play"  # Default shortlist type
    elif 'close' in rec_lower or 'not quite' in rec_lower:
        matched = "Close, but not quite"
    elif 'eliminated' in rec_lower or 'avoid' in rec_lower:
        matched = "Eliminated"
    else:
        matched = "Needs Review"
    
    # Validate results - don't save if any field has an error
    has_error = ('Error:' in str(qualitative) or 'Error:' in str(synthesis))
    
    # Update progress
    with progress_lock:
        progress_stats['completed'] += 1
        elapsed = (datetime.now() - progress_stats['start_time']).total_seconds()
        pct = (progress_stats['completed'] / progress_stats['total']) * 100
        rate = progress_stats['completed'] / elapsed if elapsed > 0 else 0
        remaining = (progress_stats['total'] - progress_stats['completed']) / rate if rate > 0 else 0
        
        if has_error:
            safe_print(f"✗ [{progress_stats['completed']}/{progress_stats['total']}] {pct:.1f}% | {zip_code} ({city}, {state}): FAILED - will retry next run")
            return None  # Don't save errors
        else:
            safe_print(f"✓ [{progress_stats['completed']}/{progress_stats['total']}] {pct:.1f}% | {zip_code} ({city}, {state}): {matched} | ETA: {remaining/60:.1f} min")
    
    return {
        'ZIP': zip_code,
        'City': city,
        'State': state,
        'AI_Qualitative': sanitize_for_csv(qualitative),
        'AI_Synthesis': sanitize_for_csv(synthesis),
        'AI_Recommendation': matched,
        'AI_Analysis_DateTime': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'AI_Prompt_Version': PROMPT_VERSION,
        'AI_Model': MODEL
    }


def main():
    import sys
    global progress_stats
    
    print("="*80)
    print(f"GPT-5.2 PRO ZIP CODE ANALYSIS v{PROMPT_VERSION}")
    print(f"Model: {MODEL}")
    print("="*80)
    
    # Load master data
    master_file = f'{DATA_DIR}/master_zip_data.csv'
    df = pd.read_csv(master_file)
    df['ZIP'] = df['ZIP'].astype(str).str.zfill(5)
    print(f"\nLoaded {len(df)} ZIP codes")
    
    # Check for specific ZIPs or neighborhood sets from command line
    if len(sys.argv) > 1:
        args = sys.argv[1:]
        
        # Check for neighborhood set flags (--la, --sf, --nyc, or --all for all three)
        neighborhood_keys = []
        zip_args = []
        
        for arg in args:
            if arg == '--la':
                neighborhood_keys.append('la')
            elif arg == '--sf':
                neighborhood_keys.append('sf')
            elif arg == '--nyc':
                neighborhood_keys.append('nyc')
            elif arg == '--all' or arg == '--target':
                neighborhood_keys = ['la', 'sf', 'nyc']
            elif arg == '--help':
                print("\nUsage: python gemini_zip_analysis.py [OPTIONS] [ZIP_CODES...]")
                print("\nNeighborhood Sets:")
                print("  --la      Los Angeles: Culver City, Santa Monica, West LA, Playa Del Rey, Westwood, Pasadena (18 zips)")
                print("  --sf      San Francisco: All neighborhoods (24 zips)")
                print("  --nyc     NYC Area: Manhattan (FiDi-UES/UWS), Brooklyn, LIC, Astoria, Jersey City (80 zips)")
                print("  --all     All of the above (122 zips)")
                print("\nExamples:")
                print("  python gemini_zip_analysis.py --all")
                print("  python gemini_zip_analysis.py --la --sf")
                print("  python gemini_zip_analysis.py 90210 90211 90212")
                return
            else:
                zip_args.append(arg)
        
        # Get zips from neighborhood sets
        if neighborhood_keys:
            specific_zips = get_neighborhood_zips(neighborhood_keys)
            print(f"\nSelected neighborhood sets: {', '.join(neighborhood_keys)}")
            for key in neighborhood_keys:
                if key in NEIGHBORHOOD_SETS:
                    print(f"  - {NEIGHBORHOOD_SETS[key]['name']}: {len(NEIGHBORHOOD_SETS[key]['zips'])} zips")
        else:
            specific_zips = []
        
        # Add any additional zip codes from command line
        if zip_args:
            specific_zips.extend([z.zfill(5) for z in zip_args])
        
        specific_zips = list(set(specific_zips))  # Remove duplicates
        to_evaluate = df[df['ZIP'].isin(specific_zips)].copy()
        print(f"\nRunning for {len(to_evaluate)} specific ZIPs")
        
        # Check for missing ZIPs
        found_zips = set(to_evaluate['ZIP'].tolist())
        missing = [z for z in specific_zips if z not in found_zips]
        if missing:
            print(f"WARNING: ZIPs not found in master data: {missing}")
    else:
        # Default filter: >4% cash flow, positive population & HHI growth, crime < US avg
        mask = (
            (df['Unlevered_Cash_Flow_ROI_%'] > 4) &
            (pd.to_numeric(df['Population_3yr_Growth_%'], errors='coerce') > 0) &
            (pd.to_numeric(df['HHI_3yr_Growth_%'], errors='coerce') > 0) &
            (pd.to_numeric(df['Total_Crime_Rate_Per_100K'], errors='coerce') < 2851)
        )
        to_evaluate = df[mask].copy()
        # Sort by home value descending (higher value neighborhoods first)
        to_evaluate = to_evaluate.sort_values('Recent_ZHVI', ascending=False)
        print(f"ZIPs matching criteria (>4% CF, pop 3Y+, HHI 3Y+, crime<2851): {len(to_evaluate)}")
        print(f"Sorted by home value (highest first): ${to_evaluate['Recent_ZHVI'].iloc[0]:,.0f} to ${to_evaluate['Recent_ZHVI'].iloc[-1]:,.0f}")
    
    # Initialize columns if missing
    for col in ['AI_Qualitative', 'AI_Synthesis', 'AI_Recommendation', 'AI_Analysis_DateTime', 'AI_Prompt_Version', 'AI_Model']:
        if col not in df.columns:
            df[col] = 'Not evaluated' if col in ['AI_Qualitative', 'AI_Synthesis', 'AI_Recommendation'] else ''
    
    # Initialize progress tracking
    total = len(to_evaluate)
    progress_stats['total'] = total
    progress_stats['completed'] = 0
    progress_stats['start_time'] = datetime.now()
    
    # Check for already-evaluated ZIPs in master file (v1.0 only)
    # Handle both string and float versions (1.0 vs "1.0")
    df['AI_Prompt_Version'] = df['AI_Prompt_Version'].astype(str)
    already_evaluated = set(df[df['AI_Prompt_Version'] == PROMPT_VERSION]['ZIP'].tolist())
    if already_evaluated:
        print(f"Found {len(already_evaluated)} ZIPs already evaluated with v{PROMPT_VERSION}")
        to_evaluate = to_evaluate[~to_evaluate['ZIP'].isin(already_evaluated)]
    
    total = len(to_evaluate)
    progress_stats['total'] = total
    
    print(f"\nProcessing {total} ZIPs with {MAX_WORKERS} parallel workers...")
    print(f"Started at: {progress_stats['start_time'].strftime('%Y-%m-%d %H:%M:%S')}")
    print("-"*80)
    
    if total == 0:
        print("All ZIPs already processed!")
    else:
        # Lock for thread-safe master file updates
        master_lock = threading.Lock()
        
        def save_result_to_master(result):
            """Save a single result to master file immediately"""
            with master_lock:
                master_df = pd.read_csv(master_file)
                master_df['ZIP'] = master_df['ZIP'].astype(str).str.zfill(5)
                zip_code = str(result['ZIP']).zfill(5)
                
                # Update the row for this ZIP
                mask = master_df['ZIP'] == zip_code
                for col in ['AI_Qualitative', 'AI_Synthesis', 'AI_Recommendation', 'AI_Analysis_DateTime', 'AI_Prompt_Version', 'AI_Model']:
                    if col in result:
                        master_df.loc[mask, col] = result[col]
                
                master_df.to_csv(master_file, index=False)
        
        results = []
        
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = {}
            for idx, (_, row) in enumerate(to_evaluate.iterrows()):
                future = executor.submit(evaluate_zip, row, idx, total)
                futures[future] = row['ZIP']
            
            for future in as_completed(futures):
                try:
                    result = future.result()
                    if result is not None:  # Skip failed evaluations
                        results.append(result)
                        # Save to master file immediately
                        save_result_to_master(result)
                        
                except Exception as e:
                    with progress_lock:
                        progress_stats['completed'] += 1
                    print(f"✗ Error - ZIP {futures[future]}: {e}")
    
    # Final summary
    elapsed_total = (datetime.now() - progress_stats['start_time']).total_seconds()
    
    print("\n" + "-"*80)
    print(f"Session completed in {elapsed_total/60:.1f} minutes")
    
    if total > 0 and results:
        results_df = pd.DataFrame(results)
        results_df.to_csv(f'{OUTPUT_DIR}/gemini_results.csv', index=False)
        print(f"Processed {len(results)} ZIPs this session")
        
        # Summary
        print("\n" + "="*80)
        print("RECOMMENDATION DISTRIBUTION (this session)")
        print("="*80)
        print(results_df['AI_Recommendation'].value_counts())
    
    # Overall stats from master
    final_master = pd.read_csv(master_file)
    final_master['AI_Prompt_Version'] = final_master['AI_Prompt_Version'].astype(str)
    evaluated = final_master[final_master['AI_Prompt_Version'] == PROMPT_VERSION]
    print(f"\nTotal ZIPs with v{PROMPT_VERSION} analysis: {len(evaluated)}")
    
    print("\n" + "="*80)
    print(f"COMPLETE - Prompt Version {PROMPT_VERSION}")
    print("="*80)


if __name__ == "__main__":
    main()
