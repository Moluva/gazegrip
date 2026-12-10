# gazegrip

**Yapay zekâ ajanları için gözler ve eller.**

[![PyPI](https://img.shields.io/pypi/v/gazegrip.svg)](https://pypi.org/project/gazegrip/)
[![Python](https://img.shields.io/pypi/pyversions/gazegrip.svg)](https://pypi.org/project/gazegrip/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![GitHub](https://img.shields.io/badge/GitHub-Moluva%2Fgazegrip-181717?logo=github)](https://github.com/Moluva/gazegrip)

gazegrip, herhangi bir yapay zekâ ajanının bilgisayarını **görmesini** ve izin
verdiğin ölçüde **yönetmesini** sağlayan yerel bir
[MCP](https://modelcontextprotocol.io) sunucusudur. Windows, macOS ve Linux.

Model görüntü göremese bile çalışır: OCR pikselleri metne çevirir, erişilebilirlik
ağacı düğmeleri isimle verir, şablon eşleme ikonları bulur. Yani metin tabanlı bir
model de *"Kaydet düğmesine tıkla, pencereyi bekle, sonucu oku"* diyebilir.

```
[ AI ajanı ] ──MCP──> [ gazegrip ] ──> ekran · fare · klavye · pencereler · pano
                                       OCR · erişilebilirlik · şablon · shell
```

Bulut yok, hesap yok. Sunucu senin makinende çalışır; izin kapsamları ve onay
penceresi senin kontrolünde.

![gazegrip işaretli ekran görüntüsü](docs/demo.png)

*Her OCR bloğu numaralanır; metin tabanlı bir ajan ya da insan, tıklama
koordinatlarını önceden doğrulayabilir.*

> İngilizce tam dokümantasyon: [README.md](README.md)

## Kurulum

Python 3.10+ ve [uv](https://docs.astral.sh/uv/) önerilir:

```bash
uvx gazegrip serve        # kurmadan çalıştır
pipx install gazegrip     # veya kalıcı kur
gazegrip doctor           # ekran, imleç, pencere, pano ve OCR kontrolü
```

> **İlk PyPI sürümünden önce** doğrudan repodan çalıştırabilirsin:
>
> ```bash
> uvx --from git+https://github.com/Moluva/gazegrip gazegrip serve
> ```

## Bir istemciye bağlama

Komut her yerde aynı: `uvx gazegrip serve` (stdio).

**Claude Desktop** — `claude_desktop_config.json`:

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

**Cline / Roo** — `cline_mcp_settings.json` aynı `mcpServers` yapısı.

**OpenCode** — `~/.config/opencode/opencode.jsonc`:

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

**Cursor** — `~/.cursor/mcp.json`, yine `mcpServers`.

## Neler yapabilir?

- **Görmek:** `screenshot`, `ocr`, `find_text`, `pick_text`, `ui_tree`,
  `ui_find`, `find_image`
- **Kullanmak:** `mouse_click`, `mouse_drag`, `mouse_scroll`, `type_text`,
  `key_press`, `window_focus`, `ui_click`, `ui_set_value`
- **Beklemek:** `wait_for_text`, `wait_for_change`, `wait_for_window`,
  `wait_for_image`, `wait_until_stable` — sabit `sleep` yerine gerçek durumu
  bekler; ekran değişmediği sürece OCR'ı tekrarlamaz
- **Belirsizliği çözmek:** metin, görsel ve erişilebilirlik aramaları tüm
  adayları döndürür; aynı etikette iki hedef varsa tıklama araçları tahmin
  etmek yerine reddeder (`require_unique`, `context`, `index`)
- **Sormak:** reddin içinde hazır soru ve seçenekler gelir; `on_ambiguous="ask"`
  veya `ask_user` ile insana sorup cevabı tıklar
- **Harcamayı azaltmak:** önce yazı, kompakt OCR, `expect_text` ile aynı çağrıda
  doğrulama ve `include_image=false` ile tokensız kanıt
- **Doğrulamak:** `screenshot(mark="ocr", save="kanit.png")` kutuları numaralı
  çizer; `gazegrip run senaryo.json` PASS/FAIL raporu verir
- **İzlemek:** `gazegrip watch` tarayıcıda canlı MJPEG akışı

Önerilen sıra: `window_focus` + kısayol → `ui_tree`/`ui_find`/`ui_click` →
`find_text` → `find_image` → ham koordinat.

## Aynı etiket, iki hedef

Bu Discord'a özel değil: her arayüzde iki kontrol aynı etiketi taşıyabilir
(iki botun `/rank` komutu, arkadaki sayfanın ve diyaloğun "Kaydet" düğmesi,
listede tekrar eden kapatma ikonu, iki "Ara" alanı). İlk eşleşmeye tıklamak
yazı tura atmaktır.

```python
pick_text("/rank")                    # ambiguous=True, iki satır
pick_text("/rank", context="Tatsu")   # tek satır: aynı satırda Tatsu yazıyor
click_text("/rank", context="Tatsu")  # context aynı görsel satırda olmalı
ui_find("Kaydet")                     # iki aday: düğme ve menü öğesi
click_image("icons/kapat.png", index=2)
```

`click_text`, `click_image`, `ui_click` ve `ui_set_value` varsayılan olarak
`require_unique=true` ile çalışır: birden fazla farklı hedef eşleşirse hiçbir
şeye dokunmadan adayları döndürür. `index=N` bilinçli seçim, `context` ise
metin aramasında aynı satırdaki ayırt edici kelimedir.

Bir insan varsa karar vermek yerine sorun. Red, `kind="needs_choice"` ile hazır
bir soru ve her aday için bir seçenek döndürür:

```python
click_text("/rank")                     # reddeder, seçenekler: iki satır
click_text("/rank", on_ambiguous="ask") # sorar, cevabı tıklar
ask_user("Hangi hesap?", ["iş", "kişisel"])
```

`on_ambiguous="ask"` ve `ask_user`, istemci destekliyorsa MCP elicitation
kullanır; desteklemiyorsa seçenekleri döndürür, ajan kendi sohbetinde sorup
`index=N` ile tekrar dener. Soracak kimse yoksa reddetmek doğru sonuçtur.

## Hız: beklemek değil, durumu izlemek

Bir kare ve bir OCR sonucu `GAZEGRIP_CACHE_MS` (varsayılan 1000 ms) boyunca
yeniden kullanılır; her girdi eylemi (tıklama, tuş, yazma, kaydırma, odak)
önbelleği hemen temizler. Bu yüzden `pick_text` → `click_text` → `find_text`
zinciri aynı ekranda tek OCR yapar ve `cached: true` döner. `wait_for_*`
her zaman taze kare alır ama pikseller değişmedikçe OCR'ı atlar; kısa aralık
(0.2 sn) bu yüzden ucuzdur. `GAZEGRIP_CACHE_MS=0` ile tamamen kapatılabilir.

### Görüntü değil, algı harcayın

Bir ekran görüntüsü, sonraki her mesajda yeniden ödenen bir görüntüdür; yazı
neredeyse bedavadır. 1080p'de ölçüm: 1400 px görüntü ≈ 1.470 token, 800 px
≈ 480, kart boyu kırpım ≈ 230, aynı bölgenin OCR metni ≈ 200.

- Önce yazıyı okuyun: `find_text`, `pick_text`, `ocr(region=...)`, `ui_find`.
- Görüntüyü düzen, görünüm veya kanıt için alın; her eylemin öncesi/sonrası
  değil. `region=` ile kırpın, `max_width=800..1024` verin.
- `screenshot(save="kanit.png", include_image=false)` insana kanıt yazar,
  görüntüyü modele göndermez.
- `ocr(compact=true)` tam bloklar yerine `metin@x,y` satırları döndürür.
- `click_text(..., expect_text="Rank Card")` bulur, tıklar ve aynı çağrıda
  doğrular: daha az tur, kanıt olarak `verified`.
- `ask_user` / `on_ambiguous="ask"` beraberliği tahmine değil tek soruya çevirir.

Tam kontrol listesi: [`docs/SPEED.md`](docs/SPEED.md).

## Bekleme (sabit süre değil)

```json
{ "action": "wait_for_text", "text": "Kaydedildi", "timeout_s": 15 }
{ "action": "wait_for_text", "text": "/rank", "context": "Tatsu", "timeout_s": 5 }
{ "action": "wait_until_stable", "region": "0,0,600,400", "quiet_s": 0.6 }
{ "action": "wait_for_change", "region": "0,0,600,200", "threshold": 0.02 }
{ "action": "wait_for_window", "query": "Discord", "state": "focused" }
```

Zaman aşımında `ok: false, kind: "timeout"` döner; ajan tahmin etmek yerine
uyum sağlar.

## Senaryolar

```json
{
  "name": "not defterine yaz ve doğrula",
  "steps": [
    { "action": "focus", "query": "Notepad" },
    { "action": "type", "text": "merhaba gazegrip" },
    { "action": "assert_text", "text": "merhaba gazegrip" },
    { "action": "screenshot", "save": "snapshots/kanit.png", "mark": "ocr" }
  ]
}
```

```bash
gazegrip run examples/notepad.json
```

## Güvenlik

`GAZEGRIP_SCOPES` (varsayılan `read,input`):

- `read` — ekran, pencere, pano okuma, OCR
- `input` — fare, klavye, pano yazma, pencere odaklama
- `system` — shell (her çağrıda onay)
- `files` — dosya işlemleri (rezerve)

`GAZEGRIP_APPROVAL`: `prompt` (varsayılan, masaüstü onay penceresi), `auto`,
`deny`. Her karar `~/.gazegrip/audit.jsonl` dosyasına yazılır; yazılan metin ve
pano varsayılan olarak gizlenir.

> **Prompt injection:** ekrandaki yazı güvenilmez veridir. Güvenmediğin içeriği
> okurken `system` kapsamını kapalı tut ve onay penceresini gerçekten oku.

## Platformlar

| Özellik | Windows | macOS | Linux (X11) |
| --- | --- | --- | --- |
| Ekran / fare / klavye | ✅ | ✅ | ✅ |
| Pencere listesi/odak | ✅ | ✅ `pyobjc-framework-Quartz` | ✅ `wmctrl` / `xdotool` |
| Erişilebilirlik ağacı | ✅ UIA | — | — |
| OCR | ✅ Windows OCR + RapidOCR | ✅ RapidOCR | ✅ RapidOCR |

- macOS: Ekran Kaydı + Erişilebilirlik izni gerekir.
- Linux: Wayland genel girdi/yakalamayı kısıtlar; X11 oturumu kullan.
- Windows: yönetici pencerelerine UIPI nedeniyle girdi yapılamaz.

## OCR ve diller

Motor otomatik seçilir (`GAZEGRIP_OCR_ENGINE=auto`):

1. **Windows OCR** — kurulu **tüm dil paketlerini** tam Unicode ile okur
   (Türkçe aksanlar korunur). Dil paketleri: *Ayarlar → Saat ve dil*.
2. **RapidOCR** — macOS/Linux ve yedek. Sözlüğü Çince+İngilizce olduğu için
   aksan düşürebilir; eşleştirici aksan-duyarsız olduğu için aramalar yine
   çalışır.

Küçük yazılar için: `ocr(region="...", scale=2, enhance=True)`.

## Ayar ve CLI

| Değişken | Varsayılan | Açıklama |
| --- | --- | --- |
| `GAZEGRIP_HOME` | `~/.gazegrip` | Denetim kaydı klasörü |
| `GAZEGRIP_SCOPES` | `read,input` | Açık kapsamlar |
| `GAZEGRIP_APPROVAL` | `prompt` | Onay davranışı |
| `GAZEGRIP_OCR_ENGINE` | `auto` | `auto`, `winrt`, `rapidocr` |
| `GAZEGRIP_OCR_LANG` | sistem | OCR dil etiketi, ör. `tr` |
| `GAZEGRIP_SHELL_ALLOWLIST` | boş | `;` ile ayrılmış komut önekleri |

```bash
gazegrip serve [--http] [--preview]
gazegrip doctor
gazegrip snapshot kanit.png --mark ocr
gazegrip windows
gazegrip focus "Discord"
gazegrip ocr --scale 2 --enhance
gazegrip run examples/notepad.json [--json]
gazegrip watch
gazegrip audit -n 20
```

## Sınırlar

- Electron/Chromium uygulamaları (VS Code, Slack, Discord…) çoğu zaman boş UIA
  `Pane` döndürür; orada OCR kullanılır.
- Erişilebilirlik ağacı şu an yalnızca Windows.
- Windows OCR için dil paketi gerekir; ayrıca `winsdk` wheel'i şu an Python
  3.12'de bitiyor. Python 3.13'te gazegrip otomatik olarak RapidOCR kullanır.
- Yönetici pencereleri ve UAC güvenli masaüstü kontrol edilemez.
- Bu bir **sandbox değildir**; makineyi zaten kontrol edebilen kullanıcı için
  yerel bir otomasyon aracıdır.

## Katkı ve lisans

[CONTRIBUTING.md](CONTRIBUTING.md) ve [SECURITY.md](SECURITY.md). Değişiklikler
[CHANGELOG.md](CHANGELOG.md) içinde. Lisans: MIT ([LICENSE](LICENSE)).
