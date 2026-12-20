# HarvestIQ – Week 3 Design Document
## Market Data and Clean Tables

**Client:** Girna Valley Farmer Producer Company Ltd.  
**Client Contact:** Swati Pawar  
**Project:** HarvestIQ – Phase 1  
**Week:** 3 (26 December – 1 January)  
**Status:** Proposed for review

### 1. Introduction

During Week 3, we will focus on collecting agricultural market data and combining it with the client's onion procurement records.

The main objective is to understand whether farmers received a fair market-linked price for their onions and to prepare reliable data for the final dashboard and business reports.

### 2. Agmarknet Data Collection

We plan to download daily onion prices and arrivals from Agmarknet for the markets and twelve-month period relevant to the client's transactions.

The process will include:

- Confirming the required markets and date range.
- Selecting onion as the commodity.
- Downloading daily minimum, maximum and modal prices.
- Collecting available arrival information.
- Checking the downloaded records for completeness.
- Keeping the original downloaded files unchanged.

### 3. Market Data Documentation

We will maintain a separate source note to record:

- Data source and URL.
- Actual download date.
- Selected markets and commodity.
- Date range covered.
- Original file names.
- Missing market days.
- Any data gaps or limitations.

Public market data will not be manually edited. Any cleaning or correction will be performed through documented processing steps.

### 4. Clean Tables in DuckDB

Once the market data is collected, we will prepare clean tables in DuckDB using SQL.

The work will include:

- Standardising dates and market names.
- Checking missing and duplicate records.
- Validating minimum, maximum and modal prices.
- Preparing clean procurement and market price tables.
- Connecting procurement records with the corresponding market data.
- Maintaining documented SQL transformations.

We will also define important business measures centrally so that the same calculation is used consistently throughout the dashboard and reports.

### 5. Business Measures

We will calculate the following measures using the available and client-approved data.

**Purchase price comparison**

Compare the price paid to farmers with the same-day market benchmark for the corresponding onion grade.

**Selling price comparison**

Compare the selling price received by the company with the relevant market price.

**Margins**

Calculate the difference between selling and procurement prices, including additional costs wherever reliable cost data is available.

**Payment delays**

Calculate the number of days between procurement and farmer payment and identify payments completed within the seven-day target.

**BRD-specific analysis**

- Grade A: Maximum market price.
- Grade B: Modal market price.
- Grade C: Minimum market price.
- Estimate storage losses using the agreed 4% monthly assumption for stored rabi onions.

### 6. Data Quality and Testing

We will run validation checks before using the data for business analysis.

These checks will cover:

- Missing market prices.
- Duplicate market records.
- Invalid or inconsistent dates.
- Incorrect price values.
- Procurement and market price matching.
- Payment delay calculations.
- Margin calculations.
- Storage loss calculations.

Any missing data or assumptions affecting the results will be documented.

### 7. Expected Deliverables

By the end of Week 3, we aim to complete:

1. Agmarknet onion price and arrival data for the required twelve months.
2. Market data source documentation.
3. Missing market-day records.
4. Clean DuckDB tables.
5. Documented SQL transformations.
6. Centralised business metric definitions.
7. Procurement and market price comparison.
8. Selling price and margin analysis.
9. Farmer payment delay analysis.
10. BRD-specific business analysis.
11. Automated tests and supporting evidence.

### 8. Dependencies and Client Confirmation

Before finalising the analysis, we need confirmation of:

- The exact markets to be included.
- The required twelve-month date range.
- Grade-wise price benchmarking rules.
- Treatment of missing market prices.
- Cost components to include in margin calculations.
- The availability of selling price and storage records.

### 9. Next Steps

We will begin by collecting and documenting the Agmarknet data. Once the data is available, we will prepare the clean tables and implement the agreed business calculations.

The completed analysis will then be used to build the Streamlit dashboard and findings report in Week 4.

**Approval status:** Awaiting review.

**Approved by:** To be confirmed.

**Approval date:** To be confirmed.