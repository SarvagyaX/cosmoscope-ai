import { useMemo, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Html, Line, OrbitControls, Stars } from "@react-three/drei";
import * as THREE from "three";
import { CanvasErrorBoundary } from "./CanvasErrorBoundary";
import type { ExoplanetRecord } from "../types/api";

interface PlanetSystem3DProps {
  systemPlanets: ExoplanetRecord[];
  selectedPlanetName?: string;
  onSelectPlanet?: (planet: ExoplanetRecord) => void;
}

function starColorFromTeff(teff?: number | null): string {
  if (!teff) return "#fbbf24";
  if (teff >= 7500) return "#93c5fd";
  if (teff >= 6000) return "#f8fafc";
  if (teff >= 5000) return "#fde047";
  if (teff >= 3700) return "#fb923c";
  return "#f87171";
}

function planetColor(pl: ExoplanetRecord): string {
  const teq = pl.pl_eqt ?? 300;
  const rade = pl.pl_rade ?? 1.5;
  if (teq > 1000) return "#f97316";
  if (rade > 6) return "#a78bfa";
  if (teq >= 220 && teq <= 330 && rade <= 2.2) return "#38bdf8";
  return "#94a3b8";
}

interface OrbitingPlanetProps {
  planet: ExoplanetRecord;
  orbitRadius: number;
  visualRadius: number;
  angularSpeed: number;
  initialAngle: number;
  selected: boolean;
  showLabels: boolean;
  onSelect: () => void;
}

function OrbitingPlanet({
  planet,
  orbitRadius,
  visualRadius,
  angularSpeed,
  initialAngle,
  selected,
  showLabels,
  onSelect,
}: OrbitingPlanetProps) {
  const groupRef = useRef<THREE.Group>(null);
  const angleRef = useRef(initialAngle);

  useFrame((_, delta) => {
    angleRef.current += delta * angularSpeed;
    if (groupRef.current) {
      groupRef.current.position.x = Math.cos(angleRef.current) * orbitRadius;
      groupRef.current.position.z = Math.sin(angleRef.current) * orbitRadius;
    }
  });

  const ringPoints = useMemo(() => {
    const pts: [number, number, number][] = [];
    const segs = 72;
    for (let i = 0; i <= segs; i++) {
      const a = (i / segs) * Math.PI * 2;
      pts.push([Math.cos(a) * orbitRadius, 0, Math.sin(a) * orbitRadius]);
    }
    return pts;
  }, [orbitRadius]);

  const color = planetColor(planet);

  return (
    <>
      <Line
        points={ringPoints}
        color={selected ? "#38bdf8" : "#334155"}
        lineWidth={selected ? 1.8 : 0.9}
        transparent
        opacity={selected ? 0.85 : 0.5}
      />
      <group
        ref={groupRef}
        position={[
          Math.cos(initialAngle) * orbitRadius,
          0,
          Math.sin(initialAngle) * orbitRadius,
        ]}
      >
        <mesh
          onClick={(e) => {
            e.stopPropagation();
            onSelect();
          }}
        >
          <sphereGeometry args={[visualRadius, 24, 24]} />
          <meshStandardMaterial
            color={color}
            emissive={selected ? color : "#000000"}
            emissiveIntensity={selected ? 0.55 : 0.1}
            roughness={0.55}
          />
        </mesh>
        {selected && (
          <mesh rotation={[Math.PI / 2, 0, 0]}>
            <ringGeometry args={[visualRadius * 1.35, visualRadius * 1.55, 32]} />
            <meshBasicMaterial color="#38bdf8" side={THREE.DoubleSide} />
          </mesh>
        )}
        {(showLabels || selected) && (
          <Html distanceFactor={14} position={[0, visualRadius + 0.35, 0]} center>
            <button
              type="button"
              onClick={onSelect}
              className={`px-2 py-0.5 rounded text-[11px] font-mono whitespace-nowrap border transition ${
                selected
                  ? "bg-cyan-950/90 text-cyan-200 border-cyan-400"
                  : "bg-slate-950/80 text-slate-300 border-slate-700 hover:border-cyan-500"
              }`}
            >
              {planet.pl_name}
            </button>
          </Html>
        )}
      </group>
    </>
  );
}

export function PlanetSystem3D({
  systemPlanets,
  selectedPlanetName,
  onSelectPlanet,
}: PlanetSystem3DProps) {
  const [showLabels, setShowLabels] = useState(true);
  const [paused, setPaused] = useState(false);

  const sorted = useMemo(() => {
    return [...systemPlanets].sort((a, b) => (a.pl_orbper ?? 9999) - (b.pl_orbper ?? 9999));
  }, [systemPlanets]);

  const starTeff = sorted[0]?.st_teff;
  const starColor = starColorFromTeff(starTeff);

  return (
    <div className="relative rounded-xl border border-slate-800 bg-[#040711] overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 border-b border-slate-800/80 bg-slate-950/70 text-xs">
        <div className="flex items-center gap-2 text-slate-300">
          <span className="font-semibold text-cyan-300">3D Planetary System Model:</span>
          <span>{sorted[0]?.hostname || "Host Star"}</span>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setPaused((p) => !p)}
            className="px-2.5 py-1 rounded border border-slate-700 hover:border-cyan-500 text-slate-200"
          >
            {paused ? "Resume Orbits" : "Pause Orbits"}
          </button>
          <button
            type="button"
            onClick={() => setShowLabels((l) => !l)}
            className="px-2.5 py-1 rounded border border-slate-700 hover:border-cyan-500 text-slate-200"
          >
            {showLabels ? "Hide Labels" : "Show Labels"}
          </button>
        </div>
      </div>

      <div className="h-[360px] w-full">
        <CanvasErrorBoundary fallbackTitle="3D Planetary System WebGL Context Unavailable">
          <Canvas camera={{ position: [0, 8, 13], fov: 45 }}>
          <color attach="background" args={["#040711"]} />
          <ambientLight intensity={0.4} />
          <pointLight position={[0, 0, 0]} intensity={2.4} color={starColor} />
          <Stars radius={60} depth={30} count={1400} factor={2.2} fade />

          {/* Central Host Star */}
          <mesh>
            <sphereGeometry args={[0.9, 32, 32]} />
            <meshStandardMaterial
              color={starColor}
              emissive={starColor}
              emissiveIntensity={1.4}
            />
          </mesh>

          {sorted.map((pl, idx) => {
            const sma = pl.pl_orbsmax ?? (pl.pl_orbper ? Math.pow(pl.pl_orbper / 365.25, 2 / 3) : idx + 1);
            const orbitRadius = 2.4 + Math.log10(1 + sma * 12) * 3.8 + idx * 0.55;
            const visualRadius = Math.max(0.18, Math.min(0.62, 0.16 + Math.sqrt(pl.pl_rade ?? 1.2) * 0.12));
            const speed = paused ? 0 : 0.65 / Math.sqrt(orbitRadius);
            return (
              <OrbitingPlanet
                key={pl.pl_name}
                planet={pl}
                orbitRadius={orbitRadius}
                visualRadius={visualRadius}
                angularSpeed={speed}
                initialAngle={(idx * 2.1) % (Math.PI * 2)}
                selected={pl.pl_name === selectedPlanetName}
                showLabels={showLabels}
                onSelect={() => onSelectPlanet?.(pl)}
              />
            );
          })}

          <OrbitControls enablePan enableZoom minDistance={4} maxDistance={36} />
        </Canvas>
        </CanvasErrorBoundary>
      </div>

      <div className="px-4 py-2 bg-amber-950/20 border-t border-amber-500/20 text-[11px] text-amber-200/90">
        Scale Notice: Planet radii, orbital separations, and angular speeds are normalized for visual
        inspection. This is a schematic representation from archival orbital parameters, not a direct
        resolved image.
      </div>
    </div>
  );
}
