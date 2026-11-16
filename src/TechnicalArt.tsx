import { useId, useRef } from "react";
import { motion, useInView, useScroll, useTransform } from "motion/react";

const point = (x: number, y: number, z = 0) => [
  330 + (x - y) * 0.92,
  356 + (x + y) * 0.46 - z,
];
const path = (points: number[][], close = false) =>
  points.map((p, i) => `${i ? "L" : "M"}${p.join(" ")}`).join(" ") +
  (close ? "Z" : "");
const plane = (x: number, y: number, w: number, d: number, z = 0) =>
  path(
    [
      point(x, y, z),
      point(x + w, y, z),
      point(x + w, y + d, z),
      point(x, y + d, z),
    ],
    true,
  );

export function ProcessorArt({ reduced = false }: { reduced?: boolean }) {
  const ref = useRef<HTMLDivElement>(null);
  const active = useInView(ref, { margin: "30px" });
  const { scrollYProgress } = useScroll({
    target: ref,
    offset: ["start end", "end start"],
  });
  const rise = useTransform(scrollYProgress, [0, 1], [18, -28]);
  const draw = useTransform(scrollYProgress, [0, 0.35], [0, 1]);
  const gradient = useId().replaceAll(":", "");
  return (
    <div
      className="processor-art technical-art"
      ref={ref}
      data-active={active && !reduced}
    >
      <svg viewBox="0 0 660 620" fill="none" aria-hidden="true">
        <defs>
          <radialGradient id={gradient}>
            <stop stopColor="#ff5e35" stopOpacity=".08" />
            <stop offset="1" stopColor="#ff5e35" stopOpacity="0" />
          </radialGradient>
        </defs>
        <ellipse
          cx="340"
          cy="326"
          rx="280"
          ry="245"
          fill={`url(#${gradient})`}
        />
        <g className="art-grid" stroke="#25282a" strokeWidth=".65">
          {Array.from({ length: 9 }, (_, i) => (
            <g key={i}>
              <path
                d={path([
                  point(-180, -180 + i * 45, -10),
                  point(180, -180 + i * 45, -10),
                ])}
              />
              <path
                d={path([
                  point(-180 + i * 45, -180, -10),
                  point(-180 + i * 45, 180, -10),
                ])}
              />
            </g>
          ))}
        </g>
        <g stroke="#596063" strokeWidth=".8" fill="#101214">
          <path d={plane(-139, -139, 278, 278, -12)} />
          <motion.path
            d={plane(-139, -139, 278, 278, 0)}
            initial={reduced ? false : { pathLength: 0 }}
            whileInView={{ pathLength: 1 }}
            viewport={{ once: true }}
            transition={{ duration: 1.8, ease: "easeInOut" }}
          />
          {[
            [-139, -139],
            [139, -139],
            [139, 139],
            [-139, 139],
          ].map(([x, y], i) => (
            <path key={i} d={path([point(x, y, -12), point(x, y, 0)])} />
          ))}
        </g>
        <g stroke="#343b3e" strokeWidth=".8">
          {Array.from({ length: 8 }, (_, i) => {
            const t = -105 + i * 30;
            return (
              <g key={i}>
                <path
                  d={path([
                    point(-130, t, 1),
                    point(-96, t, 1),
                    point(-82, t + 12, 1),
                    point(-60, t + 12, 1),
                  ])}
                />
                <path
                  d={path([
                    point(130, t, 1),
                    point(104, t, 1),
                    point(88, t - 12, 1),
                    point(62, t - 12, 1),
                  ])}
                />
                <path
                  d={path([
                    point(t, -130, 1),
                    point(t, -105, 1),
                    point(t + 14, -90, 1),
                    point(t + 14, -60, 1),
                  ])}
                />
                <path
                  d={path([
                    point(t, 130, 1),
                    point(t, 109, 1),
                    point(t - 14, 93, 1),
                    point(t - 14, 60, 1),
                  ])}
                />
              </g>
            );
          })}
        </g>
        <g stroke="#797f80" strokeWidth=".8">
          {Array.from({ length: 12 }, (_, i) => {
            const t = -50 + i * 9;
            return (
              <g key={i}>
                <path d={path([point(t, -62, 5), point(t, -75, 5)])} />
                <path d={path([point(t, 62, 5), point(t, 75, 5)])} />
                <path d={path([point(-62, t, 5), point(-75, t, 5)])} />
                <path d={path([point(62, t, 5), point(75, t, 5)])} />
              </g>
            );
          })}
        </g>
        <g stroke="#62696b" fill="#141719" strokeWidth=".8">
          {[
            [-117, -110],
            [-117, -61],
            [-117, 67],
            [81, -118],
            [75, 96],
            [105, 58],
          ].map(([x, y], i) => (
            <g key={i}>
              <path d={plane(x, y, 20, 30, 4)} />
              <path d={plane(x, y, 20, 30, 8)} />
            </g>
          ))}
        </g>
        <motion.g style={{ y: reduced ? 0 : rise }}>
          <g stroke="#c3c8c7" strokeWidth=".85" fill="#131617">
            <path d={plane(-62, -62, 124, 124, 10)} />
            <path d={plane(-62, -62, 124, 124, 28)} />
            {[
              [-62, -62],
              [62, -62],
              [62, 62],
              [-62, 62],
            ].map(([x, y], i) => (
              <path key={i} d={path([point(x, y, 10), point(x, y, 28)])} />
            ))}
          </g>
          <g stroke="#363e40" strokeWidth=".7">
            {Array.from({ length: 7 }, (_, i) => (
              <g key={i}>
                <path
                  d={path([
                    point(-49 + i * 16, -49, 29),
                    point(-49 + i * 16, 49, 29),
                  ])}
                />
                <path
                  d={path([
                    point(-49, -49 + i * 16, 29),
                    point(49, -49 + i * 16, 29),
                  ])}
                />
              </g>
            ))}
          </g>
          <motion.path
            d={plane(-49, -49, 98, 98, 30)}
            stroke="#ff643d"
            strokeWidth="1.4"
            initial={reduced ? false : { pathLength: 0 }}
            whileInView={{ pathLength: 1 }}
            viewport={{ once: true }}
            transition={{ duration: 1.5, delay: 0.2, ease: "easeInOut" }}
          />
          <path
            d={plane(-23, -23, 46, 46, 31)}
            fill="#ff5e3514"
            stroke="#ff643d"
          />
          <g stroke="#5b6567" strokeWidth=".7">
            {[74, 113, 152].map((z, i) => (
              <g key={z} opacity={1 - i * 0.2}>
                <path d={plane(-62, -62, 124, 124, z)} />
                {[-62, 0, 62].map((x) => (
                  <path key={x} d={path([point(x, -62, z), point(x, 62, z)])} />
                ))}
                {[-62, 0, 62].map((y) => (
                  <path key={y} d={path([point(-62, y, z), point(62, y, z)])} />
                ))}
              </g>
            ))}
          </g>
          <g stroke="#ff643d" strokeWidth="1.15">
            {[
              [-31, -31],
              [31, -31],
              [31, 31],
              [-31, 31],
            ].map(([x, y], i) => (
              <motion.path
                key={i}
                d={path([point(x, y, 31), point(x, y, 152)])}
                style={{ pathLength: reduced ? 1 : draw }}
                opacity=".65"
              />
            ))}
          </g>
          <g fill="#ff643d">
            {[
              [-31, -31],
              [31, -31],
              [31, 31],
              [-31, 31],
            ].map(([x, y], i) => {
              const p = point(x, y, 152);
              return <circle key={i} cx={p[0]} cy={p[1]} r="2.1" />;
            })}
          </g>
        </motion.g>
        <g stroke="#ff643d" strokeWidth="1.2">
          <path className="signal-trace" d="M23 341H83L174 386 242 352" />
          <path
            className="signal-trace trace-delay"
            d="m416 385 83 42h79l51-26"
          />
          <path className="signal-trace trace-slow" d="m332 486 67 34h133" />
        </g>
        <g className="diagram-guides" stroke="#4b5153" strokeWidth=".7">
          <path d="M78 132h99l56 28" />
          <path d="M426 192h72l29-30h65" />
          <path d="M67 484h76l55-28" />
        </g>
        <g className="diagram-type" fill="#888f90">
          <text x="76" y="119">
            GENERAL CAPABILITY
          </text>
          <text x="529" y="149">
            ADAPTATION
          </text>
          <text x="66" y="505">
            WORKLOAD SIGNALS
          </text>
          <text x="430" y="544" fill="#ff754f">
            YOUR MODEL / YOUR VERSION
          </text>
        </g>
        <g stroke="#797f80" strokeWidth=".7">
          <path d="M40 74h10m-5-5v10M606 544h10m-5-5v10M576 70h10m-5-5v10" />
        </g>
      </svg>
      <div className="art-caption">
        <span>01—∞</span>
        <span>FROM GENERAL CAPABILITY TO YOUR INTELLIGENCE</span>
      </div>
    </div>
  );
}

export function AdaptationArt({
  progress = 0,
  reduced = false,
}: {
  progress?: number;
  reduced?: boolean;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const active = useInView(ref);
  return (
    <div ref={ref} className="adaptation-art technical-art" data-active={active && !reduced}>
      <svg viewBox="0 0 600 580" fill="none" aria-hidden="true">
        <g stroke="#252c2e" strokeWidth=".8">
          {Array.from({ length: 7 }, (_, i) => (
            <path key={i} d={`M${78 + i * 72} 66V498M57 ${80 + i * 66}H550`} />
          ))}
        </g>
        <g
          className="network-lines"
          stroke="#515d60"
          strokeWidth=".7"
          opacity={progress > 1 ? 0.25 : 0.7}
        >
          {Array.from({ length: 6 }, (_, i) =>
            Array.from({ length: 6 }, (_, j) => (
              <path
                key={`${i}-${j}`}
                d={`M120 ${144 + i * 42} 273 ${144 + j * 42} 438 ${144 + i * 42}`}
              />
            )),
          )}
        </g>
        <g stroke="#b8bfc0" fill="#101315">
          {[120, 273, 438].map((x, j) =>
            Array.from({ length: 6 }, (_, i) => (
              <rect
                key={`${j}-${i}`}
                x={x - 8}
                y={136 + i * 42}
                width="16"
                height="16"
                rx="1"
                opacity={progress > 1 && j !== 1 ? 0.35 : 0.9}
              />
            )),
          )}
        </g>
        <g stroke="#ff6b43" strokeWidth="1.3">
          {[1, 2, 4].map((i, j) => (
            <g key={i}>
              <path
                className="network-route"
                d={`M120 ${144 + i * 42} 273 ${144 + (j + 1) * 42} 438 ${144 + i * 42}`}
                style={{ opacity: progress === 0 ? 0.4 : 1 }}
              />
              <path
                className="signal-trace"
                style={{ animationDelay: `${j * -1.8}s` }}
                d={`M120 ${144 + i * 42} 273 ${144 + (j + 1) * 42} 438 ${144 + i * 42}`}
              />
            </g>
          ))}
        </g>
        <g className={`network-focus focus-${progress}`}>
          <rect
            x="241"
            y="166"
            width="64"
            height="148"
            rx="5"
            fill="#131719"
            stroke="#ff6b43"
          />
          <path
            d="M251 190h44m-44 24h44m-44 24h44m-44 24h44m-44 24h44"
            stroke="#ff6b43"
            strokeOpacity=".55"
          />
          <path d="M273 149v-24m0 206v25" stroke="#ff6b43" />
          <circle cx="273" cy="122" r="3" fill="#ff6b43" />
        </g>
        <path
          d="M120 405v26h318v-26M273 431v39"
          stroke="#495457"
          strokeWidth=".8"
        />
        <rect
          x="207"
          y="471"
          width="132"
          height="36"
          fill="#141819"
          stroke={progress > 1 ? "#ff6b43" : "#596568"}
        />
        <g className="diagram-type" fill="#869295">
          <text x="97" y="104">
            INPUTS
          </text>
          <text x="233" y="89">
            ADAPTATION
          </text>
          <text x="408" y="104">
            OUTPUTS
          </text>
          <text x="232" y="493" fill={progress > 1 ? "#ff805e" : "#c7cecd"}>
            WORKLOAD / V03
          </text>
          <text x="210" y="547">
            QUALITY REMAINS THE BAR
          </text>
        </g>
      </svg>
      <div className="art-caption">
        <span>0{progress + 1} / 03</span>
        <span>
          {
            ["GENERAL CAPABILITY", "WORKLOAD ADAPTATION", "A VERSION YOU OWN"][
              progress
            ]
          }
        </span>
      </div>
    </div>
  );
}

export function ModelDrawing({
  type = "model",
}: {
  type?: "model" | "host" | "privacy";
}) {
  const ref = useRef<SVGSVGElement>(null);
  const active = useInView(ref);
  return (
    <svg
      ref={ref}
      data-active={active}
      className="model-drawing"
      viewBox="0 0 260 180"
      fill="none"
      aria-hidden="true"
    >
      {type === "host" ? (
        <g stroke="#788386" strokeWidth="1">
          <path d="m47 52 79-36 88 40-80 39-87-43Zm0 0v77l87 40 80-41V56M134 95v74" />
          <path d="m47 79 87 42 80-39M47 105l87 41 80-39" />
          <path
            className="signal-trace"
            stroke="#ff6b43"
            d="m47 79 87 42 80-39"
          />
          <path d="m152 111 39-19m-39 45 39-19" stroke="#ff6b43" />
        </g>
      ) : type === "privacy" ? (
        <g stroke="#869194" strokeWidth="1">
          <path d="m130 16 69 29v49c0 41-69 70-69 70S61 135 61 94V45l69-29Z" />
          <path
            d="m130 30 56 24v38c0 30-56 58-56 58S74 122 74 92V54l56-24Z"
            stroke="#424d50"
          />
          <rect x="105" y="76" width="50" height="39" rx="3" stroke="#ff6b43" />
          <path d="M115 76V64a15 15 0 0 1 30 0v12m-15 14v11" stroke="#ff6b43" />
        </g>
      ) : (
        <g stroke="#879295" strokeWidth="1">
          {[0, 24, 48].map((y, i) => (
            <g key={y} transform={`translate(0 ${y})`}>
              <path
                d="m53 55 76-35 79 36-77 36-78-37Z"
                fill="#111517"
                stroke={i === 0 ? "#ff6b43" : "#596468"}
              />
              <path d="M53 55v14l78 37 77-36V56M131 92v14" />
            </g>
          ))}
          <path d="m108 56 20-10 23 10-22 11-21-11Z" stroke="#ff6b43" />
        </g>
      )}
    </svg>
  );
}
