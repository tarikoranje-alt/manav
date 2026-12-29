#!/bin/bash
# Manav uygulamasını uygulama menüsüne ekler.
set -e
D=$(cd "$(dirname "$0")" && pwd)
if ! command -v git >/dev/null || ! python3 -c 'import gi; gi.require_version("Gtk","4.0"); gi.require_version("WebKit","6.0")' 2>/dev/null; then
  echo "Manav için birkaç paket eksik. Şunu çalıştırıp yeniden dene:"
  if command -v dnf >/dev/null; then echo "  sudo dnf install git python3-gobject gtk4 webkitgtk6.0"
  elif command -v apt >/dev/null; then echo "  sudo apt install git python3-gi gir1.2-gtk-4.0 gir1.2-webkit-6.0"
  elif command -v pacman >/dev/null; then echo "  sudo pacman -S git python-gobject gtk4 webkitgtk-6.0"
  else echo "  git, PyGObject, GTK 4, WebKitGTK 6.0"; fi
  exit 1
fi
APPS=~/.local/share/applications
ICONS=~/.local/share/icons/hicolor/scalable/apps
mkdir -p "$APPS" "$ICONS" ~/.local/bin
chmod +x "$D/manav.py"
cp "$D/icon.svg" "$ICONS/dev.tarik.Manav.svg"
ln -sf "$D/manav.py" ~/.local/bin/manav
cat > "$APPS/dev.tarik.Manav.desktop" <<E
[Desktop Entry]
Type=Application
Name=Manav
GenericName=Uygulama vitrini
Comment=Uygulamaların, kaynak kodları ve GitHub sayfaları
Exec=python3 $D/manav.py
Icon=dev.tarik.Manav
Terminal=false
Categories=Development;
Keywords=uygulama;kaynak;kod;github;
StartupNotify=true
StartupWMClass=dev.tarik.Manav
E
update-desktop-database "$APPS" 2>/dev/null || true
# simge önbelleği tutma: eskiyince yeni simgeleri gizliyor
rm -f ~/.local/share/icons/hicolor/icon-theme.cache; touch ~/.local/share/icons/hicolor
echo "kuruldu: uygulama menüsünde 'Manav'"
