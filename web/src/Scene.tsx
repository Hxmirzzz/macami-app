import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { usePlayer } from "./player";

export const reducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const lowEndDevice = () => (navigator.hardwareConcurrency ?? 8) <= 4 || window.innerWidth < 600;

function heartGeometry() {
  const s = new THREE.Shape();
  s.moveTo(0, -0.9);
  s.bezierCurveTo(-1.6, 0.2, -0.9, 1.3, 0, 0.45);
  s.bezierCurveTo(0.9, 1.3, 1.6, 0.2, 0, -0.9);
  const g = new THREE.ExtrudeGeometry(s, { depth: 0.25, bevelEnabled: true, bevelSize: 0.12, bevelThickness: 0.12 });
  g.center();
  return g;
}

function Hearts({ count }: { count: number }) {
  const { level } = usePlayer();
  const mesh = useRef<THREE.InstancedMesh>(null);
  const geometry = useMemo(heartGeometry, []);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const seeds = useMemo(
    () =>
      Array.from({ length: count }, () => ({
        x: (Math.random() - 0.5) * 22,
        y: (Math.random() - 0.5) * 14,
        z: -Math.random() * 10,
        speed: 0.15 + Math.random() * 0.4,
        scale: 0.08 + Math.random() * 0.2,
        phase: Math.random() * Math.PI * 2,
      })),
    [count],
  );
  const frames = useRef({ n: 0, t: 0 });

  useEffect(() => {
    const color = new THREE.Color();
    seeds.forEach((_, i) => mesh.current?.setColorAt(i, color.setHSL(0.93 + Math.random() * 0.1, 0.8, 0.65)));
    if (mesh.current?.instanceColor) mesh.current.instanceColor.needsUpdate = true;
  }, [seeds]);

  useFrame((state, delta) => {
    const m = mesh.current;
    if (!m) return;
    // Calidad adaptable: si el equipo no llega a 40 FPS, dibuja la mitad.
    const f = frames.current;
    f.n += 1;
    f.t += delta;
    if (f.t > 3) {
      if (f.n / f.t < 40 && m.count > 20) m.count = Math.floor(m.count / 2);
      f.n = 0;
      f.t = 0;
    }
    const t = reducedMotion() ? 0 : state.clock.elapsedTime;
    const beat = 1 + level.current * 1.4;
    seeds.forEach((s, i) => {
      const y = ((s.y + t * s.speed + 7) % 14) - 7;
      dummy.position.set(s.x + Math.sin(t * 0.3 + s.phase) * 0.4, y, s.z);
      dummy.rotation.set(0, Math.sin(t * 0.6 + s.phase) * 0.8, Math.sin(t * 0.4 + s.phase) * 0.2);
      dummy.scale.setScalar(s.scale * beat);
      dummy.updateMatrix();
      m.setMatrixAt(i, dummy.matrix);
    });
    m.instanceMatrix.needsUpdate = true;
    if (!reducedMotion()) {
      state.camera.position.x += (state.pointer.x * 0.8 - state.camera.position.x) * 0.03;
      state.camera.position.y += (state.pointer.y * 0.5 - state.camera.position.y) * 0.03;
      state.camera.lookAt(0, 0, -4);
    }
  });

  return (
    <instancedMesh ref={mesh} args={[geometry, undefined, count]} frustumCulled={false}>
      <meshStandardMaterial roughness={0.35} metalness={0.2} transparent opacity={0.55} />
    </instancedMesh>
  );
}

export function Background() {
  const count = useMemo(() => (lowEndDevice() ? 45 : 120), []);
  return (
    <div className="background" aria-hidden="true">
      <Canvas camera={{ position: [0, 0, 6], fov: 60 }} dpr={[1, 1.5]} eventSource={document.body} eventPrefix="client">
        <ambientLight intensity={0.8} />
        <pointLight position={[4, 4, 4]} intensity={60} color="#ffb3c6" />
        <pointLight position={[-6, -3, 2]} intensity={40} color="#8a6bff" />
        <Hearts count={count} />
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
          <meshStandardMaterial color="#0d0b10" roughness={0.3} metalness={0.6} />
        </mesh>
        {[1.85, 1.65, 1.45, 1.25].map((r) => (
          <mesh key={r} position={[0, 0, 0.065]}>
            <ringGeometry args={[r, r + 0.02, 96]} />
            <meshStandardMaterial color="#3a3342" metalness={0.8} roughness={0.2} />
          </mesh>
        ))}
        <mesh position={[0, 0, 0.07]}>
          <circleGeometry args={[0.95, 64]} />
          {texture ? (
            <meshBasicMaterial key="cover" map={texture} toneMapped={false} />
          ) : (
            <meshBasicMaterial key="plain" color="#ff6f91" />
          )}
        </mesh>
        <mesh position={[0, 0, 0.08]}>
          <circleGeometry args={[0.08, 24]} />
          <meshBasicMaterial color="#120b16" />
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
