# Manav

Yaptığım uygulamaların durduğu bir manav tezgahı. Beğendiğini arabaya atıyorsun, kuruluyor ve buzdolabına giriyor.

![Tezgah](ekran/tezgah.png)

## Kurulum

Linux ve GNOME için. Terminale yapıştır:

```
git clone https://github.com/tarikoranje-alt/manav ~/.local/share/manav-uygulama && ~/.local/share/manav-uygulama/install.sh
```

Eksik paket varsa hangi komutla kurulacağını söyler. Sonra uygulama menüsünden **Manav**'ı aç.

Yeni eklenen uygulamaları görmek için:

```
git -C ~/.local/share/manav-uygulama pull
```

## Bilmekte fayda var

- Uygulamalar bu hesaptaki depolardan iner ve kendi klasörüne kurulur, yönetici şifresi istemez.
- GNOME eklentileri ilk kurulumdan sonra oturumu bir kez kapatıp açınca görünür. Oyun Kaydı ve Basket Ekranı'nın masaüstü modu GNOME 50 ister.
- Satranç, motorlarını kurulum sırasında derler. Bunun için `make` ve `g++` gerekir.
- Şarkestur bilgisayarda Java bulamazsa kendisi indirir (yaklaşık 200 MB).

## Başkalarının emeği

- Kod renklendirme: [highlight.js](https://highlightjs.org) (BSD-3-Clause, `web/hljs-LICENSE`)
