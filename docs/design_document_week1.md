# HarvestIQ – Phase 1 Design Document
## Data Foundation and Market Analytics

**Client:** Girna Valley Farmer Producer Company Ltd.  
**Project:** HarvestIQ  
**Phase:** Phase 1 – Data Foundation and Market Analytics  
**Status:** Draft submitted for client review

### 1. Introduction

The goal of HarvestIQ is to help Girna Valley Farmer Producer Company manage onion procurement and make better decisions using reliable data.

In the first phase, we plan to build the data foundation and create a simple analytics dashboard. This will help the team track procurement, compare purchase prices with the Lasalgaon APMC market rates, monitor farmer payments, and understand storage losses.

### 2. Proposed Technology

We plan to use the following technologies:

- Python for data processing.
- DuckDB for analytical data storage and queries.
- Parquet for storing datasets.
- Polars or Pandas for data analysis.
- Pandera for data quality checks.
- Streamlit for the dashboard.
- Pytest for automated testing.
- GitHub Actions for continuous integration.

### 3. How the System Will Work

The proposed workflow is straightforward:

1. Collect procurement, market price, payment, and storage data.
2. Load the available data into the pipeline.
3. Check the data for missing values, duplicates, and incorrect records.
4. Clean and organize the data.
5. Store the processed data in DuckDB.
6. Calculate the required business metrics.
7. Display the results through a Streamlit dashboard.

### 4. Business Rules

We have identified three important business rules that will guide the development.

**Market price comparison**

Every onion purchase should be compared with the Lasalgaon APMC market price for the same day and corresponding grade.

- Grade A – Maximum market price.
- Grade B – Modal market price.
- Grade C – Minimum market price.

**Farmer payments**

The company aims to complete payments to farmers within seven days of procurement. We will use payment records to track whether this timeline is being followed.

**Storage losses**

For stored rabi onions, we will initially use an estimated storage loss of 4% per month. This assumption will be confirmed with the client before it is used in the final calculations.

### 5. Data We Need

To build the system, we will need access to the following information:

- Farmer and member details.
- Onion procurement records.
- Purchase date, quantity, price, and grade.
- Daily Lasalgaon APMC market prices.
- Farmer payment details and payment dates.
- Storage stock and inventory movement records.

We would also like to confirm the format and availability of these datasets with the client.

### 6. First Data Slice

Before building the complete system, we propose starting with a small sample of actual procurement data.

This initial exercise will help us verify that we can successfully load the data, validate important fields, compare purchase prices against the market benchmark, and reconcile the results.

Once this first data slice is reviewed and accepted, we can move ahead with the remaining pipeline and dashboard development.

The NYC Taxi dataset supplied in the starter kit will be used only to practise and demonstrate the technical pipeline. It will not be treated as actual onion procurement data.

### 7. Data Quality and Testing

We will include checks to identify missing information, duplicate records, incorrect dates, and invalid quantities or prices.

We will also maintain a record of rejected data and run automated tests to make sure that the pipeline produces consistent results.

### 8. Dashboard Plan

The initial dashboard is expected to cover:

- Total onion procurement.
- Grade-wise procurement details.
- Purchase price versus Lasalgaon APMC market price.
- Farmer payment status.
- Storage stock and estimated losses.

The final dashboard layout and metrics will be finalized after discussing the requirements with the client.

### 9. Points for Client Confirmation

Before expanding development beyond the first data slice, we would like the client's confirmation on:

1. Availability and format of the required datasets.
2. Grade A, B, and C classification.
3. Same-day Lasalgaon APMC price benchmarking.
4. Seven-day farmer payment rule.
5. The 4% monthly storage-loss assumption.
6. Fields and expected output for the first data slice.
7. Initial dashboard requirements.

### 10. Next Steps

We will share this document with the client for review and feedback. Any suggested changes will be incorporated before proceeding.

Our immediate focus is to complete and validate the first data slice. Further development will continue once the client has reviewed and approved the proposed design and business rules.

**Approval status:** Awaiting client feedback.

**Approved by:** To be confirmed.

**Approval date:** To be confirmed.

