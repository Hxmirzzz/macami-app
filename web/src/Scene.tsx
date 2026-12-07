import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { usePlayer } from "./player";

export const reducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function heartGeometry() {
  const s = new THREE.Shape();
  s.moveTo(0, -0.9);
  s.bezierCurveTo(-1.6, 0.2, -0.9, 1.3, 0, 0.45);
  s.bezierCurveTo(0.9, 1.3, 1.6, 0.2, 0, -0.9);
  const g = new THREE.ExtrudeGeometry(s, { depth: 0.2, bevelEnabled: true, bevelSize: 0.16, bevelThickness: 0.34, bevelSegments: 16, curveSegments: 64 });
  g.center();
  return g;
}

function PulsingHeart() {
  const { level } = usePlayer();
  const group = useRef<THREE.Group>(null);
  const geometry = useMemo(heartGeometry, []);
  useFrame((state) => {
    const g = group.current;
    if (!g) return;
    const t = reducedMotion() ? 0 : state.clock.elapsedTime;
    const beat = Math.pow(Math.max(0, Math.sin(t * 2.4)), 8) * 0.07 + level.current * 0.25;
    g.scale.setScalar(1 + beat);
    g.rotation.y = Math.sin(t * 0.7) * 0.55;
    g.position.y = Math.sin(t * 1.1) * 0.07;
  });
  return (
    <group ref={group}>
      <mesh geometry={geometry}>
        <meshPhysicalMaterial color="#ee5d8c" roughness={0.22} clearcoat={1} clearcoatRoughness={0.1} />
      </mesh>
    </group>
  );
}

export function Heart3D() {
  return (
    <div className="heart3d" aria-hidden="true">
      <Canvas camera={{ position: [0, 0, 4.2], fov: 40 }} dpr={[1, 2]}>
        <ambientLight intensity={0.8} />
        <directionalLight position={[-3, 4, 4]} intensity={2.4} />
        <pointLight position={[-4, -1, 3]} intensity={25} color="#ffd1df" />
        <PulsingHeart />
      </Canvas>
    </div>
  );
}

function useCover(url: string | null) {
  const [texture, setTexture] = useState<THREE.Texture | null>(null);
  useEffect(() => {
    setTexture(null);
    if (!url) return;
    let alive = true;
    new THREE.TextureLoader().load(url, (t) => {
      t.colorSpace = THREE.SRGBColorSpace;
      if (alive) setTexture(t);
    });
    return () => {
      alive = false;
    };
  }, [url]);
  return texture;
}

function Disc({ cover }: { cover: string | null }) {
  const { playing, time, level } = usePlayer();
  const group = useRef<THREE.Group>(null);
  const spin = useRef<THREE.Group>(null);
  const texture = useCover(cover);
  const { viewport } = useThree();
  const last = useRef(time);

  useFrame((state, delta) => {
    if (!spin.current || !group.current) return;
    if (playing && !reducedMotion()) spin.current.rotation.z -= delta * 1.8;
    else spin.current.rotation.z -= (time - last.current) * 1.8; // gira al arrastrar
    last.current = time;
    group.current.rotation.x = -0.35 + state.pointer.y * 0.12;
    group.current.rotation.y = state.pointer.x * 0.25;
    group.current.scale.setScalar(Math.min(1, viewport.width / 4.6) * (1 + level.current * 0.05));
  });

  return (
    <group ref={group}>
      <group ref={spin}>
        <mesh rotation={[Math.PI / 2, 0, 0]}>
          <cylinderGeometry args={[2, 2, 0.12, 96]} />
          <meshStandardMaterial color="#d94f7e" roughness={0.3} metalness={0.35} />
        </mesh>
        {[1.85, 1.65, 1.45, 1.25].map((r) => (
          <mesh key={r} position={[0, 0, 0.065]}>
            <ringGeometry args={[r, r + 0.02, 96]} />
            <meshStandardMaterial color="#ffc2d4" metalness={0.5} roughness={0.25} />
          </mesh>
        ))}
        <mesh position={[0, 0, 0.07]}>
          <circleGeometry args={[0.95, 64]} />
          {texture ? (
            <meshBasicMaterial key="cover" map={texture} toneMapped={false} />
          ) : (
            <meshBasicMaterial key="plain" color="#ffe3eb" />
          )}
        </mesh>
        <mesh position={[0, 0, 0.08]}>
          <circleGeometry args={[0.08, 24]} />
          <meshBasicMaterial color="#ffffff" />
        </mesh>
      </group>
    </group>
  );
}

export function Vinyl({ cover }: { cover: string | null }) {
  const { time, seek } = usePlayer();
  const drag = useRef<{ x: number; t: number } | null>(null);
  return (
    <div
      className="vinyl"
      title="Arrastra para adelantar o retroceder"
      onPointerDown={(e) => {
        drag.current = { x: e.clientX, t: time };
        e.currentTarget.setPointerCapture(e.pointerId);
      }}
      onPointerMove={(e) => drag.current && seek(drag.current.t + (e.clientX - drag.current.x) / 12)}
      onPointerUp={() => (drag.current = null)}
      onPointerCancel={() => (drag.current = null)}
    >
      <Canvas camera={{ position: [0, 0, 5], fov: 50 }} dpr={[1, 2]}>
        <ambientLight intensity={0.9} />
        <pointLight position={[3, 3, 4]} intensity={50} />
        <pointLight position={[-4, -2, 3]} intensity={25} color="#ff6f91" />
        <Disc cover={cover} />
      </Canvas>
    </div>
  );
}
