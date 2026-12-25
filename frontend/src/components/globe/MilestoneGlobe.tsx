import React, { Component, useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import * as THREE from "three";
import { createEarthTextures, createOpportunityBadgeTexture } from "./earthTextures";
import { GlobeFallback } from "./GlobeFallback";

const GLOBE_RADIUS = 1.65;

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
  const x = -radius * Math.sin(phi) * Math.cos(theta);
  const z = radius * Math.sin(phi) * Math.sin(theta);
  const y = radius * Math.cos(phi);
  return new THREE.Vector3(x, y, z);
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
        varying vec3 vPositionNormal;
        void main() {
          vNormal = normalize(normalMatrix * normal);
          vPositionNormal = normalize((modelViewMatrix * vec4(position, 1.0)).xyz);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
      `,
      fragmentShader: `
        uniform vec3 glowColor;
        uniform vec3 secondaryColor;
        varying vec3 vNormal;
        varying vec3 vPositionNormal;
        void main() {
          float intensity = pow(0.68 - dot(vNormal, vec3(0.0, 0.0, 1.0)), 3.2);
          vec3 col = mix(glowColor, secondaryColor, clamp(vNormal.y * 0.5 + 0.5, 0.0, 1.0));
          gl_FragColor = vec4(col, clamp(intensity, 0.0, 0.85));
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
    <mesh scale={1.19}>
      <sphereGeometry args={[GLOBE_RADIUS, 48, 48]} />
      <primitive object={material} attach="material" />
    </mesh>
  );
}

function ConnectionArc({ fromIdx, toIdx, color, speedOffset }: { fromIdx: number; toIdx: number; color: string; speedOffset: number }) {
  const pulseRef = useRef<THREE.Mesh>(null);

  const { curve, geometry } = useMemo(() => {
    const start = latLonToVec3(HUBS[fromIdx].lat, HUBS[fromIdx].lon, GLOBE_RADIUS + 0.015);
    const end = latLonToVec3(HUBS[toIdx].lat, HUBS[toIdx].lon, GLOBE_RADIUS + 0.015);
    const dist = start.distanceTo(end);
    const mid = start.clone().add(end).multiplyScalar(0.5);
    mid.normalize().multiplyScalar(GLOBE_RADIUS + 0.25 + dist * 0.24);
    const c = new THREE.QuadraticBezierCurve3(start, mid, end);
    const g = new THREE.TubeGeometry(c, 42, 0.009, 6, false);
    return { curve: c, geometry: g };
  }, [fromIdx, toIdx]);

  useEffect(() => () => geometry.dispose(), [geometry]);

  useFrame(({ clock }) => {
    if (!pulseRef.current) return;
    const t = (clock.getElapsedTime() * 0.26 + speedOffset) % 1;
    const pos = curve.getPointAt(t);
    pulseRef.current.position.copy(pos);
  });

  return (
    <group>
      <mesh geometry={geometry}>
        <meshBasicMaterial color={color} transparent opacity={0.5} blending={THREE.AdditiveBlending} />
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
    () => HUBS.map((h) => ({ ...h, pos: latLonToVec3(h.lat, h.lon, GLOBE_RADIUS + 0.025) })),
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
            <sphereGeometry args={[0.042, 14, 14]} />
            <meshBasicMaterial color={h.color} />
          </mesh>
          <mesh name="halo">
            <sphereGeometry args={[0.068, 14, 14]} />
            <meshBasicMaterial color={h.color} transparent opacity={0.32} blending={THREE.AdditiveBlending} />
          </mesh>
        </group>
      ))}
    </group>
  );
}

function FloatingOpportunityIcons() {
  const refs = useRef<Array<THREE.Sprite | null>>([]);
  const items = useMemo(
    () => [
      { glyph: "cap" as const, color: "#55D9ED", radius: 2.38, speed: 0.24, yAmp: 0.28, phase: 0.2, tilt: 0.35 },
      { glyph: "briefcase" as const, color: "#956BFF", radius: 2.52, speed: 0.19, yAmp: 0.34, phase: 1.9, tilt: -0.25 },
      { glyph: "trophy" as const, color: "#B9A0FF", radius: 2.34, speed: 0.22, yAmp: 0.3, phase: 3.5, tilt: 0.2 },
      { glyph: "certificate" as const, color: "#55D9ED", radius: 2.48, speed: 0.17, yAmp: 0.25, phase: 5.0, tilt: -0.35 },
    ],
    []
  );

  const textures = useMemo(
    () => items.map((it) => createOpportunityBadgeTexture(it.glyph, it.color)),
    [items]
  );

  useEffect(() => () => textures.forEach((t) => t.dispose()), [textures]);

  useFrame(({ clock }) => {
    const t = clock.getElapsedTime();
    items.forEach((it, idx) => {
      const sprite = refs.current[idx];
      if (!sprite) return;
      const angle = t * it.speed + it.phase;
      sprite.position.set(
        Math.cos(angle) * it.radius,
        Math.sin(angle) * it.radius * it.tilt + Math.sin(t * 1.4 + it.phase) * it.yAmp,
        Math.sin(angle) * it.radius
      );
      const scale = 0.42 + (sprite.position.z + 2.5) * 0.032;
      sprite.scale.set(scale, scale, 1);
    });
  });

  return (
    <group>
      {items.map((it, idx) => (
        <sprite
          key={it.glyph}
          ref={(el) => {
            refs.current[idx] = el;
          }}
        >
          <spriteMaterial map={textures[idx]} transparent depthWrite={false} />
        </sprite>
      ))}
    </group>
  );
}

function ParticleField() {
  const pointsRef = useRef<THREE.Points>(null);
  const geometry = useMemo(() => {
    const count = 240;
    const positions = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      const r = 2.6 + Math.random() * 2.1;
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
      pointsRef.current.rotation.y += delta * 0.03;
      pointsRef.current.rotation.x += delta * 0.008;
    }
  });

  return (
    <points ref={pointsRef} geometry={geometry}>
      <pointsMaterial
        color="#B9A0FF"
        size={0.028}
        transparent
        opacity={0.55}
        blending={THREE.AdditiveBlending}
        depthWrite={false}
      />
    </points>
  );
}

function OrbitalRings() {
  const r1 = useRef<THREE.Mesh>(null);
  const r2 = useRef<THREE.Mesh>(null);
  const r3 = useRef<THREE.Mesh>(null);

  useFrame((_, delta) => {
    if (r1.current) r1.current.rotation.z += delta * 0.22;
    if (r2.current) r2.current.rotation.z -= delta * 0.16;
    if (r3.current) r3.current.rotation.z += delta * 0.12;
  });

  return (
    <group>
      <mesh ref={r1} rotation={[Math.PI * 0.42, 0.28, 0]}>
        <torusGeometry args={[2.18, 0.011, 12, 120]} />
        <meshBasicMaterial color="#55D9ED" transparent opacity={0.52} blending={THREE.AdditiveBlending} />
      </mesh>
      <mesh ref={r2} rotation={[Math.PI * 0.56, -0.42, 0.2]}>
        <torusGeometry args={[2.42, 0.009, 12, 120]} />
        <meshBasicMaterial color="#956BFF" transparent opacity={0.44} blending={THREE.AdditiveBlending} />
      </mesh>
      <mesh ref={r3} rotation={[Math.PI * 0.34, 0.65, -0.3]}>
        <torusGeometry args={[2.62, 0.006, 10, 120]} />
        <meshBasicMaterial color="#B9A0FF" transparent opacity={0.28} blending={THREE.AdditiveBlending} />
      </mesh>
    </group>
  );
}

function GlobeScene({ mouseTarget }: { mouseTarget: React.MutableRefObject<{ x: number; y: number }> }) {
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
      earthGroupRef.current.rotation.y += delta * 0.16;
    }
    if (tiltGroupRef.current) {
      tiltGroupRef.current.rotation.x = THREE.MathUtils.lerp(
        tiltGroupRef.current.rotation.x,
        0.18 + mouseTarget.current.y * 0.24,
        0.045
      );
      tiltGroupRef.current.rotation.y = THREE.MathUtils.lerp(
        tiltGroupRef.current.rotation.y,
        mouseTarget.current.x * 0.32,
        0.045
      );
    }
  });

  return (
    <>
      <ambientLight intensity={0.62} color="#B9A0FF" />
      <directionalLight position={[5, 3, 5]} intensity={1.8} color="#DCEEFF" />
      <pointLight position={[-5, -2, 3]} intensity={1.1} color="#956BFF" />
      <pointLight position={[3, 4, -4]} intensity={1.0} color="#55D9ED" />

      <group ref={tiltGroupRef}>
        <group ref={earthGroupRef}>
          <mesh>
            <sphereGeometry args={[GLOBE_RADIUS, 64, 64]} />
            <meshStandardMaterial
              map={colorMap}
              bumpMap={bumpMap}
              bumpScale={0.03}
              roughness={0.55}
              metalness={0.22}
              emissive="#102544"
              emissiveIntensity={0.42}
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
        <OrbitalRings />
        <FloatingOpportunityIcons />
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
  const [supported, setSupported] = useState(true);
  const [contextLost, setContextLost] = useState(false);
  const mouseTarget = useRef({ x: 0, y: 0 });

  useEffect(() => {
    const prefersReduced = window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;
    if (!canUseWebGL() || prefersReduced) {
      setSupported(false);
    }
  }, []);

  if (!supported || contextLost) {
    return <GlobeFallback />;
  }

  return (
    <GlobeErrorBoundary>
      <div
        className="relative h-[300px] w-full sm:h-[340px] lg:h-[385px]"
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
          camera={{ position: [0, 0, 6.2], fov: 44 }}
          dpr={[1, 1.75]}
          gl={{ antialias: true, alpha: true, powerPreference: "high-performance" }}
          onCreated={({ gl }) => {
            gl.domElement.addEventListener("webglcontextlost", (e) => {
              e.preventDefault();
              setContextLost(true);
            });
          }}
        >
          <GlobeScene mouseTarget={mouseTarget} />
        </Canvas>
      </div>
    </GlobeErrorBoundary>
  );
}
