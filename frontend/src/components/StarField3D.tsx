import { useMemo } from "react";
import { Canvas } from "@react-three/fiber";
import { Html, OrbitControls, Stars } from "@react-three/drei";
import { CanvasErrorBoundary } from "./CanvasErrorBoundary";
import type { GaiaStarRecord } from "../types/api";

interface StarField3DProps {
  stars: GaiaStarRecord[];
  selectedSourceId?: string;
  onSelectStar?: (star: GaiaStarRecord) => void;
}

function starColorFromTempOrBpRp(star: GaiaStarRecord): string {
  const teff = star.teff_gspphot;
  if (teff) {
    if (teff >= 8500) return "#93c5fd";
    if (teff >= 6200) return "#e2e8f0";
    if (teff >= 5000) return "#fde047";
    if (teff >= 3700) return "#fb923c";
    return "#f87171";
  }
  const bprp = star.bp_rp ?? 1.0;
  if (bprp < 0.3) return "#93c5fd";
  if (bprp < 0.8) return "#f8fafc";
  if (bprp < 1.5) return "#fde047";
  return "#fb923c";
}

export function StarField3D({ stars, selectedSourceId, onSelectStar }: StarField3DProps) {
  const validStars = useMemo(() => {
    return stars.filter(
      (s) =>
        s.distance_valid &&
        s.cartesian_x_pc !== null &&
        s.cartesian_y_pc !== null &&
        s.cartesian_z_pc !== null,
    );
  }, [stars]);

  const maxDist = useMemo(() => {
    const vals = validStars.map((s) => s.distance_pc ?? 1);
    return Math.max(10, ...vals);
  }, [validStars]);

  const scaleFactor = 14 / Math.cbrt(maxDist);

  return (
    <div className="rounded-xl border border-slate-800 bg-[#040711] overflow-hidden">
      <div className="flex items-center justify-between px-4 py-2.5 border-b border-slate-800/80 bg-slate-950/70 text-xs">
        <span className="font-semibold text-cyan-300">
          3D Local Neighborhood Star Map ({validStars.length} parallax-validated stars)
        </span>
        <span className="text-slate-400">Drag to orbit · Scroll to zoom · Click star to inspect</span>
      </div>

      <div className="h-[380px] w-full">
        <CanvasErrorBoundary fallbackTitle="3D Gaia Star Field WebGL Context Unavailable">
          <Canvas camera={{ position: [0, 9, 18], fov: 48 }}>
          <color attach="background" args={["#040711"]} />
          <ambientLight intensity={0.7} />
          <Stars radius={70} depth={30} count={1000} factor={2} fade />

          {/* Solar System origin */}
          <mesh position={[0, 0, 0]}>
            <sphereGeometry args={[0.28, 16, 16]} />
            <meshBasicMaterial color="#facc15" />
          </mesh>
          <Html position={[0, 0.55, 0]} center>
            <span className="px-1.5 py-0.5 rounded bg-yellow-950/90 border border-yellow-500/40 text-[10px] font-mono text-yellow-200 whitespace-nowrap">
              Sun (0 pc)
            </span>
          </Html>

          {validStars.map((s) => {
            const x = (s.cartesian_x_pc ?? 0) * scaleFactor * 0.35;
            const y = (s.cartesian_z_pc ?? 0) * scaleFactor * 0.35;
            const z = (s.cartesian_y_pc ?? 0) * scaleFactor * 0.35;
            const isSel = s.source_id === selectedSourceId;
            const mag = s.phot_g_mean_mag ?? 8;
            const radius = Math.max(0.14, Math.min(0.42, 0.44 - mag * 0.02));
            const color = starColorFromTempOrBpRp(s);

            return (
              <group key={s.source_id} position={[x, y, z]}>
                <mesh
                  onClick={(e) => {
                    e.stopPropagation();
                    onSelectStar?.(s);
                  }}
                >
                  <sphereGeometry args={[isSel ? radius * 1.5 : radius, 16, 16]} />
                  <meshStandardMaterial
                    color={color}
                    emissive={color}
                    emissiveIntensity={isSel ? 1.8 : 0.9}
                  />
                </mesh>
                {isSel && (
                  <Html position={[0, radius * 2.2 + 0.25, 0]} center>
                    <div className="px-2 py-0.5 rounded bg-cyan-950/95 border border-cyan-400 text-[11px] font-mono text-cyan-200 whitespace-nowrap">
                      {s.designation} ({s.distance_pc?.toFixed(2)} pc)
                    </div>
                  </Html>
                )}
              </group>
            );
          })}

          <OrbitControls enablePan enableZoom minDistance={3} maxDistance={45} />
        </Canvas>
        </CanvasErrorBoundary>
      </div>

      <div className="px-4 py-2 bg-slate-950/90 border-t border-slate-800 text-[11px] text-slate-400">
        Coordinate Assumption: Heliocentric ICRS Cartesian projection from d = 1000 / parallax (mas)
        for stars with parallax SNR &ge; 5. Represents a bounded local sample, not a full Milky Way
        reconstruction.
      </div>
    </div>
  );
}
