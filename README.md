# VoxelSpire Launcher

لانشر Minecraft Java لويندوز بواجهة عصرية: نسخ، مودات، سكنات، سيرفرات، تحسينات FPS وطبيب كراشات.

![الواجهة الرئيسية](docs/assets/app-dashboard.png)

## التحميل

- **ويندوز**: [أحدث إصدار](https://github.com/ahmfar32/voidside/releases/latest) — فك الضغط وشغّل `VoidSide-Launcher.exe` (ينزّل Java تلقائيًا لو ناقص).
- **الموقع**: https://ahmfar32.github.io/voidside/
- **الموبايل (جافا على أندرويد)**: [دليل VoxelSpire Mobile](https://ahmfar32.github.io/voidside/mobile.html) — عبر PojavLauncher.

## التشغيل من المصدر

```
python -m pip install -r requirements.txt
python launcher.py
```

يتطلب Python 3.9+.

## المميزات

- **النسخ**: قائمة كل إصدارات Mojang مع بحث وفلترة (Release / Snapshot / Installed) وتحميل متوازٍ مع التحقق من SHA1 وتخطي الملفات الموجودة.
- **الحسابات**: تسجيل دخول Microsoft (Device Code) أو وضع Offline باسم مستعار.
- **Java**: كشف تلقائي أو تنزيل Temurin بالـ major المطلوب لكل نسخة، وتخزين المسار المكتشف.
- **التشغيل**: تشغيل اللعبة مباشرة مع كونسول مباشر وسجل دائم في `data/logs`.
- **الكراشات**: طبيب كراشات يقرأ آخر تقرير ويقترح الحل (رام، جافا، مودات…).
- **المودات**: متصفح Modrinth (Mods / Modpacks / Resource Packs / Shaders / Data Packs) مع تثبيت الاعتماديات تلقائيًا، تفعيل/تعطيل وحذف، وتثبيت Fabric.
- **Boost FPS**: تثبيت Sodium + Lithium + FerriteCore + Entity Culling + Fabric API بضغطة.
- **السكنات**: معاينة حقيقية بكل الطبقات (Classic/Slim)، بحث عن سكن أي لاعب من Mojang، رفع لحساب Microsoft، وحفظ محلي للكراك مع مزامنة CustomSkinLoader.
- **السيرفرات**: أشهر السيرفرات الأصلية والمكركة مع حالة حية (لاعبين/بنق) ودخول مباشر بـ Quick Play.
- **الإعدادات**: الرام، مسار اللعبة، مسار Java، Snapshots، حفظ النافذة، وروابط الديسكورد/يوتيوب.
- **الدعم**: صفحة About فيها نسخ معلومات التشخيص وإرسال الملاحظات إلى Discord.

## الهيكل

| ملف | الوظيفة |
| --- | --- |
| `launcher.py` | النافذة الرئيسية، السايدبار، التنقل، التشغيل |
| `dashboard.py` / `hub.py` | الرئيسية: الخلفية المتحركة، Quick Play، الاستكشاف، الإحصاءات |
| `library.py` | صفحات الإصدارات والسكنات |
| `mods_view.py` / `mods.py` | صفحة المودات ومنطق Modrinth وFabric |
| `servers_view.py` / `server_ping.py` | صفحة السيرفرات وفحص الحالة |
| `settings_view.py` / `about_view.py` | الإعدادات وAbout |
| `theme.py` | الهوية البصرية (ألوان، خطوط، Material Icons، رسم) |
| `core.py` | تحميل النسخ والمكتبات والأصول وتشغيل اللعبة |
| `auth.py` / `java.py` / `skins.py` | الحسابات، Java، السكنات |
| `diagnostics.py` / `crash_dialog.py` | تحليل الكراشات وعرضها |
| `docs/` | الموقع (GitHub Pages) |

## المجتمع

- Discord: https://discord.gg/z6NbNNf59B
- YouTube: https://www.youtube.com/@MightMess
