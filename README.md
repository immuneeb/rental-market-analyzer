# Rental Market Analyzer

AI-powered real estate underwriting and market analysis.

## What It Does

Two-part system: **(1)** a Pandas pipeline ingests Zillow data across **389 metros** and **7,789 zip codes** for ROI ranking, **(2)** a Claude Agent SDK agent orchestrates per-property underwriting -- closing costs, comparable rents, bear/base/bull stress tests -- and populates Google Sheets with formatted pro formas.

## Architecture

```
rental-market-analyzer/
├── analysis/                  # Market-wide data pipeline
│   ├── code/                  # Python scripts for data ingestion & analysis
│   │   ├── rental_analysis.py           # Metro-level ROI analysis (389 metros)
│   │   ├── zip_analysis.py              # Zip-level ROI analysis (7,789 zips)
│   │   ├── acquire_census_data.py       # Census ACS demographic data
│   │   ├── acquire_crime_data.py        # FBI UCR crime statistics
│   │   ├── acquire_unemployment_data.py # BLS unemployment data
│   │   ├── create_master_zip_data.py    # Merge all data sources
│   │   ├── gemini_zip_analysis.py       # AI-powered zip code evaluation
│   │   └── ...                          # Supporting scripts
│   └── data/
│       ├── sample/                      # Sample reference data
│       └── METRIC_DEFINITIONS.md        # Data dictionary
│
├── underwriting/              # Per-property underwriting agent
│   └── (uses CLAUDE.md as agent instructions)
│
├── viewer/                    # Interactive HTML dashboard
│   └── index.html             # ZIP code investment analysis viewer
│
├── CLAUDE.md                  # Claude Agent SDK instructions for underwriting
├── .env.example               # Required environment variables
└── README.md
```

## Key Outcomes

- **389 metro areas** and **7,789 zip codes** analyzed for investment potential
- **Automated end-to-end property underwriting** via Claude Agent SDK
- **Multi-scenario stress testing** (bear / base / bull cases)
- **Google Sheets output** with formulas, formatting, and linked pro formas
- **Interactive dashboard** for browsing zip-level investment rankings

## Tech Stack

- **Python 3** with Pandas and NumPy for data pipelines
- **Claude Agent SDK** for autonomous underwriting agent
- **Google Sheets MCP** for structured pro forma output
- **Playwright MCP** for web-based data verification
- **Zillow Research Data** (ZHVI, ZORI, ZORDI, ZHVF)
- **Census Bureau / FBI / BLS APIs** for demographic enrichment

## Setup

### 1. Clone and install dependencies

```bash
git clone https://github.com/immuneeb/rental-market-analyzer.git
cd rental-market-analyzer
pip install pandas numpy censusdis requests
```

### 2. Configure environment variables

```bash
cp .env.example .env
# Edit .env with your API keys (see .env.example for links)
```

### 3. Download Zillow data

Download CSV files from [Zillow Research](https://www.zillow.com/research/data/) and place them in `analysis/data/`:
- ZHVI (Home Value Index) -- Metro and Zip level
- ZORI (Observed Rent Index) -- Metro and Zip level
- ZORDI (Observed Renter Demand Index) -- Metro level
- ZHVF (Home Value Forecast) -- Metro and Zip level

### 4. Run the analysis pipeline

```bash
cd analysis/code

# Metro-level analysis
python3 rental_analysis.py

# Zip-level analysis
python3 zip_analysis.py

# Enrich with demographic data
python3 acquire_census_data.py
python3 acquire_crime_data.py
python3 acquire_unemployment_data.py
python3 create_master_zip_data.py
```

### 5. Run the underwriting agent

The underwriting agent uses Claude Code with the instructions in `CLAUDE.md`. It requires:
- A Google Cloud service account with Sheets API access
- The Google Sheets MCP server configured in Claude Code
- Playwright MCP for web browsing

Provide a Zillow listing URL and the agent will generate a complete pro forma.

## Data Sources

| Source | Data | Coverage |
|--------|------|----------|
| [Zillow Research](https://www.zillow.com/research/data/) | Home values, rents, forecasts, demand | National |
| [Census Bureau ACS](https://www.census.gov/programs-surveys/acs) | Population, income, demographics | Zip level |
| [FBI UCR](https://crime-data-explorer.fr.cloud.gov/) | Crime statistics | City/Zip level |
| [Bureau of Labor Statistics](https://www.bls.gov/) | Unemployment rates | County level |

## License

MIT
