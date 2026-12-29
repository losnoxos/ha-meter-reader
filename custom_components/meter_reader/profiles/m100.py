"""Heitland M100. Coordinates refer to the normalized reference plane."""

import json
from functools import lru_cache
from itertools import permutations
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

MODEL = "Heitland M100"


def components(mask):
    """Label 8-connected horizontal runs, then compute x, y, w, h, area."""
    h, w = mask.shape
    yy, xx = np.where(np.diff(np.pad(mask > 0, ((0, 0), (1, 1))), axis=1))
    if len(yy) > 50000:
        raise ValueError("Too many edges")
    runs = list(zip(yy[::2].tolist(), xx[::2].tolist(), xx[1::2].tolist()))
    parent = list(range(len(runs)))

    def root(a):
        while a != parent[a]:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    j = 0
    for i, (y, left, right) in enumerate(runs):
        while j < i and (
            runs[j][0] < y - 1 or runs[j][0] == y - 1 and runs[j][2] < left
        ):
            j += 1
        k = j
        while k < i and runs[k][0] == y - 1 and runs[k][1] <= right:
            parent[root(k)] = root(i)
            k += 1
    lab = np.zeros((h, w), np.int32)
    ids = {}
    stats = [[0, 0, w, h, 0]]
    for i, (y, left, right) in enumerate(runs):
        a = root(i)
        if a not in ids:
            ids[a] = len(stats)
            stats.append([left, y, right, y + 1, 0])
        idx = ids[a]
        s = stats[idx]
        s[0] = min(s[0], left)
        s[2] = max(s[2], right)
        s[3] = y + 1
        s[4] += right - left
        lab[y, left:right] = idx
    stats = np.array(stats)
    stats[:, 2:4] -= stats[:, :2]
    return lab, stats


def distance(m):
    # horizontal distances then lower envelope across rows
    h, w = m.shape
    x = np.arange(w)
    d = (
        np.minimum(
            x - np.maximum.accumulate(np.where(m, -w, x), 1),
            np.minimum.accumulate(np.where(m, w * 2, x)[:, ::-1], 1)[:, ::-1] - x,
        )
        ** 2
    )
    best = d.copy()
    for k in range(1, min(h, int(np.sqrt(d.max())) + 1)):
        if k * k > best.max():
            break
        best[k:] = np.minimum(best[k:], d[:-k] + k * k)
        best[:-k] = np.minimum(best[:-k], d[k:] + k * k)
    return np.sqrt(best)


def fit(src, dst):
    """Least-squares similarity transform of the four matched dial axes."""
    a = src.astype(float)
    b = dst.astype(float)
    a = a[:, 0] + 1j * a[:, 1]
    b = b[:, 0] + 1j * b[:, 1]
    z = np.vdot(a - a.mean(), b - b.mean()) / np.vdot(a - a.mean(), a - a.mean())
    t = b.mean() - z * a.mean()
    return np.array([[z.real, -z.imag, t.real], [z.imag, z.real, t.imag]])


def warp(im, m, size):
    inv = np.linalg.inv(np.vstack((m, [0, 0, 1])))[:2]
    inv[:, 2] += 0.5 - 0.5 * inv[:, :2].sum(1)
    return np.array(
        Image.fromarray(im).transform(
            size, Image.Transform.AFFINE, inv.ravel(), Image.Resampling.BILINEAR
        )
    )


def otsu(gray):
    hist = np.bincount(gray.ravel(), minlength=256).astype(float)
    p = hist.cumsum()
    s = (hist * np.arange(256)).cumsum()
    v = (s[-1] * p - s * p[-1]) ** 2 / np.maximum(p * (p[-1] - p), 1)
    return (gray <= v.argmax()).astype("uint8") * 255


def bounds(a):
    box = Image.fromarray(a).getbbox()
    if not box:
        raise ValueError("Empty glyph")
    x, y, r, b = box
    return x, y, r - x, b - y


def resize(a, size):
    return np.asarray(Image.fromarray(a).resize(size, Image.Resampling.BILINEAR))


def validate_geometry(data):
    """Bounds include the sampling windows and the annotated crop."""
    if (
        not isinstance(data, dict)
        or set(data) != {"layout", "plane", "wheels", "dials"}
        or data["layout"] != "five_wheels_four_clockwise_v1"
        or data["plane"] != [920, 1080]
    ):
        raise ValueError("Unsupported dial layout")
    for key, count, xmin, xmax, ymin, ymax in (
        ("wheels", 5, 198, 801, 470, 1023),
        ("dials", 4, 257, 742, 513, 972),
    ):
        points = data[key]
        if not isinstance(points, list) or len(points) != count:
            raise ValueError("Unexpected number of reference points")
        for point in points:
            if (
                not isinstance(point, list)
                or len(point) != 2
                or not all(type(v) is int for v in point)
                or not (xmin <= point[0] <= xmax and ymin <= point[1] <= ymax)
            ):
                raise ValueError("Invalid reference point")
        if len(set(map(tuple, points))) != count:
            raise ValueError("Duplicate reference point")
    if any(a[0] >= b[0] for a, b in zip(data["wheels"], data["wheels"][1:])):
        raise ValueError("Wheels must run left to right")
    return np.float32(data["dials"]), tuple(map(tuple, data["wheels"]))


@lru_cache(maxsize=1)
def geometry():
    """Read only the bundled, reviewed template on the executor thread."""
    return validate_geometry(
        json.loads(Path(__file__).with_name("heitland_m100.json").read_bytes())
    )


def red_mask(im):
    r, g, b = np.moveaxis(im.astype(np.int16), 2, 0)
    return (255 * ((r > 27) & (r - g > 15) & (r - b > 12) & (r * 10 > g * 13))).astype(
        np.uint8
    )


def hubs(mask):
    labels, stats = components(mask)
    points = []
    for i in np.argsort(-stats[:, 4]):
        x, y, w, h, area = stats[i]
        if i == 0 or area < max(14, mask.size * 0.00012) or area > mask.size * 0.046:
            continue
        if not 0.33 < w / h < 3 or area < 0.23 * w * h:
            continue
        segment = np.pad((labels[y : y + h, x : x + w] == i).astype(np.uint8), 1)
        dist = distance(segment)
        v, u = np.where(dist >= 0.89 * dist.max())
        if dist.max() >= 2:
            points.append([x + u.mean() - 1, y + v.mean() - 1, dist.max()])
        if len(points) == 16:
            break
    return np.array(points)


def register(points, axes):
    if len(points) < 4:
        return None
    xy = points[:, :2]
    best = None
    # Match the two outer pointers, predict the other two, then refine.
    z = xy[:, 0] + 1j * xy[:, 1]
    ref = axes[:, 0] + 1j * axes[:, 1]
    for i, j in permutations(range(len(z)), 2):
        if abs(z[j] - z[i]) < 1:
            continue
        scale = (z[j] - z[i]) / (ref[3] - ref[0])
        if abs(scale) < 0.12:
            continue
        target = z[i] + scale * (ref - ref[0])
        idx = np.abs(target[:, None] - z).argmin(axis=1)
        if len(set(idx)) != 4:
            continue
        radii = points[idx, 2] / abs(scale)
        if radii.min() < 12 or radii.max() > 39:
            continue
        err = max(abs(target - z[idx])) / abs(scale)
        if err > 38 or (best and err >= best[0]):
            continue
        best = err, xy[idx]
    if best is None:
        return None
    err, src = best
    matrix = fit(src, axes)
    if matrix is None:
        return None
    residual = np.linalg.norm((src @ matrix[:, :2].T + matrix[:, 2]) - axes, axis=1)
    if residual.max() > 17:
        return None
    return matrix, round(float(err), 2)


def dial_center(gray, x, y):
    # The printed circle is fixed; a moving pointer biases the red centroid.
    # Sample its dark outline at 120 angles over nearby centers and radii.
    theta = np.arange(120) * np.pi / 60
    dx, dy = np.meshgrid(np.arange(-10, 11), np.arange(-10, 11))
    scores = []
    for radius in (71, 72, 73, 74, 75, 76, 77):
        u = x + dx.ravel()[:, None] + np.rint(radius * np.cos(theta)).astype(int)
        v = y + dy.ravel()[:, None] + np.rint(radius * np.sin(theta)).astype(int)
        scores.append(gray[v, u].mean(axis=1))
    score = np.array(scores)
    _, i = np.unravel_index(score.argmin(), score.shape)
    if np.median(score) - score.min() < 10:
        return int(x), int(y)
    return int(x + dx.ravel()[i]), int(y + dy.ravel()[i])


def pointer(mask, x, y):
    # Outer red pixels point away from the circular hub.
    local = mask[y - 67 : y + 68, x - 67 : x + 68]
    labels, _ = components(local)
    center = labels[67, 67]
    if not center:
        return None
    v, u = np.where(labels == center)
    dx, dy = u - 67, v - 67
    r = np.hypot(dx, dy)
    keep = (r > 34) & (r < 66)
    if keep.sum() < 65:
        return None
    vec = (dx[keep] + 1j * dy[keep]) / r[keep]
    mean = vec.mean()
    if abs(mean) < 0.93:
        return None
    return float((np.angle(mean) * 5 / np.pi + 2.5) % 10)


def norm(glyph):
    x, y, w, h = bounds(glyph)
    if h < 5 or w < 2:
        return None
    return resize(glyph[y : y + h, x : x + w], (24, 40)) / 255.0


@lru_cache(maxsize=1)
def templates():
    """Pillow's bundled font, independent of host system fonts."""
    font = ImageFont.load_default(size=75)
    models = []
    for n in range(10):
        tile = Image.new("L", (100, 110))
        ImageDraw.Draw(tile).text((5, 0), str(n), font=font, fill=255)
        models.append((n, norm(np.asarray(tile))))
    return models


def recognize(gray, models):
    bw = otsu(gray)
    # Rejoin strokes split by glare, ignoring the thin window borders.
    labels, stats = components(bw)
    keep = [
        i
        for i, (x, y, w, h, area) in enumerate(stats)
        if i and w >= 6 and area > 46 and 7 < x + w / 2 < 46
    ]
    if not keep:
        return "?", None
    bw = np.isin(labels, keep).astype(np.uint8) * 255
    x, y, w, h = bounds(bw)
    if not 31 <= h <= 52 or not 6 <= w <= 38 or y == 0 or y + h >= gray.shape[0]:
        return "?", None
    sample = norm(bw)
    scores = [
        min(float(np.mean(abs(sample - t))) for d, t in models if d == n)
        for n in range(10)
    ]
    a, b = np.argsort(scores)[:2]
    ok = scores[a] < 0.32 and scores[b] - scores[a] > 0.022
    return str(a) if ok else "?", round(scores[a], 3)


def read(image, *, calibration=None):
    """Return whole litres, optional m³ including tenths, reason and a control image."""
    im = np.asarray(image)
    points = hubs(red_mask(im))
    axes, digits_xy = (
        geometry() if calibration is None else validate_geometry(calibration)
    )
    reg = register(points, axes)
    if reg is None:
        return None, None, "no_geometry", None
    matrix, _ = reg
    face = warp(im, matrix, (920, 1080))
    overlay = Image.fromarray(face)
    gray = np.asarray(overlay.convert("L"))
    mask = red_mask(face)
    draw = ImageDraw.Draw(overlay)
    font = ImageFont.load_default(size=20)
    angles = []
    for cx, cy in axes.astype(int):
        x, y = dial_center(gray, cx, cy)
        a = pointer(mask, x, y)
        angles.append(a)
        draw.ellipse((x - 73, y - 73, x + 73, y + 73), outline="#ffd232", width=3)
        if a is not None:
            rad = a * np.pi / 5
            tip = (round(x + 65 * np.sin(rad)), round(y - 65 * np.cos(rad)))
            draw.line(((x, y), tip), fill="#00ffff", width=4)
            draw.ellipse(
                (tip[0] - 4, tip[1] - 4, tip[0] + 4, tip[1] + 4), fill="#00ffff"
            )
            draw.rectangle((x - 32, y - 102, x + 32, y - 77), fill="#202f36")
            draw.text((x, y - 90), f"{a:.2f}", font=font, anchor="mm")
    digits = ""
    for x, y in digits_xy:
        digit, _ = recognize(gray[y - 36 : y + 36, x - 28 : x + 28], templates())
        digits += digit
        color = "#ff5432" if digit == "?" else "#31ea86"
        draw.rectangle((x - 24, y - 30, x + 24, y + 30), outline=color, width=3)
        draw.text(
            (x, y - 47),
            digit,
            font=font,
            anchor="mm",
            stroke_width=2,
            stroke_fill="#162836",
        )
    result = {"candidate_m3": None}
    if None not in angles:
        # Resolve near-boundary errors from the next finer dial.
        consistent = True
        frac = [int(angles[-1])]
        for a, finer in zip(angles[-2::-1], angles[:0:-1]):
            phase = a - finer / 10
            consistent &= abs(phase - round(phase)) < 0.36
            frac.insert(0, round(phase) % 10)
        result["fraction"] = "".join(map(str, frac))
        if not consistent:
            result["reason"] = "dial_mismatch"
        elif abs(angles[-1] - round(angles[-1])) < 0.12:
            result["reason"] = "fine_dial_boundary"
        elif "?" in digits:
            result["reason"] = "digit_uncertain"
        else:
            result.update(
                status="candidate", candidate_m3=digits + "." + result["fraction"]
            )
    else:
        result["reason"] = "pointer_uncertain"
    # Retain whole litres only when the uncertain tenth cannot cross a litre.
    if result["candidate_m3"] or (
        result.get("reason") == "fine_dial_boundary"
        and "?" not in digits
        and 0.5 < angles[-1] < 9.5
    ):
        result["candidate_litres"] = int(digits + result["fraction"][:3])

    elif result.get("reason") == "fine_dial_boundary":
        result["reason"] = "digit_uncertain" if "?" in digits else "litre_boundary"
    preview = overlay.crop((170, 410, 830, 1060))
    reason = result.get("reason", "candidate")
    return result.get("candidate_litres"), result["candidate_m3"], reason, preview
