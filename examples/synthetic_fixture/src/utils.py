"""Small helpers for loading and normalizing weather data."""
import pandas as pd


def load(path):
    return pd.read_csv(path)
