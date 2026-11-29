import pandas as pd
import json

from ml.feature_engineering import RAW_FEATURES


df = pd.read_csv("data/processed/val.csv")


for label in [0, 1]:

    row = df[df["Class"] == label].iloc[0]

    payload = {
        feature: float(row[feature])
        for feature in RAW_FEATURES
    }

    payload["actual_class"] = label

    print(f"\nTransaction class: {label}\n")

    print(json.dumps(payload, indent=4))