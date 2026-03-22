import numpy as np
from pathlib import Path
import json
import math

# ------------------------------------------------------------
# Mapping definition (simplified)
# ------------------------------------------------------------
# MediaPipe Hand Landmarks: 0: Wrist, 4: Thumb Tip, 8: Index Tip, etc.
# Mixamo Bones: mixamorigRightArm, mixamorigRightForeArm, mixamorigRightHand, etc.

def landmarks_to_rotations(frame_lms):
    rotations = []
    
    # Extract segments
    lh = frame_lms[0:63]
    rh = frame_lms[63:126]
    pose = frame_lms[126:171]
    
    # 1. Pose / Arms
    if any(v != 0 for v in pose):
        # Right Arm (indices for pose: 12 is R Shoulder, 14 is R Elbow)
        rs = pose[12*3:12*3+3]
        re = pose[14*3:14*3+3]
        if any(rs) and any(re):
            dx, dy = re[0]-rs[0], re[1]-rs[1]
            angle = math.atan2(dy, dx)
            # Normalizing to Sign-Kit's range
            rotations.append(["mixamorigRightArm", "rotation", "x", -angle/1.5, "-" if angle > 0 else "+"])

    # 2. Hands 
    # MediaPipe: 0: Wrist, 4: Thumb, 8: Index, 12: Middle, 16: Ring, 20: Pinky
    # We'll map a few key rotations to give a sense of hand shape
    if any(v != 0 for v in rh):
        # Index finger curl
        base = rh[5*3:5*3+3]
        tip = rh[8*3:8*3+3]
        if any(base) and any(tip):
            dist = math.sqrt((tip[0]-base[0])**2 + (tip[1]-base[1])**2)
            if dist < 0.06: # Curled
                rotations.append(["mixamorigRightHandIndex1", "rotation", "z", math.pi/2.2, "+"])
                rotations.append(["mixamorigRightHandIndex2", "rotation", "z", math.pi/2.2, "+"])
            else: # Extended
                rotations.append(["mixamorigRightHandIndex1", "rotation", "z", 0, "-"])

    return rotations

def generate_js(gloss, landmark_file):
    lms = np.load(landmark_file)
    n_frames = len(lms)
    if n_frames == 0: return ""
    
    # Filter for frames with visible landmarks (non-zero hands or pose)
    valid_indices = []
    for idx in range(n_frames):
        if np.any(lms[idx] != 0):
            valid_indices.append(idx)
    
    if not valid_indices:
        print(f"Warning: No valid landmarks in {landmark_file} for gloss {gloss}")
        # Sample from all frames as a last resort if none are "valid"
        indices = np.linspace(0, n_frames - 1, min(15, n_frames)).astype(int)
    else:
        # Sample up to 15 frames from the valid set
        num_samples = min(15, len(valid_indices))
        sampler = np.linspace(0, len(valid_indices) - 1, num_samples).astype(int)
        indices = [valid_indices[i] for i in sampler]
    
    safe_name = gloss.replace(' ', '_').upper()
    js_buffer = [f"export const {safe_name} = (ref) => {{", "    let animations = [];"]
    
    for idx in indices:
        rotations = landmarks_to_rotations(lms[idx])
        
        js_buffer.append("\n    animations = [];")
        if not rotations:
            js_buffer.append("    // No rotations for this frame")
        else:
            for rot in rotations:
                val_str = str(rot[3]) if isinstance(rot[3], (int, float)) else rot[3]
                js_buffer.append(f"    animations.push([\"{rot[0]}\", \"{rot[1]}\", \"{rot[2]}\", {val_str}, \"{rot[4]}\"]);")
        
        js_buffer.append("    ref.animations.push(animations);")
        
    js_buffer.append("\n    if(ref.pending === false){")
    js_buffer.append("        ref.pending = true;")
    js_buffer.append("        ref.animate();")
    js_buffer.append("    }\n}")
    
    return "\n".join(js_buffer)

def main():
    dataset_root = Path("data/ISL_SUBSET")
    output_root = Path("../msl-app/src/animations/sign-kit/Words")
    output_root.mkdir(parents=True, exist_ok=True)
    
    unique_glosses = {} # name -> path
    
    # 1. Scan Word-level (train/val)
    for split in ["train", "val"]:
        split_dir = dataset_root / split
        if not split_dir.exists(): continue
        for gloss_dir in split_dir.iterdir():
            if not gloss_dir.is_dir(): continue
            npy_files = list(gloss_dir.glob("*.npy"))
            if npy_files:
                unique_glosses[gloss_dir.name] = npy_files[0]

    # 2. Scan Sentence-level
    for split in ["train", "val"]:
        sent_dir = dataset_root / "sentences" / split
        if not sent_dir.exists(): continue
        for sent_id_dir in sent_dir.iterdir():
            if not sent_id_dir.is_dir(): continue
            npy_file = sent_id_dir / "video.npy"
            if npy_file.exists():
                # For sentences, the "gloss" is often the directory name/ID
                unique_glosses[sent_id_dir.name] = npy_file

    words_registry = []
    
    for gloss, npy_path in unique_glosses.items():
        print(f"Generating animation for: {gloss}")
        js_content = generate_js(gloss, npy_path)
        if not js_content: continue
        
        safe_name = gloss.replace(' ', '_').replace('-', '_').upper()
        (output_root / f"{safe_name}.js").write_text(js_content, encoding="utf-8")
        words_registry.append(safe_name)
        
    print("Generation complete.")
    print("New words/phrases:", sorted(words_registry))

if __name__ == "__main__":
    main()
