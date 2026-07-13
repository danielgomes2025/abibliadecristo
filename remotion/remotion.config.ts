import {Config} from '@remotion/cli/config';

Config.setVideoImageFormat('jpeg');
Config.setOverwriteOutput(true);
// Qualidade boa para redes sociais sem arquivos gigantes.
Config.setCrf(20);
