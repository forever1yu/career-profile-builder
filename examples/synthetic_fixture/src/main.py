"""Entry point for the weather forecast pipeline."""
import pandas as pd
from sklearn.linear_model import LinearRegression


def train(features, targets):
    model = LinearRegression()
    model.fit(features, targets)
    return model
