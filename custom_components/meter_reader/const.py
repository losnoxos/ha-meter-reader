"""Shared settings for Meter Reader."""

DOMAIN = "meter_reader"
CAMERA = "camera"
PROFILE = "profile"
MINUTES = "minutes"
AUTO = "automatic"
TTL = 900
MAX_BYTES = 2 * 1024 * 1024
STATES = (
    "idle",
    "reading",
    "candidate",
    "fine_dial_boundary",
    "dark",
    "wrong_size",
    "invalid_image",
    "no_geometry",
    "dial_mismatch",
    "digit_uncertain",
    "pointer_uncertain",
    "decrease",
    "jump",
    "unconfirmed",
    "camera_error",
    "needs_calibration",
    "repeated_image",
    "litre_boundary",
    "processing_error",
    "storage_error",
)
