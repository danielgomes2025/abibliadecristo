import React from 'react';
import {
  AbsoluteFill,
  Audio,
  interpolate,
  Sequence,
  staticFile,
  useVideoConfig,
} from 'remotion';
import {VideoProps} from './types';
import {SceneLayer} from './SceneLayer';
import {Captions} from './Captions';
import {Particles} from './Particles';
import {Grain} from './Grain';
import {OutroCard} from './OutroCard';
import {getTheme} from './theme';

export const MentoriaVideo: React.FC<VideoProps> = (props) => {
  const {fps, durationInFrames} = useVideoConfig();
  const theme = getTheme(props.estilo);
  const seg = (s: number) => Math.round(s * fps);

  // Transição entre cenas: cada cena fica um pouco mais na tela e a
  // seguinte entra por cima num fade curto (crossfade).
  const fade = Math.round(0.4 * fps);

  // Música: entra suave, segura o vídeo inteiro e sai num fade no final.
  const volumeMusica = (f: number) =>
    props.musicVolume *
    interpolate(
      f,
      [0, fps, Math.max(durationInFrames - 2 * fps, fps + 1), durationInFrames],
      [0, 1, 1, 0],
      {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}
    );

  return (
    <AbsoluteFill style={{backgroundColor: theme.background}}>
      {/* Fundo: uma cena por trecho da locução, cortada no timestamp exato */}
      {props.scenes.map((scene, i) => {
        const from = seg(scene.from);
        const ultima = i === props.scenes.length - 1;
        // A última cena segue até o fim do vídeo: ela fica de fundo,
        // escurecida, durante a vinheta final.
        const duration = Math.max(
          ultima ? durationInFrames - from : seg(scene.to) - from + fade,
          1
        );
        return (
          <Sequence key={i} from={from} durationInFrames={duration}>
            <SceneLayer
              scene={scene}
              durationInFrames={duration}
              index={i}
              fadeInFrames={i > 0 ? fade : 0}
            />
          </Sequence>
        );
      })}

      {/* Grão pincelado que tremula (efeito "boil" de gouache à mão) */}
      <Grain />

      {/* Partículas de luz flutuando (vida por cima das pinturas) */}
      <Particles />

      {/* Legendas animadas palavra a palavra, sincronizadas com a voz */}
      <Captions captions={props.captions} theme={theme} />

      {/* Vinheta final: "curta e siga…" (canal.json + assets/) */}
      {props.outro ? (
        <Sequence
          from={seg(props.outro.from)}
          // O cartão fica até o último frame (inclui o respiro de trilha
          // no final) — o áudio da vinheta nunca é cortado.
          durationInFrames={Math.max(
            durationInFrames - seg(props.outro.from),
            1
          )}
        >
          <OutroCard outro={props.outro} theme={theme} />
          {props.outro.audio ? (
            <Audio src={staticFile(props.outro.audio)} />
          ) : null}
        </Sequence>
      ) : null}

      {/* Locução */}
      {props.audio ? <Audio src={staticFile(props.audio)} /> : null}

      {/* Música de fundo opcional (qualquer áudio na pasta do vídeo) */}
      {props.music ? (
        <Audio src={staticFile(props.music)} volume={volumeMusica} loop />
      ) : null}
    </AbsoluteFill>
  );
};
