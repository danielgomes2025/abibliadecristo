// Identidade visual do canal. Mude aqui para ajustar cores, fonte e posição
// das legendas sem tocar no resto do código.

export type Theme = {
  background: string;
  font: string;
  highlight: string; // cor da palavra sendo falada agora
  textSpoken: string; // palavras já ditas
  textIdle: string; // palavras que ainda vêm
  uppercase: boolean; // legendas em CAIXA ALTA?
  outline: string; // cor do contorno grosso das letras ('' = sem contorno)
  position: 'middle' | 'bottom'; // onde a legenda fica na tela
};

export const THEMES: Record<string, Theme> = {
  // Arte sacra clássica (padrão do canal "A Bíblia de Cristo"):
  // legenda branca arredondada com contorno preto, no meio da tela,
  // em minúsculas — todas as palavras da mesma cor.
  biblico: {
    background: '#12100a',
    font: '"Arial Rounded MT Bold", "Nunito", "Helvetica Neue", Arial, sans-serif',
    highlight: '#ffffff',
    textSpoken: '#ffffff',
    textIdle: '#ffffff',
    uppercase: false,
    outline: '#000000',
    position: 'middle',
  },
  // Ilustração etérea (alternativo).
  mistico: {
    background: '#0a0f1f',
    font: 'Georgia, "Times New Roman", serif',
    highlight: '#ffd97a',
    textSpoken: '#f4ecff',
    textIdle: 'rgba(244,236,255,0.5)',
    uppercase: false,
    outline: '',
    position: 'bottom',
  },
};

export const getTheme = (estilo: string): Theme =>
  THEMES[estilo] ?? THEMES.biblico;
