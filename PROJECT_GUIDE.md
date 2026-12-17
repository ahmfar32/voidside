# VoidSide Launcher — الدليل التقني الكامل

> ملف مرجعي لأي مطوّر أو AI يريد تعديل المشروع أو تنفيذ مهام فيه.
> آخر إصدار: 2.2 · المسار: `minecraft-launcher/` · المستودع: https://github.com/ahmfar32/voidside

---

## 1. نظرة عامة

- **التطبيق**: لانشر Minecraft Java Edition لويندوز، بواجهة CustomTkinter عصرية بهوية أسود/أحمر/أزرق.
- **اللغة**: Python 3.14 (يشتغل على 3.9+ نظريًا لكن مُختبر على 3.14).
- **الواجهة**: CustomTkinter 6.0 (فوق Tkinter/Tk 8.6) + Pillow + خط Google Material Icons.
- **الإدخال**: `launcher.py` → `main()` → `App(ctk.CTk)` → `mainloop()`.
- **التعبئة**: PyInstaller (`--windowed --onedir`) لإنتاج `dist/VoidSide-Launcher/`.
- **الموقع**: مجلد `docs/` منشور على GitHub Pages: https://ahmfar32.github.io/voidside/
- **سيرفر السكنات**: Cloudflare Worker في `skin-server/` منشور على:
  `https://voidside-skins.ahmed-loka1412.workers.dev`

## 2. الاعتماديات

`requirements.txt`:
```
customtkinter>=6.0
pillow>=10
```
أدوات تطوير (غير مطلوبة للتشغيل): `pyinstaller` للبناء، `fonttools` (استُخدمت مرة واحدة لإعادة تسمية خط الأيقونات).
Node 22 يُستخدم فقط لاختبار سيرفر السكنات (`skin-server/test.mjs`).

## 3. التشغيل

```
python launcher.py
```
أو `run.bat` (يشغّل عبر `pythonw` بدون نافذة CMD)، أو اختصار الديسكتوب.

## 4. خريطة الملفات

### الواجهة
| ملف | المحتوى الرئيسي |
|---|---|
| `launcher.py` | كلاس `App(ctk.CTk)`: دورة الحياة، الإعدادات، السايدبار، التسجيل الكسول للصفحات، طابور تحديث الواجهة، تحميل النسخ، الحسابات، تدفق التشغيل، الكونسول واللوج، إجراءات الإعدادات، وقت اللعب، الملاحظات |
| `theme.py` | الهوية البصرية: الألوان، الخطوط، `card()`, `badge()`, `logo()`, `icon()`, `icon_image()`, تسجيل خط الأيقونات، `blend/paint_stops/paint_hero` (خلفية الرئيسية المتحركة)، `draw_cube` (بلوكات)، `draw_logo` |
| `dashboard.py` | الرئيسية: `build`, `background` (خلفية متحركة)، `draw_greeting`, `quick_play`, `play_bar`, `news`, `_tint_cards` (محاكاة شفافية الكروت) |
| `hub.py` | `content_hub` (كروت الاستكشاف)، `bottom`، `instances` (قائمة النسخ)، `playtime` (رسم بياني لآخر 7 أيام) |
| `library.py` | `_page_title`، صفحة `versions` (قائمة/بحث/فلترة/حذف)، صفحة `skins` (معاينة السكن الحقيقي + المكتبة) |
| `mods_view.py` | صفحة المودات: تبويب Installed + تبويب Browse (Modrinth)، Boost FPS، إضافة من ملف |
| `servers_view.py` | صفحة السيرفرات: قائمة ثابتة + حالة حية (ping) + Join/ Copy IP + رابط استضافة Mightycraft |
| `settings_view.py` | الإعدادات: الرام (Slider)، مسارات اللعبة/Java، Snapshots، البقاء مفتوحًا، Webhook، رابط سيرفر السكنات، حفظ |
| `about_view.py` | About + إرسال الملاحظات + نسخ التشخيص + الروابط. `VERSION = "2.2"` |
| `login_dialog.py` | نافذة تسجيل الدخول: Microsoft (Device Code) أو Offline |
| `instance_dialog.py` | نافذة New Instance: اسم، نسخة، Mod Loader، تشغيل بعد التثبيت |

### المنطق
| ملف | المحتوى |
|---|---|
| `core.py` | محرك Minecraft: تحميل المانيفست والنسخ، دمج `inheritsFrom`، قواعد `rules`، بناء أمر التشغيل، تشغيل اللعبة |
| `auth.py` | تسجيل Microsoft (Device Code → Xbox Live → XSTS → Minecraft) ووضع Offline، رفع السكن |
| `java.py` | كشف Java (`find_java`) وتنزيله من Adoptium (`download_java` حسب الـ major) |
| `mods.py` | مجلدات مودات لكل نسخة، المزامنة قبل التشغيل، Modrinth (بحث/تثبيت + اعتماديات)، حزمة FPS، تثبيت Fabric |
| `skins.py` | جلب سكن لاعب من Mojang، مكتبة السكنات المحلية، ترتيب أولوية CustomSkinLoader، النشر على سيرفرنا، ربط الـ provider |
| `server_ping.py` | بروتوكول Server List Ping (VarInt + Handshake + Status) و`close_all()` |
| `diagnostics.py` | تحليل الكراش: قواعد regex → سبب/حل مقترح |
| `crash_dialog.py` | نافذة عرض التشخيص بعد الكراش |

### أخرى
- `skin-server/` : `index.js` (Worker)، `wrangler.toml`، `test.mjs` (اختبار Node مع KV وهمي)، `README.md`.
- `docs/` : الموقع (`index.html`, `mobile.html`, `styles.css`, `manifest.json`, `assets/` بما فيها لقطات اللعبة والـ zip).
- `old-ui/` : نسخة احتياطية من واجهة Tkinter القديمة قبل إعادة التصميم.
- `assets/` : `emblem.png`، `logo.png`، `fonts/VoidSideIcons.otf`، `fonts/codepoints.txt`.

## 5. معمارية الواجهة

- **الجذر**: `App` يمتد `ctk.CTk`؛ شبكة: السايدبار عمود 0 (عرض 78)، المحتوى عمود 1.
- **السايدبار**: لوجو مدوّر + مجموعات أيقونات مفصولة بخطوط:
  `dashboard, versions, servers` | `mods, skins` | زر `+` (إنستانس جديد) | مساحة مرنة | `settings, about` | رقم الإصدار.
  العنصر النشط = Pill أزرق بخلفية ممتلئة وأيقونة بيضاء.
- **بناء كسول للصفحات**: `_builders` يحفظ الدوال؛ `_ensure_page(name)` يبني الصفحة أول مرة تُفتح فقط (لتحسين زمن الإقلاع). أي كود يظن أن ودجة موجودة لازم يستخدم `hasattr` احتياطًا.
- **التنقل**: `show_page(name)` يبني عند الحاجة، `tkraise()`، يحدّث الأيقونة النشطة، ويشغّل `ping_servers` عند فتح السيرفرات.
- **الخيوط (Threading)**: لا تلمس أي عملية شبكة أو ملفات ثقيلة واجهة Tk مباشرة:
  - العمال (workers) يضعون التحديثات في `self._ui_queue` عبر `app.ui(fn, *args)`.
  - `_drain_ui()` (كل 60ms على الخيط الرئيسي) ينفذها.
  - التقدم عبر `app.progress(done, total)` + `_tick_progress()` (كل 120ms) يقرأ حالة مقفولة بـ Lock.
  - أي متغير Tk (`StringVar` …) يُقرأ في الخيط الرئيسي قبل بدء العامل ويُمرَّر كقيمة.
- **الأيقونات**: خط Material Icons نُزّل من Google وأعيدت تسمية عائلته إلى `VoidSide Icons` (عبر fontTools) لتجنب استبدال ويندوز بنسخة قديمة. الخط يُسجَّل للعملية عبر `AddFontResourceExW(..., FR_PRIVATE)`.
  ⚠️ `CTkButton` لا يرسم معظم رموز Private Use كنص، لذلك أيقوناتها تُرسم كصور PNG بـ Pillow (`theme.icon_image(name, size, color)`) وتُمرَّر كـ `CTkImage`.
- **الشفافية**: Tk لا يدعم alpha للودجات. "الزجاج" محاكاة: الكروت في الرئيسية تُلوَّن بلون الخلفية المتدرجة تحت موضعها ممزوجًا بسطح غامق (`_tint_cards`).

## 6. الهوية البصرية (`theme.py`)

```python
BG = "#0B0B1E"; SIDEBAR = "#060608"
SURFACE = "#141418"; SURFACE_2 = "#1C1C22"
GLASS = "#151A27"; GLASS_BORDER = "#2B3348"; BORDER = "#2A2A32"
TEXT = "#F2F2F5"; MUTED = "#9B9BA5"
RED = "#FF3B30"; RED_HOVER = "#FF5C53"; RED_GLOW = "#5E1815"; RED_DIM = "#2E1311"
BLUE = "#3B82F6"; BLUE_HOVER = "#60A5FA"; BLUE_DIM = "#122546"
```
- الخطوط: `Segoe UI` (hero 34، h1 20، h2 14، body 12، small 10، tiny 9) و`VoidSide Icons` للأيقونات.
- أنصاف الأقطار: الكروت 18، أزرار السايدبار 14–16، زر PLAY 28، الحقول 8–10.
- خلفية الرئيسية: 120 شريطًا لونيًا بين 8 محطات (107+ درجة فعلية) + هالتان (زرقاء/حمراء) + نجوم + قمر متوهج + تلال وأشجار؛ تُعاد كل 0.9 ثانية فقط والصفحة معروضة.

## 7. الصفحات بالتفصيل

- **Dashboard** (`dashboard.py` + `hub.py`):
  خلفية متحركة؛ تحية؛ Browse Library؛ Quick Play (7 مكعبات مرسومة، المكعب i يشغّل النسخة رقم i)؛ Explore (3 كروت: Versions / Mods & Packs / Skins)؛ Your Instances (أول 4 نسخ مع شارة Fabric/Vanilla و#ترتيب)؛ Playtime (أعمدة آخر 7 أيام من `config.playtime`، اليوم أحمر)؛ شريط التشغيل: قائمة النسخ، الحساب، الحالة، Console، زر PLAY بهالة تنبض، شريط تقدم + نسبة؛ يمين: News (3 أخبار)، كارت الحساب + Switch، أزرار Discord/YouTube.
- **Versions** (`library.versions`): عنوان + New instance؛ بحث؛ فلتر All/Release/Snapshot/Installed؛ Refresh (force)؛ قائمة (حتى 60 صف) بكل نسخة: الاسم، شارة النوع، INSTALLED، التاريخ، Play، Select، و✕ (حذف) للنسخ المحلية.
- **Servers** (`servers_view`): كارت استضافة Mightycraft؛ فلتر All/Premium/Cracked؛ 11 سيرفر (Hypixel, CubeCraft, Wynncraft, Minehut, 2b2t, MineBerry, PikaNetwork, ExtremeCraft, Rempolon, Twenture, Mineland) مع الحالة الحية وعدد اللاعبين والبنق، Copy IP، وJoin (يدخل السيرفر مباشرة).
- **Mods** (`mods_view`): تبويب Installed (عدد المثبتين، إضافة من ملف، Boost FPS= Sodium+Lithium+FerriteCore+Entity Culling+Fabric API، قائمة بتفعيل/تعطيل/حذف) وتبويب Browse (بحث Modrinth، نوع المحتوى، الودر، الترتيب، نتائج بكروت وزر Install).
- **Skins** (`library.skins`): معاينة مرسومة من بكسلات السكن (الطبقة الأساسية + Overlay، Classic/Slim)، ملف السكن + Browse، Upload (MS) أو حفظ محلي، Install skin mod، Publish skin، Look up player، مكتبة السكنات (View/Use).
- **Settings** (`settings_view`): قابل للتمرير؛ الرام 1–16GB؛ مسار اللعبة (+ Open)؛ مسار Java (+ Auto-detect، Download)؛ Snapshots؛ Keep launcher open؛ Feedback webhook؛ Skin server URL؛ Save.
- **About** (`about_view`): الهوية، خانة ملاحظات + Send feedback، Join Discord/YouTube/Copy diagnostics، روابط، معلومات الجهاز.

## 8. خط التشغيل (Launch pipeline)

1. `play_version(version_id, server=None)`:
   - `entry_for(id)` من `versions` أو `local_profiles` أو `all_versions`.
   - إن لا يوجد حساب: إنشاء حساب Offline باسم `account_var`.
   - يُخزَّن في الخيط الرئيسي: الرام، مسار Java، مجلد اللعبة، keep_open.
   - `set_busy(True)`, تصفير التقدم، تشغيل Thread.
2. `_play_worker`:
   - `mods.sync_to_game(root, version_id, game_dir)` ينسخ مودات النسخة فقط إلى `game/mods` ويحذف القديمة وفق المانيفست.
   - `core.version_data(entry, DATA)` (JSON مخزّن أو تنزيل).
   - `core.required_java(data, DATA)` يتبع `inheritsFrom` → major المطلوب.
   - `java.find_java(HERE, java_setting)` (المسار المحدد يُستخدم فورًا) أو `java.download_java(HERE, progress, needed)`.
   - `core.prepare_version(...)`: دمج الأب، مكتبات (downloads أو Maven) بالتوازي 8، استخراج النيتف، client jar، فهرس الأصول + تنزيلها، إعداد اللوج.
   - `core.launch(...)`: يبني الأمر ويشغّل `Popen` مع `CREATE_NO_WINDOW` (بدون نافذة CMD) ويبث stdout إلى اللوج.
   - عند الخروج: تسجيل المدة في `playtime`، ولو الكود ≠ 0 → `diagnostics.diagnose(...)` → `crash_dialog`.
3. `core.build_command`: يحل `${...}`، يقيم `rules` (نظام التشغيل + features)، ويضيف `--quickPlayMultiplayer` فقط عند دخول سيرفر.

## 9. الحسابات (`auth.py`)

- **Microsoft** (Device Code Flow): client id عام `00000000402b5328`، scope `service::user.auth.xboxlive.com::MBI_SSL` → رمز Microsoft → Xbox Live → XSTS (`rp://api.minecraftservices.com/`) → `login_with_xbox` → بروفايل. يُحفظ في `account.json`.
- **Offline**: `uuid = UUID(md5("OfflinePlayer:<name>"), version=3)`، `token="0"`، `user_type="legacy"`.
- `account.json` مثال: `{"name": "...", "uuid": "...", "token": "...", "user_type": "legacy|msa"}`.

## 10. السكنات (`skins.py`)

- ملفات في `data/skins/<الاسم الآمن>.png` (64×64 أو 64×32).
- `prioritize_local_skin(game_dir)`: يرتّب `CustomSkinLoader.json` بحيث `LocalSkin` قبل كل خدمات الإنترنت.
- `configure_provider(game_dir, url)`: يضيف/يحرك `{"name": "VoidSide", "type": "CustomSkinAPI", "root": "<url>/"}` بعد LocalSkin.
- الترتيب الحالي: `GameProfile → LocalSkin → VoidSide → Mojang → LittleSkin → …`
- داخل اللعبة: السكن المحلي يظهر عبر CustomSkinLoader؛ أو بلجن سيرفر (SkinsRestorer)؛ أو السيرفر الخاص بنا.

## 11. سيرفر السكنات (`skin-server/index.js`)

مسارات Worker:
- `PUT /skin/<username>` (جسم PNG؛ رأس `X-Upload-Key` إذا `UPLOAD_KEY` مضبوط)
- `GET /csl/<username>.json` → `{"username", "skins": {"default": "<sha1>"}, "model": "auto"}`
- `GET /textures/<sha1>` → PNG
- `GET /` → صفحة رفع بسيطة

مفاتيح KV (`SKINS`):
- `own:<name>` = PNG مع metadata `{hash}` (سكناتنا).
- `tex:<sha1>` = PNG (كل الصور).
- `lookup:<name>` = hash أو `"miss"` (كاش 6 ساعات / 30 دقيقة للفشل).

القراءة التجميعية بالترتيب: **Mojang** (`api.mojang.com` → `sessionserver` → textures URL) ثم **LittleSkin** (`littleskin.cn/csl/<name>.json` + `/textures/<hash>`) ثم **Ely.by** (`skinsystem.ely.by/textures/<name>.png`).

## 12. نظام المودات (`mods.py`)

- لكل نسخة مجلد: `data/mods/<version-id-آمن>/`.
- قبل التشغيل: `sync_to_game` ينسخ المفعّلة (`.jar`) فقط إلى `game/mods`، ويحذف ما سبق نسخه ولم يعد مطلوبًا (المانيفست `.voidside-modlist.json`).
- `migrate_shared_mods`: أول تشغيل ينقل مودات مجلد اللعبة القديم إلى مجلد النسخة الحالية مرة واحدة (علامة `.migrated`).
- Modrinth: `search_mods(query, mc, loader, project_type, index)` و`install_modrinth(...)` مع تثبيت الاعتماديات المطلوبة (حتى عمق 2).
- `install_fabric(mc, root)`: يجلب بروفايل Fabric من `meta.fabricmc.net` ويحفظه في `data/versions/<id>/`.
- `install_optimization_pack`: Sodium, Lithium, FerriteCore, Entity Culling, Fabric API.

## 13. السيرفرات (`servers_view.py` + `server_ping.py`)

- قائمة ثابتة داخل الملف (يمكن تعديلها).
- `ping(address)`: TCP → Handshake (protocol 767) → Status Request → JSON (`players.online/max`, `version.name`) + زمن الاستجابة.
- كاش 60 ثانية في `_STATUS_CACHE`؛ الفحص يبدأ فقط عند فتح الصفحة؛ `close_all()` عند إغلاق التطبيق.
- `Join`: `join_server` → `play_version(..., server=ip)` → Quick Play داخل اللعبة (1.20+).

## 14. التشخيص واللوجات

- كل اللانشر ينحفظ في `data/logs/launcher-YYYYMMDD-HHMMSS.log` + كونسول داخلي (زر Console).
- `diagnostics.RULES` يلتقط: OutOfMemory, UnsupportedClassVersion, Mixin, اعتماديات ناقصة, مودات مكررة, NoSuchMethod, JVM options, مشاكل GPU, Quick Play.
- الكراش ريبورت من اللعبة: `game/crash-reports/*.txt` أو `game/logs/latest.log`.

## 15. تخزين البيانات

```
minecraft-launcher/
  config.json          إعدادات اللانشر (ram, game_dir, java, snapshots, keep_open,
                       player, version, geometry, discord, youtube, feedback_webhook,
                       skin_server, playtime{date: seconds})
  account.json         الحساب الحالي
  data/
    versions/<id>/     <id>.json + <id>.jar + natives/
    libraries/         مكتبات Maven وMojang
    assets/            indexes/ objects/ log_configs/ virtual/
    game/              saves, options.txt, mods (المزامنة), logs, crash-reports,
                       CustomSkinLoader/
    mods/<version>/    مودات كل نسخة
    skins/             السكنات المحلية
    logs/              لوجات اللانشر
    version_manifest.json
  jre/<temurin>/       جافا المنزّلة
```

## 16. الخدمات الخارجية المستخدمة

| الخدمة | الاستخدام |
|---|---|
| piston-meta / resources.download.minecraft.net | المانيفست والنسخ والأصول |
| api.mojang.com / sessionserver.mojang.com | سكنات اللاعبين |
| login.microsoftonline.com + Xbox + api.minecraftservices.com | تسجيل الحساب |
| api.adoptium.net | تنزيل Java (حسب major) |
| meta.fabricmc.net | بروفايلات Fabric |
| api.modrinth.com | المودات والمحتوى |
| Cloudflare Workers + KV | سيرفر السكنات |
| GitHub Pages | الموقع |

## 17. اختصارات وتجربة الاستخدام

- `Ctrl+Enter`: تشغيل · `F5`: تحديث النسخ (force) · `Enter` في البحث: بحث.
- لانشر يفتح الصفحات عند الطلب (إقلاع ~2.4 ثانية)، يحفظ حجم/مكان النافذة، ويتذكر النسخة والرام وجافا.
- Toast في أسفل الشاشة + حالة في شريط التشغيل + شريط تقدم.

## 18. قيود معروفة

- الودرات المدعومة: **Vanilla + Fabric** فقط (Forge/NeoForge/Quilt غير منفّذة — تحتاج المشغّل الرسمي).
- تنزيل Modpacks غير منفّذ (زر معطّل أو رسالة "قريبًا").
- الشفافية الحقيقية للودجات غير ممكنة في Tk؛ الزجاج محاكاة.
- السكن داخل اللعبة يحتاج CustomSkinLoader أو بلجن سيرفر.
- `api.github.com` غير متاح من جهاز المستخدم: إنشاء Releases بـ gh يفشل؛ التنزيل مُستضاف على GitHub Pages.
- وضع Microsoft يحتاج امتلاك اللعبة؛ Offline لا يدعم السيرفرات الأصلية.
- التوكنات/الحساب محفوظة محليًا بلا تشفير (`account.json`).

## 19. قواعد لأي AI يعدّل المشروع

1. **لا تلمس واجهة Tk من خيوط العمال** — استخدم `app.ui(...)` دائمًا، واقرأ متغيرات Tk في الخيط الرئيسي فقط.
2. استخدم ثوابت `theme.py` بدل ألوان مكتوبة يدويًا.
3. احترم البناء الكسول: لا تفترض وجود ودجة صفحة لم تُفتح؛ استخدم `hasattr`.
4. لا تحذف أو تعدّل `data/` أو `jre/` أو `account.json` أو `config.json` للمستخدم.
5. حافظ على وضع Offline والترحيل التلقائي للمودات.
6. لكل تعديل: `python -m py_compile <file>` + اختبار واجهة بدون mainloop:
   أنشئ `App()` مع تعويض `core.fetch_version_manifest` و`auth.save_account`، ثم `app.update()` وافتح الصفحات و`app.destroy()`.
7. اختبر سيرفر السكنات بـ `node skin-server/test.mjs`.
8. الملفات القديمة محفوظة في `old-ui/` للمراجعة فقط.
