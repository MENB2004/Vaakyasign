export const SORRY = (ref) => {
    let animations = [];

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.0848052492674864, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 0, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.0603915979091938, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 0, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.0232750260683006, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 1.427996660722633, "+"]);
    animations.push(["mixamorigRightHandIndex2", "rotation", "z", 1.427996660722633, "+"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.262137025307163, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.0731365290345742, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.069785722123232, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 0, "-"]);
    ref.animations.push(animations);

    if(ref.pending === false){
        ref.pending = true;
        ref.animate();
    }
}