# VoidSide Skin Server

سيرفر سكنات على Cloudflare Workers بصيغة **CustomSkinAPI** اللي يفهمها CustomSkinLoader.

## إيش بيعمل

- يستقبل سكنات مرفوعة من اللانشر على `PUT /skin/<username>`.
- يعرض `GET /csl/<username>.json` و`GET /textures/<hash>` لأي عميل CustomSkinLoader.
- لو اللاعب ما عنده سكن عندنا، يقرأه من **Mojang** ثم **LittleSkin** ثم **Ely.by** ويخزنه في الكاش (6 ساعات).
- صفحة رفع بسيطة على الرابط الرئيسي.

## النشر

```bash
npm i -g wrangler
wrangler login
wrangler kv namespace create SKINS    # انسخ الـ id وحطه في wrangler.toml
wrangler deploy
```

مفتاح اختياري للرفع:

```bash
wrangler secret put UPLOAD_KEY
```

بعد النشر رح يكون عندك رابط مثل `https://voidside-skins.<account>.workers.dev`.

## في اللانشر

1. Settings → **Skin server URL** → الصق رابط السيرفر.
2. Skins → **Publish skin to our server**.
3. اللانشر يضيف السيرفر تلقائيًا في إعدادات CustomSkinLoader.

أي لاعب ثاني عنده CustomSkinLoader رح يشوف سكنك من سيرفرنا.

## الاختبار

```bash
node test.mjs
```
