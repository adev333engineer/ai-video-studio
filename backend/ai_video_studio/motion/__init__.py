"""Programmatic Motion Graphics and Procedural Sound Design (SFX) engine."""

from .generators import MOTION_GRAPHIC_CATALOG, MotionGraphicsEngine
from .physics import (
    ParticleSystem,
    add_glow,
    ease_in_out_cubic,
    ease_out_back,
    ease_out_cubic,
    ease_out_elastic,
    ease_out_expo,
    spring_value,
)
from .sfx import SFX_CATALOG, ProceduralSFXEngine, detect_audio_beats

__all__ = [
    "MOTION_GRAPHIC_CATALOG",
    "MotionGraphicsEngine",
    "ParticleSystem",
    "ProceduralSFXEngine",
    "SFX_CATALOG",
    "add_glow",
    "detect_audio_beats",
    "ease_in_out_cubic",
    "ease_out_back",
    "ease_out_cubic",
    "ease_out_elastic",
    "ease_out_expo",
    "spring_value",
]
