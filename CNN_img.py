#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Dataset-Loader für PRE-Images (ohne weitere Vorverarbeitung) + CNN (Keras)

- Liest PRE-Bilder unter ./preview_pre/<label>/*_preproc.png (Standard)
- Label = Ordnername (-2, -1, 0, 1, 2)
- Keine Bildverarbeitung mehr (nur Laden, optionales Resize, Normalisierung)
- Optional: Preview-Grid (headless) --preview
- Optional: Training (--train)
"""

import os
import glob
import json
import argparse
import random
from typing import List, Dict, Optional, Tuple

import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")  # Headless-Preview per PNG (keine GUI nötig)
import matplotlib.pyplot as plt

# Keras / TF 2.x
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dropout, Dense, Flatten, Conv2D, MaxPooling2D
from tensorflow.keras.optimizers import SGD
from tensorflow.keras.utils import to_categorical

# =========================
# Defaults
# =========================
DEFAULT_IMG_SIZE = 64          # Zielgröße (Quadrat) als Default
DTYPE = np.float32             # float32 fürs Training
DEFAULT_ROOT = "./preview_pre" # Standard-Root für PRE-Images
BATCH_SIZE = 32
EPOCHS = 10

# =========================
# Hilfsfunktionen
# =========================

def list_pre_images(
    root: str,
    pattern: str = "*_preproc.png",
    also_jpg: bool = False
) -> List[str]:
    """
    Sammelt PRE-Bilder unter root/<label>/(pattern).
    Default: *_preproc.png (aus deiner Preview-Ablage).
    Setze also_jpg=True, um zusätzlich .jpg zuzulassen (falls du PRE als JPG gespeichert hast).
    """
    paths = glob.glob(os.path.join(root, "*", pattern))
    if also_jpg and pattern.endswith(".png"):
        paths += glob.glob(os.path.join(root, "*", pattern.replace(".png", ".jpg")))
    # Pfade normalisieren (Win/Linux)
    paths = [p.replace("\\", "/") for p in paths]
    return paths


def get_class_from_path(p: str) -> int:
    """
    Ordnername ist die Klasse: ./preview_pre/-2/2026..._preproc.png -> -2
    """
    label_dir = os.path.basename(os.path.dirname(p))
    return int(label_dir)


def load_image_rgb01(path: str) -> np.ndarray:
    """
    Lädt ein Bild per cv2 (BGR) -> RGB, normalisiert nach [0..1], float32.
    """
    bgr = cv2.imread(path, cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError(f"cv2.imread returned None for {path}")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    rgb = rgb.astype(np.float32) / 255.0
    return rgb


def ensure_size(img_rgb01: np.ndarray, img_size: int) -> np.ndarray:
    """
    Stellt sicher, dass das Bild (H, W, 3) die Zielgröße (img_size, img_size) hat.
    Falls nötig, wird mit cv2.resize skaliert.
    """
    h, w = img_rgb01.shape[:2]
    if (h, w) == (img_size, img_size):
        return img_rgb01
    # cv2 erwartet BGR/Gray; hier ist es egal -> wir passen nur die Größe an
    img_u8 = (np.clip(img_rgb01, 0, 1) * 255.0).astype(np.uint8)
    img_u8 = cv2.resize(img_u8, (img_size, img_size), interpolation=cv2.INTER_AREA)
    img_rgb01 = img_u8.astype(np.float32) / 255.0
    return img_rgb01


def build_cnn_model(img_size: int, num_classes: int) -> Sequential:
    """
    CNN wie besprochen (Keras Sequential).
    """
    model = Sequential()
    # Block 1
    model.add(Conv2D(32, (3, 3), padding='same', activation='relu',
                     input_shape=(img_size, img_size, 3)))
    model.add(Conv2D(32, (3, 3), activation='relu'))
    model.add(MaxPooling2D(pool_size=(2, 2)))
    model.add(Dropout(0.2))

    # Block 2
    model.add(Conv2D(64, (3, 3), padding='same', activation='relu'))
    model.add(Conv2D(64, (3, 3), activation='relu'))
    model.add(MaxPooling2D(pool_size=(2, 2)))
    model.add(Dropout(0.2))

    # Block 3
    model.add(Conv2D(128, (3, 3), padding='same', activation='relu'))
    model.add(Conv2D(128, (3, 3), activation='relu'))
    model.add(MaxPooling2D(pool_size=(2, 2)))
    model.add(Dropout(0.2))

    # Classifier
    model.add(Flatten())
    model.add(Dense(512, activation='relu'))
    model.add(Dropout(0.5))
    model.add(Dense(num_classes, activation='softmax'))
    return model


def show_preview_grid(paths: List[str], out_path: str = "dataset_preview_pre.png", n: int = 9):
    """
    Speichert ein Grid der ersten n PRE-Bilder als PNG (headless-freundlich).
    """
    if not paths:
        print("[Preview] Keine Pfade.")
        return
    sel = paths[:min(n, len(paths))]
    cols = int(np.ceil(np.sqrt(len(sel))))
    rows = int(np.ceil(len(sel) / cols))
    plt.figure(figsize=(3.5 * cols, 3.5 * rows))

    for i, p in enumerate(sel):
        ax = plt.subplot(rows, cols, i + 1)
        try:
            bgr = cv2.imread(p, cv2.IMREAD_COLOR)
            if bgr is None:
                raise ValueError("cv2.imread lieferte None")
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            ax.imshow(rgb)
            lbl = os.path.basename(os.path.dirname(p))
            ax.set_title(f"{lbl} | PRE", fontsize=9)
        except Exception as e:
            ax.text(0.5, 0.5, f"Fehler\n{os.path.basename(p)}\n{e}", ha="center", va="center")
            ax.set_facecolor("#fdd")
        ax.axis("off")

    plt.tight_layout()
    plt.savefig(out_path, dpi=120)
    print(f"[Preview] Gespeichert: {out_path}")


# =========================
# Main
# =========================

def main():
    parser = argparse.ArgumentParser(description="PRE-Image Loader (ohne weitere Vorverarbeitung) + CNN (Keras)")
    parser.add_argument("--root", type=str, default=DEFAULT_ROOT, help="Wurzelordner (Standard: ./preview_pre)")
    parser.add_argument("--img_size", type=int, default=DEFAULT_IMG_SIZE, help="Bildgröße (Quadrat), Standard 64")
    parser.add_argument("--pattern", type=str, default="*_preproc.png", help="Dateimuster (Standard: *_preproc.png)")
    parser.add_argument("--also_jpg", action="store_true", help="Auch *_preproc.jpg zulassen")
    parser.add_argument("--train", action="store_true", help="Wenn gesetzt, trainiere das Modell")
    parser.add_argument("--epochs", type=int, default=EPOCHS, help="Epochen (Standard: 10)")
    parser.add_argument("--batch", type=int, default=BATCH_SIZE, help="Batchgröße (Standard: 32)")
    parser.add_argument("--preview", action="store_true", help="Speichere ein Grid der ersten PRE-Bilder als PNG")
    parser.add_argument("--seed", type=int, default=42, help="Zufallsseed für Shuffling (Standard: 42)")
    args = parser.parse_args()

    img_size = int(args.img_size)

    # --- Dateien sammeln (PRE)
    img_paths = list_pre_images(args.root, pattern=args.pattern, also_jpg=args.also_jpg)
    print(f"Gefundene PRE-Bilder: {len(img_paths)} (root={args.root}, pattern={args.pattern}, also_jpg={args.also_jpg})")
    if len(img_paths) == 0:
        print("Abbruch: keine PRE-Bilder gefunden.")
        return

    # Shuffle (reproduzierbar)
    random.seed(args.seed)
    random.shuffle(img_paths)

    # --- Optional: PRE-Preview (Grid) abspeichern
    if args.preview:
        show_preview_grid(img_paths, out_path="dataset_preview_pre.png", n=9)

    # --- Labels sammeln & Mapping bauen (automatisch aus Daten, sortiert)
    labels_pre = []
    for p in img_paths:
        try:
            labels_pre.append(get_class_from_path(p))
        except Exception:
            pass

    unique_classes = sorted(set(labels_pre))  # z. B. [-2, -1, 0, 1, 2]
    class_to_index: Dict[int, int] = {c: i for i, c in enumerate(unique_classes)}
    index_to_class: Dict[int, int] = {i: c for c, i in class_to_index.items()}
    num_classes = len(unique_classes)

    print("Klassen (sorted):", unique_classes)
    print("Mapping class->index:", class_to_index)
    print("NUM_CLASSES:", num_classes)

    # --- Bilder laden (ohne weitere Preproc), ggf. auf img_size resizen, normalisieren
    X_list: List[np.ndarray] = []
    idx_list: List[int] = []
    skipped = 0

    for p in img_paths:
        try:
            rgb01 = load_image_rgb01(p)           # (H, W, 3), [0..1], float32
            rgb01 = ensure_size(rgb01, img_size)  # -> (img_size, img_size, 3)

            lbl = get_class_from_path(p)
            idx = class_to_index[lbl]

            X_list.append(rgb01)
            idx_list.append(idx)
        except Exception:
            skipped += 1
            # Optional: print(f"Skip {p}: {e}")

    if not X_list:
        print("Abbruch: Alle Bilder konnten nicht verarbeitet werden.")
        return

    X = np.stack(X_list, axis=0).astype(DTYPE)  # (N, H, W, 3)
    Y = to_categorical(idx_list, num_classes=num_classes).astype(np.uint8)

    print(f"Fertig geladen: X.shape={X.shape}, Y.shape={Y.shape}, skipped={skipped}")

    # --- Modell bauen & kompilieren
    model = build_cnn_model(img_size, num_classes)
    lr = 0.01
    sgd = SGD(learning_rate=lr, decay=1e-6, momentum=0.9, nesterov=True)
    model.compile(loss='categorical_crossentropy', optimizer=sgd, metrics=['accuracy'])
    model.summary()

    if args.train:
        # Einfache Train/Val Aufteilung (80/20)
        n = X.shape[0]
        n_train = int(0.8 * n)
        X_train, Y_train = X[:n_train], Y[:n_train]
        X_val, Y_val = X[n_train:], Y[n_train:]

        print(f"Train: {X_train.shape}, Val: {X_val.shape}")

        history = model.fit(
            X_train, Y_train,
            batch_size=args.batch,
            epochs=args.epochs,
            validation_data=(X_val, Y_val),
            shuffle=True
        )

        # Modell & Mapping speichern
        out_model = "cnn_model_snapshots"
        model.save(out_model)
        print(f"Modell gespeichert: {out_model}")

        with open("class_mapping.json", "w", encoding="utf-8") as f:
            json.dump(index_to_class, f, ensure_ascii=False, indent=2)
        print("Mapping gespeichert: class_mapping.json")


if __name__ == "__main__":
    main()