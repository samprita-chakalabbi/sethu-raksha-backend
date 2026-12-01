"""Train and save the fraud model on synthetic data:  python train_model.py"""
import json
from app.ml.train import train

if __name__ == "__main__":
    print(json.dumps(train(), indent=2))
