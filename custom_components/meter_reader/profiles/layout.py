"""Shared point validation for the local tool and the HA wizard."""

from . import m100


def normalize(points):
    """Fixed M100 mount with a dial radius of about 50 pixels."""
    if not isinstance(points, list) or len(points) != 9:
        raise ValueError("points")
    for p in points:
        if (
            not isinstance(p, list)
            or len(p) != 2
            or not all(type(v) is int for v in p)
            or not (0 <= p[0] < 640 and 0 <= p[1] < 480)
        ):
            raise ValueError("points")
    if any(a[0] <= b[0] for a, b in zip(points[5:], points[6:])):
        raise ValueError("order")
    xy = [[round(x * 1.5), round(y * 1.5 + 400)] for x, y in points]
    # Translate the whole layout together when a sampling window meets the crop.
    # Preserve relative distances and leave already valid layouts unchanged.
    for axis, (wheel, dial) in enumerate(
        (((198, 801), (257, 742)), ((470, 1023), (513, 972)))
    ):
        limits = [wheel] * 5 + [dial] * 4
        low = max(bound[0] - p[axis] for p, bound in zip(xy, limits))
        high = min(bound[1] - p[axis] for p, bound in zip(xy, limits))
        if low > high:
            raise ValueError("span")
        offset = min(max(0, low), high)
        for point in xy:
            point[axis] += offset
    profile = {
        "layout": "five_wheels_four_clockwise_v1",
        "plane": [920, 1080],
        "wheels": xy[:5],
        "dials": xy[5:],
    }
    m100.validate_geometry(profile)
    return profile
