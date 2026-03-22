export const BAD = (ref) => {
    let animations = [];

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.1872424743699133, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 1.427996660722633, "+"]);
    animations.push(["mixamorigRightHandIndex2", "rotation", "z", 1.427996660722633, "+"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.1802046368711157, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 0, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.1183739837496394, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 0, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.50588377484819, "-"]);
    ref.animations.push(animations);

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.1891332139220372, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 0, "-"]);
    ref.animations.push(animations);

    if(ref.pending === false){
        ref.pending = true;
        ref.animate();
    }
}