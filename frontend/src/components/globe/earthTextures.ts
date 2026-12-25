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
  [-122.4, 37.8, 1.0], [-74.0, 40.7, 1.0], [-87.6, 41.9, 0.7], [-79.4, 43.7, 0.8],
  [-46.6, -23.5, 0.7], [-0.12, 51.5, 1.0], [2.35, 48.8, 0.9], [8.54, 47.37, 0.8],
  [13.4, 52.5, 0.9], [12.5, 41.9, 0.7], [37.6, 55.7, 0.7], [55.3, 25.2, 0.8],
  [77.59, 12.97, 1.0], [72.88, 19.07, 0.9], [77.2, 28.6, 0.9], [80.27, 13.08, 0.8],
  [103.82, 1.35, 1.0], [114.16, 22.32, 0.9], [121.47, 31.23, 0.9], [116.4, 39.9, 0.9],
  [126.97, 37.56, 0.8], [139.69, 35.69, 1.0], [151.2, -33.86, 0.8], [18.4, -33.9, 0.6],
  [3.38, 6.52, 0.6], [31.23, 30.04, 0.7], [28.97, 41.0, 0.7], [-99.13, 19.43, 0.7],
];

function lonLatToXY(lon: number, lat: number, w: number, h: number): [number, number] {
  const x = ((lon + 180) / 360) * w;
  const y = ((90 - lat) / 180) * h;
  return [x, y];
}

export function createEarthTextures() {
  const width = 1024;
  const height = 512;

  // 1. Albedo / Night-Executive Color Map
  const colorCanvas = document.createElement("canvas");
  colorCanvas.width = width;
  colorCanvas.height = height;
  const ctx = colorCanvas.getContext("2d")!;

  const oceanGrad = ctx.createLinearGradient(0, 0, 0, height);
  oceanGrad.addColorStop(0, "#0b1a33");
  oceanGrad.addColorStop(0.25, "#0d2240");
  oceanGrad.addColorStop(0.5, "#0f2749");
  oceanGrad.addColorStop(0.75, "#0d213d");
  oceanGrad.addColorStop(1, "#091529");
  ctx.fillStyle = oceanGrad;
  ctx.fillRect(0, 0, width, height);

  // Subtle lat/lon graticule grid
  ctx.strokeStyle = "rgba(85, 217, 237, 0.085)";
  ctx.lineWidth = 0.75;
  for (let lon = -180; lon <= 180; lon += 20) {
    const [x] = lonLatToXY(lon, 0, width, height);
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, height);
    ctx.stroke();
  }
  for (let lat = -80; lat <= 80; lat += 20) {
    const [, y] = lonLatToXY(0, lat, width, height);
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(width, y);
    ctx.stroke();
  }

  // Continents with luminous cyan-blue coastal edge
  const drawContinents = (targetCtx: CanvasRenderingContext2D, fill: string | CanvasGradient, stroke?: string, lw = 1) => {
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

  // Soft outer coastal glow
  ctx.save();
  ctx.shadowColor = "rgba(85, 217, 237, 0.45)";
  ctx.shadowBlur = 10;
  drawContinents(ctx, "#162d50", "rgba(85, 217, 237, 0.55)", 1.3);
  ctx.restore();

  // Inner continent tone gradient texture
  const landGrad = ctx.createLinearGradient(0, 0, width, height);
  landGrad.addColorStop(0, "#1c3661");
  landGrad.addColorStop(0.5, "#192f57");
  landGrad.addColorStop(1, "#222f5c");
  drawContinents(ctx, landGrad, "rgba(185, 160, 255, 0.35)", 0.8);

  // Micro stippled texture on continents for crisp geographic depth
  ctx.fillStyle = "rgba(85, 217, 237, 0.14)";
  for (let i = 0; i < 650; i++) {
    const lon = ((i * 73.13) % 360) - 180;
    const lat = ((i * 37.91) % 140) - 65;
    const [x, y] = lonLatToXY(lon, lat, width, height);
    ctx.fillRect(x, y, 1.5, 1.5);
  }

  // City hub lights
  for (const [lon, lat, intensity] of CITY_LIGHTS) {
    const [x, y] = lonLatToXY(lon, lat, width, height);
    const rg = ctx.createRadialGradient(x, y, 0, x, y, 11 * intensity);
    rg.addColorStop(0, `rgba(245, 247, 255, ${0.95 * intensity})`);
    rg.addColorStop(0.25, `rgba(85, 217, 237, ${0.65 * intensity})`);
    rg.addColorStop(0.6, `rgba(149, 107, 255, ${0.28 * intensity})`);
    rg.addColorStop(1, "rgba(149, 107, 255, 0)");
    ctx.fillStyle = rg;
    ctx.beginPath();
    ctx.arc(x, y, 11 * intensity, 0, Math.PI * 2);
    ctx.fill();
  }

  // 2. Bump Map
  const bumpCanvas = document.createElement("canvas");
  bumpCanvas.width = width;
  bumpCanvas.height = height;
  const bctx = bumpCanvas.getContext("2d")!;
  bctx.fillStyle = "#111111";
  bctx.fillRect(0, 0, width, height);
  drawContinents(bctx, "#999999", "#bbbbbb", 1);

  const colorMap = new THREE.CanvasTexture(colorCanvas);
  colorMap.colorSpace = THREE.SRGBColorSpace;
  colorMap.anisotropy = 4;

  const bumpMap = new THREE.CanvasTexture(bumpCanvas);

  return { colorMap, bumpMap };
}

export function createOpportunityBadgeTexture(
  glyph: "cap" | "briefcase" | "trophy" | "certificate",
  accent: string
): THREE.CanvasTexture {
  const size = 128;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext("2d")!;

  // Soft outer glow
  const glow = ctx.createRadialGradient(size / 2, size / 2, 16, size / 2, size / 2, 62);
  glow.addColorStop(0, accent + "66");
  glow.addColorStop(0.55, accent + "22");
  glow.addColorStop(1, accent + "00");
  ctx.fillStyle = glow;
  ctx.fillRect(0, 0, size, size);

  // Glass pill disc
  ctx.beginPath();
  ctx.arc(size / 2, size / 2, 34, 0, Math.PI * 2);
  ctx.fillStyle = "rgba(11, 18, 34, 0.88)";
  ctx.fill();
  ctx.lineWidth = 3;
  ctx.strokeStyle = accent;
  ctx.stroke();

  // Crisp vector glyph
  ctx.strokeStyle = "#F5F7FF";
  ctx.fillStyle = "#F5F7FF";
  ctx.lineWidth = 3.2;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  const cx = size / 2;
  const cy = size / 2;

  if (glyph === "cap") {
    ctx.beginPath();
    ctx.moveTo(cx, cy - 13);
    ctx.lineTo(cx + 18, cy - 3);
    ctx.lineTo(cx, cy + 7);
    ctx.lineTo(cx - 18, cy - 3);
    ctx.closePath();
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(cx - 10, cy + 3);
    ctx.lineTo(cx - 10, cy + 12);
    ctx.quadraticCurveTo(cx, cy + 17, cx + 10, cy + 12);
    ctx.lineTo(cx + 10, cy + 3);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(cx + 16, cy - 2);
    ctx.lineTo(cx + 16, cy + 11);
    ctx.stroke();
  } else if (glyph === "briefcase") {
    ctx.strokeRect(cx - 15, cy - 6, 30, 20);
    ctx.beginPath();
    ctx.moveTo(cx - 7, cy - 6);
    ctx.lineTo(cx - 7, cy - 12);
    ctx.lineTo(cx + 7, cy - 12);
    ctx.lineTo(cx + 7, cy - 6);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(cx - 15, cy + 3);
    ctx.lineTo(cx + 15, cy + 3);
    ctx.stroke();
  } else if (glyph === "trophy") {
    ctx.beginPath();
    ctx.moveTo(cx - 11, cy - 12);
    ctx.lineTo(cx + 11, cy - 12);
    ctx.lineTo(cx + 8, cy + 2);
    ctx.quadraticCurveTo(cx, cy + 9, cx - 8, cy + 2);
    ctx.closePath();
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(cx, cy + 6);
    ctx.lineTo(cx, cy + 13);
    ctx.moveTo(cx - 9, cy + 13);
    ctx.lineTo(cx + 9, cy + 13);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(cx - 12, cy - 6, 4.5, Math.PI * 0.5, Math.PI * 1.5);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(cx + 12, cy - 6, 4.5, -Math.PI * 0.5, Math.PI * 0.5);
    ctx.stroke();
  } else {
    // Certificate ribbon
    ctx.strokeRect(cx - 14, cy - 11, 28, 20);
    ctx.beginPath();
    ctx.moveTo(cx - 8, cy - 4);
    ctx.lineTo(cx + 8, cy - 4);
    ctx.moveTo(cx - 8, cy + 2);
    ctx.lineTo(cx + 3, cy + 2);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(cx + 8, cy + 8, 5, 0, Math.PI * 2);
    ctx.fillStyle = accent;
    ctx.fill();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}
