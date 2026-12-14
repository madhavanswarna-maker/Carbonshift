import pandas as pd

# Load dataset
file_path = r"E:\CarbonShift\dataset\carbonshift\03_carbonshift_final_dataset.csv"

df = pd.read_csv(file_path)

print("Original shape:", df.shape)

print("\nColumns:")
print(df.columns.tolist())

# Remove duplicate rows
df = df.drop_duplicates()

# Remove missing values
df = df.dropna()

print("\nAfter cleaning:", df.shape)

# Save cleaned dataset
output_path = r"E:\CarbonShift\results\cleaned_carbonshift_dataset.csv"

df.to_csv(output_path, index=False)

print("\nCleaned dataset saved successfully!")
print("Saved to:", output_path)