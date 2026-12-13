# FinSight AI — ML Workspace

> **Phase 1 Status:** Training scripts and notebooks are scaffolded. **No models are trained in Phase 1.**
> **Disclaimer:** Outputs from all models are for informational purposes only and do not constitute financial advice.

## Structure
- `common/`: Shared `pandas` preprocessing and `SHAP` explainability helpers.
- `fraud/`: Kaggle Credit Card Fraud (`creditcard.csv`) pipeline using XGBoost, LightGBM, PyTorch Autoencoder, and SHAP.
- `stocks/`: `yfinance` market ingestion, Prophet decomposition, and PyTorch LSTM forecasting.
- `risk/`: Portfolio & credit risk modeling with `scikit-learn`, XGBoost, and SHAP.
- `business/`: Operational KPI forecasting and anomaly detection with `Prophet` and `scikit-learn`.
- `artifacts/`: Target directory for serialized models (`.joblib`, `.pt`, `.json`) generated in Phase 2.

## Datasets (Phase 2)
1. **Kaggle Credit Card Fraud Detection**: Place `creditcard.csv` in `ml/data/creditcard.csv`.
2. **Stock Market Data**: Fetched dynamically via `yfinance`.
