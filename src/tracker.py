# src/tracker.py

import itertools
from typing import List, Tuple
import numpy as np
import cv2


def iou(boxA, boxB):
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])

    interW = max(0, xB - xA)
    interH = max(0, yB - yA)
    interArea = interW * interH
    if interArea == 0:
        return 0.0

    boxAArea = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
    boxBArea = (boxB[2] - boxB[0]) * (boxB[3] - boxB[1])
    union = boxAArea + boxBArea - interArea
    if union <= 0:
        return 0.0
    return interArea / union


class Track:
    """
    A single tracked vehicle with Kalman smoothing.
    """

    def __init__(self, tid: int, bbox: Tuple[int,int,int,int]):
        self.id = tid
        self.bbox = bbox

        self.age = 0
        self.time_since_update = 0
        self.hits = 1

        self.ocr_done = False
        self.ocr_text = None

        # ---------------------------------------
        # KALMAN FILTER (FLOAT32 SAFE)
        # ---------------------------------------
        self.kf = cv2.KalmanFilter(8, 4, cv2.CV_32F)

        dt = np.float32(1.0)

        self.kf.transitionMatrix = np.array([
            [1,0,0,0,dt,0,0,0],
            [0,1,0,0,0,dt,0,0],
            [0,0,1,0,0,0,dt,0],
            [0,0,0,1,0,0,0,dt],
            [0,0,0,0,1,0,0,0],
            [0,0,0,0,0,1,0,0],
            [0,0,0,0,0,0,1,0],
            [0,0,0,0,0,0,0,1],
        ], dtype=np.float32)

        self.kf.measurementMatrix = np.eye(4, 8, dtype=np.float32)
        self.kf.processNoiseCov = np.eye(8, dtype=np.float32) * 0.03
        self.kf.measurementNoiseCov = np.eye(4, dtype=np.float32) * 0.5

        x1,y1,x2,y2 = bbox
        cx = np.float32((x1 + x2) / 2)
        cy = np.float32((y1 + y2) / 2)
        w = np.float32(x2 - x1)
        h = np.float32(y2 - y1)

        self.kf.statePre  = np.array([[cx],[cy],[w],[h],[0],[0],[0],[0]], dtype=np.float32)
        self.kf.statePost = self.kf.statePre.copy()

    # ---------------------------------------------------------
    def update(self, bbox):
        """
        Correct Kalman with new detection bbox.
        """
        x1,y1,x2,y2 = bbox
        cx = np.float32((x1 + x2) / 2)
        cy = np.float32((y1 + y2) / 2)
        w = np.float32(x2 - x1)
        h = np.float32(y2 - y1)

        measurement = np.array([[cx],[cy],[w],[h]], dtype=np.float32)
        self.kf.correct(measurement)

        pred = self.kf.predict()
        cx, cy, w, h = pred[0][0], pred[1][0], pred[2][0], pred[3][0]

        x1 = int(cx - w/2)
        y1 = int(cy - h/2)
        x2 = int(cx + w/2)
        y2 = int(cy + h/2)
        self.bbox = (x1, y1, x2, y2)

        self.hits += 1
        self.time_since_update = 0
        self.age += 1

    # ---------------------------------------------------------
    def mark_missed(self):
        """
        No matched detection → use Kalman predict only.
        """
        pred = self.kf.predict()
        cx, cy, w, h = pred[0][0], pred[1][0], pred[2][0], pred[3][0]

        x1 = int(cx - w/2)
        y1 = int(cy - h/2)
        x2 = int(cx + w/2)
        y2 = int(cy + h/2)

        self.bbox = (x1, y1, x2, y2)

        self.time_since_update += 1
        self.age += 1


class SimpleTracker:
    """
    IoU-based multi-object tracker with Kalman smoothing.
    """

    def __init__(self, iou_threshold=0.3, max_age=12, min_hits=1):
        self.iou_threshold = iou_threshold
        self.max_age = max_age
        self.min_hits = min_hits

        self.tracks = []
        self._next_id = itertools.count(1)

    # ---------------------------------------------------------
    def update(self, dets: List[Tuple[int,int,int,int]]):
        assigned = [-1] * len(dets)
        track_matched = [False] * len(self.tracks)

        # ---------------------------------------------
        # MATCH DETECTIONS TO TRACKS
        # ---------------------------------------------
        for d_i, dbox in enumerate(dets):
            best_iou_val = 0.0
            best_t = -1

            for t_i, tr in enumerate(self.tracks):
                score = iou(dbox, tr.bbox)
                if score > best_iou_val:
                    best_iou_val = score
                    best_t = t_i

            if best_iou_val >= self.iou_threshold and best_t >= 0 and not track_matched[best_t]:
                assigned[d_i] = best_t
                track_matched[best_t] = True

        # ---------------------------------------------
        # UPDATE MATCHED TRACKS
        # ---------------------------------------------
        for d_i, t_i in enumerate(assigned):
            if t_i != -1:
                self.tracks[t_i].update(dets[d_i])

        # ---------------------------------------------
        # CREATE NEW TRACKS FOR UNMATCHED DETS
        # ---------------------------------------------
        for d_i, t_i in enumerate(assigned):
            if t_i == -1:
                new_tid = next(self._next_id)
                self.tracks.append(Track(new_tid, dets[d_i]))

        # ---------------------------------------------
        # MARK MISSED TRACKS (SAFE)
        # ---------------------------------------------
        for idx in range(len(self.tracks)):
            if idx < len(track_matched) and track_matched[idx]:
                continue
            self.tracks[idx].mark_missed()

        # ---------------------------------------------
        # REMOVE OLD TRACKS
        # ---------------------------------------------
        self.tracks = [t for t in self.tracks if t.time_since_update <= self.max_age]

        # ---------------------------------------------
        # BUILD RESULT LIST
        # ---------------------------------------------
        results = []
        for tr in self.tracks:
            results.append({
                "id": tr.id,
                "bbox": tr.bbox,
                "is_confirmed": (tr.hits >= self.min_hits),
                "is_new": (tr.hits <= 2),
                "ocr_done": tr.ocr_done,
                "ocr_text": tr.ocr_text
            })

        return results

    # ---------------------------------------------------------
    def mark_ocr_done(self, track_id: int, text: str):
        for tr in self.tracks:
            if tr.id == track_id:
                tr.ocr_done = True
                tr.ocr_text = text
                return
