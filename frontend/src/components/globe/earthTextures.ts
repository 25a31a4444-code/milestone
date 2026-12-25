import * as THREE from "three";

// Simplified real-world continent outlines [lon, lat] for crisp, offline-reliable midnight globe rendering
const CONTINENTS: Array<Array<[number, number]>> = [
  // North America
  [[-168, 65], [-160, 70], [-135, 70], [-115, 71], [-95, 70], [-82, 64], [-64, 60], [-54, 52], [-66, 44], [-75, 35], [-81, 25], [-84, 30], [-97, 26], [-96, 18], [-87, 21], [-83, 10], [-78, 8], [-84, 10], [-92, 15], [-105, 20], [-114, 31], [-122, 37], [-125, 49], [-136, 58], [-150, 60], [-164, 55]],
  // Greenland
  [[-52, 60], [-42, 62], [-22, 70], [-18, 80], [-40, 83], [-62, 81], [-70, 76], [-56, 70]],
  // South America
  [[-78, 10], [-69, 12], [-60, 9], [-50, 1], [-35, -6], [-38, -14], [-42, -23], [-48, -28], [-54, -34], [-62, -41], [-67, -50], [-71, -55], [-74, -46], [-71, -30], [-72, -18], [-81, -5], [-80, 2]],
  // Europe
  [[-10, 36], [-9, 43], [-2, 43], [-4, 48], [2, 51], [8, 54], [10, 58], [5, 62], [16, 69], [28, 71], [40, 67], [55, 68], [60, 60], [50, 48], [40, 46], [30, 45], [26, 40], [20, 39], [14, 42], [12, 45], [6, 43], [0, 38], [-5, 36]],
  // UK & Ireland
  [[-6, 50], [2, 51], [1, 55], [-3, 58], [-6, 57], [-5, 53]],
  // Africa
  [[-17, 15], [-16, 21], [-10, 30], [-5, 36], [10, 37], [15, 32], [25, 32], [33, 31], [41, 15], [51, 11], [45, 2], [40, -10], [35, -24], [28, -33], [18, -34], [14, -22], [12, -6], [8, 4], [0, 5], [-8, 5], [-14, 10]],
  // Madagascar
  [[44, -25], [47, -25], [50, -14], [48, -12], [44, -18]],
  // Asia
  [[27, 41], [35, 42], [42, 41], [50, 48], [60, 60], [65, 68], [85, 72], [115, 73], [145, 71], [170, 66], [175, 60], [162, 58], [156, 51], [142, 54], [135, 44], [129, 36], [124, 38], [122, 31], [120, 24], [114, 22], [108, 18], [109, 12], [104, 10], [103, 1], [100, 5], [98, 15], [90, 22], [86, 20], [80, 13], [77, 8], [72, 19], [67, 25], [57, 26], [56, 22], [49, 15], [43, 13], [36, 28], [34, 36]],
  // Japan
  [[130, 31], [135, 34], [140, 36], [145, 44], [141, 45], [137, 37], [132, 34]],
  // Indonesia / SE islands
  [[95, 5], [105, -6], [115, -8], [119, -4], [115, 2], [108, -1], [100, 2]],
  // Philippines
  [[120, 14], [123, 18], [126, 12], [125, 7], [122, 9]],
  // Australia
  [[114, -22], [122, -18], [130, -12], [136, -12], [142, -11], [146, -18], [153, -27], [151, -34], [147, -38], [138, -36], [129, -32], [115, -34], [113, -26]],
  // New Zealand
  [[167, -46], [174, -41], [178, -37], [175, -35], [171, -41], [166, -45]],
  // Antarctica subtle rim
  [[-180, -75], [-120, -72], [-60, -68], [0, -71], [60, -69], [120, -70], [180, -74], [180, -89], [-180, -89]],
];

const CITY_LIGHTS: Array<[number, number, number]> = [
  [-122.4, 37.8, 1.0], [-74.0, 40.7, 1.0], [-87.6, 41.9, 0.75], [-79.4, 43.7, 0.85],
  [-46.6, -23.5, 0.75], [-0.12, 51.5, 1.0], [2.35, 48.8, 0.9], [8.54, 47.37, 0.85],
  [13.4, 52.5, 0.9], [12.5, 41.9, 0.7], [37.6, 55.7, 0.75], [55.3, 25.2, 0.85],
  [77.59, 12.97, 1.0], [72.88, 19.07, 0.9], [77.2, 28.6, 0.95], [80.27, 13.08, 0.85],
  [103.82, 1.35, 1.0], [114.16, 22.32, 0.9], [121.47, 31.23, 0.9], [116.4, 39.9, 0.9],
  [126.97, 37.56, 0.85], [139.69, 35.69, 1.0], [151.2, -33.86, 0.8], [18.4, -33.9, 0.65],
  [3.38, 6.52, 0.65], [31.23, 30.04, 0.75], [28.97, 41.0, 0.75], [-99.13, 19.43, 0.75],
];

function lonLatToXY(lon: number, lat: number, w: number, h: number): [number, number] {
  const x = ((lon + 180) / 360) * w;
  const y = ((90 - lat) / 180) * h;
  return [x, y];
}

export function createEarthTextures() {
  const width = 1024;
  const height = 512;

  // 1. High-resolution luminous sapphire/electric-blue & cyan globe map
  const colorCanvas = document.createElement("canvas");
  colorCanvas.width = width;
  colorCanvas.height = height;
  const ctx = colorCanvas.getContext("2d")!;

  const oceanGrad = ctx.createLinearGradient(0, 0, 0, height);
  oceanGrad.addColorStop(0, "#05142f");
  oceanGrad.addColorStop(0.22, "#072048");
  oceanGrad.addColorStop(0.5, "#0a2a5e");
  oceanGrad.addColorStop(0.78, "#071f46");
  oceanGrad.addColorStop(1, "#05112a");
  ctx.fillStyle = oceanGrad;
  ctx.fillRect(0, 0, width, height);

  // Delicate electric-blue lat/lon network grid
  ctx.strokeStyle = "rgba(85, 217, 237, 0.11)";
  ctx.lineWidth = 0.8;
  for (let lon = -180; lon <= 180; lon += 18) {
    const [x] = lonLatToXY(lon, 0, width, height);
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, height);
    ctx.stroke();
  }
  for (let lat = -72; lat <= 72; lat += 18) {
    const [, y] = lonLatToXY(0, lat, width, height);
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(width, y);
    ctx.stroke();
  }

  const drawContinents = (
    targetCtx: CanvasRenderingContext2D,
    fill: string | CanvasGradient,
    stroke?: string,
    lw = 1.6
  ) => {
    for (const poly of CONTINENTS) {
      targetCtx.beginPath();
      poly.forEach(([lon, lat], i) => {
        const [x, y] = lonLatToXY(lon, lat, width, height);
        if (i === 0) targetCtx.moveTo(x, y);
        else targetCtx.lineTo(x, y);
      });
      targetCtx.closePath();
      targetCtx.fillStyle = fill;
      targetCtx.fill();
      if (stroke) {
        targetCtx.strokeStyle = stroke;
        targetCtx.lineWidth = lw;
        targetCtx.stroke();
      }
    }
  };

  // Smooth glowing coastal halo
  ctx.save();
  ctx.shadowColor = "rgba(85, 217, 237, 0.9)";
  ctx.shadowBlur = 14;
  drawContinents(ctx, "rgba(22, 68, 130, 0.45)", "#55D9ED", 2.2);
  ctx.restore();

  // Luminous translucent continent body with cyan/electric-blue gradient edge
  const landGrad = ctx.createLinearGradient(0, 0, width, height);
  landGrad.addColorStop(0, "rgba(28, 86, 158, 0.78)");
  landGrad.addColorStop(0.5, "rgba(20, 68, 136, 0.74)");
  landGrad.addColorStop(1, "rgba(42, 66, 148, 0.78)");
  drawContinents(ctx, landGrad, "rgba(123, 228, 244, 0.95)", 1.35);

  // Subtle network node stipples across continents for dimensional detail
  ctx.fillStyle = "rgba(123, 228, 244, 0.2)";
  for (let i = 0; i < 520; i++) {
    const lon = ((i * 73.13) % 360) - 180;
    const lat = ((i * 37.91) % 136) - 62;
    const [x, y] = lonLatToXY(lon, lat, width, height);
    ctx.beginPath();
    ctx.arc(x, y, 1.0, 0, Math.PI * 2);
    ctx.fill();
  }

  // Luminous global education/career hub lights
  for (const [lon, lat, intensity] of CITY_LIGHTS) {
    const [x, y] = lonLatToXY(lon, lat, width, height);
    const rg = ctx.createRadialGradient(x, y, 0, x, y, 11 * intensity);
    rg.addColorStop(0, `rgba(255, 255, 255, ${0.98 * intensity})`);
    rg.addColorStop(0.28, `rgba(85, 217, 237, ${0.8 * intensity})`);
    rg.addColorStop(0.62, `rgba(59, 130, 246, ${0.38 * intensity})`);
    rg.addColorStop(1, "rgba(149, 107, 255, 0)");
    ctx.fillStyle = rg;
    ctx.beginPath();
    ctx.arc(x, y, 11 * intensity, 0, Math.PI * 2);
    ctx.fill();
  }

  // 2. Bump Map for realistic surface relief under directional light
  const bumpCanvas = document.createElement("canvas");
  bumpCanvas.width = width;
  bumpCanvas.height = height;
  const bctx = bumpCanvas.getContext("2d")!;
  bctx.fillStyle = "#181818";
  bctx.fillRect(0, 0, width, height);
  drawContinents(bctx, "#a0a0a0", "#dcdcdc", 1.2);

  // 3. Emissive Map so ocean stays rich & deep while outlines glow smoothly
  const emissiveCanvas = document.createElement("canvas");
  emissiveCanvas.width = width;
  emissiveCanvas.height = height;
  const ectx = emissiveCanvas.getContext("2d")!;
  ectx.fillStyle = "#040d22";
  ectx.fillRect(0, 0, width, height);
  drawContinents(ectx, "rgba(18, 72, 130, 0.55)", "#38c6e8", 1.8);

  const colorMap = new THREE.CanvasTexture(colorCanvas);
  colorMap.colorSpace = THREE.SRGBColorSpace;
  colorMap.anisotropy = 4;

  const bumpMap = new THREE.CanvasTexture(bumpCanvas);

  const emissiveMap = new THREE.CanvasTexture(emissiveCanvas);
  emissiveMap.colorSpace = THREE.SRGBColorSpace;

  return { colorMap, bumpMap, emissiveMap };
}
