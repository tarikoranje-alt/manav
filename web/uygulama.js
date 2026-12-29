'use strict';
/* Adresler: #/ tezgah, #/u/<id> uygulama, #/k/<id>/<dosya yolu> kaynak kodu,
   #/araba alışveriş arabası, #/buzdolabi yüklü uygulamalar */
const $ = (s, k = document) => k.querySelector(s);
const sayfa = $('#sayfa');
const kacir = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const dosyaUrl = y => 'file://' + y.split('/').map(encodeURIComponent).join('/');
const sade = s => String(s ?? '').toLocaleLowerCase('tr').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/ı/g, 'i');
const sayi = n => n.toLocaleString('tr-TR');
const boyut = b => b < 1024 ? b + ' B' : b < 1048576 ? sayi(Math.round(b / 1024)) + ' KB' : (b / 1048576).toLocaleString('tr-TR', { maximumFractionDigits: 1 }) + ' MB';

const I = {
  ara: '<svg class="i" viewBox="0 0 24 24"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>',
  geri: '<svg class="i" viewBox="0 0 24 24"><path d="m14.5 5-7 7 7 7"/></svg>',
  ok: '<svg class="i" viewBox="0 0 24 24"><path d="m9 6 6 6-6 6"/></svg>',
  kod: '<svg class="i" viewBox="0 0 24 24"><path d="m8.5 7-5 5 5 5M15.5 7l5 5-5 5"/></svg>',
  klasor: '<svg class="i" viewBox="0 0 24 24"><path d="M3.5 18V6.5A1.5 1.5 0 0 1 5 5h4.2l2 2.5H19A1.5 1.5 0 0 1 20.5 9v9a1.5 1.5 0 0 1-1.5 1.5H5A1.5 1.5 0 0 1 3.5 18z"/></svg>',
  dosya: '<svg class="i" viewBox="0 0 24 24"><path d="M6 3.5h7.5L18.5 8.500V20.500H6zM13.500 3.500v5h5"/></svg>',
  araba: '<svg class="i" viewBox="0 0 24 24"><path d="M2.5 4h2.6l2.300 11h10.300l2.300-8H6"/><circle cx="9" cy="19" r="1.500"/><circle cx="16.500" cy="19" r="1.500"/></svg>',
  dolap: '<svg class="i" viewBox="0 0 24 24"><rect x="5.500" y="2.500" width="13" height="18" rx="2.500"/><path d="M5.500 9.500h13M9 5.500v1.500M9 12.500v3M8 20.500v1.500M16 20.500v1.500"/></svg>',
  github: '<svg class="i dolu" viewBox="0 0 16 16"><path d="M8 0C3.580 0 0 3.580 0 8c0 3.540 2.290 6.530 5.470 7.590.4.070.55-.17.55-.38 0-.19-.01-.82-.01-1.490-2.010.37-2.530-.49-2.690-.94-.09-.23-.48-.94-.82-1.130-.28-.15-.68-.52-.01-.53.63-.01 1.080.58 1.230.82.72 1.210 1.870.87 2.330.66.07-.52.28-.87.51-1.070-1.780-.2-3.640-.89-3.640-3.950 0-.87.31-1.590.82-2.150-.08-.2-.36-1.020.08-2.120 0 0 .67-.21 2.200.82.64-.18 1.320-.27 2-.27s1.360.09 2 .27c1.530-1.040 2.200-.82 2.200-.82.44 1.100.16 1.920.08 2.120.51.56.82 1.270.82 2.150 0 3.070-1.870 3.750-3.650 3.950.29.25.54.73.54 1.480 0 1.070-.01 1.930-.01 2.200 0 .21.15.46.55.38A8.010 8.010 0 0 0 16 8c0-4.420-3.580-8-8-8z"/></svg>',
};
const DIL_RENK = { Python: '#3d7ab5', JavaScript: '#d9b429', TypeScript: '#3178c6', Java: '#c06a28', Kotlin: '#9266e0', C: '#7d8b93', 'C++': '#d9578a', Rust: '#c98a63', GDScript: '#4a94a8', GLSL: '#5f7fc7', CSS: '#7a55b5', HTML: '#d9532c', Shell: '#6aa84f', Gradle: '#2f7f78', XML: '#8c9a5b' };
const UZANTI = { gd: 'python', gdshader: 'glsl', frag: 'glsl', vert: 'glsl', mjs: 'javascript', svg: 'xml', tscn: 'ini', godot: 'ini', cfg: 'ini', desktop: 'ini', service: 'ini', timer: 'ini' };

/* ── Python köprüsü ── */
let sayac = 0;
const bekleyen = new Map();
const iste = (op, a) => new Promise((tamam, red) => {
  bekleyen.set(++sayac, [tamam, red]);
  webkit.messageHandlers.manav.postMessage(JSON.stringify({ no: sayac, op, a }));
});
const yap = async (op, a) => { try { const r = await iste(op, a); if (typeof r === 'string') tost(r); return r; } catch (e) { tost(e.message); } };

let tostSaat;
function tost(m) {
  const t = $('#tost');
  t.textContent = m; t.classList.add('acik');
  clearTimeout(tostSaat); tostSaat = setTimeout(() => t.classList.remove('acik'), Math.max(2600, m.length * 55));
}

/* ── durum ── */
let araba = [], yeniVar = new Set(), bakiliyor = false;
let katalog = [], tur = '', aranan = '', imza = '', cizim = 0, vitrinKonum = 0;
const kapali = new Map(); // kaynak ağacında kapalı klasörler, uygulama başına
const bul = id => katalog.find(u => u.id === id);
const renkStil = u => `style="--renk:${/^#[0-9a-f]{6}$/i.test(u.renk) ? u.renk : '#6b8f71'}"`;
const simge = u => u.simge ? `<img class="simge" src="${kacir(dosyaUrl(u.simge))}" alt="">` : `<span class="simge">${kacir([...u.ad][0])}</span>`;

async function yenile() {
  const yeni = await iste('liste');
  const i = JSON.stringify(yeni);
  if (i === imza) return;
  katalog = yeni; imza = i;
  ciz();
}
/* Yüklü uygulamaların yeni hali var mı: önce yerel dosyalar, internet yarım saatte bir */
let sonInternet = 0;
async function guncellemeBak() {
  if (bakiliyor) return;
  bakiliyor = true;
  const internet = Date.now() - sonInternet > 18e5;
  const eski = [...yeniVar].sort().join();
  await Promise.all(katalog.filter(u => u.kurulu).map(async u => {
    try { await iste('guncelleme', { id: u.id, internet }) ? yeniVar.add(u.id) : (internet || !u.kur?.flatpak) && yeniVar.delete(u.id); } catch { /* internet yoksa eski bilgi kalsın */ }
  }));
  if (internet) sonInternet = Date.now();
  bakiliyor = false;
  if ([...yeniVar].sort().join() !== eski) tazele();
}
const mesgul = i => i && i.asama !== 'bitti' && i.asama !== 'hata';
const isi = id => araba.find(i => i.id === id);
/* Sayfa değişmeden, duruma bağlı parçaları tazeler */
function tazele() {
  for (const n of document.querySelectorAll('.yerler')) n.outerHTML = yerler();
  if ($('.arabaYer')) arabaDoldur();
  if ($('.dolapYer')) dolapDoldur();
  const u = $('.kunye') && bul(location.hash.split('/')[2]);
  if (u) $('#anaDugme').innerHTML = anaDugme(u);
}
function arabaGeldi(l) {
  const once = araba;
  araba = l;
  let bitti = false;
  for (const i of l) {
    const e = once.find(x => x.id === i.id);
    if (i.asama === 'bitti' && e?.asama !== 'bitti') {
      bitti = true; yeniVar.delete(i.id);
      if (!$('.arabaYer')) tost(`${bul(i.id)?.ad} buzdolabında${i.not ? '. ' + i.not : ''}`);
    }
    if (i.asama === 'hata' && e?.asama !== 'hata' && !$('.arabaYer')) tost(`${bul(i.id)?.ad} yüklenemedi, ayrıntısı arabada`);
  }
  // yalnız yüzde değiştiyse sayfayı baştan kurma
  if (once.map(i => i.id + i.asama).join() === l.map(i => i.id + i.asama).join()) { arabaYuzde(); return; }
  if (bitti) yenile().then(tazele); else tazele();
}

function ciz() {
  cizim++;
  $('#buyuk').hidden = true;
  if ($('#onay').open) $('#onay').close();
  const [, s, id, ...kalan] = location.hash.split('/').map(decodeURIComponent);
  if (s === 'araba') return arabaSayfa();
  if (s === 'buzdolabi') return dolapSayfa();
  const u = bul(id);
  if (s === 'u' && u) return detay(u);
  if (s === 'k' && u) return kaynak(u, kalan.join('/'));
  vitrin();
}

/* ── ortak: araba ve buzdolabı tabelaları ── */
function yerler() {
  const n = araba.filter(mesgul).length, h = location.hash;
  return `<nav class="yerler" aria-label="Yerler">
    <button data-git="#/araba" aria-current="${h === '#/araba'}">${I.araba}Araba${n ? `<b>${n}</b>` : yeniVar.size ? `<b class="yeni" title="Güncelleme var">${yeniVar.size}</b>` : ''}</button>
    <button data-git="#/buzdolabi" aria-current="${h === '#/buzdolabi'}">${I.dolap}Buzdolabım</button></nav>`;
}
const ustluk = () => `<div class="tente"><i></i></div><header class="askili"><button class="tabela" data-git="#/" aria-label="Tezgaha dön"><img src="../icon.svg" alt="">Manav</button>${yerler()}</header>`;

/* ── alışveriş arabası ── */
const ARABA_ARKA = `<svg viewBox="0 0 640 470" aria-hidden="true"><ellipse cx="345" cy="446" rx="235" ry="15" fill="var(--golge)"/>
  <path d="M118 96H604L560 318H176Z" fill="var(--tel-ic)"/><g fill="none" stroke="var(--tel-k)" stroke-width="4"><path d="M170 116H586M178 160H578M186 204H570M194 248H562"/><path d="M214 100 240 300M274 100 290 300M334 100V300M394 100 384 300M454 100 434 300M514 100 486 300"/></g></svg>`;
const ARABA_ON = `<svg viewBox="0 0 640 470" aria-hidden="true"><g fill="none" stroke="var(--tel)" stroke-linecap="round" stroke-linejoin="round">
  <g stroke-width="5"><path d="M133 154H594M144 210H583M156 266H572"/><path d="M178 98 218 316M246 98 272 316M314 98 326 316M382 98 380 316M450 98 434 316M518 98 488 316"/></g>
  <path stroke-width="11" d="M118 96H604L560 318H176Z"/><path stroke-width="11" d="M176 318 206 380H540"/><path stroke-width="11" d="M118 96 92 40H52"/></g>
  <path d="M66 40H20" stroke="#d94a3d" stroke-width="20" stroke-linecap="round"/>
  <g class="teker"><circle cx="228" cy="414" r="27" fill="#2b2f2c"/><circle cx="228" cy="414" r="11" fill="var(--tel)"/><path d="M228 393v42M207 414h42" stroke="#59605b" stroke-width="4"/></g>
  <g class="teker"><circle cx="512" cy="414" r="27" fill="#2b2f2c"/><circle cx="512" cy="414" r="11" fill="var(--tel)"/><path d="M512 393v42M491 414h42" stroke="#59605b" stroke-width="4"/></g></svg>`;
// sepetteki yerler: [soldan %, alttan %, eğim]; dipten yukarı dolar
const SEPET = [[57, 35, 0], [43, 35, -6], [71, 35, 7], [32, 46, -9], [50, 53, 5], [64, 53, -4], [79, 48, 9], [40, 66, 7], [57, 70, -6], [73, 67, 5]];
const ASAMA = { sirada: 'Sırada', indiriliyor: 'İndiriliyor', kuruluyor: 'Kuruluyor', bitti: 'Buzdolabında', hata: 'Yüklenemedi' };
const asamaYazi = i => i.asama === 'indiriliyor' ? `İndiriliyor %${i.yuzde}` : ASAMA[i.asama];

function arabaSayfa() {
  document.title = 'Alışveriş arabası';
  sayfa.innerHTML = `<div class="tezgah arabaYer">${ustluk()}<div class="kaydir"><div class="arabaIc">
    <section class="arabaCizim" aria-hidden="true">${ARABA_ARKA}<div class="sepet"></div>${ARABA_ON}</section>
    <section class="arabaYan"></section></div></div></div>`;
  arabaDoldur();
  guncellemeBak();
}
function arabaDoldur() {
  const icinde = araba.filter(i => i.asama !== 'bitti');
  $('.arabaCizim').classList.toggle('yolda', icinde.some(i => i.asama === 'indiriliyor' || i.asama === 'kuruluyor'));
  // yerinde duranlar yeniden düşmesin: yalnız eksikler eklenir, bitenler çıkar
  const sepet = $('.sepet');
  for (const e of [...sepet.children]) if (!icinde.some(i => i.id === e.dataset.kid)) e.remove();
  icinde.slice(0, SEPET.length).forEach((i, n) => {
    const u = bul(i.id);
    if (!u) return;
    let e = [...sepet.children].find(x => x.dataset.kid === i.id);
    if (!e) {
      e = document.createElement('div');
      e.className = 'parca'; e.dataset.kid = i.id;
      e.innerHTML = `<div class="dusen">${simge(u)}</div><span class="yuzde"></span>`;
      e.style.setProperty('--renk', u.renk || '#6b8f71');
      sepet.append(e);
    }
    const [x, y, r] = SEPET[n];
    e.style.left = x + '%'; e.style.bottom = y + '%'; e.style.setProperty('--e', r + 'deg');
  });
  const guncel = katalog.filter(u => yeniVar.has(u.id) && !mesgul(isi(u.id))), yok = katalog.filter(u => !u.kurulu && !isi(u.id));
  const sirali = (l, ad) => `<div class="onerilen">${l.map(u => `<div ${renkStil(u)}>${simge(u)}<span>${kacir(u.ad)}</span><button class="dugme" data-op="arabaya" data-id="${u.id}">${ad}</button></div>`).join('')}</div>`;
  $('.arabaYan').innerHTML = `
    ${araba.length ? `<div class="fis"><header><b>MANAV</b><span>${new Date().toLocaleDateString('tr-TR')}</span></header><ul>${araba.map(i => {
      const u = bul(i.id);
      return u ? `<li data-kid="${i.id}" class="${i.asama}"><div><b>${kacir(u.ad)}</b><span class="durum"></span>${i.asama === 'sirada' ? `<button data-op="arabadan" data-id="${i.id}">Çıkar</button>` : ''}</div>
        ${mesgul(i) ? '<small class="yazi"></small><div class="cubukcuk" role="progressbar" aria-valuemin="0" aria-valuemax="100"><i></i></div>' : ''}
        ${i.asama === 'hata' ? `<pre>${kacir(i.hata)}</pre><button data-op="arabaya" data-id="${i.id}">Yeniden dene</button>` : ''}
        ${i.asama === 'bitti' && i.not ? `<small>${kacir(i.not)}</small>` : ''}</li>` : '';
    }).join('')}</ul><footer>${araba.some(mesgul) ? `<span>Kalan</span><b>${araba.filter(mesgul).length}</b>` : `<button data-op="fisTemizle">Fişi at</button><button data-git="#/buzdolabi">Buzdolabını aç</button>`}</footer></div>`
      : `<h2>Araban boş</h2><p>${guncel.length || yok.length ? 'Aşağıdakileri arabaya atabilirsin. İnip kurulurken burada görürsün.' : 'Bütün uygulamalar yüklü ve güncel. Yenisi çıkınca burada görünecek.'}</p>`}
    ${guncel.length ? `<h3>Güncellemesi var${guncel.length > 1 ? '<button class="baglanti" data-op="hepsi">Hepsini at</button>' : ''}</h3>${sirali(guncel, 'Güncelle')}` : ''}
    ${yok.length ? `<h3>Yüklü değil</h3>${sirali(yok, 'Yükle')}` : ''}`;
  arabaYuzde();
}
function arabaYuzde() {
  for (const i of araba) {
    const e = document.querySelector(`.parca[data-kid="${i.id}"]`), li = document.querySelector(`.fis li[data-kid="${i.id}"]`);
    if (e) $('.yuzde', e).textContent = { indiriliyor: '%' + i.yuzde, kuruluyor: 'Kuruluyor', hata: 'Olmadı' }[i.asama] || '';
    if (!li) continue;
    $('.durum', li).textContent = asamaYazi(i);
    if ($('.yazi', li)) $('.yazi', li).textContent = i.yazi || '';
    const c = $('.cubukcuk', li);
    if (c) { c.classList.toggle('belirsiz', i.asama === 'kuruluyor'); $('i', c).style.width = i.asama === 'kuruluyor' ? '100%' : i.yuzde + '%'; i.asama === 'kuruluyor' ? c.removeAttribute('aria-valuenow') : c.setAttribute('aria-valuenow', i.yuzde); }
  }
  const b = $('#anaDugme .suren'), u = b && isi(location.hash.split('/')[2]);
  if (u) b.textContent = asamaYazi(u);
}

/* ── buzdolabı ── */
function dolapSayfa() {
  document.title = 'Buzdolabım';
  sayfa.innerHTML = `<div class="tezgah dolapYer">${ustluk()}<div class="kaydir"><div class="dolap"><div class="govde"><div class="lamba"></div><div class="raflar"></div>
    <div class="cekmece" aria-hidden="true"><i></i><i></i></div></div>
    <div class="kapi" aria-hidden="true"><div class="kapiIc"><span class="s1"></span><span class="s2"></span><span class="s3"></span></div><div class="kapiIc"><span class="s4"></span><span class="s5"></span></div><div class="kapiIc"><span class="s6"></span><span class="s7"></span><span class="s6"></span></div></div></div></div></div>`;
  dolapDoldur();
  guncellemeBak();
}
function dolapDoldur() {
  const l = katalog.filter(u => u.kurulu).sort((a, b) => a.ad.localeCompare(b.ad, 'tr'));
  const n = Math.max(1, Math.min(5, Math.floor(($('.raflar').clientWidth || 700) / 158))), sira = Math.max(2, Math.ceil(l.length / n));
  dolapSutun = n;
  $('.raflar').innerHTML = (l.length ? '' : '<p class="yok" role="status">Buzdolabı boş</p>') + Array.from({ length: sira }, (_, r) => `<div class="camRaf" style="--n:${n}">${l.slice(r * n, r * n + n).map(u => {
    const i = isi(u.id);
    return `<div class="yiyecek" ${renkStil(u)}><button class="yer" data-git="#/u/${u.id}" title="${kacir(u.ozet)}">${simge(u)}<b>${kacir(u.ad)}</b></button>
      ${mesgul(i) ? '<button class="hap" data-git="#/araba">Arabada</button>' : yeniVar.has(u.id) ? `<button class="hap yeni" data-op="arabaya" data-id="${u.id}">Güncelle</button>` : `<button class="hap" data-op="ac" data-id="${u.id}" aria-label="${kacir(u.ad)} uygulamasını aç">Aç</button>`}</div>`;
  }).join('')}</div>`).join('');
}
let dolapSutun = 0;
addEventListener('resize', () => { if ($('.raflar') && Math.max(1, Math.min(5, Math.floor($('.raflar').clientWidth / 158))) !== dolapSutun) dolapDoldur(); });

/* ── tezgah ── */
// Kasadaki yığın: [soldan %, alttan px, boy px, eğim]; arkadan öne, son sıradaki ortadaki üstte durur
const YIGIN = [[25, 116, 60, -9], [42, 121, 60, 6], [59, 118, 60, -5], [76, 115, 60, 10], [17, 88, 68, 8], [38, 94, 68, -7], [62, 93, 68, 7], [83, 87, 68, -9], [28, 60, 76, -6], [72, 60, 76, 7], [50, 63, 82, 0]];
const kasa = u => {
  const govde = ic => `<span class="ic-tahta"></span>${ic}<span class="on-tahta"></span>`;
  if (!u) return `<div class="sandik bosk" aria-hidden="true">${govde('')}</div>`;
  const yigin = YIGIN.map(([x, y, b, e], i) => `<span class="tane${i === YIGIN.length - 1 ? ' one' : ''}" style="left:${x}%;bottom:${y}px;--b:${b}px;--e:${e}deg">${simge(u)}</span>`).join('');
  return `<button class="sandik" data-git="#/u/${u.id}" ${renkStil(u)} title="${kacir(u.ozet)}" aria-label="${kacir(u.ad + ', ' + u.turAd + '. ' + u.ozet)}">
    ${govde('<span class="kagit"></span>' + yigin)}<span class="etiket"><b>${kacir(u.ad)}</b><small>${kacir(u.turAd)}${u.github ? I.github : ''}</small></span></button>`;
};
let sutun = 0, satir = 0;
const olcu = () => { const r = $('#raf'); return [Math.max(1, Math.floor(r.clientWidth / 262)), Math.max(1, Math.ceil(r.parentNode.clientHeight / 262))]; };

function vitrin() {
  document.title = 'Manav';
  const adet = {};
  for (const u of katalog) adet[u.turAd] = (adet[u.turAd] || 0) + 1;
  if (tur && !adet[tur]) tur = '';
  const turler = Object.keys(adet).sort((a, b) => adet[b] - adet[a]);
  sayfa.innerHTML = `<div class="tezgah"><div class="tente"><i></i></div>
    <header class="askili"><h1 class="tabela"><img src="../icon.svg" alt="">Manav</h1>
      ${yerler()}
      <label class="ara tahta">${I.ara}<input type="search" placeholder="Uygulama ara" aria-label="Uygulama ara" value="${kacir(aranan)}"></label></header>
    <div class="kaydir">${turler.length > 1 ? `<nav class="turler" aria-label="Türler">${['', ...turler].map(t => `<button data-tur="${kacir(t)}" aria-pressed="${t === tur}">${kacir(t || 'Tümü')}<span>${t ? adet[t] : katalog.length}</span></button>`).join('')}</nav>` : ''}<div id="raf"></div></div></div>`;
  $('.ara input').oninput = e => { aranan = e.target.value; raf(); $('.kaydir').scrollTop = 0; };
  raf();
  $('.kaydir').scrollTop = vitrinKonum;
}
function raf() {
  const a = sade(aranan.trim());
  const l = katalog.filter(u => (!tur || u.turAd === tur) && (!a || sade([u.ad, u.ozet, u.turAd, u.id].join(' ')).includes(a)));
  [sutun, satir] = olcu();
  const n = Math.max(satir, Math.ceil(l.length / sutun));
  const not = !katalog.length ? 'Tezgah henüz boş' : !l.length ? (a ? `“${kacir(aranan.trim())}” tezgahta yok` : 'Burada uygulama yok') : '';
  $('#raf').innerHTML = (not ? `<p class="yok" role="status">${not}</p>` : '') + Array.from({ length: n }, (_, r) =>
    `<div class="sira" style="--n:${sutun}">${Array.from({ length: sutun }, (_, c) => kasa(l[r * sutun + c])).join('')}</div>`).join('');
}
addEventListener('resize', () => { if ($('#raf') && olcu().join() !== [sutun, satir].join()) raf(); });

/* ── uygulama sayfası ── */
const AC_AD = { masaustu: 'Aç', eklenti: 'Aç / kapat', goster: 'Dosyayı göster', dosya: 'Aç' };
function anaDugme(u) {
  if (mesgul(isi(u.id))) return `<button class="dugme ana suren" data-git="#/araba">${asamaYazi(isi(u.id))}</button>`;
  if (!u.kurulu && !['goster', 'dosya'].includes(u.ac?.tur)) return `<button class="dugme ana" data-op="arabaya" data-id="${u.id}">Arabaya at</button>`;
  return `<button class="dugme ana" data-op="ac">${AC_AD[u.ac?.tur] || 'Aç'}</button>${yeniVar.has(u.id) ? `<button class="dugme" data-op="arabaya" data-id="${u.id}">Güncelle</button>` : ''}`;
}
function detay(u) {
  document.title = u.ad;
  const gh = u.github && `<button class="dugme" data-link="${kacir(u.github)}">${I.github}GitHub</button>`;
  sayfa.innerHTML = `<div class="kaydir" ${renkStil(u)}><div class="tente ince"><i></i></div>
    <div class="cubuk"><button class="duz" data-git="#/">${I.geri}Tezgah</button>${yerler()}</div>
    <div class="detay">
      <header class="kunye"><div class="kasa">${simge(u)}</div><div><h1>${kacir(u.ad)}</h1><p>${kacir(u.ozet)}</p>
        <div class="dugmeler">
          <span id="anaDugme">${anaDugme(u)}</span>
          ${u.var ? `<button class="dugme" data-git="#/k/${u.id}">${I.kod}Kaynak kodu</button>` : ''}
          ${gh || ''}
          ${u.var ? `<button class="dugme" data-op="klasor">${I.klasor}Klasör</button>` : ''}
        </div></div></header>
      ${u.ekran.length ? `<div class="ekranlar">${u.ekran.map((e, i) => `<button data-buyut="${i}" aria-label="Ekran görüntüsü ${i + 1}"><img src="${kacir(dosyaUrl(e))}" alt=""></button>`).join('')}</div>` : ''}
      <div class="iki${u.aciklama ? '' : ' tek'}">${u.aciklama ? `<div class="metin">${u.aciklama.split(/\n\s*\n/).map(p => `<p>${kacir(p)}</p>`).join('')}</div>` : ''}
        <dl class="bilgi"></dl></div>
    </div></div>`;
  bilgi(u);
}
async function bilgi(u) {
  const c = cizim;
  const satirlar = [['Tür', kacir(u.turAd)]];
  let ust = '';
  if (u.var) {
    const [o, d] = await Promise.all([iste('ozet', { id: u.id }), iste('durum', { id: u.id })].map(p => p.catch(e => ({ hata: e.message }))));
    if (c !== cizim) return;
    if (!o.hata) {
      const top = o.diller.reduce((t, x) => t + x[1], 0);
      if (top) ust = `<dd class="tam"><div class="serit">${o.diller.map(([a, n]) => `<i style="flex:${n};background:${DIL_RENK[a]}"></i>`).join('')}</div>
        ${o.diller.slice(0, 4).map(([a, n]) => `<span class="dil"><i style="background:${DIL_RENK[a]}"></i>${a} <b>%${Math.max(1, Math.round(n / top * 100))}</b></span>`).join('')}</dd>`;
      satirlar.push(['Kod', `${sayi(o.satir)} satır`], ['Dosya', `${sayi(o.dosyalar.length)} dosya, ${boyut(o.boyut)}`],
        ['Son değişiklik', new Date(o.son * 1000).toLocaleDateString('tr-TR', { day: 'numeric', month: 'long', year: 'numeric' })]);
    }
    satirlar.push(['GitHub', d.durum === 'yok' ? 'Henüz yayınlanmadı' : d.durum === 'guncel' ? 'Güncel'
      : d.durum === 'farkli' ? '<button class="baglanti" data-op="gonder">Değişiklikleri gönder</button>' : 'Yayında']);
  } else satirlar.push(['Kaynak', u.github ? 'GitHub’da' : 'Bu bilgisayarda yok']);
  if (u.gorunur === 'private') satirlar.push(['Görünürlük', 'Yalnızca sana açık']);
  $('.bilgi').innerHTML = ust + satirlar.map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join('');
}
async function gonder(u) {
  const d = await yap('durum', { id: u.id });
  if (!d) return;
  const n = d.degisen.length, k = $('#onay');
  k.innerHTML = `<form method="dialog"><h2>GitHub’a gönderilsin mi?</h2>
    <p>${n ? `${sayi(n)} dosya ${kacir(u.github)} deposuna gidecek.` : `Bekleyen kayıtlar ${kacir(u.github)} deposuna gidecek.`}${u.gorunur === 'private' ? '' : ' Depo herkese açık.'}</p>
    ${n ? `<ul>${d.degisen.slice(0, 200).map(x => `<li>${kacir(x)}</li>`).join('')}</ul><input name="mesaj" placeholder="Ne değişti? (isteğe bağlı)" aria-label="Ne değişti?" autocomplete="off">` : ''}
    <div class="dugmeler"><button class="dugme" value="" type="button" data-kapat>Vazgeç</button><button class="dugme ana" value="tamam">Gönder</button></div></form>`;
  k.returnValue = '';
  k.onclose = async () => {
    if (k.returnValue !== 'tamam') return;
    const b = $('[data-op=gonder]');
    if (b) { b.disabled = true; b.textContent = 'Gönderiliyor…'; }
    if (await iste('gonder', { id: u.id, mesaj: k.querySelector('input')?.value.trim() || null }).catch(e => void tost(e.message))) tost('GitHub güncellendi');
    if (location.hash === '#/u/' + u.id) bilgi(u);
  };
  k.showModal();
}

/* ── kaynak kodu ── */
async function kaynak(u, yol) {
  const c = cizim;
  document.title = u.ad + ' kaynak kodu';
  if ($('.kaynak')?.dataset.id !== u.id) {
    let o;
    try { o = await iste('ozet', { id: u.id }); } catch (e) { tost(e.message); location.replace('#/u/' + u.id); return; }
    if (c !== cizim) return;
    sayfa.innerHTML = `<div class="kaynak" data-id="${u.id}" ${renkStil(u)}>
      <div class="cubuk"><button class="duz" data-git="#/u/${u.id}" aria-label="Geri">${I.geri}</button>${simge(u)}<strong>${kacir(u.ad)}</strong>
        ${u.github ? `<button class="duz" data-link="${kacir(u.github)}">${I.github}GitHub</button>` : ''}<button class="duz" data-op="klasor">${I.klasor}Klasör</button></div>
      <div class="bolme"><div class="agac"><label class="ara">${I.ara}<input type="search" placeholder="Dosya ara" aria-label="Dosya ara"></label><div class="dallar"></div></div>
        <section class="kod"><div class="kodust"></div><div class="kodic"></div></section></div></div>`;
    const kok = $('.kaynak');
    kok.dosyalar = o.dosyalar;
    if (!kapali.has(u.id)) {
      // büyük projelerde klasörler kapalı gelsin
      const kl = new Set();
      if (o.dosyalar.length > 40) for (const d of o.dosyalar) d.split('/').slice(0, -1).forEach((_, i, a) => kl.add(a.slice(0, i + 1).join('/')));
      kapali.set(u.id, kl);
    }
    $('.agac input').oninput = () => agac(u);
  }
  const l = $('.kaynak').dosyalar;
  if (!l.length) { $('.kodic').innerHTML = '<p class="not">Bu projede gösterilecek dosya yok.</p>'; return; }
  if (!l.includes(yol)) yol = l.find(x => /^readme/i.test(x)) || l.find(x => !x.includes('/') && /\.(py|js|java|c|gd|sh)$/.test(x)) || l[0];
  $('.kaynak').dataset.yol = yol;
  yol.split('/').slice(0, -1).forEach((_, i, a) => kapali.get(u.id).delete(a.slice(0, i + 1).join('/')));
  agac(u);
  $('.dallar [aria-current=true]')?.scrollIntoView({ block: 'nearest' });
  let d;
  try { d = await iste('dosya', { id: u.id, yol }); } catch (e) { d = { tur: 'hata', metin: e.message, boyut: 0 }; }
  if (c !== cizim) return;
  $('.kodust').innerHTML = `<span class="yol">${kacir(yol)}</span><span class="boy">${boyut(d.boyut)}</span>
    ${d.tur === 'metin' ? '<button class="duz" data-kopya>Kopyala</button>' : ''}
    ${u.github ? `<button class="duz" data-link="${kacir(u.github + '/blob/HEAD/' + yol.split('/').map(encodeURIComponent).join('/'))}">GitHub’da gör</button>` : ''}`;
  const ic = $('.kodic');
  ic.scrollTo(0, 0);
  if (d.tur === 'resim') ic.innerHTML = `<img src="${kacir(dosyaUrl(d.yol))}" alt="">`;
  else if (d.tur !== 'metin') ic.innerHTML = `<p class="not">${d.tur === 'ikili' ? 'Bu dosya metin değil, burada gösterilemiyor.' : kacir(d.metin)}</p>`;
  else {
    ic.metin = d.metin;
    const uz = yol.split('.').pop().toLowerCase(), dil = UZANTI[uz] || uz;
    const renkli = hljs.getLanguage(dil) && d.metin.length < 300000 ? hljs.highlight(d.metin, { language: dil, ignoreIllegals: true }).value : kacir(d.metin);
    const n = d.metin.replace(/\n$/, '').split('\n').length;
    ic.innerHTML = `<pre class="no" aria-hidden="true">${Array.from({ length: n }, (_, i) => i + 1).join('\n')}</pre><pre class="yazi">${renkli}</pre>`;
    if (d.kesik) tost('Dosya çok büyük, yalnızca başı gösteriliyor.');
  }
}
function agac(u) {
  const kok = $('.kaynak'), a = sade($('.agac input').value.trim()), secili = kok.dataset.yol, kl = kapali.get(u.id);
  const dal = (d, y, ad) => `<button style="--d:${d}" data-git="#/k/${u.id}/${kacir(y.split('/').map(encodeURIComponent).join('/'))}" aria-current="${y === secili}" title="${kacir(y)}">${I.dosya}<span>${kacir(ad)}</span></button>`;
  if (a) {
    const l = kok.dosyalar.filter(x => sade(x).includes(a));
    $('.dallar').innerHTML = l.slice(0, 300).map(x => dal(0, x, x)).join('') || '<p class="not" style="padding:10px;color:var(--soluk)">Dosya bulunamadı</p>';
    return;
  }
  const agaci = { k: new Map(), d: [] };
  for (const x of kok.dosyalar) {
    let n = agaci;
    const p = x.split('/'), ad = p.pop();
    for (const s of p) { if (!n.k.has(s)) n.k.set(s, { k: new Map(), d: [] }); n = n.k.get(s); }
    n.d.push([x, ad]);
  }
  const ser = (n, d, on) => [...n.k].map(([ad, alt]) => {
    const y = on + ad, acik = !kl.has(y);
    return `<button class="kl" style="--d:${d}" data-klasor="${kacir(y)}" aria-expanded="${acik}">${I.ok}<span>${kacir(ad)}</span></button>` + (acik ? ser(alt, d + 1, y + '/') : '');
  }).join('') + n.d.map(([x, ad]) => dal(d, x, ad)).join('');
  $('.dallar').innerHTML = ser(agaci, 0, '');
}

/* ── olaylar ── */
document.addEventListener('click', e => {
  const buyuk = $('#buyuk');
  if (!buyuk.hidden) { buyuk.hidden = true; return; }
  const b = e.target.closest('button');
  if (!b) return;
  const v = b.dataset, u = bul(decodeURIComponent(location.hash.split('/')[2] || ''));
  if (v.git) { if ($('#raf')) vitrinKonum = $('.kaydir').scrollTop; location.hash = v.git; }
  else if (v.link) yap('link', { yol: v.link });
  else if ('tur' in v) { tur = v.tur; for (const x of b.parentNode.children) x.setAttribute('aria-pressed', x === b); raf(); }
  else if (v.op === 'gonder') gonder(u);
  else if (v.op === 'hepsi') for (const id of yeniVar) iste('arabaya', { id });
  else if (v.op === 'arabaya') { yap('arabaya', { id: v.id }); if (!$('.arabaYer')) tost(`${bul(v.id).ad} arabaya atıldı`); }
  else if (v.op) yap(v.op, { id: v.id || u?.id });
  else if (v.buyut) { buyuk.innerHTML = `<img src="${kacir(dosyaUrl(u.ekran[v.buyut]))}" alt="">`; buyuk.dataset.i = v.buyut; buyuk.hidden = false; }
  else if (v.klasor) { const kl = kapali.get(u.id); kl.delete(v.klasor) || kl.add(v.klasor); agac(u); }
  else if ('kopya' in v) yap('kopyala', { metin: $('.kodic').metin }).then(() => tost('Kopyalandı'));
  else if ('kapat' in v) $('#onay').close();
});
document.addEventListener('keydown', e => {
  const buyuk = $('#buyuk'), giris = $('.ara input');
  if (!buyuk.hidden) {
    const u = bul(location.hash.split('/')[2]), y = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (e.key === 'Escape') buyuk.hidden = true;
    else if (y) { const i = (+buyuk.dataset.i + y + u.ekran.length) % u.ekran.length; buyuk.dataset.i = i; $('img', buyuk).src = dosyaUrl(u.ekran[i]); }
    return;
  }
  if ($('#onay').open) return;
  const kutular = $('#raf') && [...document.querySelectorAll('button.sandik')], sira = kutular?.indexOf(document.activeElement);
  if (kutular?.length && document.activeElement === giris && (e.key === 'Enter' || e.key === 'ArrowDown')) {
    e.preventDefault();
    if (e.key === 'ArrowDown') kutular[0].focus(); else if (aranan.trim()) kutular[0].click();
    return;
  }
  const adim = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: sutun, ArrowUp: -sutun }[e.key];
  if (sira >= 0 && adim) { e.preventDefault(); (kutular[sira + adim] || (e.key === 'ArrowUp' ? giris : kutular[sira])).focus(); return; }
  if (giris && ((e.ctrlKey && e.key === 'f') || (e.key === '/' && document.activeElement.tagName !== 'INPUT'))) { e.preventDefault(); giris.focus(); giris.select(); }
  else if (e.key === 'Escape') {
    if (giris?.value) { giris.value = ''; giris.dispatchEvent(new Event('input')); }
    else if (location.hash.startsWith('#/k/')) location.hash = '#/u/' + location.hash.split('/')[2];
    else if (/^#\/(u\/|araba|buzdolabi)/.test(location.hash)) location.hash = '#/';
  }
});
addEventListener('hashchange', ciz);

window.MANAV = {
  cevap(no, r, hata) { const [t, x] = bekleyen.get(no) || []; bekleyen.delete(no); hata === null ? t?.(r) : x?.(new Error(hata)); },
  yenile: () => yenile().then(guncellemeBak),
  araba: arabaGeldi,
};
yenile().then(guncellemeBak);
