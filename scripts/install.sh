#!/usr/bin/env bash
# Postulo installer for Claude Code (Linux, and macOS without Claude Desktop).
#
# Installs the Postulo MCP server and skill for the current user:
#   - extension  -> ${XDG_DATA_HOME:-~/.local/share}/postulo/extension
#   - skill      -> ~/.claude/skills/postulo
#   - MCP server -> registered in Claude Code (user scope) as "postulo"
#
# Release files are always checked against SHA256SUMS.txt before use.
# Nothing runs with root privileges; nothing is written outside the user's home.

set -euo pipefail
umask 077

REPO="waytogold17/postulo"
NAME="postulo"
DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/postulo"
INSTALL_DIR="$DATA_DIR/extension"
SKILL_DIR="$HOME/.claude/skills/postulo"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/postulo"
TOKEN_FILE="$CONFIG_DIR/lba_token"

VERSION="latest"
FROM_DIR=""
WORKSPACE=""
ASK_TOKEN=0
ASSUME_YES=0
UNINSTALL=0
WITH_VEILLE=0

say()  { printf '%s\n' "$*"; }
ok()   { printf '  [ok] %s\n' "$*"; }
warn() { printf '  [!] %s\n' "$*" >&2; }
die()  { printf '\nErreur : %s\n' "$*" >&2; exit 1; }

usage() {
  cat <<'EOF'
Installation de Postulo pour Claude Code.

Usage : bash install.sh [options]

  --workspace DIR   Dossier où ranger ton profil et tes candidatures
                    (par défaut : ~/Documents/Postulo, ou ~/Postulo)
  --lba-token       Demande ton jeton La bonne alternance (saisie masquée)
  --veille          Installe aussi la veille quotidienne (Python 3.10+, pipx ou uv)
  --from DIR        Utilise les fichiers de release déjà téléchargés dans DIR
  --version vX.Y.Z  Installe cette version au lieu de la dernière
  --yes             Ne pose aucune question (valeurs par défaut)
  --uninstall       Désinstalle Postulo (tes candidatures sont conservées)
  -h, --help        Affiche cette aide
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --workspace) WORKSPACE="${2:?--workspace attend un dossier}"; shift 2 ;;
    --lba-token) ASK_TOKEN=1; shift ;;
    --veille) WITH_VEILLE=1; shift ;;
    --from) FROM_DIR="${2:?--from attend un dossier}"; shift 2 ;;
    --version) VERSION="${2:?--version attend une version}"; shift 2 ;;
    --yes|-y) ASSUME_YES=1; shift ;;
    --uninstall) UNINSTALL=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; die "option inconnue : $1" ;;
  esac
done

if [ "$(id -u)" = "0" ]; then
  die "ne lance pas ce script en root (ni avec sudo). Postulo s'installe pour ton utilisateur."
fi

need() { command -v "$1" >/dev/null 2>&1; }

sha256_check() {
  # Verify every file listed in SHA256SUMS.txt that we need.
  local dir="$1"; shift
  local f expected actual
  for f in "$@"; do
    expected="$(awk -v n="$f" '$2 == n || $2 == "*"n {print $1}' "$dir/SHA256SUMS.txt")"
    [ -n "$expected" ] || die "$f absent de SHA256SUMS.txt"
    if need sha256sum; then
      actual="$(sha256sum "$dir/$f" | awk '{print $1}')"
    else
      actual="$(shasum -a 256 "$dir/$f" | awk '{print $1}')"
    fi
    [ "$expected" = "$actual" ] || die "empreinte invalide pour $f : fichier corrompu ou modifié. Installation annulée."
  done
}

# ---------- Uninstall ----------
if [ "$UNINSTALL" = "1" ]; then
  say "Désinstallation de Postulo"
  if need claude; then
    claude mcp remove -s user "$NAME" >/dev/null 2>&1 && ok "serveur retiré de Claude Code" || warn "serveur non trouvé dans Claude Code"
  fi
  rm -rf -- "$SKILL_DIR" && ok "skill supprimé"
  rm -rf -- "$DATA_DIR" && ok "extension supprimée"
  rm -f -- "$TOKEN_FILE" && ok "jeton supprimé"
  if need postulo-veille; then
    postulo-veille schedule remove >/dev/null 2>&1 || true
    if need pipx && pipx uninstall postulo-veille >/dev/null 2>&1; then ok "veille supprimée"
    elif need uv && uv tool uninstall postulo-veille >/dev/null 2>&1; then ok "veille supprimée"
    else warn "veille : désinstalle-la avec pipx ou uv"; fi
  fi
  say ""
  say "Tes candidatures et ton profil sont conservés dans ton dossier Postulo."
  say "Supprime ce dossier toi-même si tu veux tout effacer."
  exit 0
fi

# ---------- Prerequisites ----------
say "Installation de Postulo pour Claude Code"
say ""
say "Vérifications"

need claude || die "Claude Code n'est pas installé. Installe-le (https://code.claude.com), connecte-toi avec 'claude', puis relance ce script. Claude Code nécessite un abonnement Claude payant (Pro, Max...) ou une clé API."
ok "Claude Code trouvé"

need node || die "Node.js 18 ou plus est requis. Exemple : 'sudo apt install nodejs' ou https://nodejs.org"
NODE_MAJOR="$(node -p 'process.versions.node.split(".")[0]')"
[ "$NODE_MAJOR" -ge 18 ] || die "Node.js $NODE_MAJOR détecté, il faut la version 18 ou plus."
ok "Node.js $NODE_MAJOR"

need unzip || die "'unzip' est requis (exemple : sudo apt install unzip)."
need sha256sum || need shasum || die "'sha256sum' ou 'shasum' est requis."

# ---------- Release files ----------
WORK="$(mktemp -d)"
trap 'rm -rf -- "$WORK"' EXIT
FILES=(postulo.mcpb postulo-skill.zip)
WHEEL=""

if [ -z "$FROM_DIR" ]; then
  # Default to files sitting next to this script (manual download from Releases).
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || true)"
  if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/postulo.mcpb" ] && [ -f "$SCRIPT_DIR/SHA256SUMS.txt" ]; then
    FROM_DIR="$SCRIPT_DIR"
  fi
fi

if [ -n "$FROM_DIR" ]; then
  for f in "${FILES[@]}" SHA256SUMS.txt; do
    [ -f "$FROM_DIR/$f" ] || die "$f introuvable dans $FROM_DIR"
    cp -- "$FROM_DIR/$f" "$WORK/$f"
  done
  ok "fichiers de release trouvés dans $FROM_DIR"
else
  need curl || die "'curl' est requis pour télécharger Postulo."
  if [ "$VERSION" = "latest" ]; then
    BASE="https://github.com/$REPO/releases/latest/download"
  else
    case "$VERSION" in v[0-9]*.[0-9]*.[0-9]*) ;; *) die "version invalide : $VERSION (exemple : v0.2.0)";; esac
    BASE="https://github.com/$REPO/releases/download/$VERSION"
  fi
  for f in "${FILES[@]}" SHA256SUMS.txt; do
    curl -fsSL --proto '=https' --tlsv1.2 --retry 2 -o "$WORK/$f" "$BASE/$f" || die "téléchargement impossible : $BASE/$f"
  done
  ok "release téléchargée depuis github.com/$REPO"
fi

if [ "$WITH_VEILLE" = "1" ]; then
  WHEEL="$(awk '$2 ~ /^\*?postulo_veille-[0-9.]+-py3-none-any\.whl$/ {sub(/^\*/, "", $2); print $2; exit}' "$WORK/SHA256SUMS.txt")"
  [ -n "$WHEEL" ] || die "cette version de Postulo ne contient pas la veille (fichier .whl absent)."
  if [ -n "$FROM_DIR" ]; then
    [ -f "$FROM_DIR/$WHEEL" ] || die "$WHEEL introuvable dans $FROM_DIR"
    cp -- "$FROM_DIR/$WHEEL" "$WORK/$WHEEL"
  else
    curl -fsSL --proto '=https' --tlsv1.2 --retry 2 -o "$WORK/$WHEEL" "$BASE/$WHEEL" || die "téléchargement impossible : $BASE/$WHEEL"
  fi
  FILES+=("$WHEEL")
fi

sha256_check "$WORK" "${FILES[@]}"
ok "empreintes SHA-256 vérifiées"

# ---------- Workspace ----------
if [ -z "$WORKSPACE" ]; then
  if [ -d "$HOME/Documents" ]; then DEFAULT_WS="$HOME/Documents/Postulo"; else DEFAULT_WS="$HOME/Postulo"; fi
  WORKSPACE="$DEFAULT_WS"
  if [ "$ASSUME_YES" = "0" ] && [ -t 0 ]; then
    printf '\nDossier pour ton profil et tes candidatures [%s] : ' "$DEFAULT_WS"
    read -r answer || true
    [ -n "${answer:-}" ] && WORKSPACE="$answer"
  fi
fi
case "$WORKSPACE" in "~"*) WORKSPACE="$HOME${WORKSPACE#\~}" ;; esac
case "$WORKSPACE" in /*) ;; *) WORKSPACE="$PWD/$WORKSPACE" ;; esac
mkdir -p -- "$WORKSPACE"
ok "dossier Postulo : $WORKSPACE"

# ---------- Extension ----------
mkdir -p -- "$DATA_DIR"
STAGE="$WORK/extension"
mkdir -p -- "$STAGE"
unzip -q "$WORK/postulo.mcpb" -d "$STAGE"
[ -f "$STAGE/server/index.js" ] || die "archive d'extension invalide."
rm -rf -- "$INSTALL_DIR.old"
[ -d "$INSTALL_DIR" ] && mv -- "$INSTALL_DIR" "$INSTALL_DIR.old"
mv -- "$STAGE" "$INSTALL_DIR"
rm -rf -- "$INSTALL_DIR.old"
ok "extension installée dans $INSTALL_DIR"

# ---------- Skill ----------
mkdir -p -- "$HOME/.claude/skills"
unzip -q "$WORK/postulo-skill.zip" -d "$WORK/skill"
[ -f "$WORK/skill/postulo/SKILL.md" ] || die "archive de skill invalide."
rm -rf -- "$SKILL_DIR"
mv -- "$WORK/skill/postulo" "$SKILL_DIR"
ok "skill installé dans $SKILL_DIR"

# ---------- Optional token (never passed on the command line) ----------
if [ "$ASK_TOKEN" = "1" ]; then
  [ -t 0 ] || die "--lba-token demande une saisie au clavier."
  printf '\nColle ton jeton La bonne alternance (il ne s affichera pas) : '
  read -rs token || true
  printf '\n'
  if [ -n "${token:-}" ]; then
    mkdir -p -- "$CONFIG_DIR"
    printf '%s\n' "$token" > "$TOKEN_FILE"
    chmod 600 -- "$TOKEN_FILE"
    unset token
    ok "jeton enregistré dans $TOKEN_FILE (lisible par toi seul)"
  else
    warn "aucun jeton saisi, recherche d'offres désactivée"
  fi
fi

# ---------- Register the MCP server in Claude Code ----------
claude mcp remove -s user "$NAME" >/dev/null 2>&1 || true
claude mcp add -s user "$NAME" -e "POSTULO_WORKSPACE=$WORKSPACE" -- node "$INSTALL_DIR/server/index.js" >/dev/null \
  || die "impossible d'enregistrer Postulo dans Claude Code ('claude mcp add' a échoué)."
ok "serveur 'postulo' enregistré dans Claude Code"

# ---------- Self-test: start the server and list its tools ----------
# Portable (no coreutils timeout on macOS): node drives the handshake itself.
if POSTULO_WORKSPACE="$WORKSPACE" node -e '
  const { spawn } = require("node:child_process");
  const srv = spawn(process.execPath, [process.argv[1]], { stdio: ["pipe", "pipe", "ignore"] });
  let out = "";
  const done = (code) => { srv.kill(); process.exit(code); };
  setTimeout(() => done(1), 15000);
  srv.stdout.on("data", (d) => { out += d; if (out.includes("postulo_dossier_generer")) done(0); });
  const send = (m) => srv.stdin.write(JSON.stringify(m) + "\n");
  send({ jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "install", version: "0" } } });
  send({ jsonrpc: "2.0", method: "notifications/initialized" });
  send({ jsonrpc: "2.0", id: 2, method: "tools/list" });
' "$INSTALL_DIR/server/index.js"; then
  ok "le serveur démarre et expose ses outils"
else
  die "le serveur ne répond pas correctement. Vérifie ta version de Node.js."
fi

# ---------- Optional daily watch ----------
if [ "$WITH_VEILLE" = "1" ]; then
  need python3 || die "la veille demande Python 3.10 ou plus."
  python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' || die "la veille demande Python 3.10 ou plus."
  if need pipx; then
    pipx install --force "$WORK/$WHEEL" >/dev/null || die "installation de la veille impossible (pipx)."
  elif need uv; then
    uv tool install --force "$WORK/$WHEEL" >/dev/null || die "installation de la veille impossible (uv)."
  else
    die "installe d'abord pipx (exemple : sudo apt install pipx) ou uv, puis relance avec --veille."
  fi
  need postulo-veille || die "postulo-veille installé mais introuvable : lance 'pipx ensurepath' puis ouvre un nouveau terminal."
  ok "veille quotidienne installée"
  if [ "$ASSUME_YES" = "0" ] && [ -t 0 ]; then
    say ""
    postulo-veille init --workspace "$WORKSPACE" || warn "configuration de la veille interrompue : relance 'postulo-veille init'"
  else
    say "  Configure-la ensuite avec : postulo-veille init"
  fi
fi

cat <<EOF

C'est installé.

Pour commencer :
  1. Ouvre un terminal et lance : claude
  2. Écris : Je cherche une alternance (ou un CDI, un stage), aide-moi
  3. La première fois, Claude te demande d'autoriser les outils Postulo : accepte-les un par un.

Tes CV et lettres seront rangés dans : $WORKSPACE/Candidatures
Pour désinstaller : bash install.sh --uninstall
EOF
