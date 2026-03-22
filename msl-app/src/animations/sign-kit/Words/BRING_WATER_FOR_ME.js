export const BRING_WATER_FOR_ME = (ref) => {
    let animations = [];

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.1199708504732058, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.1141700844555085, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.1139378827680368, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.1127794362705397, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.1227694795065488, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.1674515130938372, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.2750066591218034, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 1.427996660722633, "+"]);
    animations.push(["mixamorigRightHandIndex2", "rotation", "z", 1.427996660722633, "+"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.300161001843468, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 1.427996660722633, "+"]);
    animations.push(["mixamorigRightHandIndex2", "rotation", "z", 1.427996660722633, "+"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.239744743050212, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.2771105827428166, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 1.427996660722633, "+"]);
    animations.push(["mixamorigRightHandIndex2", "rotation", "z", 1.427996660722633, "+"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.7115014064367022, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 0, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.8339876052926811, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 1.427996660722633, "+"]);
    animations.push(["mixamorigRightHandIndex2", "rotation", "z", 1.427996660722633, "+"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.441348737440209, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 0, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.3353563128819672, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 0, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.3226476004471943, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 1.427996660722633, "+"]);
    animations.push(["mixamorigRightHandIndex2", "rotation", "z", 1.427996660722633, "+"]);
    ref.animations.push(animations);

    if(ref.pending === false){
        ref.pending = true;
        ref.animate();
    }
}