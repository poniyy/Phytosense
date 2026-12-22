"""Detection helpers for the Okra Harvest Checker. No Streamlit here, so it can be tested on its own."""
from collections import Counter
from PIL import Image, ImageDraw, ImageFont, ImageOps

STAGES = ["Under-mature", "Mature", "Over-mature"]

# Colours chosen to stand out on green plants
COLORS = {"Under-mature": (21, 101, 192),   # blue
          "Mature":       (255, 193, 7),    # amber: ready to harvest
          "Over-mature":  (211, 47, 47)}    # red
TEXT_COLORS = {"Mature": "black"}           # dark text on the light amber label

ADVICE = {
    "Under-mature": "Not ready yet. Check again in a few days.",
    "Mature":       "Ready to harvest now.",
    "Over-mature":  "Past the best harvest time. The pod is likely tough; harvest or remove it so the plant keeps producing.",
}


def normalise_stage(name):
    """Map a model class name (any case, spaces, underscores) to one of STAGES."""
    key = str(name).strip().lower().replace("_", "-").replace(" ", "-")
    for s in STAGES:
        if key == s.lower():
            return s
    if "under" in key or "immature" in key or "unripe" in key:
        return "Under-mature"
    if "over" in key:
        return "Over-mature"
    if "mature" in key or "ripe" in key:
        return "Mature"
    return str(name)


def load_photo(file):
    """Open an uploaded or camera photo, turned upright using its EXIF data."""
    img = Image.open(file)
    img = ImageOps.exif_transpose(img)
    return img.convert("RGB")


def detections_from_result(result, names):
    """Turn one Ultralytics result into a list of pods: stage, confidence, box (x0, y0, x1, y1)."""
    pods = []
    boxes = result.boxes
    for xyxy, cls, conf in zip(boxes.xyxy.tolist(), boxes.cls.tolist(), boxes.conf.tolist()):
        pods.append({"stage": normalise_stage(names[int(cls)]),
                     "confidence": float(conf),
                     "box": [float(v) for v in xyxy]})
    pods.sort(key=lambda p: (p["box"][0], p["box"][1]))   # left to right, so numbers are easy to follow
    for i, p in enumerate(pods, 1):
        p["pod"] = i
    return pods


def draw_pods(img, pods):
    """Draw a numbered, coloured box on each pod."""
    out = img.copy()
    d = ImageDraw.Draw(out)
    w = max(3, round(min(out.size) / 150))
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", max(13, round(min(out.size) / 34)))
    except OSError:
        font = ImageFont.load_default()
    for p in pods:
        col = COLORS.get(p["stage"], (90, 90, 90))
        x0, y0, x1, y1 = p["box"]
        d.rectangle([x0 - w, y0 - w, x1 + w, y1 + w], outline="white", width=max(1, w // 2))   # thin white edge
        d.rectangle([x0, y0, x1, y1], outline=col, width=w)
        tag = f" {p['pod']} {p['stage']} "          # confidence is in the table below the photo
        tb = d.textbbox((0, 0), tag, font=font)
        th, tw = tb[3] - tb[1] + 6, tb[2] - tb[0]
        tx = min(x0, out.width - tw)                       # keep the label inside the photo
        tx = max(0, tx)
        ty = y0 - th if y0 - th > 0 else y0
        d.rectangle([tx, ty, tx + tw, ty + th], fill=col)
        d.text((tx, ty + 2), tag, fill=TEXT_COLORS.get(p["stage"], "white"), font=font)
    return out


def summarise(pods):
    """Count pods per stage and build the overall advice lines."""
    counts = Counter(p["stage"] for p in pods)
    lines = []
    if counts.get("Mature"):
        n = counts["Mature"]
        lines.append(("success", f"{n} pod{'s' if n > 1 else ''} ready to harvest now."))
    if counts.get("Over-mature"):
        n = counts["Over-mature"]
        lines.append(("error", f"{n} pod{'s' if n > 1 else ''} past the best harvest time: likely tough. Harvest or remove soon."))
    if counts.get("Under-mature"):
        n = counts["Under-mature"]
        lines.append(("info", f"{n} pod{'s are' if n > 1 else ' is'} not ready yet. Check again in a few days."))
    if not pods:
        lines.append(("warning", "No pods found. Take a closer photo with the pods clearly in view, or lower the confidence threshold."))
    return {s: counts.get(s, 0) for s in STAGES}, lines


# ---------- uploads: photos, several files, or a zipped folder ----------
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
MAX_IMAGES = 60      # per upload, so one batch can't overload the app


def expand_uploads(files, max_images=MAX_IMAGES):
    """Turn uploaded files (images and/or .zip folders) into a list of (name, PIL image).
    Returns (images, skipped) where skipped lists files that were not usable photos."""
    import io
    import os
    import zipfile
    images, skipped = [], []

    def add(name, data):
        if len(images) >= max_images:
            skipped.append(f"{name} (limit of {max_images} photos per upload)")
            return
        try:
            images.append((name, load_photo(io.BytesIO(data))))
        except Exception:
            skipped.append(f"{name} (not a readable image)")

    for f in files or []:
        name = getattr(f, "name", "photo")
        data = f.getvalue() if hasattr(f, "getvalue") else f.read()
        if name.lower().endswith(".zip"):
            try:
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    for member in sorted(z.namelist()):
                        base = os.path.basename(member)
                        if member.endswith("/") or "__MACOSX" in member or base.startswith("."):
                            continue
                        if base.lower().endswith(IMAGE_EXTS):
                            add(member, z.read(member))
                        else:
                            skipped.append(f"{member} (not an image)")
            except zipfile.BadZipFile:
                skipped.append(f"{name} (damaged zip file)")
        elif name.lower().endswith(IMAGE_EXTS):
            add(name, data)
        else:
            skipped.append(f"{name} (not an image)")
    return images, skipped
