"""Surya OCR wrapper (surya-ocr 0.17.0 classic predictor API). Models load lazily on first call."""


_SURYA = {}


def is_loaded():
    return bool(_SURYA)


def run_surya(image_path):
    from PIL import Image
    if not _SURYA:
        from surya.detection import DetectionPredictor
        from surya.foundation import FoundationPredictor
        from surya.recognition import RecognitionPredictor
        _SURYA["det"] = DetectionPredictor()
        _SURYA["rec"] = RecognitionPredictor(FoundationPredictor())
    img = Image.open(image_path).convert("RGB")
    result = _SURYA["rec"]([img], det_predictor=_SURYA["det"])[0]
    return [{"text": ln.text, "confidence": float(ln.confidence), "bbox": [float(v) for v in ln.bbox]}
            for ln in result.text_lines]


def surya_device():
    try:
        from surya.settings import settings
        return str(settings.TORCH_DEVICE_MODEL)
    except Exception:
        return "unknown"
