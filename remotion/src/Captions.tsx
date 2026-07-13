import React from 'react';
import {
  AbsoluteFill,
  Easing,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {loadFont} from '@remotion/google-fonts/Nunito';
import {Caption} from './types';
import {Theme} from './theme';

// Fonte arredondada das legendas (com acentos do português). No Mac, se a
// "Arial Rounded MT Bold" existir, ela tem prioridade no tema caveirinha.
// Para renderizar sem internet: REMOTION_SEM_WEBFONT=1 usa só fontes locais.
if (process.env.REMOTION_SEM_WEBFONT !== '1') {
  loadFont('normal', {weights: ['700'], subsets: ['latin', 'latin-ext']});
}

export const Captions: React.FC<{captions: Caption[]; theme: Theme}> = ({
  captions,
  theme,
}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;

  const ativa = captions.find((c) => t >= c.start && t < c.end);
  if (!ativa) {
    return null;
  }

  const vertical = height >= width;
  const fontSize = Math.min(width, height) * 0.062;

  // Posição: no meio da tela (referência @soul.sonato) ou embaixo, acima
  // da zona dos botões do TikTok/Reels.
  const noMeio = theme.position === 'middle';

  // Entrada do cartão inteiro: um "assentar" suave quando a legenda troca.
  const entradaCartao = spring({
    frame: frame - ativa.start * fps,
    fps,
    config: {damping: 200},
    durationInFrames: Math.round(fps * 0.18),
  });

  return (
    <AbsoluteFill
      style={{
        justifyContent: noMeio ? 'center' : 'flex-end',
        alignItems: 'center',
        padding: '0 7%',
      }}
    >
      <div
        style={{
          marginBottom: noMeio ? 0 : vertical ? '24%' : '9%',
          display: 'flex',
          flexWrap: 'wrap',
          justifyContent: 'center',
          alignItems: 'baseline',
          gap: `${fontSize * 0.1}px ${fontSize * 0.34}px`,
          textAlign: 'center',
          transform: `scale(${0.96 + entradaCartao * 0.04})`,
        }}
      >
        {ativa.words.map((w, i) => {
          const falada = t >= w.start;
          const atual = t >= w.start && t < w.end;

          // Ênfase suave quando a palavra é falada: uma "respiração" que
          // sobe devagar e desce devagar (slow in / slow out — o 1º dos
          // 12 princípios da animação). Sem pulo: começa e termina em 1.
          const t0 = w.start * fps;
          const subida = interpolate(frame, [t0, t0 + fps * 0.3], [0, 1], {
            extrapolateLeft: 'clamp',
            extrapolateRight: 'clamp',
            easing: Easing.inOut(Easing.cubic),
          });
          const descida = interpolate(
            frame,
            [t0 + fps * 0.3, t0 + fps * 0.72],
            [0, 1],
            {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
              easing: Easing.inOut(Easing.cubic),
            }
          );
          const escala = falada ? 1 + 0.055 * subida - 0.055 * descida : 1;

          const cor = atual
            ? theme.highlight
            : falada
              ? theme.textSpoken
              : theme.textIdle;

          const estiloTexto: React.CSSProperties = {
            fontFamily: theme.font,
            // Mais fina porém legível (pedido do Daniel).
            fontWeight: 700,
            fontSize,
            lineHeight: 1.18,
            textTransform: theme.uppercase ? 'uppercase' : 'none',
            letterSpacing: '0.3px',
          };

          // Contorno grosso estilo Reels em duas camadas: uma cópia do
          // texto só com o traço preto atrás, e o preenchimento por cima
          // (senão o traço de uma letra invade a letra vizinha).
          return (
            <span
              key={i}
              style={{
                position: 'relative',
                display: 'inline-block',
                transform: `scale(${escala})`,
                transformOrigin: 'center center',
              }}
            >
              {theme.outline ? (
                <span
                  aria-hidden
                  style={{
                    ...estiloTexto,
                    position: 'absolute',
                    left: 0,
                    top: 0,
                    color: 'transparent',
                    WebkitTextStroke: `${fontSize * 0.06}px ${theme.outline}`,
                  }}
                >
                  {w.text}
                </span>
              ) : null}
              <span
                style={{
                  ...estiloTexto,
                  position: 'relative',
                  color: cor,
                  // Sombra suave e difusa, 50% de transparência.
                  textShadow: theme.outline
                    ? '0 4px 26px rgba(0,0,0,0.5)'
                    : '0 4px 26px rgba(0,0,0,0.5), 0 0 8px rgba(0,0,0,0.5)',
                }}
              >
                {w.text}
              </span>
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
