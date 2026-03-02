#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Modulare Bildverarbeitungs-Strategie(n) mit optionalen PREVIEW-PNGs.

Features:
- Strategy-Pattern: BaseStrategy + konkrete HSVRoiCannyStrategy
- Verarbeitung von np.ndarray (Frames) oder *_raw.jpg Dateien
- Optional: PREVIEW-PNGs (mit Label-Leiste) ablegen
- Hilfsfunktionen zum Batch-Processing aus Ordnern

Einsatz:
- Offline: python3 image_strategy.py --root ./img --save_previews
- In CVCar: strategy.process(frame) aufrufen und Resultate übernehmen

Abhängigkeiten: numpy, opencv-python
Optional (CLI-Preview nicht nötig): matplotlib (nur falls du später Grid o.ä. willst)
"""

from __future__ import annotations
import os
import glob
import argparse
from dataclasses import dataclass
from typing import Optional, Tuple, Dict, Any, List

import numpy as np
import cv2


# =========================
# Datentypen & Utilities
# =========================

@dataclass
class ProcessingResult:
    """Ergebniscontainer für eine Strategie."""
    pre: Optional[np.ndarray]               # BGR, 3-Kanal (z. B. proc_pre)
    edges: Optional[np.ndarray]             # 1-Kanal Edge-Bild (uint8)
    mask: Optional[np.ndarray]              # 1-Kanal Maske (uint8), optional
    ref_point: Optional[Tuple[int, int]]    # (x_ref, y_ref)
    debug: Dict[str, Any]                   # beliebige Debug-Werte


def roi_polygon() -> np.ndarray:
    """
    normalisierte Koordinaten (x/W, y/H):
      (0.20,0.01) → (0.80,0.01) → (1.00,0.85) → (0.00,0.85)
    """
    return np.array([
        [0.20, 0.01],
        [0.80, 0.01],
        [1.00, 0.85],
        [0.00, 0.85],
    ], dtype=np.float32)

def scale_poly_norm_to_px(poly_norm: np.ndarray, w: int, h: int) -> np.ndarray:
    """Normierte Punkte [0..1] → Pixelkoordinaten (int32) für aktuelles (W,H)."""
    poly_px = np.zeros_like(poly_norm, dtype=np.int32)
    poly_px[:, 0] = np.clip(np.round(poly_norm[:, 0] * (w - 1)), 0, w - 1).astype(np.int32)
    poly_px[:, 1] = np.clip(np.round(poly_norm[:, 1] * (h - 1)), 0, h - 1).astype(np.int32)
    return poly_px

def _ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def _draw_label_bar_on_bgr(
    bgr_u8: np.ndarray,
    label_text: str,
    bar_height: int = 18,
    bg_color: Tuple[int, int, int] = (30, 30, 30),
    fg_color: Tuple[int, int, int] = (255, 255, 255),
) -> np.ndarray:
    """
    Fügt oben eine Leiste hinzu und schreibt Label-Text hinein (cv2.putText).
    Erwartet BGR uint8.
    """
    h, w = bgr_u8.shape[:2]
    bar = np.full((bar_height, w, 3), bg_color, dtype=np.uint8)
    out = np.vstack([bar, bgr_u8])

    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.5
    thickness = 1
    cv2.putText(out, label_text, (6, bar_height - 5), font, scale, fg_color, thickness, cv2.LINE_AA)
    return out


def _rgb_float01_to_bgr_u8(img_rgb_f: np.ndarray) -> np.ndarray:
    """
    Hilfswandlung: RGB float [0..1] -> BGR uint8, falls du Previews mit cv2 speichern willst.
    In dieser Datei arbeiten wir im Strategy-Output jedoch standardmäßig mit BGR (uint8),
    daher wird diese Funktion selten gebraucht – ist aber nützlich für generische Pipelines.
    """
    img_u8 = np.clip(img_rgb_f * 255.0, 0, 255).astype(np.uint8)
    return cv2.cvtColor(img_u8, cv2.COLOR_RGB2BGR)


# =========================
# Strategy-Basis
# =========================

class BaseStrategy:
    """
    Basisklasse für Bildverarbeitungs-Strategien.
    Jede konkrete Strategie implementiert `process(frame_bgr)` und gibt ProcessingResult zurück.
    """

    def process(self, frame_bgr: np.ndarray) -> ProcessingResult:
        """
        Verarbeitet ein einzelnes Frame (BGR, uint8) und liefert ein ProcessingResult.
        Muss von konkreten Strategien überschrieben werden.
        """
        raise NotImplementedError

    # --------- Hilfs-Wrapper für Files & Previews ---------

    def process_file(
        self,
        img_path: str,
        save_preview: bool = False,
        preview_root: str = "preview_strategy",
        label_from_dir: bool = True,
        preview_suffix: str = "_preproc",
        add_label_bar: bool = True,
    ) -> Optional[str]:
        """
        Lädt ein Bild (z. B. *_raw.jpg), verarbeitet es und speichert optional ein PREVIEW-PNG.
        Gibt den Pfad des PREVIEW-PNGs zurück (oder None, wenn nicht erstellt).
        """
        bgr = cv2.imread(img_path, cv2.IMREAD_COLOR)
        if bgr is None:
            return None

        res = self.process(bgr)

        if not save_preview or res.pre is None:
            return None

        # res.pre ist BGR uint8 (3-Kanal) erwartet
        pre_bgr = res.pre
        if pre_bgr.dtype != np.uint8:
            pre_bgr = np.clip(pre_bgr, 0, 255).astype(np.uint8)
        if pre_bgr.ndim == 2:
            pre_bgr = cv2.cvtColor(pre_bgr, cv2.COLOR_GRAY2BGR)

        label_text = ""
        lbl = "unknown"
        if label_from_dir:
            lbl = os.path.basename(os.path.dirname(img_path))
            label_text = f"Label={lbl} | PREPROC"
        else:
            label_text = "PREPROC"

        if add_label_bar:
            pre_bgr = _draw_label_bar_on_bgr(pre_bgr, label_text)

        # Zielpfad
        stem = os.path.splitext(os.path.basename(img_path))[0]
        if stem.endswith("_raw"):
            stem = stem[:-4]
        out_dir = os.path.join(preview_root, lbl)
        _ensure_dir(out_dir)
        out_path = os.path.join(out_dir, f"{stem}{preview_suffix}.png")

        ok = cv2.imwrite(out_path, pre_bgr)
        return out_path if ok else None

    def process_folder(
        self,
        root: str,
        pattern: str = "*_raw.jpg",
        save_preview: bool = True,
        preview_root: str = "preview_strategy",
        limit: Optional[int] = None,
    ) -> int:
        """
        Batch-Verarbeitung für Dateien unterhalb root/*/<pattern>.
        Gibt die Anzahl erzeugter Previews zurück (wenn save_preview=True).
        """
        paths = glob.glob(os.path.join(root, "*", pattern))
        paths = [p.replace("\\", "/") for p in paths]
        if limit is not None:
            paths = paths[:limit]

        count = 0
        for i, p in enumerate(paths, 1):
            out = self.process_file(
                img_path=p,
                save_preview=save_preview,
                preview_root=preview_root,
                label_from_dir=True,
                preview_suffix="_preproc",
                add_label_bar=False,
            )
            if out:
                count += 1
            if i % 50 == 0 or i == len(paths):
                print(f"[INFO] Processed {i}/{len(paths)} (previews: {count})")
        return count


# =========================
# Konkrete Strategie: HSV + ROI + Median + Fallback + Canny
# (Refaktor deiner aktuellen Pipeline in eine Klasse)
# =========================

class HSVRoiCannyStrategy(BaseStrategy):
    """
    Entspricht deiner bisherigen Pipeline:

      - HSV Maske mit hsv_lower/hsv_upper
      - ROI-Polygon (crop_poly)
      - MedianBlur auf der Maske
      - Fallback: falls Maske "zu offen", auf Gray+ROI für Canny umschalten
      - Canny + ROI
      - pre = farbiges 3-Kanal-Bild (BGR) als PRE (Maske/ROI in BGR)
      - edges = Canny-Resultat (1-Kanal)
    """

class HSVRoiCannyStrategy(BaseStrategy):
    def __init__(
        self,
        hsv_lower: Tuple[int, int, int] = (0, 60, 0),
        hsv_upper: Tuple[int, int, int] = (179, 255, 255),
        canny_low: int = 100,
        canny_high: int = 200,
        y_ref_frac: float = 0.5,
        crop_poly: Optional[np.ndarray] = None,
        median_ksize: int = 13,
        add_roi_polygon: bool = False,             # <-- NEU: Overlay-Schalter
        roi_color: Tuple[int,int,int] = (0,255,255),  # BGR-Farbe (gelb)
        roi_thickness: int = 1,                    # Linienstärke
    ) -> None:
        self.hsv_lower = np.array(hsv_lower, dtype=np.uint8)
        self.hsv_upper = np.array(hsv_upper, dtype=np.uint8)
        self.canny_low = int(canny_low)
        self.canny_high = int(canny_high)
        self.y_ref_frac = float(y_ref_frac)
        self.crop_poly = crop_poly
        self.median_ksize = int(median_ksize)

        # Overlay-Optionen
        self.add_roi_polygon = bool(add_roi_polygon)
        self.roi_color = tuple(roi_color)
        self.roi_thickness = int(roi_thickness)

    def _make_default_poly(self, w: int, h: int) -> np.ndarray:
        """Falls kein Polygon gesetzt ist: benutze gesamte Fläche als Rechteck."""
        return np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], dtype=np.int32)

    def process(self, frame_bgr: np.ndarray) -> ProcessingResult:
        assert frame_bgr.ndim == 3 and frame_bgr.shape[2] == 3
        H, W = frame_bgr.shape[:2]

        x_ref = int(W * 0.5)
        y_ref = int(H * self.y_ref_frac)
        ref_point = (x_ref, y_ref)

        hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self.hsv_lower, self.hsv_upper)

        # Polygon bestimmen
        if self.crop_poly is not None:
            poly_np = np.array(self.crop_poly, dtype=np.int32)
        else:
            poly_np = scale_poly_norm_to_px(roi_polygon(), W, H)

        # ROI-Maske füllen
        roi_mask = np.zeros((H, W), dtype=np.uint8)
        cv2.fillPoly(roi_mask, [poly_np], 255)

        # Preproc in ROI
        median_blurred = cv2.medianBlur(mask, self.median_ksize)
        pre_full = cv2.bitwise_and(median_blurred, roi_mask)
        pre_bgr = cv2.cvtColor(pre_full, cv2.COLOR_GRAY2BGR)

        # ---------- VARIANTE A: ROI-Kontur VOR dem Crop zeichnen ----------
        if self.add_roi_polygon:
            cv2.polylines(
                pre_bgr,
                [poly_np.reshape(-1, 1, 2)],
                isClosed=True,
                color=self.roi_color,
                thickness=self.roi_thickness,
                lineType=cv2.LINE_AA
            )
        # -------------------------------------------------------------------

        # Fallback-Logik
        mask_ratio = float(np.count_nonzero(pre_full)) / (pre_full.size + 1e-9)
        if mask_ratio > 0.95:
            gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
            src_for_canny = cv2.bitwise_and(gray, roi_mask)
        else:
            src_for_canny = pre_full

        # Canny + ROI
        edges_full = cv2.Canny(src_for_canny, self.canny_low, self.canny_high)
        edges_full = cv2.bitwise_and(edges_full, roi_mask)

        # Zuschneiden auf BoundingRect des Polygons
        x, y, w, h = cv2.boundingRect(poly_np)
        pre_bgr_cropped   = pre_bgr[y:y+h, x:x+w, :]
        edges_cropped     = edges_full[y:y+h, x:x+w]

        debug = {
            "mask_ratio": mask_ratio,
            "edges_nz": int(np.count_nonzero(edges_full)),
            "poly": poly_np.tolist(),
            "w": W, "h": H,
            "x_ref": x_ref, "y_ref": y_ref,
            "crop_rect": [int(x), int(y), int(w), int(h)],
            "roi_drawn": bool(self.add_roi_polygon),
        }

        return ProcessingResult(
            pre=pre_bgr_cropped,
            edges=edges_cropped,
            mask=mask,  # (wenn gewünscht: mask[y:y+h, x:x+w])
            ref_point=ref_point,
            debug=debug
        )

# =========================
# CLI – Offline Processing
# =========================

def main():
    parser = argparse.ArgumentParser(description="Modulare Bildverarbeitung mit Preview-Option (Strategy-Pattern).")
    parser.add_argument("--root", type=str, default="./img", help="Wurzelordner mit <label>/*_raw.jpg")
    parser.add_argument("--save_previews", action="store_true", help="Preprocessed-PNGs (mit Label-Leiste) erzeugen")
    parser.add_argument("--preview_out", type=str, default="preview_strategy", help="Zielordner für Previews")
    parser.add_argument("--limit", type=int, default=0, help="Max. Anzahl Dateien (0 = alle)")
    # Strategy-Parameter (optional von CLI setzbar)
    parser.add_argument("--hmin", type=int, default=0)
    parser.add_argument("--smin", type=int, default=60)
    parser.add_argument("--vmin", type=int, default=0)
    parser.add_argument("--hmax", type=int, default=179)
    parser.add_argument("--smax", type=int, default=255)
    parser.add_argument("--vmax", type=int, default=255)
    parser.add_argument("--canny_low", type=int, default=100)
    parser.add_argument("--canny_high", type=int, default=200)
    parser.add_argument("--y_ref_frac", type=float, default=0.5)
    parser.add_argument("--median_ksize", type=int, default=13)
    args = parser.parse_args()

    hsv_lower = (args.hmin, args.smin, args.vmin)
    hsv_upper = (args.hmax, args.smax, args.vmax)

    # Strategie instanziieren (Polygon bleibt None => gesamtes Bild als ROI)
    strategy = HSVRoiCannyStrategy(
        hsv_lower=hsv_lower,
        hsv_upper=hsv_upper,
        canny_low=args.canny_low,
        canny_high=args.canny_high,
        y_ref_frac=args.y_ref_frac,
        crop_poly=None,
        median_ksize=args.median_ksize,
    )

    limit = None if args.limit <= 0 else args.limit
    count = strategy.process_folder(
        root=args.root,
        pattern="*_raw.jpg",
        save_preview=args.save_previews,
        preview_root=args.preview_out,
        limit=limit,
    )
    print(f"[DONE] Dateien verarbeitet. Previews erzeugt: {count}")


if __name__ == "__main__":
    main()