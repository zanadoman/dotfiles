#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

sudo cp -r "$SCRIPT_DIR/system/." /
mkdir -p "$HOME"/{Desktop,Documents,Downloads,Music,Pictures,Projects,Public,Repos,Templates,Videos}

sudo pacman -Syu --needed --noconfirm git base-devel
rm -rf "$HOME/Repos/yay-bin"
git clone https://aur.archlinux.org/yay-bin.git "$HOME/Repos/yay-bin"
(cd "$HOME/Repos/yay-bin" && makepkg -si --noconfirm)
xargs yay -S --needed --noconfirm < "$SCRIPT_DIR/pkgs.txt"
pacman -Qdtq | sudo pacman -Rns - || true
pacman -Qq > "$SCRIPT_DIR/pkgs.lock"

curl -L https://github.com/Niko1221/Strata/releases/latest/download/install.sh -o "$HOME/Repos/strata.sh"
chmod +x "$HOME/Repos/strata.sh"
"$HOME/Repos/strata.sh"

sudo systemctl enable bluetooth

cp -r "$SCRIPT_DIR/user/." "$HOME"
git config --global user.signingkey "$HOME/.ssh/id_ed25519"

rustup default stable
cargo install bevy_brp_mcp@0.22.10 --locked
cargo install dioxus-cli@0.7.10 --locked

chsh -s "$(command -v fish)"
reboot
