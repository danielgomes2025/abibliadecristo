import React from 'react';
import {AbsoluteFill, Audio, staticFile} from 'remotion';
import {VinhetaProps} from './types';
import {OutroCard} from './OutroCard';
import {Particles} from './Particles';
import {getTheme} from './theme';

// A vinheta como vídeo independente: fundo do canal + partículas +
// o mesmo cartão do fim (avatar, nome, @, botão Seguir) + a voz e a
// trilha embutidas. Renderizada uma vez para assets/vinheta.mp4.
export const VinhetaStandalone: React.FC<VinhetaProps> = (props) => {
  const theme = getTheme(props.estilo);
  const outro = {
    from: 0,
    seconds: props.seconds,
    nome: props.nome,
    arroba: props.arroba,
    frase: props.frase,
    audio: null, // o áudio toca abaixo, no clipe inteiro
    avatar: props.avatar,
  };
  return (
    <AbsoluteFill style={{backgroundColor: theme.background}}>
      <Particles />
      <OutroCard outro={outro} theme={theme} />
      {props.audio ? <Audio src={staticFile(props.audio)} /> : null}
      {props.music ? (
        <Audio src={staticFile(props.music)} volume={props.musicVolume} loop />
      ) : null}
    </AbsoluteFill>
  );
};
