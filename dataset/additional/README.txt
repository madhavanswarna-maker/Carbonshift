CarbonShift Additional Reduced Datasets

01_customer_support_ticket_clean.csv
  5,000 reduced tickets: priority, complexity, duration, SLA and status.

02_aws_region_clean.csv
  Compact AWS region reference with region code/name/geography/AZ count.

03_aws_cost_clean.csv
  Compact EC2 On-Demand reference by region and instance type.

04_aws_region_cost_reference.csv
  Joined AWS region + cost lookup.

PROVENANCE / ACADEMIC NOTE
These are reduced PROJECT/PROTOTYPE files prepared for CarbonShift.
They are not presented as raw customer records or as a live AWS billing export.

The customer-ticket schema is based on publicly documented support-ticket
dataset structures. AWS region information follows AWS Regions/AZ documentation.
AWS pricing documentation states that AWS service price-list files are available
in CSV/JSON and contain product/pricing information across AWS Regions.

The cost numbers in this compact file are representative project inputs.
For a production/billing-accurate system, use the current AWS Price List/API
or your own AWS Cost and Usage Report and record the extraction date.

Recommended role in CarbonShift:
Customer tickets -> workload priority/complexity/duration
AWS regions -> execution location
AWS cost -> cost constraint/objective
