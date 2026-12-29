# 10 — النشر (الجدولة الصباحية، القنوات، أدوات النشر)

> الهدف: من final.mp4 + metadata.json + thumbnail إلى منشور مجدول على قناة يوتيوب — صباحاً بتوقيت الجمهور الصحيح.

---

## 1) قنوات النشر الحقيقية

| نسخة الإنتاج | القناة على يوتيوب | معرف القناة | الجمهور |
|---|---|---|---|
| ar-main | **kimr Mod** | `UCx9xHYljZFsCiZPlVVkbzhw` | عربي (خليج) |
| en-main | **Modetaris** | `UCi1WaeVQtv-cLsD5AzDgU6g` | إنجليزي (أمريكا) |

- قناة واحدة لكل نسخة لغة — لا تنشر نسخة على قناة لغة أخرى أبداً.
- إذا أضاف المالك قنوات جديدة فحدّث هذا الجدول من كلامه هو فقط.

## 2) التوقيت — صباحاً بالتوقيت الصحيح (G19)

- كل فيديو يُجدول **صباحاً** بتوقيت جمهور القناة لا بتوقيتك:
  - ar-main → 09:00 بتوقيت الرياض (Asia/Riyadh)
  - en-main → 09:00 بتوقيت نيويورك (America/New_York)
  - th-main (مستقبلاً) → 09:00 بتوقيت بانكوك (Asia/Bangkok)
- جدولة مسبقة دائماً — لا نشر فوري إلا بطلب صريح من المالك.
- **مقطع واحد لكل قناة في اليوم الواحد** — فيديوهات متعددة جاهزة = أيام متتالية، ليس دفعة واحدة.
- اعرض للمالك الوقت دائماً بصيغة: "اليوم، 09:00 بتوقيت الرياض".

## 3) أداة النشر — OmniCast (بوت النشر)

خدمة النشر المركزية للمالك: `https://omnicast-9994.onrender.com` (مستودعها `gpdosss-crypto/OmniCast`).

- **المصادقة**: مفتاح الوكيل يُقرأ من `config/agent_keys.json` في مستودع OmniCast (ميزة v0.6.1) — أو متغير البيئة `OMNICAST_AGENT_KEY` عند توفره. أرسله `Authorization: Bearer <key>` مع كل طلب إلى `/api/*` أو `/mcp`.
- **المزودون**: Buffer (أساسي) وBulkPublish (ثانوي) — القنوات تظهر في `GET /api/channels` مع حقل `provider` لكل قناة. معرّف القناة يخص مزوّده — لا تخلط.
- **الحدود**: مقطع واحد لكل قناة يومياً (سياسة الخدمة)، وحدود الخطة المجانية لكل مزوّد — إذا امتلأ اليوم انتقل لليوم التالي ولا تتحايل.

## 4) مسار النشر الكامل (نفس ترتيب دليل OmniCast)

1. `GET /api/channels` → اعثر على معرف القناة الهدف (kimr Mod / Modetaris) وتأكد `provider`.
2. `GET /api/channels/{id}/profile` → تأكد اللغة ar/en والنيتش minecraft.
3. `POST /api/video/check` (check_video_readiness) بالقياسات الحقيقية:
   `duration_seconds` و`width` و`height` من الملف، `format: "long"`, `embedded_text: "clean"`,
   `text_languages_checked: ["ar"]` أو `["en"]`, `thumbnail_url: <رابط عام للصورة المصغرة>`,
   `thumbnail_source: "generated"`. **جاهزية ready=true شرط إلزامي قبل أي نشر.**
4. `POST /api/publish-history/check` بـ `clip_key` ثابت لكل مقطع (مثل `arachnid-long-ar-2026-12-30`) ثم مرّر نفس الـ `clip_key` عند الإنشاء — منع تكرار النشر بين الوكلاء.
5. `POST /api/posts` بـ:
   - `mode: "customScheduled"` + `due_at` من الخطة الصباحية (UTC ISO)
   - `title` و`text` (الوصف) من metadata.json كما هي
   - `media_urls: [<رابط المقطع>]` — إما رابط staging عام أو رابط Drive من `GET /api/clips`
   - `metadata: {"youtube": {"type": "regularVideo", "categoryId": "20", "privacy": "public", "madeForKids": false, "notifySubscribers": true, "embeddable": true, "license": "youtube"}}`
   - `clip_key` نفسه من الخطوة 4
6. استخدم `plan_publish_slots` أولاً للتأكد أن اليوم الصباحي حر — إذا طلب المالك وقتاً محدداً استخدمه إن كان اليوم حراً.

## 5) تخزين المقاطع للنشر (staging)

- قبل `create_post` لمقطع محلي، ارفعه إلى مكان عام يمكن للخدمة جلبه ثم استخدم `upload_clip` في OmniCast
  (تُخزَّن نسخة في مستودع Drive الخاص بالمالك ويعاد استخدامها):
  1. ارفع الملف إلى release في مستودع staging العام (نمط: `gpdosss-crypto/oc-clip-staging`) — رابط مباشر بلا انتهاء.
  2. `POST /api/clips` (upload_clip) بـ `url=<رابط الـ release>` + العنوان + الوصف + الكلمات المفتاحية + `kind: "video"` + `thumbnail_url`.
  3. استخدم `drive_url` الراجع في `media_urls` عند `create_post`.
- ملفات كبيرة (>25MB): لا تستخدم ZCode Sites للفيديو — حدودها 25MB للملف. GitHub releases حتى 2GB.
- بعد تخزين المقطع في Drive pool يمكن حذف الـ staging.

## 6) قواعد صياغة محتوى النشر

- العنوان والوصف والكلمات المفتاحية والهاشتاقات من `CONTEXT/07_METADATA.md` (G17) — نفس الملف الذي ينتج metadata.json.
- بوابة الأسلوب البشري في OmniCast ترفض الصياغة الآلية (جدار إيموجي/هاشتاقات، فواصل زخرفية) — اكتب بشرياً من البداية.
- الوصف يجب أن يذكر تطبيق Modetaris + الرابط دائماً (قاعدة القناة الأساسية).
- لا تكشف أبداً أن المحتوى أو النشر آلي في العنوان/الوصف/الهاشتاقات.

## 7) إذا كانت القناة غير موصولة بـ OmniCast

- القنوات الجديدة يجب أن يوصلها المالك بنفسه عبر OAuth في Buffer/BulkPublish — **لا تطلب منه شيئاً**؛ جهّز كل شيء (المقطع في Drive pool + metadata + الصورة المصغرة + الموعد الصباحي) وسجّل في التسليم أن الخطوة الوحيدة المتبقية هي وصل القناة ثم النشر بخطوة واحدة.
- لا تنشر أبداً على قناة مختلفة عن المطلوبة مهما كان البديل متاحاً.
