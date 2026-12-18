"""Pretrained Vision Transformer (Food-101) food image recognition module."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import List, Optional, Tuple

from PIL import Image, ImageOps

from src.nutrition_db import get_food_info, resolve_food_key

MODEL_ID = "nateraw/food"
LOW_CONFIDENCE_THRESHOLD = 0.25

ModelBundle = Tuple[object, object, str]

_TORCH_INIT_ERROR: Optional[str] = None


def _get_torch():
    """Import torch at most once per process and preserve any original import error.

    PyTorch raises 'torch can only be initialized once per process' if a failed
    'import torch' is attempted a second time. Guarding it here ensures we never
    re-import after a failure and always surface the real root-cause error.
    """
    global _TORCH_INIT_ERROR

    if _TORCH_INIT_ERROR is not None:
        raise ImportError(_TORCH_INIT_ERROR)

    existing = sys.modules.get("torch")
    if existing is not None:
        return existing

    try:
        import torch  # noqa: PLC0415

        return torch
    except Exception as exc:
        _TORCH_INIT_ERROR = f"{type(exc).__name__}: {exc}"
        raise


@dataclass(frozen=True)
class FoodPrediction:
    """Single predicted food class from the pretrained AI model."""

    raw_label: str
    food_key: Optional[str]
    display_name: str
    confidence: float
    matched_in_db: bool


@dataclass(frozen=True)
class RecognitionResponse:
    """Result returned by food image classification."""

    success: bool
    predictions: List[FoodPrediction]
    model_id: str
    low_confidence: bool = False
    error_message: str = ""


def load_food_model(model_id: str = MODEL_ID) -> ModelBundle:
    """Load the pretrained Food-101 Vision Transformer and image processor."""
    torch = _get_torch()
    from transformers import AutoImageProcessor, AutoModelForImageClassification

    device = "cuda" if torch.cuda.is_available() else "cpu"
    processor = AutoImageProcessor.from_pretrained(model_id)
    model = AutoModelForImageClassification.from_pretrained(model_id)
    model.to(device)
    model.eval()

    return (processor, model, device)


def prepare_image_for_inference(image: Image.Image) -> Image.Image:
    """Fix EXIF orientation and ensure RGB mode before model preprocessing."""
    oriented = ImageOps.exif_transpose(image)
    if oriented.mode != "RGB":
        oriented = oriented.convert("RGB")
    return oriented


def predict_food_from_image(
    image: Image.Image,
    top_k: int = 5,
    model_id: str = MODEL_ID,
    model_bundle: Optional[ModelBundle] = None,
) -> RecognitionResponse:
    """Run real AI food recognition on a PIL image and return top-k predictions."""
    try:
        torch = _get_torch()

        rgb_image = prepare_image_for_inference(image)
        processor, model, device = (
            model_bundle if model_bundle is not None else load_food_model(model_id=model_id)
        )

        inputs = processor(images=rgb_image, return_tensors="pt")
        inputs = {k: v.to(device) for k, v in inputs.items()}

        with torch.no_grad():
            outputs = model(**inputs)
            probs = torch.softmax(outputs.logits, dim=-1)[0]

        k = min(max(1, int(top_k)), probs.shape[0])
        top_probs, top_indices = torch.topk(probs, k=k)

        id2label = getattr(model.config, "id2label", {})
        predictions: List[FoodPrediction] = []
        for prob_tensor, idx_tensor in zip(top_probs, top_indices):
            idx = int(idx_tensor.item())
            confidence = float(prob_tensor.item())
            raw_label = str(id2label.get(idx, id2label.get(str(idx), f"class_{idx}")))
            resolved_key = resolve_food_key(raw_label)
            food_info = get_food_info(resolved_key) if resolved_key else None
            display_name = (
                food_info.name
                if food_info is not None
                else raw_label.replace("_", " ").title()
            )
            predictions.append(
                FoodPrediction(
                    raw_label=raw_label,
                    food_key=resolved_key,
                    display_name=display_name,
                    confidence=confidence,
                    matched_in_db=food_info is not None,
                )
            )

        best_conf = predictions[0].confidence if predictions else 0.0
        return RecognitionResponse(
            success=len(predictions) > 0,
            predictions=predictions,
            model_id=model_id,
            low_confidence=best_conf < LOW_CONFIDENCE_THRESHOLD,
        )
    except Exception as exc:  # pragma: no cover - defensive runtime error reporting
        return RecognitionResponse(
            success=False,
            predictions=[],
            model_id=model_id,
            low_confidence=False,
            error_message=(
                f"AI recognition failed ({type(exc).__name__}: {exc}). "
                "Please verify your PyTorch/Transformers environment or select the food manually below."
            ),
        )
