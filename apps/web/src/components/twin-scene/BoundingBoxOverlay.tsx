interface BoundingBox {
  label: string;
  confidence: number;
  x: number;
  y: number;
  width: number;
  height: number;
}

/**
 * Renders boxes from the CV stub endpoint (routers/cv.py -> mock_detect) in
 * normalized [0,1] frame coordinates. Not a 3D scene component — this
 * overlays a 2D camera frame (see the twin detail page's Vision tab) — but
 * lives alongside the other twin-scene overlays since it's the same
 * "overlay driven by a backend contract" pattern as HeatmapOverlay.
 */
export function BoundingBoxOverlay({ boxes }: { boxes: BoundingBox[] }) {
  return (
    <div className="absolute inset-0">
      {boxes.map((box, i) => (
        <div
          key={i}
          className="absolute rounded-sm border-2 border-accent/80"
          style={{
            left: `${box.x * 100}%`,
            top: `${box.y * 100}%`,
            width: `${box.width * 100}%`,
            height: `${box.height * 100}%`,
          }}
        >
          <span className="telemetry absolute -top-5 left-0 whitespace-nowrap rounded bg-background/80 px-1 text-[10px] text-accent">
            {box.label} {(box.confidence * 100).toFixed(0)}%
          </span>
        </div>
      ))}
    </div>
  );
}
