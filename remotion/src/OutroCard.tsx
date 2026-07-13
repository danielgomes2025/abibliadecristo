import React from 'react';
import {
  AbsoluteFill,
  Img,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {Outro} from './types';
import {Theme} from './theme';

// Vinheta final: escurece por cima da última cena, o avatar entra num
// pulinho, nome do canal + frase "curta e siga…" — mesma em todos os
// vídeos. Conteúdo vem do canal.json (via preparar_props.py).

export const OutroCard: React.FC<{outro: Outro; theme: Theme}> = ({
  outro,
  theme,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;

  const fundo = interpolate(frame, [0, Math.round(0.5 * fps)], [0, 0.88], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const pulo = spring({frame: frame - Math.round(0.25 * fps), fps, config: {damping: 12}});
  const sobe = (atraso: number) =>
    interpolate(
      frame,
      [Math.round(atraso * fps), Math.round((atraso + 0.4) * fps)],
      [0, 1],
      {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}
    );
  const pulsa = 1 + Math.sin(t * 2.4) * 0.03;

  const contorno = theme.outline
    ? {
        textShadow: `0 3px 14px rgba(0,0,0,0.55)`,
        WebkitTextStroke: `2px ${theme.outline}`,
      }
    : {textShadow: '0 3px 14px rgba(0,0,0,0.55)'};

  return (
    <AbsoluteFill>
      <AbsoluteFill style={{backgroundColor: theme.background, opacity: fundo}} />
      <AbsoluteFill
        style={{
          justifyContent: 'center',
          alignItems: 'center',
          flexDirection: 'column',
          gap: 34,
          fontFamily: theme.font,
          padding: 60,
        }}
      >
        {outro.avatar ? (
          <Img
            src={staticFile(outro.avatar)}
            style={{
              width: 300,
              height: 300,
              borderRadius: '50%',
              objectFit: 'cover',
              border: '10px solid #ffffff',
              boxShadow: '0 10px 60px rgba(0,0,0,0.45)',
              transform: `scale(${pulo})`,
            }}
          />
        ) : null}
        <div
          style={{
            color: '#ffffff',
            fontSize: 92,
            fontWeight: 800,
            textAlign: 'center',
            opacity: sobe(0.5),
            transform: `translateY(${(1 - sobe(0.5)) * 30}px)`,
            ...contorno,
          }}
        >
          {outro.nome}
        </div>
        {outro.arroba ? (
          <div
            style={{
              color: 'rgba(255,255,255,0.85)',
              fontSize: 46,
              fontWeight: 600,
              opacity: sobe(0.75),
            }}
          >
            {outro.arroba}
          </div>
        ) : null}
        {outro.frase ? (
          <div
            style={{
              color: 'rgba(255,255,255,0.95)',
              fontSize: 52,
              fontWeight: 600,
              textAlign: 'center',
              maxWidth: '86%',
              lineHeight: 1.3,
              opacity: sobe(1.0),
              transform: `translateY(${(1 - sobe(1.0)) * 30}px)`,
              textShadow: '0 2px 10px rgba(0,0,0,0.5)',
            }}
          >
            {outro.frase}
          </div>
        ) : null}
        <div
          style={{
            marginTop: 10,
            backgroundColor: '#ffffff',
            color: '#1a1a1a',
            fontSize: 48,
            fontWeight: 800,
            padding: '22px 74px',
            borderRadius: 999,
            opacity: sobe(1.25),
            transform: `scale(${sobe(1.25) * pulsa})`,
            boxShadow: '0 8px 40px rgba(0,0,0,0.4)',
          }}
        >
          + Seguir
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
