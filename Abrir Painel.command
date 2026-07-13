#!/bin/bash
# Atalho de dois cliques para abrir o Painel do Canal (macOS).
# Ele entra na pasta do projeto, pega as últimas melhorias, fecha
# qualquer painel antigo preso e abre o painel novo no navegador.
# Deixe a janela que abrir ABERTA enquanto usa o painel.

# Descobre a pasta do projeto. Funciona tanto rodando de dentro da pasta
# quanto de uma cópia na Área de Trabalho (cai no local padrão em Documents).
DIR="$(cd "$(dirname "$0")" 2>/dev/null && pwd)"
if [ ! -f "$DIR/painel.py" ]; then
  DIR="$HOME/Documents/A BIBLIA DE CRISTO/abibliadecristo"
fi
if [ ! -f "$DIR/painel.py" ]; then
  echo "  ❌ Não encontrei a pasta do projeto."
  echo "     Esperado em: $HOME/Documents/A BIBLIA DE CRISTO/abibliadecristo"
  echo "     (Se você moveu a pasta, me avise que eu ajusto o atalho.)"
  echo ""
  read -r -p "  Aperte Enter para fechar."
  exit 1
fi
cd "$DIR" || exit 1

echo ""
echo "  ✝️  Abrindo o Painel do Canal — A Bíblia de Cristo"
echo "  ----------------------------------------------"

# Pega as últimas melhorias (se tiver internet). Nunca trava se falhar.
echo "  Buscando atualizações…"
git fetch origin -q 2>/dev/null && git reset --hard origin/main -q 2>/dev/null \
  && echo "  ✓ atualizado" || echo "  (sem atualização agora — tudo bem)"

# Fecha um painel antigo que tenha ficado aberto na porta 8765.
lsof -ti:8765 2>/dev/null | xargs kill 2>/dev/null

echo "  Abrindo no navegador…"
echo ""
python3 painel.py
