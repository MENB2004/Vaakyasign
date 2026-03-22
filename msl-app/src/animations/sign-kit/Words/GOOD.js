export const GOOD = (ref) => {
    let animations = [];

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.2322928344961581, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 1.427996660722633, "+"]);
    animations.push(["mixamorigRightHandIndex2", "rotation", "z", 1.427996660722633, "+"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.2380026909720057, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 1.427996660722633, "+"]);
    animations.push(["mixamorigRightHandIndex2", "rotation", "z", 1.427996660722633, "+"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.15624530822362, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 1.427996660722633, "+"]);
    animations.push(["mixamorigRightHandIndex2", "rotation", "z", 1.427996660722633, "+"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.1684695738954682, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.2077688726733258, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 1.427996660722633, "+"]);
    animations.push(["mixamorigRightHandIndex2", "rotation", "z", 1.427996660722633, "+"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.4774487146273352, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 0, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.4347341070644035, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 0, "-"]);
    ref.animations.push(animations);

    if(ref.pending === false){
        ref.pending = true;
        ref.animate();
    }
}