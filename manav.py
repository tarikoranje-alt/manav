#!/usr/bin/env python3
"""Manav: kendi uygulamalarının vitrini, kaynak kodlarıyla (GTK4 + WebKit; arayüz web/ klasöründe).

manav                       pencereyi açar
manav liste                 katalogdakiler
manav ekle ID --klasor ...  ekler ya da verilen alanları günceller
manav tara ID               GitHub'a gitmeden önce gizli bilgi / büyük dosya taraması
manav yayinla ID --herkese-acik | --gizli
manav cikar ID              katalogdan çıkarır (projeye ve GitHub'a dokunmaz)

Test: MANAV_KATALOG=klasör, MANAV_SHOT=x.png, MANAV_JS='...', MANAV_JS_DELAY=sn, MANAV_BOYUT=1200x800
"""
import argparse
import json
import os
import sys
import threading

import cekirdek as C

APP_ID = "dev.tarik.Manav"
SHOT = os.environ.get("MANAV_SHOT")


def komut(argv):
    p = argparse.ArgumentParser(prog="manav")
    s = p.add_subparsers(dest="is_", required=True)
    s.add_parser("liste")
    e = s.add_parser("ekle")
    e.add_argument("id")
    for a in ("klasor", "ad", "ozet", "aciklama", "renk", "repo", "github"):
        e.add_argument("--" + a)
    e.add_argument("--tur", choices=list(C.TURLER))
    e.add_argument("--ac", help="masaustu:X.desktop | eklenti:UUID | goster:DOSYA | dosya:DOSYA")
    e.add_argument("--simge")
    e.add_argument("--ekran", nargs="+")
    e.add_argument("--haric", nargs="+", help="kaynaktan çıkarılacak gitignore kalıpları")
    e.add_argument("--izinli", nargs="+", help="taramada bakılıp temiz bulunan dosyalar")
    for ad in ("tara", "cikar", "yayinla"):
        x = s.add_parser(ad)
        x.add_argument("id")
        if ad == "yayinla":
            g = x.add_mutually_exclusive_group()
            g.add_argument("--herkese-acik", dest="g", action="store_const", const="public")
            g.add_argument("--gizli", dest="g", action="store_const", const="private")
            x.add_argument("--mesaj")
    a = p.parse_args(argv)
    if a.is_ == "liste":
        for u in C.liste():
            print(f"{u['id']:<22}{u['ad']:<24}{u['turAd']:<18}{u.get('github') or '-'}")
    elif a.is_ == "ekle":
        ac = None
        if a.ac:
            tur, _, deger = a.ac.partition(":")
            if tur not in ("masaustu", "eklenti", "goster", "dosya") or not deger:
                raise C.Hata("--ac biçimi yanlış")
            ac = {"tur": tur, "deger": deger}
        alan = {k: getattr(a, k) for k in ("klasor", "ad", "ozet", "aciklama", "renk", "repo", "github", "tur", "haric", "izinli")}
        print("eklendi:", C.ekle(a.id, {**alan, "ac": ac}, a.simge, a.ekran)["ad"])
    elif a.is_ == "tara":
        engel, uyari, n, b = C.tara(C.oku(a.id))
        for x in engel:
            print("ENGEL ", x)
        for x in uyari:
            print("uyarı ", x)
        print(f"{n} dosya, {b / C.MB:.1f} MB, {'gönderilemez' if engel else 'gönderilebilir'}")
        return 1 if engel else 0
    elif a.is_ == "yayinla":
        print("https://github.com/" + C.yayinla(a.id, a.g, a.mesaj))
    elif a.is_ == "cikar":
        from gi.repository import Gio
        C.oku(a.id)
        Gio.File.new_for_path(C.yol(a.id)).trash(None)
        print("katalogdan çıkarıldı (kayıt çöp kutusunda)")
    return 0


def pencere():
    import gi
    gi.require_version("Gdk", "4.0")
    gi.require_version("Gtk", "4.0")
    gi.require_version("WebKit", "6.0")
    from gi.repository import Gdk, Gio, GLib, Gtk, WebKit

    class Araba:
        """Yükleme sırası: uygulamalar tek tek iner ve kurulur; her adım pencereye bildirilir."""

        def __init__(self, degisti):
            self.isler, self.degisti = [], degisti
            self.kilit = threading.Lock()
            self.calisiyor = False

        def ekle(self, kid):
            u = C.oku(kid)
            with self.kilit:
                eski = next((i for i in self.isler if i["id"] == kid), None)
                if eski and eski["asama"] not in ("bitti", "hata"):
                    return
                if eski:
                    self.isler.remove(eski)
                self.isler.append({"id": kid, "tur": "guncelle" if C.kurulu(u) else "yukle", "asama": "sirada",
                                   "yuzde": 0, "not": (u.get("kur") or {}).get("not")})
                basla, self.calisiyor = not self.calisiyor, True
            self.degisti()
            if basla:
                threading.Thread(target=self._calis, daemon=True).start()

        def cikar(self, kid):
            with self.kilit:
                self.isler = [i for i in self.isler if i["id"] != kid or i["asama"] in ("indiriliyor", "kuruluyor")]
            self.degisti()

        def bosalt(self):
            with self.kilit:
                self.isler = [i for i in self.isler if i["asama"] not in ("bitti", "hata")]
            self.degisti()

        def _calis(self):
            while True:
                with self.kilit:
                    i = next((i for i in self.isler if i["asama"] == "sirada"), None)
                    if not i:
                        self.calisiyor = False
                        break
                    i["asama"] = "indiriliyor"

                def bildir(asama, yuzde, yazi=None, i=i):
                    if (asama, yuzde, yazi) != (i["asama"], i["yuzde"], i.get("yazi")):
                        i["asama"], i["yuzde"], i["yazi"] = asama, yuzde, yazi
                        self.degisti()

                self.degisti()
                try:
                    C.kur(C.oku(i["id"]), bildir)
                    i["asama"] = "bitti"
                except Exception as e:  # noqa: BLE001  bir uygulama bozuksa sıradakiler yine kurulsun
                    i["asama"], i["hata"] = "hata", str(e) or type(e).__name__
                self.degisti()
            self.degisti()

    class App(Gtk.Application):
        def __init__(self):
            super().__init__(application_id=APP_ID,
                             flags=Gio.ApplicationFlags.NON_UNIQUE if SHOT else Gio.ApplicationFlags.DEFAULT_FLAGS)
            self.win = None
            self.araba = Araba(lambda: GLib.idle_add(self._araba_degisti))

        def _araba_degisti(self):
            self._js(f"window.MANAV&&MANAV.araba({json.dumps(self.araba.isler)})")
            if not self.araba.calisiyor and not self.win.get_visible():
                self.quit()
            return False

        def _kapaniyor(self, *_):
            # kurulum yarıda kesilmesin: pencere gizlenir, sıra bitince uygulama kapanır
            if self.araba.calisiyor:
                self.win.set_visible(False)
                return True
            return False

        def do_activate(self):
            if self.win:
                self.win.set_visible(True)
                self.win.present()
                return
            self.win = Gtk.ApplicationWindow(application=self, title="Manav")
            self.win.set_default_size(*map(int, os.environ.get("MANAV_BOYUT", "1200x800").split("x")))
            self.win.set_icon_name(APP_ID)
            ucm = WebKit.UserContentManager()
            ucm.register_script_message_handler("manav", None)
            ucm.connect("script-message-received::manav", self._mesaj)
            self.view = WebKit.WebView(user_content_manager=ucm)
            self.view.get_settings().set_enable_back_forward_navigation_gestures(True)
            self.ayar = Gio.Settings.new("org.gnome.desktop.interface")
            self.ayar.connect("changed::color-scheme", lambda *a: self._tema())
            self._tema(ilk=True)
            self.view.connect("context-menu", lambda *a: True)
            self.view.connect("decide-policy", self._gezinme)
            self.view.load_uri("file://" + os.path.join(C.KOK, "web", "index.html"))
            self.win.set_child(self.view)
            # başka yerde değişen katalog/kod, pencereye dönünce görünsün
            self.win.connect("notify::is-active", lambda w, _: w.is_active() and self._js("window.MANAV&&MANAV.yenile()"))
            self.win.connect("close-request", self._kapaniyor)
            if SHOT:
                GLib.timeout_add(2500, self._test_js)
            self.win.present()

        def _tema(self, ilk=False):
            tema = os.environ.get("MANAV_TEMA") or ("koyu" if self.ayar.get_string("color-scheme") == "prefer-dark" else "acik")
            bg = Gdk.RGBA()
            bg.parse("#131613" if tema == "koyu" else "#f6f8f5")
            self.view.set_background_color(bg)
            if ilk:
                self.view.get_user_content_manager().add_script(WebKit.UserScript.new(
                    f"document.documentElement.dataset.tema='{tema}'", WebKit.UserContentInjectedFrames.TOP_FRAME,
                    WebKit.UserScriptInjectionTime.START, None, None))
            else:
                self._js(f"document.documentElement.dataset.tema='{tema}'")

        def _gezinme(self, _v, karar, tur):
            if tur == WebKit.PolicyDecisionType.NAVIGATION_ACTION:
                uri = karar.get_navigation_action().get_request().get_uri()
                if not uri.startswith("file://" + os.path.join(C.KOK, "web") + "/"):
                    karar.ignore()
                    return True
            return False

        def _mesaj(self, _ucm, deger):
            try:
                m = json.loads(deger.to_string())
                no, op, a = m["no"], m["op"], m.get("a") or {}
            except (ValueError, KeyError, TypeError):
                return
            ui = {"arabaya": lambda a: self.araba.ekle(a["id"]), "arabadan": lambda a: self.araba.cikar(a["id"]),
                  "fisTemizle": lambda a: self.araba.bosalt(), "araba": lambda a: self.araba.isler, "ac": self._ac, "link": self._link, "klasor": self._klasor, "kopyala": self._kopyala}
            arka = {
                "liste": lambda a: C.liste(),
                "ozet": lambda a: C.ozet(C.oku(a["id"])),
                "dosya": lambda a: C.dosya(C.oku(a["id"]), a["yol"]),
                "durum": lambda a: C.github_durum(C.oku(a["id"])),
                "gonder": self._gonder,
                "guncelleme": lambda a: C.guncelleme(C.oku(a["id"]), a.get("internet", True)),
            }

            def cevap(sonuc, hata=None):
                self._js(f"MANAV.cevap({json.dumps(no)},{json.dumps(sonuc)},{json.dumps(hata)})")
                return False

            def dene(f, ilet):
                try:
                    r = f(a)
                except (C.Hata, GLib.Error, OSError, KeyError) as e:
                    ilet(None, getattr(e, "message", None) or str(e))
                else:
                    ilet(r)

            if op in ui:
                dene(ui[op], cevap)
            elif op in arka:
                threading.Thread(target=dene, args=(arka[op], lambda *s: GLib.idle_add(cevap, *s)), daemon=True).start()

        def _gonder(self, a):
            if not C.oku(a["id"]).get("github"):
                raise C.Hata("Bu uygulama henüz GitHub'da değil.")
            return C.yayinla(a["id"], mesaj=a.get("mesaj"))

        def _ac(self, a):
            u = C.oku(a["id"])
            ac = u.get("ac") or {}
            tur, d = ac.get("tur"), ac.get("deger", "")
            if tur == "masaustu":
                try:
                    bilgi = Gio.DesktopAppInfo.new(d)
                except TypeError:
                    bilgi = None
                if not bilgi:
                    raise C.Hata(f"{u['ad']} uygulama menüsünde kurulu değil.")
                bilgi.launch([], Gdk.Display.get_default().get_app_launch_context())
            elif tur == "eklenti":
                bilgi = C.calistir("gnome-extensions", "info", d)
                acik = any(s in bilgi for s in ("Enabled: Yes", "Etkin: Evet"))
                C.calistir("gnome-extensions", "disable" if acik else "enable", d)
                return f"{u['ad']} {'kapatıldı' if acik else 'açıldı'}"
            elif tur in ("goster", "dosya"):
                yol = os.path.expanduser(d)
                if not os.path.exists(yol):
                    raise C.Hata(f"Dosya bulunamadı: {d}")
                g = Gtk.FileLauncher.new(Gio.File.new_for_path(yol))
                (g.open_containing_folder if tur == "goster" else g.launch)(self.win, None, None)
            return None

        def _link(self, a):
            # yalnızca GitHub: sayfadaki hiçbir şey başka adres açtıramasın
            Gio.AppInfo.launch_default_for_uri("https://github.com/" + a["yol"].lstrip("/"), None)

        def _klasor(self, a):
            Gtk.FileLauncher.new(Gio.File.new_for_path(C.klasor(C.oku(a["id"])))).launch(self.win, None, None)

        def _kopyala(self, a):
            Gdk.Display.get_default().get_clipboard().set_content(Gdk.ContentProvider.new_for_value(a["metin"]))

        def _js(self, s, geri=None):
            self.view.evaluate_javascript(s, -1, None, None, None, geri)

        def _test_js(self):
            def bitti(v, r):
                try:
                    print("JS", v.evaluate_javascript_finish(r).to_string(), flush=True)
                except GLib.Error as e:
                    print("JS HATA", e.message, flush=True)
                GLib.timeout_add(int(float(os.environ.get("MANAV_JS_DELAY", "1")) * 1000), self._shot)
            self._js(os.environ.get("MANAV_JS", "1"), bitti)

        def _shot(self):
            def bitti(v, r):
                v.get_snapshot_finish(r).save_to_png(SHOT)
                self._js("window.SONUC===undefined?'':JSON.stringify(window.SONUC)", son)

            def son(v, r):
                print("SHOT", SHOT, v.evaluate_javascript_finish(r).to_string(), flush=True)
                self.win.close()
            self.view.get_snapshot(WebKit.SnapshotRegion.VISIBLE, WebKit.SnapshotOptions.NONE, None, bitti)

    return App().run(sys.argv[:1])


if __name__ == "__main__":
    try:
        sys.exit(komut(sys.argv[1:]) if len(sys.argv) > 1 else pencere())
    except C.Hata as h:
        sys.exit(f"manav: {h}")
