export const PLEASE = (ref) => {
    let animations = [];

    animations = [];
    animations.push(["mixamorigRightArm", "rotation", "x", -1.3250686807248493, "-"]);
    animations.push(["mixamorigRightHandIndex1", "rotation", "z", 0, "-"]);
    ref.animations.push(animations);

    if(ref.pending === false){
        ref.pending = true;
        ref.animate();
    }
}