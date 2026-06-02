import { BoxGeometry, Mesh, MeshBasicMaterial, Group, Color, Box3, PlaneGeometry, DoubleSide, AdditiveBlending } from "three";
import { room } from "./index";
import { raycast } from "../../utils/raycast";
import { sceneWeights } from "../../../animations/scenes";
import type { ClickableBox3 } from "../../types";
import type { Task } from "../../../types/task";
import { useRouter } from "../../../composables/useRouter";
import gsap from "gsap";

let group = new Group();
let cubes: {
  mesh: Mesh;
  glow: Mesh;
  box3: ClickableBox3;
  taskId: string;
  baseY: number;
  baseX: number;
}[] = [];
let router: any = null;

const CUBE_SIZE = 0.09;
const MAX_CUBES = 5;

// Status → color
const colorForStatus = (status: string): string => {
  switch (status) {
    case "running":   return "#7c9b65";
    case "completed": return "#0f996d";
    case "failed":    return "#cf7c5b";
    case "queued":    return "#d69a3a";
    default:          return "#a9b0b7";
  }
};

const init = () => {
  room.group.add(group);
  router = useRouter();
};

const updateTasks = (tasksList: Task[]) => {
  clearCubes();

  const sorted = [...tasksList]
    .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
    .slice(0, MAX_CUBES);

  sorted.forEach((task, index) => {
    const colorHex = colorForStatus(task.status);

    // Base positions on the desk surface
    const baseX = -0.4 + index * 0.2;
    const baseY = 1.72;

    /* ── Cube mesh ─────────────────────── */
    const geometry = new BoxGeometry(CUBE_SIZE, CUBE_SIZE, CUBE_SIZE);
    const material = new MeshBasicMaterial({
      color: new Color(colorHex),
      transparent: true,
      opacity: 0.85,
    });
    const mesh = new Mesh(geometry, material);
    mesh.position.set(baseX, baseY, -0.1);
    group.add(mesh);

    /* ── Glow disc ─────────────────────── */
    const glowGeo = new PlaneGeometry(CUBE_SIZE * 3.5, CUBE_SIZE * 3.5);
    const glowMat = new MeshBasicMaterial({
      color: new Color(colorHex),
      transparent: true,
      opacity: 0.16,
      side: DoubleSide,
      blending: AdditiveBlending,
      depthWrite: false,
    });
    const glow = new Mesh(glowGeo, glowMat);
    glow.position.set(baseX, baseY, -0.12);
    glow.rotation.x = -Math.PI / 2; // flat on desk
    group.add(glow);

    /* ── Click target ──────────────────── */
    const box3 = new Box3().setFromObject(mesh) as ClickableBox3;
    box3.onClick = () => {
      router.push(`/task/${task.id}`);
    };
    box3.hoverSound = "hover";
    raycast.boxesToCheck.push(box3);

    cubes.push({ mesh, glow, box3, taskId: task.id, baseY, baseX });
  });
};

const clearCubes = () => {
  cubes.forEach((cube) => {
    group.remove(cube.mesh);
    group.remove(cube.glow);
    cube.mesh.geometry.dispose();
    if (Array.isArray(cube.mesh.material)) {
      cube.mesh.material.forEach((m) => m.dispose());
    } else {
      cube.mesh.material.dispose();
    }
    cube.glow.geometry.dispose();
    if (Array.isArray(cube.glow.material)) {
      cube.glow.material.forEach((m) => m.dispose());
    } else {
      cube.glow.material.dispose();
    }
    const idx = raycast.boxesToCheck.indexOf(cube.box3);
    if (idx !== -1) {
      raycast.boxesToCheck.splice(idx, 1);
    }
  });
  cubes = [];
};

const tick = () => {
  const elapsedTime = gsap.ticker.time;
  // projects weight: 0 = hero visible, 1 = scrolled fully to projects
  const scatter = sceneWeights.projects || 0;

  cubes.forEach((cube, index) => {
    const phase = index * 0.7;

    // Spin
    cube.mesh.rotation.y = elapsedTime * 0.7 + phase;
    cube.mesh.rotation.x = elapsedTime * 0.25;

    // Bobbing — amplitude increases when scrolled to projects
    const bobBase = 0.03;
    const bobScatter = scatter * 0.06;
    const bobAmount = bobBase + bobScatter;
    cube.mesh.position.y = cube.baseY + Math.sin(elapsedTime * 2.5 + phase) * bobAmount;

    // Horizontal spread when scrolled to projects
    const spreadX = scatter * (index - (cubes.length - 1) / 2) * 0.12;
    cube.mesh.position.x = cube.baseX + spreadX;

    // Glow follows cube (X only, Y fixed on desk)
    cube.glow.position.x = cube.mesh.position.x;
    cube.glow.position.y = cube.baseY - 0.08;
    // Pulse the glow opacity
    const glowPulse = 0.12 + 0.08 * Math.sin(elapsedTime * 3 + phase);
    (cube.glow.material as MeshBasicMaterial).opacity = glowPulse;

    // Update raycast bounds
    cube.box3.setFromObject(cube.mesh);
    cube.box3.expandByScalar(0.06);
  });
};

const destroy = () => {
  clearCubes();
  room.group.remove(group);
};

export const taskCubes = { init, updateTasks, tick, destroy };
