"""Manav'ın pencere dışı işleri: katalog, kaynak listesi, gizli bilgi taraması, GitHub.

Katalog: katalog/<id>/uygulama.json + simge.svg|png + ekran/*.png
Kaynak listesi git kurallarıyla çıkar; uygulamada görünen kod ile GitHub'a giden kod aynıdır.
"""
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import tarfile
import threading
import time
import urllib.error
import urllib.request

KOK = os.path.dirname(os.path.realpath(__file__))
KATALOG = os.environ.get("MANAV_KATALOG") or os.path.join(KOK, "katalog")
ONBELLEK = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "manav")

VERI = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "manav")
GITHUB = os.environ.get("MANAV_GITHUB") or "https://github.com/"

TURLER = {"masaustu": "Masaüstü", "oyun": "Oyun", "eklenti": "GNOME eklentisi", "android": "Android", "film": "Film"}

HARIC = """\
# derleme çıktıları
build/
dist/
out/
.gradle/
.godot/
node_modules/
__pycache__/
*.pyc
*.class
*.apk
*.aab
*.log
.hl/
# kişisel ve gizli
.env
.env.*
*.keystore
*.jks
*.p12
*.pem
local.properties
.claude/
# düzenleyici
.idea/
.vscode/
.DS_Store
"""

DILLER = {
    "py": "Python", "js": "JavaScript", "mjs": "JavaScript", "ts": "TypeScript", "tsx": "TypeScript", "jsx": "JavaScript",
    "java": "Java", "kt": "Kotlin", "c": "C", "h": "C", "cpp": "C++", "hpp": "C++", "rs": "Rust", "gd": "GDScript",
    "gdshader": "GLSL", "glsl": "GLSL", "frag": "GLSL", "vert": "GLSL", "css": "CSS", "html": "HTML", "sh": "Shell",
    "gradle": "Gradle", "xml": "XML",
}
RESIM = {"png", "jpg", "jpeg", "webp", "gif", "svg"}
MB = 1024 * 1024


class Hata(Exception):
    pass


def calistir(*komut, cwd=None, izin=(0,)):
    try:
        s = subprocess.run(komut, cwd=cwd, capture_output=True, text=True, errors="replace",
                           env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GH_PROMPT_DISABLED": "1"})
    except FileNotFoundError:
        raise Hata(f"Bu iş için '{komut[0]}' programı gerekli, bu bilgisayarda yok.")
    if s.returncode not in izin:
        raise Hata((s.stderr or s.stdout).strip()[-600:] or f"{komut[0]} başarısız oldu")
    return s.stdout


# ── katalog ──────────────────────────────────────────────────────────

def yol(kid):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", kid or ""):
        raise Hata(f"geçersiz uygulama kimliği: {kid!r}")
    return os.path.join(KATALOG, kid)


def klasor(u):
    """Proje klasörü; bu bilgisayarda yoksa Manav'ın GitHub'dan indirdiği kopya."""
    k = os.path.realpath(os.path.expanduser(u["klasor"]))
    return k if os.path.isdir(k) else os.path.join(VERI, "projeler", u["id"])


def oku(kid):
    try:
        with open(os.path.join(yol(kid), "uygulama.json"), encoding="utf-8") as f:
            u = json.load(f)
    except (OSError, ValueError) as e:
        raise Hata(f"{kid} okunamadı: {e}")
    u["id"] = kid
    return u


def yaz(u):
    d = yol(u["id"])
    os.makedirs(d, exist_ok=True)
    hedef = os.path.join(d, "uygulama.json")
    with open(hedef + ".tmp", "w", encoding="utf-8") as f:
        json.dump({k: v for k, v in u.items() if k != "id"}, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(hedef + ".tmp", hedef)


def liste():
    """Pencerenin çizdiği bütün uygulamalar; bozuk kayıt diğerlerini düşürmez."""
    cikti = []
    try:
        adlar = sorted(os.listdir(KATALOG))
    except OSError:
        return cikti
    for kid in adlar:
        if not os.path.isfile(os.path.join(KATALOG, kid, "uygulama.json")):
            continue
        try:
            u = oku(kid)
            d = yol(kid)
        except Hata as e:
            print(e)
            continue
        simge = next((os.path.join(d, f"simge.{x}") for x in ("svg", "png") if os.path.exists(os.path.join(d, f"simge.{x}"))), None)
        ek = os.path.join(d, "ekran")
        ekran = [os.path.join(ek, x) for x in sorted(os.listdir(ek)) if x.rsplit(".", 1)[-1].lower() in RESIM] if os.path.isdir(ek) else []
        cikti.append({**u, "simge": simge, "ekran": ekran, "turAd": TURLER.get(u.get("tur"), "Uygulama"),
                      "var": os.path.isdir(klasor(u)), "kurulu": kurulu(u)})
    cikti.sort(key=lambda u: u.get("eklendi", ""), reverse=True)
    return cikti


# ── kaynak ───────────────────────────────────────────────────────────

def dosyalar(u):
    """Projenin kaynak dosyaları (göreli yol). Git deposu değilse aynı kurallar boş bir depoyla uygulanır."""
    k = klasor(u)
    if not os.path.isdir(k):
        raise Hata("Proje klasörü bu bilgisayarda yok.")
    ek = [a for h in u.get("haric", []) for a in ("-x", h)]
    if os.path.exists(os.path.join(k, ".git")):
        ham = calistir("git", "ls-files", "-z", "-co", "--exclude-standard", *ek, cwd=k)
    else:
        bos = os.path.join(ONBELLEK, "bos.git")
        if not os.path.isdir(bos):
            calistir("git", "init", "-q", "--bare", bos)
        kural = os.path.join(ONBELLEK, "haric")
        with open(kural, "w", encoding="utf-8") as f:
            f.write(HARIC)
        ham = calistir("git", f"--git-dir={bos}", f"--work-tree={k}", "ls-files", "-z", "-o",
                       f"--exclude-from={kural}", "--exclude-per-directory=.gitignore", *ek, cwd=k)
    return sorted({x for x in ham.split("\0") if x and os.path.isfile(os.path.join(k, x))})


def metin_oku(tam, sinir=5 * MB):
    """Metin dosyasıysa içeriği, ikiliyse None."""
    with open(tam, "rb") as f:
        b = f.read(sinir)
    if b"\0" in b[:8192]:
        return None
    return b.decode("utf-8", "replace")


def dosya(u, goreli):
    if goreli not in dosyalar(u):
        raise Hata("Bu dosya projede yok.")
    tam = os.path.join(klasor(u), goreli)
    if not os.path.realpath(tam).startswith(klasor(u) + os.sep):
        raise Hata("Bu bağlantı proje klasörünün dışını gösteriyor.")
    boyut = os.path.getsize(tam)
    uz = goreli.rsplit(".", 1)[-1].lower()
    if uz in RESIM and uz != "svg":
        return {"tur": "resim", "yol": tam, "boyut": boyut}
    m = metin_oku(tam, 600_000)
    if m is None:
        return {"tur": "ikili", "boyut": boyut}
    return {"tur": "metin", "metin": m, "boyut": boyut, "kesik": boyut > 600_000}


def ozet(u):
    k = klasor(u)
    d = dosyalar(u)
    diller, satir, boyut, son = {}, 0, 0, 0
    for x in d:
        tam = os.path.join(k, x)
        st = os.stat(tam)
        boyut += st.st_size
        son = max(son, st.st_mtime)
        dil = DILLER.get(x.rsplit(".", 1)[-1].lower())
        if not dil or st.st_size > MB or ".min." in x:
            continue
        m = metin_oku(tam)
        if m:
            n = m.count("\n") + 1
            satir += n
            diller[dil] = diller.get(dil, 0) + n
    return {"dosyalar": d, "satir": satir, "boyut": boyut, "son": son,
            "diller": sorted(diller.items(), key=lambda t: -t[1])}


# ── GitHub ───────────────────────────────────────────────────────────

GIZLI_AD = re.compile(r"(^|/)(\.env(\..*)?|id_(rsa|ed25519)|credentials\.json|local\.properties|.*\.(keystore|jks|p12|pem|key))$", re.I)
GIZLI_METIN = [
    ("GitHub anahtarı", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{30,}")),
    ("Claude API anahtarı", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("API anahtarı", re.compile(r"\bsk-[A-Za-z0-9_-]{32,}|\bAIza[A-Za-z0-9_-]{35}|\bAKIA[A-Z0-9]{16}\b")),
    ("koda gömülü anahtar", re.compile(r"""(?i)(secret|key|anahtar|salt)[\w\[\] ]*=[^;\n"']{0,30}["'][0-9a-f]{32,}["']""")),
    ("özel anahtar", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("yazılı şifre", re.compile(r"""(?i)\b(password|passwd|sifre|şifre|secret|token|api_?key|storePassword|keyPassword)\b["']?\s*[:=]\s*["'][^"'\s]{6,}["']""")),
    ("e-posta adresi", re.compile(r"[\w.+-]+@(gmail|outlook|hotmail|icloud|proton|protonmail|live)\.\w+", re.I)),
]
KISISEL = re.compile(re.escape(os.path.expanduser("~")) + r"\b")


def tara(u):
    """(engeller, uyarılar, dosya sayısı, toplam bayt). `izinli` listesindeki dosyalar engel sayılmaz."""
    k, engel, uyari, toplam = klasor(u), [], [], 0
    izinli = set(u.get("izinli", []))
    liste_ = dosyalar(u)
    for x in liste_:
        tam = os.path.join(k, x)
        n = os.path.getsize(tam)
        toplam += n
        if n > 95 * MB:
            engel.append(f"{x}: {n // MB} MB, GitHub 100 MB üstünü almıyor")
        elif n > 20 * MB:
            uyari.append(f"{x}: {n // MB} MB, büyük dosya")
        if x in izinli:
            continue
        if GIZLI_AD.search(x):
            engel.append(f"{x}: gizli dosya adı")
            continue
        m = metin_oku(tam)
        if m is None:
            continue
        for ad, r in GIZLI_METIN:
            b = r.search(m)
            if b:
                engel.append(f"{x}:{m.count(chr(10), 0, b.start()) + 1}: {ad} olabilir")
        b = KISISEL.search(m)
        if b:
            uyari.append(f"{x}:{m.count(chr(10), 0, b.start()) + 1}: bu bilgisayara özel yol")
    return engel, uyari, len(liste_), toplam


def github_durum(u):
    """Yerel dosyalar GitHub'daki son gönderimle aynı mı? İnternete çıkmaz."""
    if not u.get("github"):
        return {"durum": "yok"}
    k = klasor(u)
    if k.startswith(VERI + os.sep):  # Manav'ın indirdiği kopya: gönderilecek bir şey yok
        return {"durum": "guncel", "degisen": [], "dal": "main"}
    if not os.path.isdir(os.path.join(k, ".git")):
        return {"durum": "bilinmiyor"}
    degisen = [x[3:] for x in calistir("git", "status", "--porcelain", "-z", "--no-renames", "-uall", cwd=k).split("\0") if x]
    ileri = calistir("git", "rev-list", "--count", "@{u}..HEAD", cwd=k, izin=(0, 128)).strip()
    dal = calistir("git", "branch", "--show-current", cwd=k).strip() or "main"
    return {"durum": "farkli" if degisen or ileri not in ("", "0") else "guncel", "degisen": degisen, "dal": dal}


def _readme(u):
    return f"# {u['ad']}\n\n{u['ozet']}\n" + (f"\n{u['aciklama'].strip()}\n" if u.get("aciklama") else "")


def yayinla(kid, gorunur=None, mesaj=None):
    """Projeyi GitHub'a koyar; zaten oradaysa değişiklikleri gönderir. gorunur: 'public' | 'private' (ilk seferde şart)."""
    u = oku(kid)
    k = klasor(u)
    ilk = not u.get("github")
    if ilk and gorunur not in ("public", "private"):
        raise Hata("İlk yayında herkese açık mı gizli mi olacağı seçilmeli.")
    engel, *_ = tara(u)
    if engel:
        raise Hata("Gönderilmedi, önce şunlara bakılmalı:\n" + "\n".join(engel[:12]))
    kisi = json.loads(calistir("gh", "api", "user"))
    # kişisel e-posta commit'lere yazılmasın
    kimlik = ("-c", f"user.name={kisi['login']}", "-c", f"user.email={kisi['id']}+{kisi['login']}@users.noreply.github.com")
    if not os.path.exists(os.path.join(k, ".git")):
        calistir("git", "init", "-q", "-b", "main", cwd=k)
    elif ilk:
        eski = calistir("git", "log", "--all", "--format=%ae", cwd=k, izin=(0, 128)).split()
        yabanci = sorted({e for e in eski if not e.endswith("noreply.github.com")})
        if yabanci and not u.get("gecmisTamam"):
            raise Hata("Bu projenin eski git geçmişi de herkese görünür olur. Geçmişteki adresler: " + ", ".join(yabanci))
    if ilk:
        # Kurallar .gitignore'a yazılır ki kaynak listesi ile gönderilen birebir aynı olsun.
        gi = os.path.join(k, ".gitignore")
        eski = metin_oku(gi) if os.path.exists(gi) else ""
        var = set(eski.splitlines())
        yeni = [s for s in ([] if eski else HARIC.splitlines()) + u.get("haric", []) if s not in var]
        if yeni:
            with open(gi, "a", encoding="utf-8") as f:
                f.write(("\n" if eski and not eski.endswith("\n") else "") + "\n".join(yeni) + "\n")
        if not any(x.lower().startswith("readme") for x in os.listdir(k)):
            with open(os.path.join(k, "README.md"), "w", encoding="utf-8") as f:
                f.write(_readme(u))
    calistir("git", "add", "-A", cwd=k)
    if calistir("git", "status", "--porcelain", cwd=k).strip():
        calistir("git", *kimlik, "commit", "-q", "-m", mesaj or ("İlk sürüm" if ilk else "Güncelleme"), cwd=k)
    if ilk:
        ad = f"{kisi['login']}/{u.get('repo') or kid}"
        calistir("gh", "repo", "create", ad, f"--{gorunur}", "--description", u["ozet"], "--source", k, "--remote", "origin", "--push")
        u["github"] = ad
        u["gorunur"] = gorunur
        yaz(u)
    else:
        calistir("git", "push", "-q", "-u", "origin", "HEAD", cwd=k)
    return u["github"]


# ── yükleme ve güncelleme ────────────────────────────────────────────
# uygulama.json "kur" alanı:
#   {"betik": "install.sh", "yollar": [...]}  yollar: kurulu kopyayı etkileyen dosyalar (yoksa hepsi)
#   {"flatpak": "uygulama.kimligi", "dosya": {"aarch64": "X.flatpak", "x86_64": "X.tar.gz"},
#    "arsiv": {"klasor": "X", "calistir": "x", "simge": "icon.png"}}  GitHub sürümünden (Releases)
#   {"not": "..."}  bitince gösterilecek hatırlatma

KURULU = os.path.join(VERI, "kurulu.json")
_kilit = threading.Lock()


def _kayit():
    try:
        with open(KURULU, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _kayit_yaz(kid, iz, **ek):
    with _kilit:
        k = _kayit()
        k[kid] = {"iz": iz, "tarih": time.strftime("%Y-%m-%d"), **ek}
        os.makedirs(VERI, exist_ok=True)
        with open(KURULU + ".tmp", "w", encoding="utf-8") as f:
            json.dump(k, f, indent=1)
        os.replace(KURULU + ".tmp", KURULU)


def kurulu(u):
    """Uygulama bu bilgisayarda yüklü mü? Menü girdisine ya da eklenti klasörüne bakar."""
    ac = u.get("ac") or {}
    ev = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    yerler = [ev, os.path.join(ev, "flatpak/exports/share")] + (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
    if ac.get("tur") == "masaustu":
        return any(os.path.exists(os.path.join(y, "applications", ac["deger"])) for y in yerler)
    if ac.get("tur") == "eklenti":
        return any(os.path.isdir(os.path.join(y, "gnome-shell/extensions", ac["deger"])) for y in yerler)
    return False


def _iz(u):
    """Kurulumu etkileyen dosyaların parmak izi; değişmişse kurulu kopya eskidir."""
    k, h = klasor(u), hashlib.sha256()
    yollar = (u.get("kur") or {}).get("yollar")
    for x in dosyalar(u):
        if yollar and not any(x == y or x.startswith(y.rstrip("/") + "/") for y in yollar):
            continue
        if not yollar and (x.startswith("dev/") or x.lower().startswith("readme") or x == ".gitignore"):
            continue
        with open(os.path.join(k, x), "rb") as f:
            h.update(x.encode() + b"\0" + hashlib.sha256(f.read()).digest())
    return h.hexdigest()[:20]


def _surum(s):
    return tuple(int(x) for x in re.findall(r"\d+", s or "")[:4])


def _son_surum(u):
    adres = f"repos/{u['github']}/releases/latest"
    try:
        istek = urllib.request.Request("https://api.github.com/" + adres, headers={"User-Agent": "Manav", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(istek, timeout=20) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if shutil.which("gh"):  # gizli depo ya da istek sınırı: varsa kendi girişinle dene
            return json.loads(calistir("gh", "api", adres))
        raise Hata("GitHub şu an yanıt vermiyor, biraz sonra yeniden dene." if e.code in (403, 429) else "Bu uygulama GitHub'da bulunamadı.")
    except OSError:
        raise Hata("GitHub'a ulaşılamadı. İnternet bağlantını kontrol et.")


def _paket(u):
    """(kurulu sürüm, son GitHub sürümü, bu bilgisayara uygun dosya ya da None)"""
    kur = u["kur"]
    eski = _kayit().get(u["id"], {}).get("surum")
    if not eski and shutil.which("flatpak"):
        m = re.search(r"Version:\s*(\S+)|Sürüm:\s*(\S+)", calistir("flatpak", "info", kur["flatpak"], izin=(0, 1)))
        eski = m and (m[1] or m[2])
    r = _son_surum(u)
    ad = (kur.get("dosya") or {}).get(platform.machine())
    return eski, r["tag_name"], next((a for a in r["assets"] if a["name"] == ad), None)


def _arsiv_kur(u, arsiv, surum):
    """tar.gz sürümünü ~/.local/share/manav/paketler altına açar, menüye ekler. Eski sürüm ancak yenisi hazır olunca silinir."""
    a = u["kur"]["arsiv"]
    hedef = os.path.join(VERI, "paketler", u["id"])
    yeni = hedef + ".yeni"
    shutil.rmtree(yeni, ignore_errors=True)
    os.makedirs(yeni)
    with tarfile.open(arsiv) as t:
        t.extractall(yeni, filter="data")
    if not os.access(os.path.join(yeni, a["klasor"], a["calistir"]), os.X_OK):
        raise Hata("İndirilen paket beklenen biçimde değil.")
    shutil.rmtree(hedef, ignore_errors=True)
    os.rename(yeni, hedef)
    k = os.path.join(hedef, a["klasor"])
    menu = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "applications")
    os.makedirs(menu, exist_ok=True)
    with open(os.path.join(menu, u["ac"]["deger"]), "w", encoding="utf-8") as f:
        f.write(f"[Desktop Entry]\nType=Application\nName={u['ad']}\nComment={u['ozet']}\nExec=\"{k}/{a['calistir']}\"\n"
                f"Icon={k}/{a['simge']}\nTerminal=false\nCategories={a.get('kategori', 'Utility;')}\n")
    _kayit_yaz(u["id"], "", surum=surum)


def guncelleme(u, internet=True):
    """Yüklü uygulamanın yeni hali var mı?"""
    if not kurulu(u):
        return False
    if (u.get("kur") or {}).get("flatpak"):
        if not internet:
            return False
        eski, yeni, dosya = _paket(u)
        return bool(dosya and eski and _surum(yeni) > _surum(eski))
    if not os.path.isdir(klasor(u)):
        return False
    if internet and u.get("github") and os.path.isdir(os.path.join(klasor(u), ".git")):
        calistir("git", "fetch", "-q", cwd=klasor(u))
    if _geride(u):
        return True
    iz, k = _iz(u), _kayit().get(u["id"])
    if not k:  # Manav'dan önce kurulmuş: bugünkü hali başlangıç say
        _kayit_yaz(u["id"], iz)
        return False
    return k["iz"] != iz


def _geride(u):
    s = calistir("git", "rev-list", "--count", "HEAD..@{u}", cwd=klasor(u), izin=(0, 128)).strip()
    return s.isdigit() and int(s) > 0


def _git_indir(komut, bildir, cwd=None):
    p = subprocess.Popen(komut, cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                         env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"})
    son, parca = [], b""
    while True:
        b = p.stderr.read(1)
        if b and b not in b"\r\n":
            parca += b
            continue
        satir, parca = parca.decode("utf-8", "replace").strip(), b""
        m = re.search(r"Receiving objects:\s+(\d+)%", satir)
        if m:
            bildir("indiriliyor", int(m[1]))
        elif satir and "%" not in satir:
            son.append(satir)
        if not b:
            break
    if p.wait():
        raise Hata("İndirilemedi:\n" + "\n".join(son[-4:]))


def _betik(betik, bildir):
    """Kurulum betiğini çalıştırır; "» " ile başlayan satırları ekrana iletir."""
    p = subprocess.Popen(["bash", betik], cwd=os.path.dirname(betik), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, errors="replace")
    son = []
    for satir in p.stdout:
        if satir.startswith("» "):
            bildir("kuruluyor", None, satir[2:].strip())
        elif satir.strip():
            son = (son + [satir.rstrip()])[-12:]
    if p.wait():
        raise Hata("\n".join(son)[-900:] or "Kurulum betiği yarıda kaldı.")


def kur(u, bildir):
    """İndirir ve kurar. bildir(aşama, yüzde|None, açıklama=None). Hata olursa eski kurulum yerinde kalır."""
    ayar = u.get("kur") or {}
    bildir("indiriliyor", 0)
    if ayar.get("flatpak"):
        _, yeni, dosya = _paket(u)
        if not dosya:
            raise Hata("Bu bilgisayar için hazır paket yok.")
        arsiv = dosya["name"].endswith(".tar.gz")
        if not arsiv and not shutil.which("flatpak"):
            raise Hata("Bu uygulama için önce Flatpak kurulmalı: https://flatpak.org/setup/")
        os.makedirs(ONBELLEK, exist_ok=True)
        yol_, boyut, ozet = os.path.join(ONBELLEK, u["id"] + ".indirme"), dosya["size"], hashlib.sha256()
        try:
            with urllib.request.urlopen(dosya["browser_download_url"], timeout=30) as r, open(yol_, "wb") as f:
                alinan = 0
                while b := r.read(1 << 18):
                    f.write(b)
                    ozet.update(b)
                    alinan += len(b)
                    bildir("indiriliyor", int(alinan * 100 / boyut))
            if alinan != boyut:
                raise Hata("İndirme yarım kaldı.")
            if dosya.get("digest") and dosya["digest"] != "sha256:" + ozet.hexdigest():
                raise Hata("İnen dosya bozuk çıktı, yeniden dene.")
            bildir("kuruluyor", None)
            if arsiv:
                return _arsiv_kur(u, yol_, yeni)
            # uygulamanın çalışma ortamı Flathub'dan gelir
            if "flathub" not in calistir("flatpak", "remotes", "--user", "--columns=name").split():
                calistir("flatpak", "remote-add", "--user", "--if-not-exists", "flathub", "https://dl.flathub.org/repo/flathub.flatpakrepo")
            calistir("flatpak", "install", "--user", "-y", "--noninteractive", "--or-update", "--bundle", yol_)
        finally:
            if os.path.exists(yol_):
                os.remove(yol_)
        return
    k = klasor(u)
    if not os.path.isdir(k):
        if not u.get("github"):
            raise Hata("Proje bu bilgisayarda yok, GitHub'da da yayınlanmamış.")
        gecici = k + ".iniyor"
        shutil.rmtree(gecici, ignore_errors=True)
        os.makedirs(os.path.dirname(k), exist_ok=True)
        _git_indir(["git", "clone", "--progress", "--depth", "1", GITHUB + u["github"], gecici], bildir)
        os.rename(gecici, k)
    elif u.get("github") and os.path.isdir(os.path.join(k, ".git")):
        _git_indir(["git", "fetch", "--progress"], bildir, cwd=k)
        if _geride(u):
            # yalnızca ileri sarma: buradaki gönderilmemiş değişikliklerin üstüne yazılmaz
            try:
                calistir("git", "merge", "--ff-only", "@{u}", cwd=k)
            except Hata:
                raise Hata("Bu bilgisayarda gönderilmemiş değişiklikler var, GitHub'daki yeni hal alınamadı.")
    bildir("indiriliyor", 100)
    betik = os.path.join(k, ayar.get("betik", "install.sh"))
    if not os.path.isfile(betik):
        raise Hata("Bu uygulamanın kurulum betiği yok.")
    iz = _iz(u)
    bildir("kuruluyor", None)
    _betik(betik, bildir)
    if not kurulu(u):
        raise Hata("Kurulum bitti ama uygulama menüde görünmüyor.")
    _kayit_yaz(u["id"], iz)


# ── katalog komutları ────────────────────────────────────────────────

def ekle(kid, alanlar, simge=None, ekranlar=None):
    try:
        u = oku(kid)
    except Hata:
        if os.path.exists(os.path.join(yol(kid), "uygulama.json")):
            raise
        u = {"id": kid, "eklendi": time.strftime("%Y-%m-%d")}
    u.update({a: v for a, v in alanlar.items() if v is not None})
    eksik = [a for a in ("ad", "ozet", "tur", "klasor") if not u.get(a)]
    if eksik:
        raise Hata("eksik alan: " + ", ".join(eksik))
    if u["tur"] not in TURLER:
        raise Hata("tür şunlardan biri olmalı: " + ", ".join(TURLER))
    if not os.path.isdir(klasor(u)):
        raise Hata(f"klasör yok: {u['klasor']}")
    for f in ([simge] if simge else []) + (ekranlar or []):
        if not os.path.isfile(f):
            raise Hata(f"dosya yok: {f}")
    yaz(u)
    d = yol(kid)
    if simge:
        for x in ("svg", "png"):
            if os.path.exists(os.path.join(d, f"simge.{x}")):
                os.remove(os.path.join(d, f"simge.{x}"))
        shutil.copyfile(simge, os.path.join(d, "simge." + simge.rsplit(".", 1)[-1].lower()))
    if ekranlar:
        ek = os.path.join(d, "ekran")
        yeni = ek + ".yeni"
        shutil.rmtree(yeni, ignore_errors=True)
        os.makedirs(yeni)
        for i, f in enumerate(ekranlar, 1):
            shutil.copyfile(f, os.path.join(yeni, f"{i:02d}.{f.rsplit('.', 1)[-1].lower()}"))
        shutil.rmtree(ek, ignore_errors=True)
        os.rename(yeni, ek)
    return u
