import os
import glob
import numpy as np
from skimage import io
import cv2  # falls du cv2-Resize nutzt; sonst skimage.transform.resize

# ------------------------------
# Einstellungen
# ------------------------------
ROOT = "./img"          # Basisordner
USE_KIND = None         # None = alle .jpg; "raw" = nur *_raw.jpg; "pre" = nur *_pre.jpg
TARGET_SIZE = (64, 64)  # (H, W) – an dein CNN anpassen
AS_RGB = True           # True: 3 Kanäle; False: Graustufe
DTYPE = np.float32      # float32 fürs Training
NORMALIZE = True        # [0..1] normalisieren

# ------------------------------
# Hilfsfunktionen
# ------------------------------
def correct_all_paths(paths):
    return [p.replace("\\", "/") for p in paths]

def get_class_from_path(img_path: str) -> int:
    """Ordnername ist die Klasse, z. B. ./img/-2/xxxx_raw.jpg -> -2"""
    return int(os.path.basename(os.path.dirname(img_path)))

def get_kind_from_name(img_path: str) -> str:
    b = os.path.basename(img_path).lower()
    if "_raw.jpg" in b:
        return "raw"
    if "_pre.jpg" in b:
        return "pre"
    return "unknown"

def preprocess_image(img: np.ndarray) -> np.ndarray:
    """
    Einfaches Preprocessing:
    - optional in RGB/Graustufe konvertieren (falls nötig)
    - Resize
    - Normalisierung [0..1]
    """
    # skimage.io liest i.d.R. bereits RGB (PNG ggf. float [0..1])
    # Wir sorgen für genau 1 oder 3 Kanäle.
    if AS_RGB:
        if img.ndim == 2:
            img = np.stack([img, img, img], axis=-1)  # gray -> RGB
        elif img.ndim == 3 and img.shape[-1] == 4:
            img = img[..., :3]  # RGBA -> RGB
    else:
        if img.ndim == 3:
            # RGB -> Gray (luminosity)
            # schnelle Variante: weighted sum
            r, g, b = img[..., 0], img[..., 1], img[..., 2]
            img = 0.299 * r + 0.587 * g + 0.114 * b
            img = img.astype(DTYPE)

    # Datentyp harmonisieren (skimage kann float in [0..1] liefern)
    img = img.astype(DTYPE)

    # Resize
    # Variante mit OpenCV (erwartet HxW oder HxWxC, BGR/Gray egal für reines Resize):
    if AS_RGB:
        img_resized = cv2.resize(img, (TARGET_SIZE[1], TARGET_SIZE[0]), interpolation=cv2.INTER_AREA)
    else:
        # cv2.resize braucht 2D oder 3D – 2D für Graustufe
        img_resized = cv2.resize(img, (TARGET_SIZE[1], TARGET_SIZE[0]), interpolation=cv2.INTER_AREA)

    # Normalisierung (nur wenn Werte >1)
    if NORMALIZE:
        # Wenn Daten schon in [0..1] sind, bleibt es so; wenn [0..255], teilen wir
        if img_resized.max() > 1.5:
            img_resized = img_resized / 255.0

    # Kanal-Dimension sicherstellen (H, W, C) oder (H, W, 1) für Gray
    if not AS_RGB and img_resized.ndim == 2:
        img_resized = img_resized[..., None]  # (H, W, 1)

    return img_resized

# ------------------------------
# Dateien sammeln (.jpg, optional nach RAW/PRE filtern)
# ------------------------------
patterns = [os.path.join(ROOT, "*", "*.jpg")]
img_paths = []
for pat in patterns:
    img_paths.extend(glob.glob(pat))
img_paths = correct_all_paths(img_paths)
img_paths = [p for p in img_paths if p.lower().endswith("_raw.jpg")]

if USE_KIND in ("raw", "pre"):
    img_paths = [p for p in img_paths if get_kind_from_name(p) == USE_KIND]

if len(img_paths) == 0:
    raise SystemExit(f"Keine .jpg-Bilder gefunden unter {ROOT} (Filter: {USE_KIND})")

print(f"Gefundene Bilder: {len(img_paths)} (Filter: {USE_KIND})")

# ------------------------------
# Labels sammeln & Mapping bauen
# ------------------------------
raw_labels = []
for p in img_paths:
    try:
        raw_labels.append(get_class_from_path(p))
    except Exception:
        # Bild in Ordner ohne int-Label überspringen
        pass

unique_classes = sorted(set(raw_labels))  # z. B. [-2, -1, 0, 1, 2]
NUM_CLASSES = len(unique_classes)

class_to_index = {c: i for i, c in enumerate(unique_classes)}   # z. B. {-2:0, -1:1, 0:2, 1:3, 2:4}
index_to_class = {i: c for c, i in class_to_index.items()}

print("Klassen:", unique_classes)
print("Mapping class->index:", class_to_index)
print("NUM_CLASSES:", NUM_CLASSES)

# ------------------------------
# X, Y bauen
# ------------------------------
images = []
indices = []

skipped = 0
for img_path in img_paths:
    try:
        label_class = get_class_from_path(img_path)
        idx = class_to_index[label_class]

        img = io.imread(img_path)      # liest Datei
        img = preprocess_image(img)    # resize/normalize/kanäle

        images.append(img)
        indices.append(idx)

    except Exception as e:
        skipped += 1
        # Optional: print(f"Skip {img_path}: {e}")

X = np.stack(images, axis=0).astype(DTYPE)  # Shape: (N, H, W, C)
Y = np.eye(NUM_CLASSES, dtype=np.uint8)[indices]  # One-Hot

print(f"Fertig: X.shape={X.shape}, Y.shape={Y.shape}, übersprungen={skipped}")
print(f"Beispiel: class index -> class value: 0 -> {index_to_class[0]}")