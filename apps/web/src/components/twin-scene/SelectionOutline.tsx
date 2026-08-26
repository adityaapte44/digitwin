import { Outlines } from "@react-three/drei";

export function SelectionOutline({ selected }: { selected: boolean }) {
  if (!selected) return null;
  return <Outlines thickness={3} color="#22d3ee" />;
}
