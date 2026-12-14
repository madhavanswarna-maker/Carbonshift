CarbonShift Reduced Datasets
=============================

Files
-----
01_workload_dataset.csv
    Workload requirements and scheduling attributes.

02_energy_carbon_dataset.csv
    Energy, carbon intensity, renewable-share and PUE features.

03_carbonshift_final_dataset.csv
    Main merged dataset for ML + carbon-aware scheduling.

04_datacenter_reference.csv
    Reference table for the simulated data-center environments.

05_train.csv / 06_test.csv
    80/20 split using a fixed random seed.

IMPORTANT PROVENANCE NOTE
-------------------------
The public sources used to design the schema are:
1. Alibaba Cluster Trace 2018:
   production-cluster workload/resource traces.
2. DataCenter-Traces-Datasets (Zenodo):
   processed Alibaba 2018, Google 2019 and Azure workload traces.
3. NESO/National Grid Carbon Intensity:
   public GB carbon-intensity data/API.

The files in this folder are a SMALL PROJECT/PROTOTYPE DATASET.
The workload and carbon columns have been reduced/simulated to create
a directly joinable dataset for the CarbonShift college project.
They should NOT be described as raw measurements from Alibaba/NESO.

For the final research version, replace the prototype carbon-intensity
column with downloaded historical observations from NESO or another
licensed grid-carbon dataset and document the exact extraction period.

Main formulas
-------------
Energy (kWh) = Power(W) * Duration(hours) / 1000
Carbon(gCO2) = Energy(kWh) * CarbonIntensity(gCO2/kWh) * PUE
