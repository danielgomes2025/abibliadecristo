import React from 'react';
import {
  AbsoluteFill,
  Img,
  interpolate,
  Loop,
  OffthreadVideo,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {Scene} from './types';

const cover: React.CSSProperties = {
  position: 'absolute',
  top: 0,
  left: 0,
  width: '100%',
  height: '100%',
  objectFit: 'cover',
};

export const SceneLayer: React.FC<{
  scene: Scene;
  durationInFrames: number;
  index: number;
  fadeInFrames?: number;
}> = ({scene, durationInFrames, index, fadeInFrames = 0}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  // Transição: a cena entra num fade suave por cima da anterior.
  const opacity =
    fadeInFrames > 0
      ? interpolate(frame, [0, fadeInFrames], [0, 1], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        })
      : 1;

  // Clipe animado (se você tiver gerado um) tem prioridade sobre a imagem.
  if (scene.clip) {
    const clipFrames = scene.clipDuration
      ? Math.max(Math.round(scene.clipDuration * fps), 1)
      : durationInFrames;
    return (
      <AbsoluteFill style={{opacity}}>
        <Loop durationInFrames={clipFrames} layout="none">
          <OffthreadVideo src={staticFile(scene.clip)} muted style={cover} />
        </Loop>
      </AbsoluteFill>
    );
  }

  // Movimento de câmera nas imagens, alternando a direção a cada cena:
  // zoom com deriva diagonal + rotação sutil + uma "respiração" contínua
  // (oscilação lenta) para a imagem nunca ficar parada de verdade.
  const progresso = frame / Math.max(durationInFrames, 1);
  const t = frame / fps; // segundos dentro da cena
  const modo = index % 4;

  let scale: number;
  let panX: number;
  let panY: number;
  let rotate: number;
  if (modo === 0) {
    // aproxima devagar, subindo um pouco
    scale = interpolate(progresso, [0, 1], [1.08, 1.22]);
    panX = interpolate(progresso, [0, 1], [0.5, -0.8]);
    panY = interpolate(progresso, [0, 1], [1.0, -1.2]);
    rotate = interpolate(progresso, [0, 1], [0, 0.6]);
  } else if (modo === 1) {
    // afasta devagar, descendo um pouco
    scale = interpolate(progresso, [0, 1], [1.22, 1.08]);
    panX = interpolate(progresso, [0, 1], [-0.6, 0.6]);
    panY = interpolate(progresso, [0, 1], [-1.0, 0.8]);
    rotate = interpolate(progresso, [0, 1], [0.5, -0.2]);
  } else if (modo === 2) {
    // desliza da esquerda para a direita, aproximando de leve
    scale = interpolate(progresso, [0, 1], [1.12, 1.2]);
    panX = interpolate(progresso, [0, 1], [-2.0, 2.0]);
    panY = interpolate(progresso, [0, 1], [0.4, -0.4]);
    rotate = interpolate(progresso, [0, 1], [-0.4, 0.3]);
  } else {
    // desliza da direita para a esquerda, afastando de leve
    scale = interpolate(progresso, [0, 1], [1.2, 1.1]);
    panX = interpolate(progresso, [0, 1], [2.0, -2.0]);
    panY = interpolate(progresso, [0, 1], [-0.4, 0.6]);
    rotate = interpolate(progresso, [0, 1], [0.3, -0.4]);
  }

  // Respiração: oscilação lenta e minúscula somada ao movimento principal.
  const respira = Math.sin(t * 0.9 + index * 2.1) * 0.006;
  const balanca = Math.sin(t * 0.6 + index * 1.3) * 0.25;

  return (
    <AbsoluteFill style={{overflow: 'hidden', opacity}}>
      {scene.image ? (
        <Img
          src={staticFile(scene.image)}
          style={{
            ...cover,
            transform:
              `scale(${scale + respira}) ` +
              `translate(${panX + balanca * 0.3}%, ${panY + balanca}%) ` +
              `rotate(${rotate}deg)`,
          }}
        />
      ) : null}
    </AbsoluteFill>
  );
};
