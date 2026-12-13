"""Shared SHAP explainability helper for tree and tabular models."""

from typing import Dict, List

import pandas as pd
import shap


def compute_top_shap_features(
    model,
    X_sample: pd.DataFrame,
    top_k: int = 5,
) -> List[Dict[str, float]]:
    """Compute top-k SHAP feature attributions for a single-row or small sample."""
    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(X_sample)

    # Handle binary classifiers returning list of arrays
    if isinstance(shap_values, list):
        values = shap_values[-1][0]
    else:
        values = shap_values[0]

    contributions = [
        {"feature": col, "shap_value": float(val)}
        for col, val in zip(X_sample.columns, values)
    ]
    contributions.sort(key=lambda item: abs(item["shap_value"]), reverse=True)
    return contributions[:top_k]
