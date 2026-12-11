# gazegrip

**Yapay zekâ ajanları için gözler ve eller.**

[![PyPI](https://img.shields.io/pypi/v/gazegrip.svg)](https://pypi.org/project/gazegrip/)
[![Python](https://img.shields.io/pypi/pyversions/gazegrip.svg)](https://pypi.org/project/gazegrip/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![MCP](https://img.shields.io/badge/protocol-MCP-6f42c1.svg)](https://modelcontextprotocol.io)
[![GitHub](https://img.shields.io/badge/GitHub-Moluva%2Fgazegrip-181717?logo=github)](https://github.com/Moluva/gazegrip)
[![Discord](https://img.shields.io/badge/Discord-join%20the%20server-5865F2?logo=discord&logoColor=white)](https://discord.gg/M4sP3ytmFk)

[English](README.md) · **Türkçe** · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [العربية](README.ar.md)

<p align="center">
  <a href="docs/images/gazegrip-demo.mp4"><img src="docs/images/gazegrip-demo.gif" width="900" alt="Bir yapay zeka ajaninin Discord'u acip Moluva sunucusunu secmesi, #general kanalini okumasi ve 14 OCR kutusunu isaretlemesi"></a>
</p>

*On bir saniye, tek bir metin modeli: Discord'u aç, sunucuyu bul, kanalı oku, işaretlediği her kutuyu doğrula. [Tam kalite MP4](docs/images/gazegrip-demo.mp4).*

gazegrip, bir yapay zekâ ajanına ekranını, faresini, klavyesini ve pencerelerini
kullandıran yerel bir [MCP](https://modelcontextprotocol.io) sunucusudur. Windows,
macOS ve Linux'ta çalışır. Bulut yok, hesap yok.

Ajanın görüntü modeli görmesi gerekmez. OCR metni koordinatlarıyla verir, Windows
erişilebilirlik ağacı düğmeleri isimle sunar, şablon eşleme ikonları bulur. Metin
tabanlı bir model de "Kaydet'e tıkla, diyaloğu bekle, sonucu oku" akışını
yürütebilir.

```
[ AI ajanı ] ──MCP──> [ gazegrip ] ──> ekran · fare · klavye · pencereler · pano
                                      OCR · erişilebilirlik · şablon · shell
```

![gazegrip işaretli ekran görüntüsü](docs/demo.png)

*Her OCR bloğu numara taşır; ajan ya da insan, tıklama koordinatlarını önceden
kontrol edebilir.*

## Neler görünüyor

Bir oyun lobisi de sıradan bir hedeftir. Ajan kontrolleri isimle ister ve gerçek
sınırlarını alır:

![Beş hedefi işaretlenmiş oyun lobisi](docs/images/game-lobby.png)

*Play, Invite friend, açık parti yuvası, sunucu adı ve sohbet kutusu. Her kutu
öğenin kendi ölçüsünden çizildi.*

Aynı lobide iki düğme **Join** yazıyor: biri parti daveti, diğeri açık maç için.
İlk eşleşmeye tıklamak yazı tura atmaktır:

![İki Join düğmesi ve tek soru](docs/images/ambiguous-join.png)

*gazegrip iki satırı da döndürür ve hangisinin tıklanacağını sorar. Cevap gelene
kadar hiçbir şeye dokunulmaz.*

Web sayfaları da aynı şekilde çalışır. Bu depo, bütün bölgeleri işaretlenmiş
halde:

![Bölgeleri işaretlenmiş gazegrip deposu](docs/images/github-repo.png)

*Başlık eylemleri, sekmeler, dal çubuğu, dosya listesi, README, About, sürümler
ve diller. Ajan bunlardan birini etikete ya da indekse göre seçebilir.*

## İçindekiler

- [Neden gazegrip](#neden-gazegrip)
- [Kurulum](#kurulum)
- [Ajanı bağlama](#ajanı-bağlama)
- [İlk çalıştırma](#ilk-çalıştırma)
- [Araçlar](#araçlar)
- [Ekranı izleyen beklemeler](#ekranı-izleyen-beklemeler)
- [Aynı ada sahip iki kontrol](#aynı-ada-sahip-iki-kontrol)
- [Hız ve token](#hız-ve-token)
- [Kontrol edilebilir kanıt](#kontrol-edilebilir-kanıt)
- [Senaryolar](#senaryolar)
- [Canlı önizleme](#canlı-önizleme)
- [Koordinatlar](#koordinatlar)
- [Güvenlik](#güvenlik)
- [Platformlar](#platformlar)
- [OCR ve diller](#ocr-ve-diller)
- [Ayarlar](#ayarlar)
- [CLI](#cli)
- [Nasıl kuruldu](#nasıl-kuruldu)
- [Sınırlar](#sınırlar)
- [Sorun giderme](#sorun-giderme)
- [Katkı](#katkı)

## Neden gazegrip

Çoğu bilgisayar kullanımı yığını bir görüntü modeli varsayar. gazegrip hiçbir
şey varsaymaz:

| Katman | Ajanın aldığı | Görüntü gerekir mi? |
| --- | --- | --- |
| Erişilebilirlik ağacı (Windows UIA) | Düğmeler, alanlar ve menüler, **isim** ve koordinatla | hayır |
| OCR | Her metin satırı ve **tıklanabilir merkezi** | hayır |
| Şablon eşleme | İkonlar ve canvas kontrolleri, **görüntü kırpımıyla** | hayır |
| Ekran görüntüsü | Pikseller, düz ya da **numaralı kutularla** | isteğe bağlı |

Geri kalanı gösteri için değil, uzun süreli iş için kuruldu:

- Konumlandırıcılar her adayı döndürür. Belirsiz hedef tahmin edilmez, reddedilir.
- Beklemeler sabit saniye uyumak yerine gerçek durumu yoklar.
- Bir yakalama ve bir OCR geçişi bul, tıkla ve doğrula adımına hizmet eder.
- Metin öncelikli araçlar görüntü tokenını düşük tutar; `include_image=false`
  insana kanıt yazar, modele görüntü göndermez.
- Kapsamlar ve onay penceresi ajanın ne yapabileceğine karar verir.
- Aynı sunucu stdio veya HTTP üzerinden MCP konuşur: Claude Desktop, Cline, Roo,
  OpenCode, Cursor ya da kendi yazdığın ajan.
- Hiçbir şey makineden çıkmaz, telemetri toplanmaz.

## Kurulum

Python 3.10 veya üzeri gerekir. En kısa yol [uv](https://docs.astral.sh/uv/):

```bash
# kurmadan çalıştır
uvx gazegrip serve

# ya da komut olarak kur
pipx install gazegrip
gazegrip doctor
```

İlk PyPI sürümünden önce depodan çalıştırabilirsin:

```bash
uvx --from git+https://github.com/Moluva/gazegrip gazegrip serve
```

`doctor`, ekran, imleç, pencere, pano ve OCR motoru için JSON raporu yazar:

```json
{
  "version": "0.5.0",
  "platform": "win32",
  "checks": {
    "screen": { "ok": true, "value": [{ "index": 1, "width": 1920, "height": 1080 }] },
    "ocr": { "ok": true, "value": { "engine": "winrt", "languages": ["tr"] } }
  }
}
```

`pip install gazegrip` de aynı şekilde çalışır.

## Ajanı bağlama

Komut her yerde aynı: `uvx gazegrip serve` (stdio). İzinleri ortam değişkeni
`GAZEGRIP_SCOPES` seçer.

**Claude Desktop**, macOS'ta `~/Library/Application Support/Claude/`, Windows'ta
`%APPDATA%\Claude\` altındaki `claude_desktop_config.json` dosyasını okur:

```json
{
  "mcpServers": {
    "gazegrip": {
      "command": "uvx",
      "args": ["gazegrip", "serve"],
      "env": { "GAZEGRIP_SCOPES": "read,input" }
    }
  }
}
```

Windows'ta istemci `uvx` bulamazsa `uvx.exe` tam yolunu ver.

**Cline ve Roo**, aynı `mcpServers` yapısıyla `cline_mcp_settings.json` okur.

**OpenCode**, `~/.config/opencode/opencode.jsonc` okur:

```jsonc
{
  "mcp": {
    "servers": {
      "gazegrip": {
        "type": "local",
        "command": ["uvx", "gazegrip", "serve"],
        "environment": { "GAZEGRIP_SCOPES": "read,input" }
      }
    }
  }
}
```

**Cursor**, `~/.cursor/mcp.json` ya da proje içindeki `.cursor/mcp.json`
dosyasını okur.

Başka bir istemci için `uvx` ve `["gazegrip", "serve"]` argümanlarını kullan.
HTTP istersen `gazegrip serve --http --port 8000` komutu streamable HTTP'yi (ve
desteklenmeyen yerde SSE'yi) `127.0.0.1` üzerinde açar.

## İlk çalıştırma

Bir editöre yazıp sonucu kontrol eden küçük bir döngü:

```
screen_info()                         # ekran düzenini bir kez öğren
window_focus("Notepad")               # editörü öne getir
type_text("Sürüm kontrol listesi")    # yaz
key_press("ctrl+s")                   # Kaydet penceresini aç
wait_for_window("Kaydet", state="visible")
click_text("Kaydet")                  # OCR düğmeyi bulur, merkezine tıklar
wait_for_text("Sürüm kontrol listesi")
screenshot(mark="ocr", save="kanit.png")
```

MCP el sıkışmasındaki ajan talimatları şu sırayı öğretir:

1. `window_focus` ve `key_press`: klavye kısayolları en güvenilir yoldur.
2. `ui_tree`, `ui_click` ve `ui_set_value`: öğeleri isimle hedefle.
3. `find_text` ve `click_text`: erişilebilir isim yoksa OCR.
4. `find_image` ve `click_image`: ikonlar ve canvas arayüzleri.
5. `mouse_click`: ham koordinat, son çare.

## Araçlar

33 araç vardır ve hepsi MCP üzerinden açıktır. Hangi kapsamı istediği
[Güvenlik](#güvenlik) bölümündedir.

### Algılama (read)

| Araç | Ne yapar |
| --- | --- |
| `capabilities` | Açık kapsamlar, onay modu, OCR motoru, platform |
| `screen_info` | Ekranlar, piksel sınırları, imleç konumu |
| `screenshot` | Ekranı ya da bölgeyi yakalar; `mark="ocr"\|"ui"`, `save=path`, `include_image=false` |
| `window_list` | Görünür pencereler: başlık, süreç, sınırlar, odak |
| `ui_tree` | İsim, rol ve koordinatlarla erişilebilirlik ağacı |
| `ui_find` | Bulanık isimle öğeler; her biri rol ve sınırlarıyla |
| `ocr` | Ekrandaki tüm metin, puan ve merkezlerle; `compact=true` ise `metin@x,y` |
| `find_text` | Metni bulur; puan, satır metni ve merkezleri döndürür |
| `pick_text` | Etikete uyan satırları listeler ve belirsiz olup olmadığını söyler |
| `find_image` | Şablon kırpımını bulur; her eşleşmeyi döndürür |
| `wait_for_text` | Metin görünene kadar bekler; `context=` tek satıra daraltır |
| `wait_for_change` | Pikseller değişene kadar bekler |
| `wait_for_window` | Pencere görünür ya da odaklanmış olana kadar bekler |
| `wait_for_image` | Şablon görünene kadar bekler |
| `wait_until_stable` | Ekran ya da bölge hareket etmeyi bırakana kadar bekler |

### İnsanı işe katma

| Araç | Ne yapar |
| --- | --- |
| `ask_user` | En fazla 9 seçenekle soru sorar; istemci destekliyorsa elicitation kullanır |

### Girdi (input)

| Araç | Ne yapar |
| --- | --- |
| `mouse_move` | İmleci taşır |
| `mouse_click` | Tıklar, çift tıklar, her düğme |
| `mouse_drag` | Basar, taşır, bırakır |
| `mouse_scroll` | Tekerlek, isteğe bağlı konumda |
| `type_text` | Metin yazar ya da yapıştırır, Unicode güvenli |
| `key_press` | `enter`, `ctrl+s`, `alt+tab` ve benzeri |
| `window_focus` | Pencereyi öne getirir |
| `clipboard_write` | Pano metnini değiştirir |
| `ui_click` | Öğeyi isimle tıklar; kopyaları reddeder; `on_ambiguous="ask"`, `expect_text=` |
| `ui_set_value` | Alanı erişilebilir isimle doldurur; kopyaları reddeder |
| `click_text` | OCR bulur ve tıklar; `context=`, `index=`, `require_unique=`, `on_ambiguous="ask"`, `expect_text=` |
| `click_image` | Şablon bulur ve tıklar; `index=`, `require_unique=`, `on_ambiguous="ask"`, `expect_text=` |

### Sistem

| Araç | Ne yapar |
| --- | --- |
| `shell_exec` | Komut çalıştırır; `system` kapsamı ve her seferinde onay ister |

Hiçbiri uymuyorsa sabit gecikme için `wait` vardır.

## Ekranı izleyen beklemeler

Sabit uyumalar, kırılgan arayüz otomasyonunun en yaygın nedenidir. Bu araçlar
durumu yoklar ve değiştiği anda döner:

```json
{ "action": "wait_for_text", "text": "Kaydedildi", "timeout_s": 15 }
{ "action": "wait_for_text", "text": "Dışa aktar", "context": "PDF", "timeout_s": 5 }
{ "action": "wait_until_stable", "region": "0,0,600,400", "quiet_s": 0.6 }
{ "action": "wait_for_change", "region": "0,0,600,200", "threshold": 0.02 }
{ "action": "wait_for_window", "query": "Notepad", "state": "focused" }
{ "action": "wait_for_image", "template_path": "icons/ok.png" }
```

Zaman aşımında `ok: false, kind: "timeout"` ile `elapsed_s` ve `attempts` döner;
ajan tahmin etmek yerine uyum sağlar.

`wait_until_stable`, hâlâ hareket eden panel ya da menü içindir. Görüntü
`quiet_s` saniye boyunca sessiz kalınca döner; yarım çizilmiş liste eksik ya da
birleşmiş OCR bloğu üretmez. Beklemeler her aralıkta taze kare alır, ama OCR'ı
yalnızca pikseller değiştiyse çalıştırır (`ocr_runs` alanı), bu yüzden
`interval_s=0.2` ucuzdur.

## Aynı ada sahip iki kontrol

Her arayüz aynı etiketi iki kez gösterebilir: diyaloğun "Kaydet" düğmesi ve
arkadaki sayfanın "Kaydet" düğmesi, iki "Ara" alanı, her kartta tekrar eden
kapatma ikonu, tek lobide iki "Join" düğmesi. İlk eşleşmeyi seçmek tahmindir.

Konumlandırıcılar adayları saklamaz, döndürür:

```python
pick_text("Dışa aktar")                    # found=True, ambiguous=True, iki satır
pick_text("Dışa aktar", context="PDF")     # tek satır: PDF yazan satır
ui_find("Kaydet")                          # iki aday: düğme ve menü öğesi
find_image("icons/kapat.png")              # ikonun göründüğü her yer
```

Sonra belirli olana tıkla:

```python
click_text("Dışa aktar", context="PDF")    # context aynı görsel satırda olmalı
click_image("icons/kapat.png", index=2)
ui_click("Kaydet", index=0)                # erişilebilir isim ve bilinçli indeks
```

- `click_text`, `click_image`, `ui_click` ve `ui_set_value` varsayılan olarak
  `require_unique=true` kullanır. Birden fazla farklı hedef eşleşirse hiçbir şeye
  dokunmadan `candidates` döndürür. `require_unique=false` yalnızca her eşleşme
  gerçekten uygunsa kullanılmalıdır.
- `context`, **aynı görsel satırda** aranır; aynı etiketli iki menü satırını bu
  ayırır. Ayırt edici metin yoksa `index=N` bilinçli seçimdir.
- `find_text` `rows`, `find_image` her eşleşmeyi, `ui_find` her öğeyi rol ve
  sınırlarıyla döndürür. Ajan tıklamadan önce seçebilir.
- Klavye kısayolu, yazıyla filtreleyen kutu ya da erişilebilir isim varsa daha
  iyi hedeftir.

İnsan varsa onun yerine karar vermek yerine sor. Ret, `kind="needs_choice"` ve her
aday için bir seçenek taşıyan hazır bir soru döndürür:

```python
click_text("Dışa aktar")                     # reddeder, seçenekler: iki satır
click_text("Dışa aktar", on_ambiguous="ask") # sorar, cevabı tıklar
ask_user("Hangi hesap?", ["iş", "kişisel"])
```

`on_ambiguous="ask"` ve `ask_user`, istemci destekliyorsa MCP elicitation kullanır.
Desteklemiyorsa seçenekleri döndürür; ajan kendi sohbetinde sorup `index=N` ile
tekrar dener. Soracak kimse yoksa reddetmek doğru sonuçtur.

Tam tarif, klavye gezinmesi ve Electron notlarıyla birlikte
[`docs/AGENT_PLAYBOOK.md`](docs/AGENT_PLAYBOOK.md) içinde.

## Hız ve token

Doğruluk ve hız yalnızca her kontrol tüm ekranı yeniden okuduğunda çatışır.
gazegrip bir yakalamayı ve bir OCR geçişini `GAZEGRIP_CACHE_MS` (varsayılan
1000 ms) boyunca yaşatır:

- Değişmeyen ekranda `pick_text` → `click_text` → `find_text` aynı OCR sonucunu
  kullanır ve `cached: true` döner. Her girdi eylemi (tıklama, tuş, yazma,
  kaydırma, odak) önbelleği hemen siler.
- Beklemeler her zaman taze kare alır, pikseller değişmedikçe OCR'ı atlar.
- Bir bekleme ilk tatmin edici yoklamada döner. Asgari uyuma yoktur.

Önbelleği kapatmak için `GAZEGRIP_CACHE_MS=0`.

### Görüntü değil, algı harca

Ekran görüntüsü, sonraki her mesajda yeniden ödenen bir görüntüdür. Yazı neredeyse
bedavadır. 1080p masaüstünde 1400 px görüntü yaklaşık 1.470 token, 800 px yaklaşık
480, kart boyu kırpım yaklaşık 230, aynı bölgenin OCR metni yaklaşık 200 tutar.

- Önce yazıyı oku: `find_text`, `pick_text`, `ocr(region=...)`, `ui_find`.
- Görüntüyü düzen, görünüm ya da kanıt için al; her eylemin öncesi ve sonrası
  için değil. `region=` ile kırp, `max_width=800..1024` ver.
- `screenshot(save="kanit.png", include_image=false)` insana kanıt yazar,
  görüntüyü modele göndermez.
- `ocr(compact=true)` tam bloklar yerine `metin@x,y` satırları döndürür.
- `click_text(..., expect_text="Dışa aktarıldı")` bulur, tıklar ve aynı çağrıda
  doğrular; `verified` kanıttır.
- `ask_user` ve `on_ambiguous="ask"` beraberliği tahmine değil tek soruya çevirir.

Ölçülen sayılar ve OCR'ın dürüst sınırları
[`docs/SPEED.md`](docs/SPEED.md) içinde.

## Kontrol edilebilir kanıt

OCR ya da UI ağacının bulduğu her şeyin çevresine numaralı kutu iste:

```python
screenshot(mark="ocr", save="kanit.png")
```

Her kutunun indeksi vardır; `ocr` ya da `ui_tree` aynı metni ve koordinatları
döndürür. Bir insan ya da görüntü modeli, ajanın doğru şeye tıklamak üzere
olduğunu doğrulayabilir.

CLI'dan:

```bash
gazegrip snapshot kanit.png --mark ocr
gazegrip snapshot ui.png --mark ui --window "Notepad"
```

## Senaryolar

Senaryo, adımlardan ve doğrulamalardan oluşan bir JSON dosyasıdır. Bir kez
çalıştır, depoda tut, her değişiklikten sonra yeniden çalıştır:

```json
{
  "name": "not defterine yaz ve doğrula",
  "defaults": { "timeout_s": 10 },
  "steps": [
    { "action": "wait_for_window", "query": "Notepad", "state": "visible" },
    { "action": "focus", "query": "Notepad" },
    { "action": "type", "text": "merhaba gazegrip" },
    { "action": "assert_text", "text": "merhaba gazegrip" },
    { "action": "screenshot", "save": "snapshots/notepad.png", "mark": "ocr" }
  ]
}
```

```bash
gazegrip run examples/notepad.json
```

```
not defterine yaz ve doğrula: PASS (5 passed, 0 failed, 0 skipped, 3.14s)
```

`--json` makine tarafından okunabilir rapor verir, `--continue-on-error` hata
sonrası devam eder. Bir adım `"optional": true` olabilir. Eylemler odak, fare,
klavye, OCR, beklemeler, doğrulamalar, ekran görüntüsü, UI ağacı ve shell
kapsar; liste
[`src/gazegrip/core/scenario.py`](src/gazegrip/core/scenario.py) içindeki
`ACTIONS` sözlüğündedir.

Çalıştırılabilir örnek: [`examples/notepad.json`](examples/notepad.json).

## Canlı önizleme

Ajanın ne gördüğünü, imleç konumu ve odaklı pencereyle izle:

```bash
gazegrip watch                  # http://127.0.0.1:8765
gazegrip serve --preview        # MCP sunucusu ve canlı önizleme birlikte
```

Akış varsayılan olarak 5 fps MJPEG'dir. `/snapshot.jpg` tek kare, `/state` JSON
döndürür.

## Koordinatlar

Bütün koordinatlar mutlak sanal masaüstü pikselidir; başlangıç birincil ekranın
sol üst köşesidir. Çoklu monitörde negatif değerler geçerlidir.

- `monitor=0` tüm ekranları, `monitor=1..n` tek ekranı yakalar.
- Token tasarrufu için yakalama küçültülebilir. Yanıt `left`, `top`, `width`,
  `height` ve `scale` içerir:

```
screen_x = left + image_x / scale
screen_y = top  + image_y / scale
```

- `ui_tree`, `find_text`, `ocr` ve `find_image` sonuçları mutlak `center` ve
  `bounds` taşır; ölçekleme gerekmez.

## Güvenlik

İzin kapsamları `GAZEGRIP_SCOPES` ile ayarlanır (varsayılan `read,input`):

| Kapsam | Verdiği |
| --- | --- |
| `read` | Ekran görüntüsü, pencere listesi, pano okuma, OCR, UI ağacı |
| `input` | Fare, klavye, pano yazma, pencere odağı |
| `system` | Shell komutları, her zaman onayla |
| `files` | Dosya işlemleri (rezerve) |

Onay davranışı `GAZEGRIP_APPROVAL` ile ayarlanır:

- `prompt` (varsayılan): riskli eylemler masaüstünde İzin Ver/Reddet penceresi
  gösterir.
- `auto`: güvenilen makinelerde sormadan çalıştırır.
- `deny`: riskli eylemleri her zaman reddeder.

Her karar `~/.gazegrip/audit.jsonl` dosyasına eklenir. Yazılan metin ve pano
içeriği varsayılan olarak gizlenir; `GAZEGRIP_REDACT=0` bunu kapatır.
`GAZEGRIP_SHELL_ALLOWLIST`, `shell_exec` komutlarını öneklerle sınırlar.

> Ekrandaki yazı güvenilmez veridir. Bir web sayfasını okuyabilen ve shell
> çalıştırabilen ajan, bir şey çalıştırmaya kandırılabilir. Güvenilmeyen içerik
> okunurken `system` kapalı olsun ve onay penceresini gerçekten oku. Ayrıntı:
> [SECURITY.md](SECURITY.md).

## Platformlar

| Özellik | Windows | macOS | Linux (X11) |
| --- | --- | --- | --- |
| Ekran yakalama | ✅ | ✅ | ✅ |
| Fare ve klavye | ✅ | ✅ | ✅ |
| Pencere listesi ve odak | ✅ Win32 | ✅ `pyobjc-framework-Quartz` ile | ✅ `wmctrl` ya da `xdotool` |
| Erişilebilirlik ağacı | ✅ UI Automation | - | - |
| OCR | ✅ Windows OCR + RapidOCR | ✅ RapidOCR | ✅ RapidOCR |
| Canlı önizleme | ✅ | ✅ | ✅ |

Notlar:

- **macOS** için gazegrip'i başlatan uygulamaya Ekran Kaydı ve Erişilebilirlik
  izni ver. Pencere listesi için `pyobjc-framework-Quartz` kur; düz `uvx` onu
  içermez.
- **Linux** tarafında Wayland, genel girdi ve yakalamayı XWayland ile sınırlar.
  Tam kapsam için X11 oturumu ya da bileşenin portalını kullan.
- **Windows**: yönetici olmayan ajan yönetici pencerelerine yazamaz (UIPI), UAC
  güvenli masaüstü tasarım gereği dokunulamaz.

## OCR ve diller

gazegrip motoru otomatik seçer (`GAZEGRIP_OCR_ENGINE=auto`):

1. **Windows OCR** (`Windows.Media.Ocr`) kurulu her dil paketini tam Unicode ile
   okur: Türkçe, Kiril, Yunanca, Arapça, Japonca, Korece, Çince ve daha fazlası.
   Model indirmez. Dil eklemek için *Ayarlar → Saat ve dil*.
2. **RapidOCR** (paket içi PP-OCR ONNX) macOS ve Linux'ta ve yedek olarak çalışır.
   Sözlüğü Çince ve İngilizce olduğu için aksan düşürebilir (`bağlılık`,
   `baglllik` olabilir). Eşleştirme aksan-duyarsızdır, aramalar yine çalışır.

Elindekini kontrol et:

```bash
gazegrip doctor | grep -A4 '"ocr"'
```

Menü, rozet ve kartlardaki küçük yazılar için büyüt ve kontrastı artır:

```
ocr(region="...", scale=2, enhance=True)
```

`scale` tanımadan önce büyütür ve koordinatları geri eşler. `enhance` CLAHE
kontrast normalizasyonu uygular. RapidOCR özel modellere
`GAZEGRIP_OCR_REC_MODEL`, `GAZEGRIP_OCR_KEYS` ve `GAZEGRIP_OCR_DET_MODEL` ile
yönlendirilebilir.

## Ayarlar

Her ayar güvenli varsayılanı olan bir ortam değişkenidir.

| Değişken | Varsayılan | Anlamı |
| --- | --- | --- |
| `GAZEGRIP_HOME` | `~/.gazegrip` | Denetim kaydı klasörü |
| `GAZEGRIP_SCOPES` | `read,input` | Açık izin kapsamları |
| `GAZEGRIP_APPROVAL` | `prompt` | `prompt`, `auto` ya da `deny` |
| `GAZEGRIP_APPROVAL_TIMEOUT` | `120` | Pencere zaman aşımı, saniye |
| `GAZEGRIP_AUDIT` | `1` | JSONL denetim kaydı yaz |
| `GAZEGRIP_REDACT` | `1` | Metin ve pano argümanlarını gizle |
| `GAZEGRIP_SHELL_ALLOWLIST` | boş | `;` ile ayrılmış komut önekleri |
| `GAZEGRIP_MAX_CAPTURE_WIDTH` | `1920` | Varsayılan küçültme sınırı |
| `GAZEGRIP_MAX_OUTPUT_CHARS` | `20000` | Araç çıktısı kırpma sınırı |
| `GAZEGRIP_OCR_ENGINE` | `auto` | `auto`, `winrt` ya da `rapidocr` |
| `GAZEGRIP_OCR_LANG` | sistem | Windows OCR dil etiketi, örneğin `tr` |

## CLI

```bash
gazegrip serve [--http] [--host H] [--port P] [--preview [PORT]]
gazegrip doctor
gazegrip snapshot shot.png [--monitor N] [--region x,y,w,h] [--max-width N]
                          [--mark ocr|ui|auto] [--window QUERY]
gazegrip windows
gazegrip focus "Notepad"
gazegrip ui [--window QUERY] [--depth N] [--max-nodes N] [--text]
gazegrip ocr [--monitor N] [--region x,y,w,h] [--min-score F]
             [--scale F] [--enhance] [--engine auto|winrt|rapidocr]
gazegrip run scenario.json [--json] [--continue-on-error]
gazegrip watch [--host H] [--port P] [--fps N] [--max-width N] [--no-browser]
gazegrip audit [-n N]
```

## Nasıl kuruldu

```
src/gazegrip/
├── adapters/mcp_server.py   MCP araçları ve ajan talimatları (tek protokol katmanı)
├── core/
│   ├── ops.py               yakalama, pencereler, imleç, klavye, pano, shell
│   ├── ops_ui.py            erişilebilirlik eylemleri
│   ├── ops_vision.py        OCR arama, şablon eşleme, tıklama yardımcıları
│   ├── ops_wait.py          wait_for_* yoklama temelleri
│   ├── scenario.py          JSON senaryo çalıştırıcısı
│   └── context.py           arka uçları tembel içe aktarmayla bağlar
├── platforms/               Win32, UIA, Quartz, wmctrl/xdotool
├── vision/                  motor seçimi, Windows OCR, numaralı katmanlar
├── cli.py                   serve | doctor | snapshot | run | watch | …
├── watch.py                 MJPEG önizleme sunucusu
├── security.py              kapsamlar ve risk kapısı
├── approval.py              tkinter İzin Ver/Reddet penceresi
├── audit.py                 gizleme destekli JSONL kayıt
└── config.py                ortam değişkeni ayarları
```

Tasarım kuralları:

- Çekirdek hiçbir protokolü içe aktarmaz. MCP, CLI ve senaryolar aynı işlevleri
  çağırır.
- İşletim sistemine özgü içe aktarmalar tembel ya da platform koşulludur; başsız
  CI yeşil kalır.
- Her yetenek `security.require` üzerinden tam bir kez geçer.
- Ekran metni veridir, talimat değildir.

## Sınırlar

- **Electron ve Chromium uygulamaları** (VS Code, Slack, Teams) çoğu zaman boş
  UIA panelleri gösterir. Orada güvenilir yol OCR'dır.
- **Erişilebilirlik ağaçları** şimdilik yalnızca Windows. macOS AX ve Linux
  AT-SPI yol haritasında.
- **Windows OCR** dil paketi ister. Yoksa RapidOCR'ın Latin kapsamı kullanılır.
  `winsdk` tekerleği Python 3.12'de duruyor; Python 3.13 Windows'ta gazegrip
  otomatik olarak RapidOCR kullanır.
- **Yönetici pencereleri** yönetici olmayan süreçten otomatikleştirilemez (UIPI),
  UAC güvenli masaüstü kontrol edilemez.
- **Wayland** genel yakalama ve girdiyi sınırlar. X11 ya da portal kullan.
- **macOS** Ekran Kaydı ve Erişilebilirlik izni, pencere listesi için `pyobjc`
  ister.
- Bu bir **sandbox değildir**. Makineyi zaten kontrol edebilen kullanıcı için
  yerel bir otomasyon aracıdır.

## Sorun giderme

| Belirti | Çözüm |
| --- | --- |
| `screenshot` siyah | macOS Ekran Kaydı izni ya da Wayland kısıtı |
| `window_focus` `focused: false` | aynı bütünlük düzeyi; ön plan kilidi düzeltmesi en son sürümü ister |
| OCR hiçbir şey bulmuyor | Windows dil paketi kur ya da `scale=2, enhance=True` dene |
| OCR aksan düşürüyor | RapidOCR'da beklenir; Windows OCR ya da Latin model kur |
| `ui_tree` boş panel döndürüyor | Electron uygulaması; `find_text` ya da `click_text` kullan |
| `shell_exec` reddedildi | `system` kapsamını aç ve pencereyi onayla, ya da `GAZEGRIP_APPROVAL=auto` |
| MCP istemcisi araç göstermiyor | komutu elle çalıştır: `uvx gazegrip serve` |
| Her yerde zaman aşımı | gerçekçi `timeout_s` ile `wait_for_*` kullan ve `elapsed_s` oku |

Önce `gazegrip doctor` çalıştır. Ekran, imleç, pencereler, pano ve OCR'ı tek
seferde kontrol eder.

## Katkı

Hata bildirimleri ve pull request'ler açıktır. [CONTRIBUTING.md](CONTRIBUTING.md)
ile başla; güvenlik sorunları için özel bildirim kullan
([SECURITY.md](SECURITY.md)). Değişiklikler [CHANGELOG.md](CHANGELOG.md)
içindedir.

Sorular, otomasyon ekran görüntüleri ve öneriler için
[Discord sunucusuna](https://discord.gg/M4sP3ytmFk) bekleriz.

## Lisans

MIT. Bkz. [LICENSE](LICENSE).

---

[English](README.md) · **Türkçe** · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [العربية](README.ar.md)
