import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';

// Grão grunge com "posterize time" (estilo After Effects): a textura e o
// wiggle só atualizam FPS_TEXTURA vezes por segundo (padrão 12), em
// degraus — o flicker de animação feita à mão, on twos/threes.
// Duas camadas: manchas grossas (grunge) + grão fino (pincelado).
//
// Ajustes rápidos:
//   opacity     intensidade geral (0.3 = presente; 0.15 = sutil)
//   fpsTextura  posterize time (12 = pedido do Daniel)
//   wigglePx    amplitude do tremor da textura, em pixels

const rnd = (s: number) => {
  const x = Math.sin(s * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};

export const Grain: React.FC<{
  opacity?: number;
  fpsTextura?: number;
  wigglePx?: number;
}> = ({opacity = 0.3, fpsTextura = 12, wigglePx = 10}) => {
  const frame = useCurrentFrame();
  const {width, height, fps} = useVideoConfig();

  // posterizeTime(fpsTextura): o "passo" só avança 12x por segundo.
  const passo = Math.floor((frame * fpsTextura) / fps);
  const seed = (passo * 7) % 997;

  // wiggle temporizado no MESMO passo (salta junto com a textura).
  const wx = (rnd(passo) - 0.5) * 2 * wigglePx;
  const wy = (rnd(passo + 57) - 0.5) * 2 * wigglePx;
  const rot = (rnd(passo + 113) - 0.5) * 0.8; // graus

  const w = Math.max(Math.round(width / 2), 2);
  const h = Math.max(Math.round(height / 2), 2);

  return (
    <AbsoluteFill style={{pointerEvents: 'none', overflow: 'hidden'}}>
      <div
        style={{
          position: 'absolute',
          // Sobra nas bordas para o wiggle nunca mostrar o limite.
          inset: -Math.ceil(wigglePx + 8),
          transform: `translate(${wx}px, ${wy}px) rotate(${rot}deg)`,
          mixBlendMode: 'overlay',
          opacity,
        }}
      >
        <svg
          width="100%"
          height="100%"
          viewBox={`0 0 ${w} ${h}`}
          preserveAspectRatio="none"
        >
          {/* Camada 1: manchas grossas — o "grunge" (sujeira de pintura) */}
          <filter id="grunge-manchas">
            <feTurbulence
              type="fractalNoise"
              baseFrequency="0.055"
              numOctaves={3}
              seed={seed}
              stitchTiles="stitch"
            />
            <feColorMatrix type="saturate" values="0" />
            {/* aumenta o contraste: vira mancha, não névoa */}
            <feComponentTransfer>
              <feFuncR type="gamma" amplitude="1" exponent="2.2" offset="0" />
              <feFuncG type="gamma" amplitude="1" exponent="2.2" offset="0" />
              <feFuncB type="gamma" amplitude="1" exponent="2.2" offset="0" />
            </feComponentTransfer>
          </filter>
          {/* Camada 2: grão fino — a textura de pincel/papel */}
          <filter id="grunge-grao">
            <feTurbulence
              type="fractalNoise"
              baseFrequency="0.9"
              numOctaves={2}
              seed={seed + 31}
              stitchTiles="stitch"
            />
            <feColorMatrix type="saturate" values="0" />
          </filter>
          <rect width={w} height={h} filter="url(#grunge-manchas)" opacity={0.9} />
          <rect width={w} height={h} filter="url(#grunge-grao)" opacity={0.75} />
        </svg>
      </div>
    </AbsoluteFill>
  );
};
