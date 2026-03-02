#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import glob
import json
import argparse
from typing import List, Dict, Tuple
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")  # kein GUI nötig
import matplotlib.pyplot as plt
import tensorflow as tf

# ---- Konfiguration (Defaults) ----
DEFAULT_ROOT = "./preview_snapshots"   # dein Ausgabeordner
MODEL_PATH   = "cnn_model_snapshots"   # SavedModel-Ordner
MAPPING_PATH = "class_mapping.json"
IMG_SIZE     = 64                      # passend zu deinem Training

# ---- Loader: RGB [0..1] + resize wenn nötig ----
def load_rgb01_resize(path: str, img_size: int = IMG_SIZE) -> np.ndarray:
    bgr = cv2.imread(path, cv2.IMREAD_COLOR)
    if bgr is None:
        raise FileNotFoundError(path)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    h, w = rgb.shape[:2]
    if (h, w) != (img_size, img_size):
        # für konsistente Größe: sauber resizen
        rgb_u8 = (np.clip(rgb, 0, 1) * 255).astype(np.uint8)
        rgb = cv2.resize(rgb_u8, (img_size, img_size), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    return rgb

def list_pngs(root: str) -> List[str]:
    paths = glob.glob(os.path.join(root, "*", "*.png"))
    paths = [p.replace("\\", "/") for p in paths]
    return paths

def get_label_from_dir(path: str) -> int:
    return int(os.path.basename(os.path.dirname(path)))

def show_grid(paths: List[str], out_path="preview_snapshots_grid.png", n: int = 9):
    if not paths:
        print("[Preview] Keine Pfade für Grid.")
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
                raise ValueError("cv2.imread None")
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            ax.imshow(rgb)
            ax.set_title(os.path.basename(os.path.dirname(p)))  # Ordnername als Label
        except Exception as e:
            ax.text(0.5, 0.5, f"Fehler\n{os.path.basename(p)}\n{e}", ha="center", va="center")
            ax.set_facecolor("#fdd")
        ax.axis("off")
    plt.tight_layout()
    plt.savefig(out_path, dpi=120)
    print(f"[Preview] Grid gespeichert: {out_path}")

def main():
    ap = argparse.ArgumentParser(description="Teste Vorhersagen auf PNGs in preview_snapshots/")
    ap.add_argument("--root", type=str, default=DEFAULT_ROOT, help="Wurzelordner der PNGs (Standard: ./preview_snapshots)")
    ap.add_argument("--img_size", type=int, default=IMG_SIZE, help="Bildgröße (Quadrat), Standard 64")
    ap.add_argument("--grid", action="store_true", help="Erzeuge Grid-Preview als PNG")
    ap.add_argument("--n_grid", type=int, default=9, help="Anzahl Bilder im Grid")
    ap.add_argument("--csv", type=str, default="", help="Pfad für optionalen CSV-Export der Vorhersagen")
    args = ap.parse_args()

    img_size = int(args.img_size)

    # 1) Model & Mapping laden
    print("[Info] Lade Model und Mapping …")
    model = tf.keras.models.load_model(MODEL_PATH)
    with open(MAPPING_PATH, "r", encoding="utf-8") as f:
        index_to_class = {int(k): v for k, v in json.load(f).items()}
    class_to_index = {v: k for k, v in index_to_class.items()}
    K = len(index_to_class)
    print("[Info] Klassen:", index_to_class)

    # 2) PNGs suchen
    paths = list_pngs(args.root)
    print(f"[Info] Gefundene PNGs: {len(paths)} in {args.root}")
    if len(paths) == 0:
        return

    # 3) Optional: Grid erzeugen
    if args.grid:
        show_grid(paths, out_path="preview_snapshots_grid.png", n=args.n_grid)

    # 4) Inferenz
    preds = []
    gts = []
    keep_paths = []
    for p in paths:
        try:
            rgb = load_rgb01_resize(p, img_size=img_size)
            x = np.expand_dims(rgb, axis=0)  # (1,H,W,3)
            probs = model.predict(x, verbose=0)[0]  # (K,)
            idx = int(np.argmax(probs))
            cls = index_to_class[idx]
            conf = float(probs[idx])

            # GT (optional aus Ordner)
            try:
                gt_cls = get_label_from_dir(p)
                gts.append(gt_cls)
            except Exception:
                gts.append(None)

            preds.append((cls, conf, idx, probs))
            keep_paths.append(p)
        except Exception as e:
            print(f"[WARN] skip {p}: {e}")

    if not preds:
        print("[Info] Keine Vorhersagen erzeugt.")
        return

    # 5) Ausgabe (Top 10)
    print("\n=== Beispiel-Vorhersagen (Top 10) ===")
    for i, p in enumerate(keep_paths[:10]):
        cls, conf, _, _ = preds[i]
        print(f"{i:02d}  {p}  -> pred={cls}  conf={conf:.3f}")

    # 6) Optional: Accuracy, falls GT im Ordnernamen
    if all(g is not None for g in gts):
        # mapping class -> index
        true_idx = [class_to_index[g] for g in gts]  # g ist z. B. -2..2
        pred_idx = [pi[2] for pi in preds]
        acc = float(np.mean(np.array(true_idx) == np.array(pred_idx)))
        print(f"\n[Eval] Accuracy (per Ordnername): {acc:.3f}")

        # kleine Confusion-Matrix ohne sklearn
        cm = np.zeros((K, K), dtype=int)
        for t, p in zip(true_idx, pred_idx):
            if 0 <= t < K and 0 <= p < K:
                cm[t, p] += 1
        print("[Eval] Confusion Matrix (Zeile=GT, Spalte=Pred):\n", cm)

    # 7) Optional CSV
    if args.csv:
        import csv
        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["path", "pred_class", "pred_conf", "pred_index"] + [f"p_{i}" for i in range(K)] + ["gt_class"])
            for p, (cls, conf, idx, probs), gt in zip(keep_paths, preds, gts):
                w.writerow([p, cls, f"{conf:.6f}", idx] + [f"{float(v):.6f}" for v in probs] + [gt])
        print(f"[CSV] Export gespeichert: {args.csv}")

if __name__ == "__main__":
    main()