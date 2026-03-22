import cv2
import mediapipe as mp
import numpy as np
from pathlib import Path

mp_holistic = mp.solutions.holistic
DATA_ROOT = Path("data/ISL_SUBSET")

# --------------------------------------------------
# Landmark extraction function
# --------------------------------------------------
def extract_landmarks_from_video(video_path, max_frames=64):
    cap = cv2.VideoCapture(str(video_path))
    landmarks_seq = []

    with mp_holistic.Holistic(static_image_mode=False) as holistic:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = holistic.process(frame)

            frame_landmarks = []

            # Hands (21 x 3 x 2)
            for hand in [results.left_hand_landmarks, results.right_hand_landmarks]:
                if hand:
                    for lm in hand.landmark:
                        frame_landmarks.extend([lm.x, lm.y, lm.z])
                else:
                    frame_landmarks.extend([0.0] * 63)

            # Pose (upper body – first 15 landmarks)
            if results.pose_landmarks:
                for lm in results.pose_landmarks.landmark[:15]:
                    frame_landmarks.extend([lm.x, lm.y, lm.z])
            else:
                frame_landmarks.extend([0.0] * (15 * 3))

            landmarks_seq.append(frame_landmarks)

            if len(landmarks_seq) >= max_frames:
                break

    cap.release()
    return np.array(landmarks_seq, dtype=np.float32)

# --------------------------------------------------
# Process word-level dataset
# --------------------------------------------------
def process_word_split(split="train"):
    split_dir = DATA_ROOT / split
    if not split_dir.exists():
        return

    for gloss_dir in split_dir.iterdir():
        if not gloss_dir.is_dir():
            continue

        print(f"[WORD] Processing class: {gloss_dir.name}")

        for video in gloss_dir.glob("*.mp4"):
            out_path = video.with_suffix(".npy")
            if out_path.exists():
                continue

            lm = extract_landmarks_from_video(video)
            np.save(out_path, lm)

# --------------------------------------------------
# Process sentence-level dataset
# --------------------------------------------------
def process_sentence_split(split="train"):
    sent_dir = DATA_ROOT / "sentences" / split
    if not sent_dir.exists():
        return

    for sent_id in sent_dir.iterdir():
        if not sent_id.is_dir():
            continue

        video = sent_id / "video.mp4"
        if not video.exists():
            continue

        out_path = video.with_suffix(".npy")
        if out_path.exists():
            continue

        print(f"[SENTENCE] Processing: {sent_id.name}")
        lm = extract_landmarks_from_video(video, max_frames=128)
        np.save(out_path, lm)

# --------------------------------------------------
# RUN ALL
# --------------------------------------------------
process_word_split("train")
process_word_split("val")
process_sentence_split("train")
process_sentence_split("val")
