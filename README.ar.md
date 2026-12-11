# gazegrip

**عيون وأيدٍ لوكلاء الذكاء الاصطناعي.**

[![PyPI](https://img.shields.io/pypi/v/gazegrip.svg)](https://pypi.org/project/gazegrip/)
[![Python](https://img.shields.io/pypi/pyversions/gazegrip.svg)](https://pypi.org/project/gazegrip/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![MCP](https://img.shields.io/badge/protocol-MCP-6f42c1.svg)](https://modelcontextprotocol.io)
[![GitHub](https://img.shields.io/badge/GitHub-Moluva%2Fgazegrip-181717?logo=github)](https://github.com/Moluva/gazegrip)
[![Discord](https://img.shields.io/badge/Discord-join%20the%20server-5865F2?logo=discord&logoColor=white)](https://discord.gg/M4sP3ytmFk)

[English](README.md) · [Türkçe](README.tr.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · **العربية**

<p align="center">
  <a href="docs/images/gazegrip-demo.mp4"><img src="docs/images/gazegrip-demo.gif" width="900" alt="وكيل ذكاء اصطناعي يفتح Discord ويختار خادم Moluva ويفتح ‎#general‎ ويعلّم 14 مربّع OCR"></a>
</p>

*إحدى عشرة ثانية، نموذج نصي واحد: افتح Discord، واعثر على الخادم، واقرأ القناة، وتحقّق من كل مربّع علّمه. [نسخة MP4 بجودة كاملة](docs/images/gazegrip-demo.mp4).*

gazegrip خادم [MCP](https://modelcontextprotocol.io) محلي يمنح وكيل الذكاء
الاصطناعي شاشتك وفأرتك ولوحة مفاتيحك ونوافذك. يعمل على Windows وmacOS وLinux،
على جهازك، بلا سحابة وبلا حساب.

لا يحتاج الوكيل إلى نموذج رؤية. يعيد OCR النص مع الإحداثيات، وتعرض شجرة إمكانية
الوصول في Windows العناصر بأسمائها، وتجد مطابقة القوالب الأيقونات. ويستطيع نموذج
نصي أن ينفّذ: «انقر فوق حفظ، انتظر مربع الحوار، اقرأ النتيجة».

```
[ وكيل الذكاء الاصطناعي ] ──MCP──> [ gazegrip ] ──> الشاشة · الفأرة · لوحة المفاتيح · النوافذ · الحافظة
                                                      OCR · شجرة إمكانية الوصول · القوالب · shell
```

![لقطة شاشة موثّقة من gazegrip](docs/demo.png)

*كل كتلة OCR تحمل رقمًا، ليتمكن الوكيل أو الإنسان من التحقق من الإحداثيات قبل
النقر.*

## ما يراه الوكيل

ردهة لعبة هدف عادي. يطلب الوكيل العناصر بأسمائها ويحصل على حدودها الحقيقية:

![ردهة لعبة بخمسة أهداف محددة](docs/images/game-lobby.png)

*Play وInvite friend ومقعد المجموعة الفارغ واسم الخادم ومربع الدردشة. كل إطار
قيس على العنصر نفسه.*

وفي الردهة نفسها زرّان يحملان الاسم **Join**، أحدهما لدعوة مجموعة والآخر لمباراة
مفتوحة. اختيار أول تطابق يشبه رمي عملة:

![زرّا Join وسؤال واحد](docs/images/ambiguous-join.png)

*يعيد gazegrip الصفّين ويسأل أيّهما المقصود. لا يُنقر شيء حتى يصل الجواب.*

تعمل صفحات الويب بالطريقة نفسها. هذا المستودع مع كل المناطق محددة:

![صفحة مستودع gazegrip مع كل المناطق محددة](docs/images/github-repo.png)

*إجراءات الرأس والتبويبات وشريط الفرع وقائمة الملفات وREADME وAbout والإصدارات
واللغات. يستطيع الوكيل اختيار أي منها بالاسم أو بالفهرس.*

## التثبيت

يلزم Python 3.10 أو أحدث. أسرع طريق هو [uv](https://docs.astral.sh/uv/):

```bash
# تشغيل دون تثبيت
uvx gazegrip serve

# أو تثبيت أمر دائم
pipx install gazegrip
gazegrip doctor
```

قبل أول إصدار على PyPI يمكنك التشغيل من المستودع مباشرة:

```bash
uvx --from git+https://github.com/Moluva/gazegrip gazegrip serve
```

يكتب `doctor` تقرير JSON عن الشاشات والمؤشر والنوافذ والحافظة ومحرك OCR النشط:

```json
{
  "version": "0.5.0",
  "platform": "win32",
  "checks": {
    "screen": { "ok": true, "value": [{ "index": 1, "width": 1920, "height": 1080 }] },
    "ocr": { "ok": true, "value": { "engine": "winrt", "languages": ["ar"] } }
  }
}
```

ويعمل `pip install gazegrip` بالطريقة نفسها.

## توصيل الوكيل

الأمر دائمًا `uvx gazegrip serve` عبر stdio. ويختار `GAZEGRIP_SCOPES` في البيئة
الصلاحيات.

**Claude Desktop** يقرأ `claude_desktop_config.json` من
`~/Library/Application Support/Claude/` على macOS أو `%APPDATA%\Claude\` على
Windows:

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

على Windows، إن لم يجد العميل `uvx` فأعطه المسار الكامل إلى `uvx.exe`.

**Cline وRoo** يقرآن `cline_mcp_settings.json` بالبنية نفسها `mcpServers`.

**OpenCode** يقرأ `~/.config/opencode/opencode.jsonc`:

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

**Cursor** يقرأ `~/.cursor/mcp.json` أو `.cursor/mcp.json` داخل المشروع.

لأي عميل آخر: استخدم `uvx` بالوسيطين `["gazegrip", "serve"]`، أو
`gazegrip serve --http --port 8000` لفتح HTTP القابل للبث (وSSE حيث لا يكون
النقل مدعومًا) على `127.0.0.1`.

## أول تشغيل

حلقة صغيرة تكتب في محرر وتتحقق من النتيجة:

```
screen_info()                         # اقرأ تخطيط الشاشة مرة واحدة
window_focus("Notepad")               # أحضر المحرر إلى الأمام
type_text("قائمة الإصدار")            # اكتب
key_press("ctrl+s")                   # افتح نافذة الحفظ
wait_for_window("حفظ باسم", state="visible")
click_text("حفظ")                     # يجد OCR الزر وينقر في وسطه
wait_for_text("قائمة الإصدار")
screenshot(mark="ocr", save="proof.png")
```

تعلّم تعليمات الوكيل في مصافحة MCP هذا الترتيب:

1. `window_focus` و`key_press`: اختصارات لوحة المفاتيح أكثر الطرق موثوقية.
2. `ui_tree` و`ui_click` و`ui_set_value`: استهدف العناصر بأسمائها.
3. `find_text` و`click_text`: استخدم OCR حين لا يوجد اسم يمكن الوصول إليه.
4. `find_image` و`click_image`: الأيقونات وواجهات canvas.
5. `mouse_click`: إحداثيات خام، كخيار أخير.

## الأدوات

هناك 33 أداة، كلها متاحة عبر MCP. الجدول الكامل بكل المعاملات في
[README الإنجليزي](README.md#tools).

- **الرؤية:** `screenshot` و`ocr` و`find_text` و`pick_text` و`ui_tree` و
  `ui_find` و`find_image`
- **التنفيذ:** `mouse_click` و`mouse_drag` و`mouse_scroll` و`type_text` و
  `key_press` و`window_focus` و`ui_click` و`ui_set_value` و`click_text` و
  `click_image`
- **الانتظار:** `wait_for_text` و`wait_for_change` و`wait_for_window` و
  `wait_for_image` و`wait_until_stable`
- **السؤال:** `ask_user`

## انتظار جاهزية الشاشة

فترات الانتظار الثابتة هي السبب المعتاد لهشاشة أتمتة الواجهات. تفحص هذه الأدوات
الحالة وتعود فور تغيّرها:

```json
{ "action": "wait_for_text", "text": "تم الحفظ", "timeout_s": 15 }
{ "action": "wait_for_text", "text": "تصدير", "context": "PDF", "timeout_s": 5 }
{ "action": "wait_until_stable", "region": "0,0,600,400", "quiet_s": 0.6 }
{ "action": "wait_for_change", "region": "0,0,600,200", "threshold": 0.02 }
{ "action": "wait_for_window", "query": "Notepad", "state": "focused" }
```

عند انتهاء المهلة تعيد `ok: false, kind: "timeout"` مع `elapsed_s` و`attempts`،
فيستطيع الوكيل التكيّف بدل التخمين.

`wait_until_stable` مخصص للوحة أو قائمة ما تزال تتحرك. يعود حين تبقى الصورة
هادئة `quiet_s` ثانية. القائمة المرسومة جزئيًا تنتج كتل OCR ناقصة أو مدموجة.
تأخذ الانتظارات إطارًا جديدًا في كل فترة، لكنها تتخطى OCR ما دامت البكسلات لم
تتغير (`ocr_runs`)، لذلك يبقى `interval_s=0.2` رخيصًا.

## عندما يحمل عنصران الاسم نفسه

يمكن لأي واجهة أن تعرض الاسم نفسه مرتين: زر «حفظ» في مربع حوار وآخر في الصفحة
خلفه، وحقلان «بحث»، وأيقونة إغلاق مكررة على كل بطاقة، وزرّا «Join» في ردهة
واحدة. اختيار أول تطابق تخمين.

تعيد أدوات التحديد المرشحين بدل إخفائهم:

```python
pick_text("تصدير")                    # found=True, ambiguous=True, صفّان
pick_text("تصدير", context="PDF")     # صف واحد: الذي يحمل PDF أيضًا
ui_find("حفظ")                        # مرشحان: زر وعنصر قائمة
find_image("icons/close.png")         # كل موضع تظهر فيه الأيقونة
```

ثم نفّذ على هدف محدد:

```python
click_text("تصدير", context="PDF")    # يجب أن يكون context في الصف البصري نفسه
click_image("icons/close.png", index=2)
ui_click("حفظ", index=0)              # اسم يمكن الوصول إليه وفهرس مقصود
```

- تستخدم `click_text` و`click_image` و`ui_click` و`ui_set_value` القيمة
  `require_unique=true` افتراضيًا. عند تطابق عدة أهداف مختلفة ترفض، وتعيد
  `candidates`، ولا تغيّر شيئًا. استخدم `require_unique=false` فقط عندما يكون
  أي تطابق مقبولًا.
- يُبحث عن `context` داخل **الصف البصري نفسه**، وهذا ما يفصل سطري قائمة
  بالاسم نفسه. ويختار `index=N` عمدًا حين لا يوجد نص مميّز.
- تعيد `find_text` الحقل `rows`، وتعيد `find_image` كل تطابق، وتعيد `ui_find`
  كل عنصر مع دوره وحدوده، فيستطيع المستدعي الاختيار قبل النقر.
- يبقى اختصار لوحة المفاتيح أو حقل التصفية أو الاسم الذي يمكن الوصول إليه
  هدفًا أفضل حين يتوفر.

حين يوجد إنسان، اسأله بدل أن تقرر عنه. يحمل الرفض `kind="needs_choice"` وسؤالًا
جاهزًا مع خيار لكل مرشح:

```python
click_text("تصدير")                     # يرفض، الخيارات: الصفّان
click_text("تصدير", on_ambiguous="ask") # يسأل ثم ينقر الجواب
ask_user("أي حساب؟", ["عمل", "شخصي"])
```

تستخدم `on_ambiguous="ask"` و`ask_user` استجلاء MCP حين يدعمه العميل. وإلا
تعيد الخيارات، فيسأل الوكيل في دردشته ويعيد المحاولة بـ `index=N`. وحين لا يوجد
من يُسأل، يكون الرفض هو النتيجة الصحيحة.

الوصفة الكاملة في [`docs/AGENT_PLAYBOOK.md`](docs/AGENT_PLAYBOOK.md).

## السرعة والرموز

لا تتعارض الدقة والسرعة إلا حين تعيد كل خطوة فحص الشاشة كلها. يحتفظ gazegrip
بلقطة ومرور OCR واحد لمدة `GAZEGRIP_CACHE_MS` (1000 مللي ثانية افتراضيًا):

- `pick_text` ← `click_text` ← `find_text` على شاشة لم تتغير تعيد استخدام نتيجة
  OCR نفسها وتعيد `cached: true`. وأي إدخال (نقر أو مفتاح أو كتابة أو تمرير أو
  تركيز) يلغيها فورًا.
- تأخذ الانتظارات إطارًا جديدًا دائمًا، لكنها تتخطى OCR ما دامت البكسلات لم
  تتغير.
- يعود الانتظار عند أول فحص ناجح. لا يوجد حد أدنى للنوم.

`GAZEGRIP_CACHE_MS=0` يعطّل إعادة الاستخدام.

### أنفق الإدراك لا الأدوار

لقطة الشاشة صورة يدفع النموذج ثمنها في كل رسالة لاحقة. أما النص فشبه مجاني. على
سطح مكتب 1080p تكلف لقطة بعرض 1400 بكسل نحو 1,470 رمزًا، و800 بكسل نحو 480،
وقصاصة بحجم بطاقة نحو 230، والمنطقة نفسها كنص OCR نحو 200.

- اقرأ النص أولًا: `find_text` و`pick_text` و`ocr(region=...)` و`ui_find`.
- خذ لقطة للتخطيط أو المظهر أو الدليل، لا قبل كل إجراء وبعده. اقتطع بـ
  `region=` وحدّد بـ `max_width=800..1024`.
- `screenshot(save="proof.png", include_image=false)` يكتب دليلًا لإنسان دون
  إرسال الصورة إلى النموذج.
- `ocr(compact=true)` يعيد أسطر `text@x,y` بدل الكتل الكاملة.
- `click_text(..., expect_text="تم التصدير")` يحدد وينقر ويتحقق في نداء واحد،
  و`verified` هو الدليل.
- `ask_user` و`on_ambiguous="ask"` يحوّلان التعادل إلى سؤال واحد.

القياسات وحدود OCR الصادقة في [`docs/SPEED.md`](docs/SPEED.md).

## دليل يمكن التحقق منه

اطلب إطارات مرقّمة حول كل ما وجده OCR أو شجرة الواجهة:

```python
screenshot(mark="ocr", save="proof.png")
```

يحمل كل إطار فهرسه، وتعيد `ocr` أو `ui_tree` النص والإحداثيات نفسها. يستطيع
إنسان أو نموذج رؤية التأكد من أن الوكيل سينقر على الشيء الصحيح.

من CLI:

```bash
gazegrip snapshot proof.png --mark ocr
gazegrip snapshot ui.png --mark ui --window "Notepad"
```

## السيناريوهات

السيناريو ملف JSON من الخطوات مع تحققات. شغّله مرة، واحفظه في المستودع، وأعد
تشغيله بعد كل تغيير:

```json
{
  "name": "notepad كتابة وتحقق",
  "defaults": { "timeout_s": 10 },
  "steps": [
    { "action": "wait_for_window", "query": "Notepad", "state": "visible" },
    { "action": "focus", "query": "Notepad" },
    { "action": "type", "text": "مرحبًا من gazegrip" },
    { "action": "assert_text", "text": "مرحبًا من gazegrip" },
    { "action": "screenshot", "save": "snapshots/notepad.png", "mark": "ocr" }
  ]
}
```

```bash
gazegrip run examples/notepad.json
```

يعطي `--json` تقريرًا قابلاً للقراءة آليًا، ويواصل `--continue-on-error` بعد
الفشل. ويمكن وسم خطوة بـ `"optional": true`. تشمل الإجراءات التركيز والفأرة
ولوحة المفاتيح وOCR والانتظار والتحقق ولقطات الشاشة وشجرة الواجهة وshell؛
والقائمة في `ACTIONS` داخل
[`src/gazegrip/core/scenario.py`](src/gazegrip/core/scenario.py).

## الأمان

تُضبط نطاقات الصلاحية بـ `GAZEGRIP_SCOPES` (الافتراضي `read,input`):

| النطاق | ما يمنحه |
| --- | --- |
| `read` | لقطات الشاشة وقائمة النوافذ وقراءة الحافظة وOCR وشجرة الواجهة |
| `input` | الفأرة ولوحة المفاتيح وكتابة الحافظة وتركيز النوافذ |
| `system` | أوامر shell، دائمًا بموافقة |
| `files` | عمليات الملفات (محجوز) |

يُضبط سلوك الموافقة بـ `GAZEGRIP_APPROVAL`:

- `prompt` (الافتراضي): تعرض الإجراءات الخطرة نافذة سماح/رفض على سطح المكتب.
- `auto`: التنفيذ دون سؤال، للأجهزة الموثوقة فقط.
- `deny`: رفض الإجراءات الخطرة دائمًا.

يُضاف كل قرار إلى `~/.gazegrip/audit.jsonl`. ويُخفى النص المكتوب ومحتوى الحافظة
افتراضيًا؛ و`GAZEGRIP_REDACT=0` يعطّل ذلك. ويقصر `GAZEGRIP_SHELL_ALLOWLIST`
`shell_exec` على بادئات أوامر محددة.

> النص على الشاشة بيانات غير موثوقة. الوكيل الذي يقرأ صفحة ويب ويشغّل أوامر
> shell يمكن خداعه ليشغّل شيئًا. أبقِ `system` معطلاً أثناء قراءة محتوى غير
> موثوق، واقرأ نافذة الموافقة. انظر [SECURITY.md](SECURITY.md).

## المنصات

| الميزة | Windows | macOS | Linux (X11) |
| --- | --- | --- | --- |
| التقاط الشاشة | ✅ | ✅ | ✅ |
| الفأرة ولوحة المفاتيح | ✅ | ✅ | ✅ |
| قائمة النوافذ والتركيز | ✅ Win32 | ✅ مع `pyobjc-framework-Quartz` | ✅ `wmctrl` أو `xdotool` |
| شجرة إمكانية الوصول | ✅ UI Automation | - | - |
| OCR | ✅ Windows OCR + RapidOCR | ✅ RapidOCR | ✅ RapidOCR |
| معاينة مباشرة | ✅ | ✅ | ✅ |

ملاحظات:

- **macOS** يحتاج إذن تسجيل الشاشة وإمكانية الوصول للتطبيق الذي يشغّل gazegrip.
  ثبّت `pyobjc-framework-Quartz` لقائمة النوافذ؛ فـ `uvx` وحده لا يضمه.
- **Linux** تحت Wayland يقصر الالتقاط والإدخال العامين على XWayland. استخدم جلسة
  X11 أو بوابة compositor للتغطية الكاملة.
- **Windows**: الوكيل غير المرفوع لا يستطيع الكتابة في النوافذ المرفوعة (UIPI)،
  وسطح مكتب UAC الآمن غير قابل للمس بالتصميم.

## OCR واللغات

يختار gazegrip المحرك تلقائيًا (`GAZEGRIP_OCR_ENGINE=auto`):

1. **Windows OCR** (`Windows.Media.Ocr`) يقرأ كل حزمة لغة مثبتة بـ Unicode كامل:
   التركية والسيريلية واليونانية والعربية واليابانية والكورية والصينية وغيرها.
   بلا تنزيل نموذج. أضف اللغات من *الإعدادات ← الوقت واللغة*.
2. **RapidOCR** (PP-OCR ONNX مضمّن) يعمل على macOS وLinux وكبديل احتياطي. قاموسه
   صيني وإنجليزي، لذلك قد تسقط الحركات (`bağlılık` تصبح `baglllik`). والمطابقة
   تتجاهل الحركات، فتعمل عمليات البحث رغم ذلك.

تحقق مما لديك:

```bash
gazegrip doctor | grep -A4 '"ocr"'
```

للنصوص الصغيرة في القوائم والشارات والبطاقات، كبّر وارفع التباين:

```
ocr(region="...", scale=2, enhance=True)
```

يكبّر `scale` قبل التعرف ويعيد الإحداثيات إلى أصلها. ويطبّق `enhance` تطبيع
تباين CLAHE. ويمكن توجيه RapidOCR إلى نماذج مخصصة عبر `GAZEGRIP_OCR_REC_MODEL`
و`GAZEGRIP_OCR_KEYS` و`GAZEGRIP_OCR_DET_MODEL`.

## الإعدادات

كل إعداد متغير بيئة بقيمة افتراضية آمنة.

| المتغير | الافتراضي | المعنى |
| --- | --- | --- |
| `GAZEGRIP_HOME` | `~/.gazegrip` | مجلد سجل التدقيق |
| `GAZEGRIP_SCOPES` | `read,input` | نطاقات الصلاحية النشطة |
| `GAZEGRIP_APPROVAL` | `prompt` | `prompt` أو `auto` أو `deny` |
| `GAZEGRIP_APPROVAL_TIMEOUT` | `120` | مهلة النافذة بالثواني |
| `GAZEGRIP_AUDIT` | `1` | كتابة سجل JSONL |
| `GAZEGRIP_REDACT` | `1` | إخفاء النص والحافظة |
| `GAZEGRIP_SHELL_ALLOWLIST` | فارغ | بادئات أوامر مفصولة بـ `;` |
| `GAZEGRIP_MAX_CAPTURE_WIDTH` | `1920` | حد التصغير الافتراضي |
| `GAZEGRIP_MAX_OUTPUT_CHARS` | `20000` | اقتطاع خرج الأدوات |
| `GAZEGRIP_OCR_ENGINE` | `auto` | `auto` أو `winrt` أو `rapidocr` |
| `GAZEGRIP_OCR_LANG` | النظام | فرض لغة Windows OCR، مثل `ar` |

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

## الحدود

- **تطبيقات Electron وChromium** (VS Code وSlack وTeams) كثيرًا ما تعرض لوحات
  UIA فارغة. هناك يكون OCR هو الطريق الموثوق.
- **أشجار إمكانية الوصول** على Windows فقط حاليًا. وmacOS AX وLinux AT-SPI على
  خريطة الطريق.
- **Windows OCR** يحتاج حزمة اللغة. وبدونها تُستخدم تغطية RapidOCR اللاتينية.
  وتتوقف حزمة `winsdk` عند Python 3.12؛ وعلى Python 3.13 يستخدم gazegrip
  RapidOCR تلقائيًا.
- **النوافذ المرفوعة** لا يمكن أتمتتها من عملية غير مرفوعة (UIPI)، وسطح مكتب UAC
  الآمن لا يمكن التحكم به.
- **Wayland** يقيد الالتقاط والإدخال العامين. استخدم X11 أو بوابة.
- **macOS** يحتاج أذونات تسجيل الشاشة وإمكانية الوصول، و`pyobjc` لقائمة النوافذ.
- هذا **ليس صندوق رمل**. إنه أداة أتمتة محلية لمن يتحكم بالجهاز أصلًا.

## استكشاف الأخطاء

| العَرَض | الحل |
| --- | --- |
| `screenshot` أسود | إذن تسجيل الشاشة على macOS، أو قيود Wayland |
| `window_focus` يعيد `focused: false` | مستوى التكامل نفسه؛ إصلاح قفل المقدمة يحتاج أحدث إصدار |
| OCR لا يجد شيئًا | ثبّت حزمة لغة Windows، أو جرّب `scale=2, enhance=True` |
| OCR يسقط الحركات | متوقع مع RapidOCR؛ ثبّت Windows OCR أو نموذجًا لاتينيًا |
| `ui_tree` يعيد لوحات فارغة | تطبيق Electron؛ استخدم `find_text` أو `click_text` |
| `shell_exec` مرفوض | فعّل نطاق `system` ووافق على النافذة، أو `GAZEGRIP_APPROVAL=auto` |
| عميل MCP لا يعرض أدوات | شغّل الأمر يدويًا: `uvx gazegrip serve` |
| مهل منتهية في كل مكان | استخدم `wait_for_*` مع `timeout_s` واقعي واقرأ `elapsed_s` |

شغّل `gazegrip doctor` أولًا. يفحص الشاشة والمؤشر والنوافذ والحافظة وOCR في مرة
واحدة.

## المساهمة

تقارير الأخطاء وطلبات السحب مرحّب بها. ابدأ من
[CONTRIBUTING.md](CONTRIBUTING.md)؛ ومشكلات الأمان عبر إشعار خاص
([SECURITY.md](SECURITY.md)). والتغييرات في [CHANGELOG.md](CHANGELOG.md).

الأسئلة ولقطات ما تؤتمته والأفكار مرحّب بها على
[خادم Discord](https://discord.gg/M4sP3ytmFk).

## الترخيص

MIT. انظر [LICENSE](LICENSE).

---

[English](README.md) · [Türkçe](README.tr.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · **العربية**
