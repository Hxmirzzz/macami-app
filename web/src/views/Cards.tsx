import { Plus } from "lucide-react";
import { motion } from "motion/react";
import { useState } from "react";
import { Header, useApp } from "../ui";
import { Dedications } from "./Dedications";
import { Letters } from "./Letters";

const SECTIONS = { dedication: "Dedicatorias", open_when: "Abrir cuando" } as const;

export function Cards() {
  const { compose, isAdmin } = useApp();
  const [section, setSection] = useState<keyof typeof SECTIONS>("dedication");
  return (
    <>
      <Header
        eyebrow="Escritas con música"
        title="Cartas"
        action={
          isAdmin && (
            <button className="btn primary small" onClick={() => compose(section)}>
              <Plus size={16} /> Nueva
            </button>
          )
        }
      />
      <div className="segmented">
        {(Object.keys(SECTIONS) as (keyof typeof SECTIONS)[]).map((key) => (
          <button key={key} className={key === section ? "on" : ""} aria-pressed={key === section} onClick={() => setSection(key)}>
            {key === section && <motion.i layoutId="segment" />}
            <span>{SECTIONS[key]}</span>
          </button>
        ))}
      </div>
      {section === "dedication" ? <Dedications /> : <Letters />}
    </>
  );
}
