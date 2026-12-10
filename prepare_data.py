"""Run this ONCE on your laptop. It reads the PRIVATE cleaned CSV and writes
anonymous summary tables (counts only) into data/. Only data/ goes to GitHub."""
import pandas as pd

SRC = "Group 1 - Cleaned Dataset.csv"   # keep this file OUT of GitHub (.gitignore)
df = pd.read_csv(SRC, keep_default_na=False)
df.columns = ["Timestamp", "Consent", "Hostel", "Mosquito_Net", "Window_Net",
              "Drainage", "Malaria", "Clinic", "Lectures"]

df["Drainage"] = df["Drainage"].replace({"Very good": "Good"})
df["Had_Malaria"] = df["Malaria"].map(
    lambda x: "Not sure" if x == "Not sure" else ("No" if x == "None" else "Yes"))
df["Lectures"] = df["Lectures"].replace(
    {"6-10 lectures": "6+ lectures", "More than 10 lectures": "6+ lectures"})

# Timestamp, consent and clinic columns are dropped. Only counts are saved.
keys = ["Mosquito_Net", "Window_Net", "Drainage"]
df.groupby(keys + ["Had_Malaria"]).size().reset_index(name="n").to_csv("data/agg_malaria.csv", index=False)
df.groupby(keys + ["Lectures"]).size().reset_index(name="n").to_csv("data/agg_lectures.csv", index=False)

# Hostel table: hostels with fewer than 5 responses are merged so no tiny group can be identified
size = df["Hostel"].value_counts()
df["Hostel_Group"] = df["Hostel"].where(df["Hostel"].map(size) >= 5, "Other hostels (<5 responses each)")
df.groupby(["Hostel_Group", "Had_Malaria"]).size().reset_index(name="n").to_csv("data/agg_hostel.csv", index=False)
print("Done. Check the data/ folder.")
