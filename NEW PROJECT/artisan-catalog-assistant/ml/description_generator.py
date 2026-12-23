"""Create transparent bilingual listing drafts from artisan-provided details."""
from __future__ import annotations


def _text(payload: dict, key: str, fallback: str = "") -> str:
    return str(payload.get(key) or fallback).strip()[:500]


def generate_descriptions(payload: dict) -> dict[str, str]:
    name = _text(payload, "name", "Handcrafted piece") or "Handcrafted piece"
    artisan = _text(payload, "artisan", "an independent artisan") or "an independent artisan"
    material = _text(payload, "material", "carefully selected materials") or "carefully selected materials"
    technique = _text(payload, "technique", "traditional craft techniques") or "traditional craft techniques"
    intended_use = _text(payload, "intended_use", "everyday use or gifting") or "everyday use or gifting"
    details = _text(payload, "details")

    extra_en = f" {details}" if details else ""
    extra_hi = f" {details}" if details else ""
    english = (
        f"Meet {name}, handcrafted by {artisan}. Made with {material} using {technique}, "
        f"this piece is suited to {intended_use}.{extra_en}"
    )
    hindi = (
        f"{name} को {artisan} ने हाथों से बनाया है। इसे {material} से {technique} के जरिए तैयार किया गया है "
        f"और यह {intended_use} के लिए उपयुक्त है।{extra_hi}"
    )
    return {"description_en": english[:1800], "description_hi": hindi[:1800]}
