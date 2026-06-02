import { PerspectiveCamera, Group, Vector3, Object3D } from "three";
import { threeSizes } from "../utils/sizes";
import { isTouch } from "../../utils/observer";
import gsap from "gsap";
import { scene } from "./scene";
import { waypoints } from "../../animations/waypoints";
import { sceneWeights, sceneWeightsInOut } from "../../animations/scenes";
import { sizes } from "../../utils/sizes";

const PARALLAX_INTENSITY = 1;
const PARALLAX_SPEED = 0.6;
const contactPosition = {
  portrait: new Vector3(0, -8, 12),
  landscape: new Vector3(0, -8.5, 9),
};
const contactFocus = {
  portrait: new Vector3(0, -9.4, 0),
  landscape: new Vector3(0, -10.5, 0),
};

const instance = new PerspectiveCamera(38, window.innerWidth / window.innerHeight, 0.01, 100);

const parallaxGroup = new Group();
scene.instance.add(parallaxGroup);
parallaxGroup.add(instance);

const cursor = { x: 0, y: 0 };

// Written by desktops.ts each tick with the main screen's world-space center
export const screenTarget = {
  center: new Vector3(0, 3, 0),
};

export const focusState = {
  progress: 0,
  onFocusChange: null as ((focused: boolean) => void) | null,
};

// Panel focus: allows zooming to any 3D point (used by About section panels)
export const panelFocus = {
  active: false,
  progress: 0,
  target: new Vector3(0, 3, 6.75),
  onEnter: null as (() => void) | null,
  onExit: null as (() => void) | null,
};

const zoomToPanel = (point: Vector3) => {
  panelFocus.target.copy(point);
  panelFocus.active = true;
  gsap.to(panelFocus, {
    progress: 1,
    duration: 1.4,
    ease: "power2.inOut",
  });
  gsap.delayedCall(1.2, () => {
    panelFocus.onEnter?.();
  });
};

const zoomOutPanel = () => {
  panelFocus.onExit?.();
  gsap.to(panelFocus, {
    progress: 0,
    duration: 1.0,
    ease: "power2.inOut",
    onComplete: () => {
      panelFocus.active = false;
    },
  });
};

const getScreenCloseup = () => {
  const center = screenTarget.center;

  // Use direction from screen center towards the current camera as the "front" direction
  // This guarantees we approach the screen from the side that's already visible to the user
  const dir = new Vector3().subVectors(waypoints.position, center);
  dir.y = 0;
  dir.normalize();

  const distance = 1.4;
  const position = new Vector3(
    center.x + dir.x * distance,
    center.y + 0.15,
    center.z + dir.z * distance,
  );

  return { position, focus: center.clone() };
};

const zoomIn = () => {
  gsap.to(focusState, {
    progress: 1,
    duration: 2.0,
    ease: "power2.inOut",
  });
  gsap.delayedCall(1.8, () => {
    focusState.onFocusChange?.(true);
  });
};

const zoomOut = () => {
  focusState.onFocusChange?.(false);
  gsap.to(focusState, {
    progress: 0,
    duration: 1.2,
    ease: "power2.inOut",
    delay: 0.3,
  });
};

const init = () => {
  threeSizes.on("resize", resize);
  resize();

  if (!isTouch()) {
    window.addEventListener("mousemove", handleMouseMove);
  }

  gsap.ticker.add(tick);
  tick();
};

const handleMouseMove = (event: MouseEvent) => {
  cursor.x = event.clientX / threeSizes.width - 0.5;
  cursor.y = event.clientY / threeSizes.height - 0.5;
};

const updateParallax = (object: Object3D) => {
  const delta = gsap.ticker.deltaRatio();
  const parallaxX = cursor.x * PARALLAX_INTENSITY;
  const parallaxY = -cursor.y * PARALLAX_INTENSITY;
  const byX = (parallaxX - object.position.x) * PARALLAX_SPEED * 0.1 * delta;
  const byY = (parallaxY - object.position.y) * PARALLAX_SPEED * 0.1 * delta;
  if (byX < 0.05 && byX > -0.05) object.position.x += byX;
  if (byY < 0.05 && byY > -0.05) object.position.y += byY;
};

const calculateContactTransform = () => {
  const isLandscape = sizes.isLandscape;
  const breakpoint = isLandscape ? "landscape" : "portrait";
  const isMd = sizes.matchMedia("md");

  const inProgress = 1 - sceneWeightsInOut.contact.in;
  const outProgress = sceneWeightsInOut.contact.out;

  instance.position.copy(contactPosition[breakpoint]);
  //instance.position.y += inProgress * (isMd ? 4 : 6);
  //instance.position.y -= outProgress * (isMd ? 4 : 6);
  if (isLandscape && isMd) {
    instance.position.y += inProgress * 4;
    instance.position.y -= outProgress * 4;
  }

  instance.lookAt(contactFocus[breakpoint]);
};

const tick = () => {
  const isContact = sceneWeights.contact > 0.001;

  if (isContact === false) {
    const basePosition = waypoints.position.clone();
    if (sizes.matchMedia("md")) {
      basePosition.y -= sceneWeightsInOut.about.out * 2.75;
    }

    if (focusState.progress > 0.001) {
      const targetPos = getScreenCloseup().position;
      instance.position.lerpVectors(basePosition, targetPos, focusState.progress);
    } else if (panelFocus.active) {
      // Zoom towards the panel point — camera goes 2 units in front of it (towards viewer)
      const dir = new Vector3().subVectors(basePosition, panelFocus.target);
      dir.y = 0;
      dir.normalize();
      const panelCamPos = new Vector3(
        panelFocus.target.x + dir.x * 2.0,
        panelFocus.target.y + 0.1,
        panelFocus.target.z + dir.z * 2.0,
      );
      instance.position.lerpVectors(basePosition, panelCamPos, panelFocus.progress);
    } else {
      instance.position.copy(basePosition);
    }
  }

  // Reduce parallax during any zoom
  if (focusState.progress < 0.5 && panelFocus.progress < 0.5) {
    updateParallax(parallaxGroup);
  } else {
    parallaxGroup.position.x *= 0.9;
    parallaxGroup.position.y *= 0.9;
  }

  if (isContact) {
    calculateContactTransform();
  } else {
    let focusPoint: Vector3;

    if (focusState.progress > 0.001) {
      const targetFoc = getScreenCloseup().focus;
      focusPoint = new Vector3().lerpVectors(waypoints.focus, targetFoc, focusState.progress);
    } else if (panelFocus.active) {
      focusPoint = new Vector3().lerpVectors(waypoints.focus, panelFocus.target, panelFocus.progress);
    } else {
      focusPoint = waypoints.focus;
    }

    instance.lookAt(focusPoint);
  }
};

const resize = () => {
  instance.aspect = threeSizes.width / threeSizes.height;
  instance.updateProjectionMatrix();
};

const project = (point: Vector3): { x: number; y: number } => {
  const projected = point.clone();
  projected.project(instance);

  const x = projected.x * threeSizes.width * 0.5;
  const y = -projected.y * threeSizes.height * 0.5;

  return { x, y };
};

const destroy = () => {
  threeSizes.off("resize", resize);
  gsap.ticker.remove(tick);
  window.removeEventListener("mousemove", handleMouseMove);
  cursor.x = 0;
  cursor.y = 0;
};

export const camera = { init, destroy, instance, parallaxGroup, updateParallax, project, focusState, zoomIn, zoomOut, zoomToPanel, zoomOutPanel, panelFocus };
