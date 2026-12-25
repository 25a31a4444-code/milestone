import React, { Component, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Canvas, useFrame } from "@react-three/fiber";
import * as THREE from "three";
import { createEarthTextures, createOpportunityPillTexture } from "./earthTextures";
import { GlobeFallback } from "./GlobeFallback";

const GLOBE_RADIUS = 1.68;

interface Hub {
  name: string;
  lat: number;
  lon: number;
  color: string;
}

const HUBS: Hub[] = [
  { name: "Bengaluru", lat: 12.97, lon: 77.59, color: "#55D9ED" },
  { name: "San Francisco", lat: 37.77, lon: -122.42, color: "#956BFF" },
  { name: "London", lat: 51.5, lon: -0.12, color: "#B9A0FF" },
  { name: "Singapore", lat: 1.35, lon: 103.82, color: "#55D9ED" },
  { name: "Zurich", lat: 47.37, lon: 8.54, color: "#B9A0FF" },
  { name: "Tokyo", lat: 35.68, lon: 139.69, color: "#55D9ED" },
  { name: "Toronto", lat: 43.65, lon: -79.38, color: "#956BFF" },
  { name: "Berlin", lat: 52.52, lon: 13.4, color: "#55D9ED" },
];

const CONNECTIONS: Array<[number, number, string]> = [
  [0, 3, "#55D9ED"],
  [0, 2, "#956BFF"],
  [2, 1, "#55D9ED"],
  [2, 4, "#B9A0FF"],
  [3, 5, "#55D9ED"],
  [1, 6, "#B9A0FF"],
  [4, 7, "#956BFF"],
  [5, 1, "#956BFF"],
  [0, 7, "#55D9ED"],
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

function AtmosphereGlow() {
  const material = useMemo(() => {
    return new THREE.ShaderMaterial({
      uniforms: {
        glowColor: { value: new THREE.Color("#55D9ED") },
        secondaryColor: { value: new THREE.Color("#956BFF") },
      },
      vertexShader: `
        varying vec3 vNormal;
        void main() {
          vNormal = normalize(normalMatrix * normal);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
      `,
      fragmentShader: `
        uniform vec3 glowColor;
        uniform vec3 secondaryColor;
        varying vec3 vNormal;
        void main() {
          float intensity = pow(0.66 - dot(vNormal, vec3(0.0, 0.0, 1.0)), 2.8);
          vec3 col = mix(secondaryColor, glowColor, clamp(vNormal.y * 0.55 + 0.5, 0.0, 1.0));
          gl_FragColor = vec4(col, clamp(intensity, 0.0, 0.82));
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
    <mesh scale={1.22}>
      <sphereGeometry args={[GLOBE_RADIUS, 48, 48]} />
      <primitive object={material} attach="material" />
    </mesh>
  );
}

function ConnectionArc({ fromIdx, toIdx, color, speedOffset }: { fromIdx: number; toIdx: number; color: string; speedOffset: number }) {
  const pulseRef = useRef<THREE.Mesh>(null);

  const { curve, geometry } = useMemo(() => {
    const start = latLonToVec3(HUBS[fromIdx].lat, HUBS[fromIdx].lon, GLOBE_RADIUS + 0.02);
    const end = latLonToVec3(HUBS[toIdx].lat, HUBS[toIdx].lon, GLOBE_RADIUS + 0.02);
    const dist = start.distanceTo(end);
    const mid = start.clone().add(end).multiplyScalar(0.5);
    mid.normalize().multiplyScalar(GLOBE_RADIUS + 0.22 + dist * 0.2);
    const c = new THREE.QuadraticBezierCurve3(start, mid, end);
    const g = new THREE.TubeGeometry(c, 40, 0.008, 6, false);
    return { curve: c, geometry: g };
  }, [fromIdx, toIdx]);

  useEffect(() => () => geometry.dispose(), [geometry]);

  useFrame(({ clock }) => {
    if (!pulseRef.current) return;
    const t = (clock.getElapsedTime() * 0.25 + speedOffset) % 1;
    pulseRef.current.position.copy(curve.getPointAt(t));
  });

  return (
    <group>
      <mesh geometry={geometry}>
        <meshBasicMaterial color={color} transparent opacity={0.45} blending={THREE.AdditiveBlending} />
      </mesh>
      <mesh ref={pulseRef}>
        <sphereGeometry args={[0.032, 12, 12]} />
        <meshBasicMaterial color="#F5F7FF" transparent opacity={0.95} blending={THREE.AdditiveBlending} />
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
        const s = 1 + 0.55 * (0.5 + 0.5 * Math.sin(t * 2.4 + idx * 1.1));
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
            <sphereGeometry args={[0.068, 14, 14]} />
            <meshBasicMaterial color={h.color} transparent opacity={0.34} blending={THREE.AdditiveBlending} />
          </mesh>
        </group>
      ))}
    </group>
  );
}

interface PillConfig {
  glyph: "cap" | "briefcase" | "trophy" | "certificate";
  label: string;
  color: string;
  category: string;
  baseX: number;
  baseY: number;
  baseZ: number;
  phase: number;
  bobAmp: number;
  swayAmp: number;
}

const PILL_CONFIGS: PillConfig[] = [
  { glyph: "cap", label: "Scholarships", color: "#55D9ED", category: "scholarship", baseX: 0.12, baseY: 1.48, baseZ: 1.15, phase: 0.0, bobAmp: 0.11, swayAmp: 0.14 },
  { glyph: "trophy", label: "Hackathons", color: "#956BFF", category: "hackathon", baseX: 1.72, baseY: 0.25, baseZ: 0.72, phase: 1.6, bobAmp: 0.13, swayAmp: 0.1 },
  { glyph: "briefcase", label: "Internships", color: "#B9A0FF", category: "internship", baseX: -1.68, baseY: -0.45, baseZ: 0.92, phase: 3.1, bobAmp: 0.12, swayAmp: 0.1 },
  { glyph: "certificate", label: "Fellowships", color: "#55D9ED", category: "fellowship", baseX: -0.48, baseY: -1.08, baseZ: 1.38, phase: 4.5, bobAmp: 0.09, swayAmp: 0.12 },
];

function FloatingOpportunityPills({ onSelectCategory }: { onSelectCategory?: (category: string) => void }) {
  const refs = useRef<Array<THREE.Sprite | null>>([]);
  const textures = useMemo(
    () => PILL_CONFIGS.map((p) => createOpportunityPillTexture(p.glyph, p.label, p.color)),
    []
  );

  useEffect(() => () => textures.forEach((t) => t.dispose()), [textures]);

  useFrame(({ clock }) => {
    const t = clock.getElapsedTime();
    PILL_CONFIGS.forEach((p, idx) => {
      const sprite = refs.current[idx];
      if (!sprite) return;
      sprite.position.set(
        p.baseX + Math.sin(t * 0.75 + p.phase) * p.swayAmp,
        p.baseY + Math.cos(t * 1.15 + p.phase) * p.bobAmp,
        p.baseZ + Math.sin(t * 0.5 + p.phase) * 0.14
      );
      const pulseScale = 1 + Math.sin(t * 1.2 + p.phase) * 0.025;
      sprite.scale.set(1.92 * pulseScale, 0.555 * pulseScale, 1);
    });
  });

  return (
    <group>
      {PILL_CONFIGS.map((p, idx) => (
        <sprite
          key={p.label}
          ref={(el) => {
            refs.current[idx] = el;
          }}
          onClick={(e) => {
            e.stopPropagation();
            onSelectCategory?.(p.category);
          }}
          onPointerOver={() => {
            document.body.style.cursor = "pointer";
          }}
          onPointerOut={() => {
            document.body.style.cursor = "auto";
          }}
        >
          <spriteMaterial map={textures[idx]} transparent depthWrite={false} depthTest={false} />
        </sprite>
      ))}
    </group>
  );
}

function OrbitalRingWithSatellite({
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

  useFrame(({ clock }) => {
    if (!satRef.current) return;
    const angle = clock.getElapsedTime() * satSpeed + satOffset;
    satRef.current.position.set(Math.cos(angle) * radius, Math.sin(angle) * radius, 0);
  });

  return (
    <group rotation={rotation}>
      <mesh>
        <torusGeometry args={[radius, tube, 12, 140]} />
        <meshBasicMaterial color={color} transparent opacity={opacity} blending={THREE.AdditiveBlending} />
      </mesh>
      <mesh ref={satRef}>
        <sphereGeometry args={[0.048, 12, 12]} />
        <meshBasicMaterial color={satColor} />
      </mesh>
    </group>
  );
}

function ParticleField() {
  const pointsRef = useRef<THREE.Points>(null);
  const geometry = useMemo(() => {
    const count = 260;
    const positions = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      const r = 2.5 + Math.random() * 2.4;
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
      pointsRef.current.rotation.y += delta * 0.025;
      pointsRef.current.rotation.x += delta * 0.006;
    }
  });

  return (
    <points ref={pointsRef} geometry={geometry}>
      <pointsMaterial
        color="#B9A0FF"
        size={0.028}
        transparent
        opacity={0.58}
        blending={THREE.AdditiveBlending}
        depthWrite={false}
      />
    </points>
  );
}

function GlobeScene({
  mouseTarget,
  onSelectCategory,
}: {
  mouseTarget: React.MutableRefObject<{ x: number; y: number }>;
  onSelectCategory?: (category: string) => void;
}) {
  const tiltGroupRef = useRef<THREE.Group>(null);
  const earthGroupRef = useRef<THREE.Group>(null);
  const { colorMap, bumpMap } = useMemo(() => createEarthTextures(), []);

  useEffect(() => {
    return () => {
      colorMap.dispose();
      bumpMap.dispose();
    };
  }, [colorMap, bumpMap]);

  useFrame((_, delta) => {
    if (earthGroupRef.current) {
      earthGroupRef.current.rotation.y += delta * 0.14;
    }
    if (tiltGroupRef.current) {
      tiltGroupRef.current.rotation.x = THREE.MathUtils.lerp(
        tiltGroupRef.current.rotation.x,
        0.14 + mouseTarget.current.y * 0.18,
        0.045
      );
      tiltGroupRef.current.rotation.y = THREE.MathUtils.lerp(
        tiltGroupRef.current.rotation.y,
        mouseTarget.current.x * 0.24,
        0.045
      );
    }
  });

  return (
    <>
      <ambientLight intensity={0.7} color="#B9A0FF" />
      <directionalLight position={[5, 3, 5]} intensity={1.7} color="#DCEEFF" />
      <pointLight position={[-5, -2, 3]} intensity={1.2} color="#956BFF" />
      <pointLight position={[3, 4, -4]} intensity={1.1} color="#55D9ED" />

      <group ref={tiltGroupRef}>
        <group ref={earthGroupRef}>
          {/* Dark midnight ocean + glowing cyan continent outline sphere */}
          <mesh>
            <sphereGeometry args={[GLOBE_RADIUS, 64, 64]} />
            <meshStandardMaterial
              map={colorMap}
              bumpMap={bumpMap}
              bumpScale={0.025}
              roughness={0.48}
              metalness={0.28}
              emissive="#091d42"
              emissiveIntensity={0.55}
              transparent
              opacity={0.94}
            />
          </mesh>

          {/* Signature geodesic wireframe lattice overlay */}
          <mesh>
            <sphereGeometry args={[GLOBE_RADIUS + 0.015, 22, 16]} />
            <meshBasicMaterial
              color="#7BE4F4"
              wireframe
              transparent
              opacity={0.14}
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

        <AtmosphereGlow />

        {/* Fine glowing orbital rings with orbiting satellite dots */}
        <OrbitalRingWithSatellite
          radius={2.28}
          tube={0.008}
          color="#55D9ED"
          opacity={0.55}
          rotation={[Math.PI * 0.44, 0.28, 0.1]}
          satSpeed={0.48}
          satColor="#7BE4F4"
          satOffset={0.4}
        />
        <OrbitalRingWithSatellite
          radius={2.52}
          tube={0.007}
          color="#956BFF"
          opacity={0.5}
          rotation={[Math.PI * 0.62, -0.52, -0.22]}
          satSpeed={-0.36}
          satColor="#D8CAFF"
          satOffset={2.2}
        />
        <OrbitalRingWithSatellite
          radius={2.05}
          tube={0.006}
          color="#B9A0FF"
          opacity={0.34}
          rotation={[Math.PI * 0.34, 0.68, 0.25]}
          satSpeed={0.3}
          satColor="#55D9ED"
          satOffset={4.1}
        />

        <FloatingOpportunityPills onSelectCategory={onSelectCategory} />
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
  const mouseTarget = useRef({ x: 0, y: 0 });

  useEffect(() => {
    const prefersReduced = window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;
    if (!canUseWebGL() || prefersReduced) {
      setSupported(false);
    }
    return () => {
      document.body.style.cursor = "auto";
    };
  }, []);

  if (!supported || contextLost) {
    return <GlobeFallback />;
  }

  return (
    <GlobeErrorBoundary>
      <div
        className="relative h-[320px] w-full sm:h-[360px] lg:h-[400px]"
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
        <Canvas
          camera={{ position: [0, 0, 7.15], fov: 44 }}
          dpr={[1, 1.75]}
          gl={{ antialias: true, alpha: true, powerPreference: "high-performance" }}
          onCreated={({ gl }) => {
            gl.domElement.addEventListener("webglcontextlost", (e) => {
              e.preventDefault();
              setContextLost(true);
            });
          }}
        >
          <GlobeScene
            mouseTarget={mouseTarget}
            onSelectCategory={(cat) => navigate(`/opportunities?category=${cat}`)}
          />
        </Canvas>
      </div>
    </GlobeErrorBoundary>
  );
}
