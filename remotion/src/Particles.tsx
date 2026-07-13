import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';

// Partículas de luz flutuando devagar (pó dourado / vagalumes), por cima
// das cenas e por baixo das legendas. Determinístico: o mesmo vídeo rende
// sempre igual. Ajuste QUANTIDADE/OPACIDADE aqui se quiser mais ou menos.

const QUANTIDADE = 16;
const OPACIDADE_MAX = 0.5;

// Pseudo-aleatório estável a partir de um número (sem Math.random, que
// mudaria a cada render e quebraria a renderização por frames).
const rnd = (i: number, salt: number) => {
  const x = Math.sin(i * 127.1 + salt * 311.7) * 43758.5453;
  return x - Math.floor(x);
};

export const Particles: React.FC = () => {
  const frame = useCurrentFrame();
  const {width, height, fps} = useVideoConfig();
  const t = frame / fps;

  const pontos = [];
  for (let i = 0; i < QUANTIDADE; i++) {
    const x0 = rnd(i, 1); // posição horizontal base (0-1)
    const velocidade = 0.012 + rnd(i, 2) * 0.02; // fração da tela por segundo
    const fase = rnd(i, 3) * 100;
    const tamanho = 3 + rnd(i, 4) * 5;

    // Sobe devagar e reaparece embaixo (ciclo contínuo).
    const y = 1.1 - (((t + fase) * velocidade) % 1.2);
    // Balanço lateral suave.
    const x = x0 + Math.sin(t * 0.5 + fase) * 0.025;
    // Pisca lentamente, cada uma no seu ritmo.
    const brilho =
      OPACIDADE_MAX * (0.35 + 0.65 * (0.5 + 0.5 * Math.sin(t * 0.8 + fase * 7)));

    pontos.push(
      <div
        key={i}
        style={{
          position: 'absolute',
          left: x * width,
          top: y * height,
          width: tamanho,
          height: tamanho,
          borderRadius: '50%',
          backgroundColor: 'rgba(255, 244, 214, 0.9)',
          boxShadow: `0 0 ${tamanho * 2.5}px ${tamanho * 0.8}px rgba(255, 234, 170, 0.45)`,
          opacity: brilho,
        }}
      />
    );
  }

  return <AbsoluteFill style={{pointerEvents: 'none'}}>{pontos}</AbsoluteFill>;
};
