"""Artifact discovery and safe loading utilities for /ml/artifacts."""

from pathlib import Path
from typing import Dict, List, Optional

from backend.app.core.config import get_settings


class ModelRegistry:
    """Inspects and loads serialized ML artifacts for each FinSight module."""

    MODULE_ARTIFACT_MAP: Dict[str, str] = {
        "fraud": "fraud_ensemble.joblib",
        "fraud_autoencoder": "fraud_autoencoder.pt",
        "stocks": "stocks_lstm_prophet.pt",
        "risk": "risk_credit_model.joblib",
        "business": "business_prophet.joblib",
    }

    def __init__(self, artifacts_dir: Optional[str] = None) -> None:
        self.artifacts_dir = Path(artifacts_dir or get_settings().ML_ARTIFACTS_DIR)

    def list_available_artifacts(self) -> List[str]:
        """Return filenames of non-placeholder model artifacts currently stored."""
        if not self.artifacts_dir.exists():
            return []
        return sorted(
            f.name
            for f in self.artifacts_dir.iterdir()
            if f.is_file() and f.name != ".gitkeep"
        )

    def get_artifact_path(self, module_name: str) -> Optional[Path]:
        """Return the expected artifact path if a trained model file exists."""
        filename = self.MODULE_ARTIFACT_MAP.get(module_name)
        if not filename:
            return None
        candidate = self.artifacts_dir / filename
        return candidate if candidate.exists() else None

    def get_stock_artifact_path(self, symbol: str) -> Optional[Path]:
        """Return the ticker-specific best Phase 3 PyTorch artifact if present."""
        key = symbol.upper().strip().replace(".", "_").replace("/", "_")
        candidate = self.artifacts_dir / f"stocks_{key}_best.pt"
        return candidate if candidate.exists() else None

    def get_module_readiness(self) -> Dict[str, str]:
        """Report whether each module has a trained artifact or uses the Phase 1 stub."""
        readiness: Dict[str, str] = {}
        available = self.list_available_artifacts()
        for module_name in self.MODULE_ARTIFACT_MAP:
            path = self.get_artifact_path(module_name)
            if path is None and module_name == "stocks":
                has_stock_ckpt = any(
                    name.startswith("stocks_") and name.endswith(".pt")
                    for name in available
                )
                readiness[module_name] = "trained_artifact" if has_stock_ckpt else "scaffold_stub"
            else:
                readiness[module_name] = "trained_artifact" if path else "scaffold_stub"
        return readiness


model_registry = ModelRegistry()
