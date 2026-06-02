import { resources } from "../../../utils/resources";
import { BufferAttribute, LinearSRGBColorSpace, Mesh, RepeatWrapping, ShaderMaterial, Box3, Vector3 } from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { room } from ".";
import fragmentShader from "../../shaders/desktops/fragment.glsl";
import vertexShader from "../../shaders/desktops/vertex.glsl";
import gsap from "gsap";
import { sceneWeights } from "../../../animations/scenes";
import { animations as avatarAnimations } from "../avatar/animations";
import { leftDesktop as avatarLeftDesktop } from "../avatar/left-desktop";
import { playSound } from "../../../features/sounds/utils/sounds";
import { raycast } from "../../utils/raycast";
import { camera, screenTarget } from "../../core/camera";

import type { Object3D, Material, BufferGeometry } from "three";
import type { ClickableBox3 } from "../../types";

let mesh: Mesh | null = null;
let material: Material | null = null;
let geometry: BufferGeometry | null = null;

let messageTween: gsap.core.Tween | null = null;
let scrollInterval: gsap.core.Tween | null = null;
let screenBox: ClickableBox3 | null = null;

// Center of the main monitor (desktop-plane-0) in local space
const mainScreenLocalCenter = new Vector3();

const uniforms = {
  uScrollDepth: { value: 0 },
  uMessageIntensity: { value: 0 },
};

const init = () => {
  setupMesh();
  startScrollInterval();
  setupClickableBox();
  tick();
};

const setupClickableBox = () => {
  if (!mesh) return;
  screenBox = new Box3().setFromObject(mesh);
  screenBox.onClick = () => {
    if (camera.focusState.progress < 0.01) {
      camera.zoomIn();
      playSound("click");
    }
  };
  screenBox.hoverSound = "hover";
  raycast.boxesToCheck.push(screenBox);
};

const setupMesh = () => {
  const resource = resources.items["room-model"];

  const desktop1 = resource.scene.children.find((child: Object3D) => child.name === "desktop-plane-0");
  const desktop2 = resource.scene.children.find((child: Object3D) => child.name === "desktop-plane-1");

  desktop1.geometry.translate(desktop1.position);
  desktop2.geometry.translate(desktop2.position);

  // Compute center of the main monitor (desktop-plane-0) in local space
  desktop1.geometry.computeBoundingBox();
  desktop1.geometry.boundingBox!.getCenter(mainScreenLocalCenter);

  // Add scrollIntensity attribute to geometries
  const scrollIntensity1 = new Float32Array(desktop1.geometry.attributes.position.count).fill(1);
  const scrollIntensity2 = new Float32Array(desktop2.geometry.attributes.position.count).fill(0);
  desktop1.geometry.setAttribute("scrollIntensity", new BufferAttribute(scrollIntensity1, 1));
  desktop2.geometry.setAttribute("scrollIntensity", new BufferAttribute(scrollIntensity2, 1));

  // add messageIntensity attribute to geometries
  const messageIntensity1 = new Float32Array(desktop1.geometry.attributes.position.count).fill(0);
  const messageIntensity2 = new Float32Array(desktop2.geometry.attributes.position.count).fill(1);
  desktop1.geometry.setAttribute("messageIntensity", new BufferAttribute(messageIntensity1, 1));
  desktop2.geometry.setAttribute("messageIntensity", new BufferAttribute(messageIntensity2, 1));

  geometry = mergeGeometries([desktop1.geometry, desktop2.geometry]);

  const texture = resources.items["desktops-texture"];
  texture.colorSpace = LinearSRGBColorSpace;
  texture.flipY = false;
  texture.wrapS = RepeatWrapping;
  texture.wrapT = RepeatWrapping;

  material = new ShaderMaterial({
    fragmentShader,
    vertexShader,
    uniforms: {
      uTexture: { value: texture },
      ...uniforms,
    },
  });

  mesh = new Mesh(geometry, material);

  room.group.add(mesh);
};

const startScrollInterval = () => {
  if (scrollInterval) scrollInterval.kill();

  scrollInterval = gsap.delayedCall(Math.random() * 2 + 3, () => {
    startScrollInterval();

    if (sceneWeights.hero < 0.95) return;

    const idleAction = avatarAnimations.actions.get("desktop-idle");
    if (!idleAction || idleAction.weight < 0.95) return;

    const isAtLeftDesktop = avatarLeftDesktop.getIsActive();
    if (isAtLeftDesktop) return;

    scroll();

    //double scroll
    if (Math.random() <= 0.33) {
      gsap.delayedCall(0.6, () => {
        if (sceneWeights.hero < 0.2) return;
        if (!idleAction || idleAction.weight < 0.95) return;
        scroll();
      });
    }
  });
};

const scroll = () => {
  const scrollDepth = Math.random() * (-0.25 - 0.25) + 0.25;

  gsap.to(uniforms.uScrollDepth, { value: scrollDepth, duration: 1 });

  playSound("mouseWheel");
};

const showMessage = () => {
  if (messageTween) messageTween.kill();
  messageTween = gsap.fromTo(uniforms.uMessageIntensity, { value: 1 }, { value: 0, duration: 1, delay: 2 });
};

const tick = () => {
  if (!mesh || !screenBox) return;
  screenBox.setFromObject(mesh);

  // Transform main screen local center to world space via room group
  screenTarget.center.copy(mainScreenLocalCenter);
  room.group.localToWorld(screenTarget.center);
};

const destroy = () => {
  material?.dispose();
  material = null;
  geometry?.dispose();
  geometry = null;
  mesh = null;
  scrollInterval?.kill();
  scrollInterval = null;
  messageTween?.kill();
  messageTween = null;
  if (screenBox) {
    raycast.boxesToCheck.splice(raycast.boxesToCheck.indexOf(screenBox), 1);
    screenBox = null;
  }
};

export const desktops = { init, destroy, scroll, showMessage, tick };
