# HarvestIQ – Week 4
## Dashboard, Report and Release

**Client:** Girna Valley Farmer Producer Company Ltd.  
**Project:** HarvestIQ  
**Phase:** Phase 1 – Data Foundation and Market Analytics  
**Week:** 4 (2 January – 12 January)  
**Status:** Proposed for review

### 1. Introduction

During Week 4, our focus will be to bring together the work completed in the previous weeks and prepare the final HarvestIQ application for client review and project submission.

We will complete the Streamlit dashboard, prepare the business findings and data quality reports, finalise the application release, and record a short demonstration video.

Our aim is to deliver a system that the client can run, understand and use for reviewing onion procurement and market performance.

### 2. Streamlit Dashboard

We will develop a user-friendly dashboard connected to the DuckDB analytical database.

The dashboard will provide a clear overview of the client's procurement and market activities.

The planned features include:

- Monthly procurement summary.
- Total purchase quantity and value.
- Grade-wise procurement analysis.
- Purchase price comparison with market prices.
- Selling price and margin analysis.
- Farmer payment status and delays.
- Storage inventory and estimated losses.
- Filters for date, market and onion grade.

The application will be designed to run using a single command:

`streamlit run dashboard/app.py`

We will also maintain application and processing logs to track the results of all twelve monthly data loads.

### 3. Findings Report and Data Quality Note

We will prepare a findings report of no more than six pages.

The report will explain the important results in a simple and understandable format.

The proposed sections are:

1. Executive summary.
2. Procurement performance.
3. Market price comparison.
4. Selling price and margin analysis.
5. Farmer payment performance.
6. Storage analysis and key observations.

Along with the findings report, we will prepare a separate data quality note covering:

- Total records received and processed.
- Missing and duplicate records.
- Corrected and excluded records.
- Missing market data.
- Validation results.
- Data limitations and assumptions.

We plan to review these documents with the client on 5 January and record their feedback and acceptance.

### 4. Final Application Release

Before releasing the project, we will check that the application can be rebuilt and run in a consistent environment.

The release preparation will include:

- Reviewing and updating the README.
- Verifying project dependencies.
- Finalising the Docker configuration.
- Checking GitHub Actions workflows.
- Running automated tests.
- Documenting database rebuild instructions.
- Reviewing the final design document.
- Preparing release notes.
- Creating the `v1.0.0` GitHub release.

We will also verify that confidential client information and raw transaction files are not included in the public source repository.

### 5. Demo Video and Team Rehearsal

We will prepare a demonstration video of no more than eight minutes.

The demonstration will cover:

- Project introduction and business objective.
- Data ingestion and validation.
- DuckDB warehouse and clean tables.
- Market price benchmarking.
- Business metrics and dashboard.
- Final findings and application release.

Each team member will explain the area they worked on and their contribution to the project.

We will conduct a team rehearsal before the final presentation to ensure the demonstration is clear and within the allotted time.

### 6. Expected Deliverables

By the end of Week 4, we aim to complete:

1. Working Streamlit dashboard.
2. Single-command application startup.
3. Processing logs covering all twelve monthly loads.
4. Findings report of six pages or fewer.
5. Separate data quality note.
6. Client review and acceptance record.
7. Final Docker configuration.
8. Working GitHub Actions rebuild workflow.
9. Automated test results.
10. Tagged `v1.0.0` release and release notes.
11. Final design document.
12. Demo video of eight minutes or less.
13. Team presentation rehearsal.

### 7. Review and Acceptance

The completed dashboard and reports will be reviewed against the agreed business requirements.

Any feedback received from the client will be documented and addressed where applicable.

We will verify that the application runs correctly, the calculations are consistent, and the final release contains the required source code and documentation.

### 8. Next Steps

We will first complete the dashboard and verify its connection with the final DuckDB tables.

After that, we will prepare the findings report and data quality note for client review.

Once the application and reports have been checked, we will finalise the release, record the demonstration video and prepare the team for the final presentation.

**Client review date:** 5 January 2027.

**Approval status:** Pending client review.

**Final release:** v1.0.0 – Planned.

**Approved by:** To be confirmed.

**Approval date:** To be confirmed.