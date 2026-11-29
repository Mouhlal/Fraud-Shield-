import pandas as pd

from ml.risk_engine import RiskEngine

engine = RiskEngine()

df = pd.read_csv("data/processed/val.csv")

transaction = (
    df[df["Class"] == 1]
    .iloc[0]
    .drop("Class")
    .to_dict()
)

result = engine.predict(transaction)

print(result)