import React from 'react';
import {Composition} from 'remotion';
import {MentoriaVideo} from './MentoriaVideo';
import {VinhetaStandalone} from './VinhetaStandalone';
import {
  defaultProps,
  defaultVinhetaProps,
  VideoProps,
  VinhetaProps,
} from './types';

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="Video"
        component={MentoriaVideo}
        durationInFrames={defaultProps.durationInFrames}
        fps={defaultProps.fps}
        width={defaultProps.width}
        height={defaultProps.height}
        defaultProps={defaultProps}
        // As dimensões e a duração reais vêm do remotion-props.json de cada
        // vídeo — aqui só as aplicamos.
        calculateMetadata={({props}: {props: VideoProps}) => ({
          durationInFrames: props.durationInFrames,
          fps: props.fps,
          width: props.width,
          height: props.height,
        })}
      />
      {/* Vinheta independente: renderizada uma vez para assets/vinheta.mp4
          e colada no fim de cada vídeo. */}
      <Composition
        id="Vinheta"
        component={VinhetaStandalone}
        durationInFrames={defaultVinhetaProps.durationInFrames}
        fps={defaultVinhetaProps.fps}
        width={defaultVinhetaProps.width}
        height={defaultVinhetaProps.height}
        defaultProps={defaultVinhetaProps}
        calculateMetadata={({props}: {props: VinhetaProps}) => ({
          durationInFrames: props.durationInFrames,
          fps: props.fps,
          width: props.width,
          height: props.height,
        })}
      />
    </>
  );
};
