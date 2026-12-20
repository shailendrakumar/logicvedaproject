# HarvestIQ –
## Load and Validate Files

**Client:** Girna Valley Farmer Producer Company Ltd.  
**Project:** HarvestIQ  
**Phase:** Phase 1 – Data Foundation and Market Analytics  
**Week:** 2 (19 December – 25 December)  
**Status:** Proposed for review

### 1. Introduction

During Week 2, our main focus will be to load all twelve monthly transaction files provided by the client and check whether the data is complete, consistent and ready for further processing.

We want to make sure that every record is accounted for and that any data issues are identified and documented rather than silently ignored.

### 2. Loading Monthly Transaction Files

We will collect and process all twelve monthly transaction files received from the client.

For each file, we will:

- Check the file format and structure.
- Record the original number of rows.
- Load the data into the ingestion pipeline.
- Compare the source and loaded row counts.
- Maintain a separate loading record for each month.
- Investigate any differences found during processing.

### 3. Transaction Processing Status

Every transaction will be assigned a clear processing status.

- **Loaded:** The record has passed validation.
- **Loaded with correction:** The record has been corrected, with the change documented.
- **Set aside:** The record has not been included in the clean data, and the reason is recorded.

This will help us maintain a clear record of what happened to every transaction.

### 4. Column-Level Validation

We will define validation checks for every column in the monthly files.

The checks will cover:

- Missing or null values.
- Incorrect data types.
- Invalid dates.
- Duplicate transactions.
- Unexpected quantities and prices.
- Test or dummy records.
- Inconsistent values across monthly files.

Validation will run whenever a file is loaded, and the results will be recorded in a data quality report.

### 5. Quantity Standardisation

We will review the quantity units used in the transaction files and confirm one standard unit with the client.

The conversion process will preserve the original quantity, document the conversion applied and verify the resulting values.

### 6. Farmer Data Privacy

Farmer identifiers will be replaced with unique internal codes for analysis and reporting.

Any mapping between original identifiers and internal codes will be stored separately with restricted access.

Personal farmer information will not be exposed in application logs or general reports.

### 7. Testing and Reporting

We will run automated tests to verify that the ingestion and validation processes work correctly.

The supporting reports will include:

- Monthly source and loaded row counts.
- Successfully loaded records.
- Corrected records and reasons.
- Records set aside and reasons.
- Duplicate and test records.
- Column-level validation results.
- Quantity conversion summaries.

### 8. Expected Deliverables

By the end of Week 2, we aim to complete:

1. All twelve monthly transaction files loaded.
2. Row counts reconciled for each file.
3. Processing status recorded for every row.
4. Documented corrections and exclusions.
5. Validation rules for every column.
6. Duplicate and test-record identification.
7. Standardised quantity units.
8. Coded farmer identifiers.
9. Logs without exposed personal information.
10. Automated tests and data quality reports.

### 9. Dependencies and Client Confirmation

We will need the following information from the client:

- All twelve monthly transaction files.
- Confirmation of expected file formats and columns.
- The standard unit for transaction quantities.
- Rules for identifying duplicate and test records.
- Confirmation of how farmer identifiers should be coded.
- Clarification of any business-specific validation rules.

### 10. Next Steps

We will begin by reviewing the available monthly files and recording their structure and row counts.

After that, we will implement the ingestion and validation checks, document any data-quality issues and prepare the cleaned data for the next stage of analysis.

Any assumptions or unclear records will be discussed with the client before proceeding.

**Approval status:** Awaiting review.

**Approved by:** To be confirmed.

**Approval date:** To be confirmed.