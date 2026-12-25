import React, { Component, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Canvas, useFrame } from "@react-three/fiber";
import { motion } from "framer-motion";
import { Award, Briefcase, GraduationCap, Trophy } from "lucide-react";
import * as THREE from "three";
import { createEarthTextures } from "./earthTextures";
import { GlobeFallback } from "./GlobeFallback";

const GLOBE_RADIUS = 1.72;

interface Hub {
  name: string;
  lat: number;
  lon: number;
  color: string;
}

const HUBS: Hub[] = [
  { name: "Bengaluru", lat: 12.97, lon: 77.59, color: "#55D9ED" },
  { name: "San Francisco", lat: 37.77, lon: -122.42, color: "#3B82F6" },
  { name: "London", lat: 51.5, lon: -0.12, color: "#B9A0FF" },
  { name: "Singapore", lat: 1.35, lon: 103.82, color: "#55D9ED" },
  { name: "Zurich", lat: 47.37, lon: 8.54, color: "#7BE4F4" },
  { name: "Tokyo", lat: 35.68, lon: 139.69, color: "#55D9ED" },
  { name: "Toronto", lat: 43.65, lon: -79.38, color: "#956BFF" },
  { name: "Berlin", lat: 52.52, lon: 13.4, color: "#55D9ED" },
];

const CONNECTIONS: Array<[number, number, string]> = [
  [0, 3, "#55D9ED"],
  [0, 2, "#3B82F6"],
  [2, 1, "#55D9ED"],
  [2, 4, "#B9A0FF"],
  [3, 5, "#55D9ED"],
  [1, 6, "#956BFF"],
  [4, 7, "#3B82F6"],
  [5, 1, "#956BFF"],
  [0, 7, "#55D9ED"],
];

// Preserved original MILESTONE 4 categories, icons, labels & composition
interface FloatingCategory {
  label: string;
  category: string;
  icon: typeof GraduationCap;
  accent: string;
  glow: string;
  positionClass: string;
  floatDuration: number;
  floatDelay: number;
}

const FLOATING_CATEGORIES: FloatingCategory[] = [
  {
    label: "Scholarships",
    category: "scholarship",
    icon: GraduationCap,
    accent: "#55D9ED",
    glow: "rgba(85, 217, 237, 0.35)",
    positionClass: "top-[6%] left-[52%] -translate-x-1/2",
    floatDuration: 4.8,
    floatDelay: 0,
  },
  {
    label: "Hackathons",
    category: "hackathon",
    icon: Trophy,
    accent: "#956BFF",
    glow: "rgba(149, 107, 255, 0.38)",
    positionClass: "top-[38%] right-[1%] sm:right-[2%]",
    floatDuration: 5.4,
    floatDelay: 0.7,
  },
  {
    label: "Internships",
    category: "internship",
    icon: Briefcase,
    accent: "#B9A0FF",
    glow: "rgba(185, 160, 255, 0.35)",
    positionClass: "top-[61%] left-[1%] sm:left-[2%]",
    floatDuration: 5.1,
    floatDelay: 1.2,
  },
  {
    label: "Fellowships",
    category: "fellowship",
    icon: Award,
    accent: "#55D9ED",
    glow: "rgba(85, 217, 237, 0.35)",
    positionClass: "bottom-[9%] left-[25%] sm:left-[27%]",
    floatDuration: 4.6,
    floatDelay: 1.8,
  },
];

function latLonToVec3(lat: number, lon: number, radius = GLOBE_RADIUS): THREE.Vector3 {
  const phi = (90 - lat) * (Math.PI / 180);
  const theta = (lon + 180) * (Math.PI / 180);
  return new THREE.Vector3(
    -radius * Math.sin(phi) * Math.cos(theta),
    radius * Math.cos(phi),
    radius * Math.sin(phi) * Math.sin(theta)
  );
}

/** Smooth electric-blue/cyan inner Fresnel rim shell for glass-like 3D spherical depth */
function InnerRimShell() {
  const material = useMemo(() => {
    return new THREE.ShaderMaterial({
      uniforms: {
        rimColor: { value: new THREE.Color("#55D9ED") },
        deepColor: { value: new THREE.Color("#2563EB") },
      },
      vertexShader: `
        varying vec3 vNormal;
        varying vec3 vViewDir;
        void main() {
          vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
          vNormal = normalize(normalMatrix * normal);
          vViewDir = normalize(-mvPos.xyz);
          gl_Position = projectionMatrix * mvPos;
        }
      `,
      fragmentShader: `
        uniform vec3 rimColor;
        uniform vec3 deepColor;
        varying vec3 vNormal;
        varying vec3 vViewDir;
        void main() {
          float fresnel = pow(1.0 - max(dot(vNormal, vViewDir), 0.0), 2.7);
          vec3 col = mix(deepColor, rimColor, fresnel);
          gl_FragColor = vec4(col, fresnel * 0.68);
        }
      `,
      blending: THREE.AdditiveBlending,
      side: THREE.FrontSide,
      transparent: true,
      depthWrite: false,
    });
  }, []);

  useEffect(() => () => material.dispose(), [material]);

  return (
    <mesh>
      <sphereGeometry args={[GLOBE_RADIUS + 0.012, 64, 64]} />
      <primitive object={material} attach="material" />
    </mesh>
  );
}

/** Soft multi-stop atmospheric glow halo surrounding the sphere */
function AtmosphereGlow() {
  const material = useMemo(() => {
    return new THREE.ShaderMaterial({
      uniforms: {
        cyanGlow: { value: new THREE.Color("#55D9ED") },
        blueGlow: { value: new THREE.Color("#3B82F6") },
        violetGlow: { value: new THREE.Color("#956BFF") },
      },
      vertexShader: `
        varying vec3 vNormal;
        void main() {
          vNormal = normalize(normalMatrix * normal);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
      `,
      fragmentShader: `
        uniform vec3 cyanGlow;
        uniform vec3 blueGlow;
        uniform vec3 violetGlow;
        varying vec3 vNormal;
        void main() {
          float intensity = pow(0.71 - dot(vNormal, vec3(0.0, 0.0, 1.0)), 2.4);
          float h = clamp(vNormal.y * 0.5 + 0.5, 0.0, 1.0);
          vec3 col = mix(cyanGlow, mix(blueGlow, violetGlow, h), smoothstep(0.08, 0.92, h));
          gl_FragColor = vec4(col, clamp(intensity * 0.96, 0.0, 0.88));
        }
      `,
      blending: THREE.AdditiveBlending,
      side: THREE.BackSide,
      transparent: true,
      depthWrite: false,
    });
  }, []);

  useEffect(() => () => material.dispose(), [material]);

  return (
    <mesh scale={1.25}>
      <sphereGeometry args={[GLOBE_RADIUS, 48, 48]} />
      <primitive object={material} attach="material" />
    </mesh>
  );
}

function ConnectionArc({
  fromIdx,
  toIdx,
  color,
  speedOffset,
}: {
  fromIdx: number;
  toIdx: number;
  color: string;
  speedOffset: number;
}) {
  const pulseRef = useRef<THREE.Mesh>(null);

  const { curve, geometry } = useMemo(() => {
    const start = latLonToVec3(HUBS[fromIdx].lat, HUBS[fromIdx].lon, GLOBE_RADIUS + 0.02);
    const end = latLonToVec3(HUBS[toIdx].lat, HUBS[toIdx].lon, GLOBE_RADIUS + 0.02);
    const dist = start.distanceTo(end);
    const mid = start.clone().add(end).multiplyScalar(0.5);
    mid.normalize().multiplyScalar(GLOBE_RADIUS + 0.24 + dist * 0.2);
    const c = new THREE.QuadraticBezierCurve3(start, mid, end);
    const g = new THREE.TubeGeometry(c, 42, 0.0085, 6, false);
    return { curve: c, geometry: g };
  }, [fromIdx, toIdx]);

  useEffect(() => () => geometry.dispose(), [geometry]);

  useFrame(({ clock }) => {
    if (!pulseRef.current) return;
    const t = (clock.getElapsedTime() * 0.24 + speedOffset) % 1;
    pulseRef.current.position.copy(curve.getPointAt(t));
  });

  return (
    <group>
      <mesh geometry={geometry}>
        <meshBasicMaterial color={color} transparent opacity={0.48} blending={THREE.AdditiveBlending} />
      </mesh>
      <mesh ref={pulseRef}>
        <sphereGeometry args={[0.032, 12, 12]} />
        <meshBasicMaterial color="#FFFFFF" transparent opacity={0.96} blending={THREE.AdditiveBlending} />
      </mesh>
    </group>
  );
}

function HubMarkers() {
  const groupRef = useRef<THREE.Group>(null);
  const positions = useMemo(
    () => HUBS.map((h) => ({ ...h, pos: latLonToVec3(h.lat, h.lon, GLOBE_RADIUS + 0.026) })),
    []
  );

  useFrame(({ clock }) => {
    if (!groupRef.current) return;
    const t = clock.getElapsedTime();
    groupRef.current.children.forEach((child, idx) => {
      const pulse = child.getObjectByName("halo");
      if (pulse) {
        const s = 1 + 0.6 * (0.5 + 0.5 * Math.sin(t * 2.2 + idx * 1.1));
        pulse.scale.set(s, s, s);
      }
    });
  });

  return (
    <group ref={groupRef}>
      {positions.map((h) => (
        <group key={h.name} position={h.pos}>
          <mesh>
            <sphereGeometry args={[0.04, 14, 14]} />
            <meshBasicMaterial color={h.color} />
          </mesh>
          <mesh name="halo">
            <sphereGeometry args={[0.072, 14, 14]} />
            <meshBasicMaterial color={h.color} transparent opacity={0.34} blending={THREE.AdditiveBlending} />
          </mesh>
        </group>
      ))}
    </group>
  );
}

function OrbitalRing({
  radius,
  tube,
  color,
  opacity,
  rotation,
  satSpeed,
  satColor,
  satOffset,
}: {
  radius: number;
  tube: number;
  color: string;
  opacity: number;
  rotation: [number, number, number];
  satSpeed: number;
  satColor: string;
  satOffset: number;
}) {
  const satRef = useRef<THREE.Mesh>(null);
  const haloRef = useRef<THREE.Mesh>(null);

  useFrame(({ clock }) => {
    const angle = clock.getElapsedTime() * satSpeed + satOffset;
    const x = Math.cos(angle) * radius;
    const y = Math.sin(angle) * radius;
    if (satRef.current) satRef.current.position.set(x, y, 0);
    if (haloRef.current) haloRef.current.position.set(x, y, 0);
  });

  return (
    <group rotation={rotation}>
      <mesh>
        <torusGeometry args={[radius, tube, 14, 160]} />
        <meshBasicMaterial color={color} transparent opacity={opacity} blending={THREE.AdditiveBlending} />
      </mesh>
      <mesh ref={satRef}>
        <sphereGeometry args={[0.046, 14, 14]} />
        <meshBasicMaterial color={satColor} />
      </mesh>
      <mesh ref={haloRef}>
        <sphereGeometry args={[0.105, 14, 14]} />
        <meshBasicMaterial color={color} transparent opacity={0.28} blending={THREE.AdditiveBlending} />
      </mesh>
    </group>
  );
}

function ParticleField() {
  const pointsRef = useRef<THREE.Points>(null);
  const geometry = useMemo(() => {
    const count = 240;
    const positions = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      const r = 2.45 + Math.random() * 2.4;
      const theta = Math.random() * Math.PI * 2;
      const phi = Math.acos(2 * Math.random() - 1);
      positions[i * 3] = r * Math.sin(phi) * Math.cos(theta);
      positions[i * 3 + 1] = r * Math.cos(phi);
      positions[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta);
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    return geo;
  }, []);

  useEffect(() => () => geometry.dispose(), [geometry]);

  useFrame((_, delta) => {
    if (pointsRef.current) {
      pointsRef.current.rotation.y += delta * 0.022;
      pointsRef.current.rotation.x += delta * 0.006;
    }
  });

  return (
    <points ref={pointsRef} geometry={geometry}>
      <pointsMaterial
        color="#9CCFFF"
        size={0.026}
        transparent
        opacity={0.55}
        blending={THREE.AdditiveBlending}
        depthWrite={false}
      />
    </points>
  );
}

function GlobeScene({
  mouseTarget,
  hoveredCategory,
}: {
  mouseTarget: React.MutableRefObject<{ x: number; y: number }>;
  hoveredCategory: string | null;
}) {
  const tiltGroupRef = useRef<THREE.Group>(null);
  const earthGroupRef = useRef<THREE.Group>(null);
  const wireRef = useRef<THREE.Mesh>(null);
  const { colorMap, bumpMap, emissiveMap } = useMemo(() => createEarthTextures(), []);

  useEffect(() => {
    return () => {
      colorMap.dispose();
      bumpMap.dispose();
      emissiveMap.dispose();
    };
  }, [colorMap, bumpMap, emissiveMap]);

  useFrame((_, delta) => {
    const speedFactor = hoveredCategory ? 0.22 : 0.14;
    if (earthGroupRef.current) {
      earthGroupRef.current.rotation.y += delta * speedFactor;
    }
    if (wireRef.current) {
      wireRef.current.rotation.y -= delta * 0.025;
    }
    if (tiltGroupRef.current) {
      tiltGroupRef.current.rotation.x = THREE.MathUtils.lerp(
        tiltGroupRef.current.rotation.x,
        0.15 + mouseTarget.current.y * 0.2,
        0.05
      );
      tiltGroupRef.current.rotation.y = THREE.MathUtils.lerp(
        tiltGroupRef.current.rotation.y,
        mouseTarget.current.x * 0.26,
        0.05
      );
    }
  });

  return (
    <>
      <ambientLight intensity={0.75} color="#B8D4FF" />
      <directionalLight position={[5.5, 4, 5]} intensity={2.1} color="#E6F4FF" />
      <pointLight position={[-5, -2.5, 3]} intensity={1.4} color="#3B82F6" />
      <pointLight position={[3, 4.5, -3.5]} intensity={1.4} color="#55D9ED" />
      <pointLight position={[0, -4, -3]} intensity={0.9} color="#956BFF" />

      <group ref={tiltGroupRef}>
        <group ref={earthGroupRef}>
          {/* Smooth luminous 3D blue/cyan globe sphere */}
          <mesh>
            <sphereGeometry args={[GLOBE_RADIUS, 72, 72]} />
            <meshPhysicalMaterial
              map={colorMap}
              bumpMap={bumpMap}
              bumpScale={0.028}
              emissiveMap={emissiveMap}
              emissive="#1D6ED8"
              emissiveIntensity={0.62}
              roughness={0.34}
              metalness={0.22}
              clearcoat={0.55}
              clearcoatRoughness={0.28}
              transparent
              opacity={0.95}
            />
          </mesh>

          {/* Subtle geodesic network wireframe integrated cleanly into the globe */}
          <mesh ref={wireRef}>
            <sphereGeometry args={[GLOBE_RADIUS + 0.018, 22, 16]} />
            <meshBasicMaterial
              color="#7BE4F4"
              wireframe
              transparent
              opacity={0.075}
              blending={THREE.AdditiveBlending}
            />
          </mesh>

          <HubMarkers />
          {CONNECTIONS.map(([from, to, color], idx) => (
            <ConnectionArc
              key={`${from}-${to}`}
              fromIdx={from}
              toIdx={to}
              color={color}
              speedOffset={idx * 0.19}
            />
          ))}
        </group>

        <InnerRimShell />
        <AtmosphereGlow />

        {/* Elegant luminous multi-inclined orbital rings with glowing satellites */}
        <OrbitalRing
          radius={2.26}
          tube={0.0085}
          color="#55D9ED"
          opacity={0.62}
          rotation={[Math.PI * 0.44, 0.28, 0.08]}
          satSpeed={0.44}
          satColor="#E8FBFF"
          satOffset={0.5}
        />
        <OrbitalRing
          radius={2.52}
          tube={0.0075}
          color="#3B82F6"
          opacity={0.52}
          rotation={[Math.PI * 0.62, -0.5, -0.2]}
          satSpeed={-0.34}
          satColor="#BCE8FF"
          satOffset={2.1}
        />
        <OrbitalRing
          radius={2.06}
          tube={0.0065}
          color="#956BFF"
          opacity={0.38}
          rotation={[Math.PI * 0.34, 0.66, 0.24]}
          satSpeed={0.28}
          satColor="#E4DAFF"
          satOffset={4.0}
        />
      </group>

      <ParticleField />
    </>
  );
}

class GlobeErrorBoundary extends Component<{ children: React.ReactNode }, { hasError: boolean }> {
  state = { hasError: false };
  static getDerivedStateFromError() {
    return { hasError: true };
  }
  render() {
    if (this.state.hasError) return <GlobeFallback />;
    return this.props.children;
  }
}

function canUseWebGL(): boolean {
  try {
    const canvas = document.createElement("canvas");
    return !!(window.WebGLRenderingContext && (canvas.getContext("webgl2") || canvas.getContext("webgl")));
  } catch {
    return false;
  }
}

export function MilestoneGlobe() {
  const navigate = useNavigate();
  const [supported, setSupported] = useState(true);
  const [contextLost, setContextLost] = useState(false);
  const [hoveredCategory, setHoveredCategory] = useState<string | null>(null);
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const mouseTarget = useRef({ x: 0, y: 0 });

  useEffect(() => {
    const prefersReduced = window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;
    if (!canUseWebGL() || prefersReduced) {
      setSupported(false);
    }
  }, []);

  const handleCategoryClick = (category: string) => {
    setSelectedCategory(category);
    window.setTimeout(() => {
      navigate(`/opportunities?category=${category}`);
    }, 120);
  };

  return (
    <div
      className="relative h-[320px] w-full select-none sm:h-[365px] lg:h-[405px]"
      onPointerMove={(e) => {
        const rect = e.currentTarget.getBoundingClientRect();
        mouseTarget.current.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
        mouseTarget.current.y = ((e.clientY - rect.top) / rect.height) * 2 - 1;
      }}
      onPointerLeave={() => {
        mouseTarget.current.x = 0;
        mouseTarget.current.y = 0;
      }}
      aria-label="Interactive 3D Global Opportunity Network"
    >
      {/* Subtle electric-blue/cyan ambient backlight behind the sphere */}
      <div
        className="pointer-events-none absolute left-1/2 top-1/2 h-[72%] w-[72%] -translate-x-1/2 -translate-y-1/2 rounded-full blur-3xl"
        style={{
          background:
            "radial-gradient(circle, rgba(59,130,246,0.28) 0%, rgba(85,217,237,0.16) 42%, rgba(149,107,255,0.1) 68%, transparent 100%)",
        }}
      />

      {/* Real 3D WebGL Globe (with automatic 2D fallback) */}
      {!supported || contextLost ? (
        <GlobeFallback />
      ) : (
        <GlobeErrorBoundary>
          <Canvas
            camera={{ position: [0, 0, 6.75], fov: 44 }}
            dpr={[1, 1.75]}
            gl={{ antialias: true, alpha: true, powerPreference: "high-performance" }}
            onCreated={({ gl }) => {
              gl.domElement.addEventListener("webglcontextlost", (e) => {
                e.preventDefault();
                setContextLost(true);
              });
            }}
          >
            <GlobeScene mouseTarget={mouseTarget} hoveredCategory={hoveredCategory} />
          </Canvas>
        </GlobeErrorBoundary>
      )}

      {/* Original 4 Floating Category Pills — crisp icons, full accessibility, clickable */}
      {FLOATING_CATEGORIES.map((item) => {
        const Icon = item.icon;
        const isHovered = hoveredCategory === item.category;
        const isSelected = selectedCategory === item.category;

        return (
          <motion.button
            key={item.category}
            type="button"
            onClick={() => handleCategoryClick(item.category)}
            onMouseEnter={() => setHoveredCategory(item.category)}
            onMouseLeave={() => setHoveredCategory(null)}
            onFocus={() => setHoveredCategory(item.category)}
            onBlur={() => setHoveredCategory(null)}
            aria-label={`Explore ${item.label}`}
            animate={{ y: [0, -7, 0] }}
            transition={{
              duration: item.floatDuration,
              repeat: Infinity,
              ease: "easeInOut",
              delay: item.floatDelay,
            }}
            whileHover={{ scale: 1.07 }}
            whileTap={{ scale: 0.96 }}
            style={{
              borderColor: isSelected || isHovered ? item.accent : `${item.accent}88`,
              boxShadow:
                isSelected || isHovered
                  ? `0 12px 30px rgba(3, 8, 22, 0.72), 0 0 24px ${item.glow}`
                  : `0 10px 24px rgba(3, 8, 22, 0.62), 0 0 14px ${item.glow.replace("0.3", "0.18")}`,
            }}
            className={`absolute z-10 inline-flex items-center gap-2 rounded-full border bg-[#0B1428]/88 px-3.5 py-2 text-xs font-semibold text-[#F5F7FF] backdrop-blur-xl transition-colors duration-200 focus:outline-none focus:ring-2 focus:ring-[#55D9ED]/60 sm:px-4 sm:py-2 sm:text-[13px] ${item.positionClass}`}
          >
            <Icon
              className="h-4 w-4 shrink-0 transition-transform duration-200"
              style={{
                color: item.accent,
                transform: isHovered ? "rotate(-6deg) scale(1.1)" : "none",
              }}
            />
            <span className="whitespace-nowrap tracking-wide">{item.label}</span>
          </motion.button>
        );
      })}
    </div>
  );
}
