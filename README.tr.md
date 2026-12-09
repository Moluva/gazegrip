# gazegrip

**Yapay zekâ ajanları için gözler ve eller.**

[![PyPI](https://img.shields.io/pypi/v/gazegrip.svg)](https://pypi.org/project/gazegrip/)
[![Python](https://img.shields.io/pypi/pyversions/gazegrip.svg)](https://pypi.org/project/gazegrip/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![GitHub](https://img.shields.io/badge/GitHub-imKryvon%2Fgazegrip-181717?logo=github)](https://github.com/imKryvon/gazegrip)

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
> uvx --from git+https://github.com/imKryvon/gazegrip gazegrip serve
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

- **Görmek:** `screenshot`, `ocr`, `find_text`, `ui_tree`, `find_image`
- **Kullanmak:** `mouse_click`, `mouse_drag`, `mouse_scroll`, `type_text`,
  `key_press`, `window_focus`, `ui_click`, `ui_set_value`
- **Beklemek:** `wait_for_text`, `wait_for_change`, `wait_for_window`,
  `wait_for_image` — sabit `sleep` yerine gerçek durumu bekler
- **Doğrulamak:** `screenshot(mark="ocr", save="kanit.png")` kutuları numaralı
  çizer; `gazegrip run senaryo.json` PASS/FAIL raporu verir
- **İzlemek:** `gazegrip watch` tarayıcıda canlı MJPEG akışı

Önerilen sıra: `window_focus` + kısayol → `ui_tree`/`ui_click` → `find_text` →
`find_image` → ham koordinat.

## Bekleme (sabit süre değil)

```json
{ "action": "wait_for_text", "text": "Kaydedildi", "timeout_s": 15 }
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
