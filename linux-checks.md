# فحوصات Linux — 4(a)، 4(b)، وبديل طباعة الرابط

- **التاريخ:** 2026-12-09
- **النطاق:** الفحوصات المعتمدة على Linux فقط: 4(a) قراءة snapshot، و4(b) استقبال live events، وبديل طباعة الرابط يدويًا (الجزء القابل للفحص من 4(g)).
- **البيئة:** Ubuntu 26.04.1 LTS، بلا واجهة رسومية (`DISPLAY` غير مضبوط)، OpenCode `v2.4.3`، Linux `7.0.0-44-generic`.
- **العزل:** مشروع مؤقت في `/tmp/opencode/linux-checks/project`، ودلائل `XDG_*` معزولة، وخدمة اختبار على `127.0.0.1:52011`. خدمة المستخدم على `127.0.0.1:49374` لم تُوقف ولم تُعد تهيئتها.
- **النتيجة العامة:** نجحت الفحوصات الثلاثة على Linux. Windows لم يُفحص، والفتح الفعلي للمتصفح ما زال غير متحقق (بيئة headless).

---

## 1. الإعداد

| العنصر | القيمة |
|---|---|
| خدمة الاختبار | `opencode serve --hostname 127.0.0.1 --port 52011` |
| المصادقة | Basic auth بكلمة مرور ولّدها خادم الاختبار؛ لم تُسجَّل في هذا التقرير |
| النموذج | `opencode/deepseek-v4.1-flash-free` |
| الجلسة | `ses_da59b2629ffeF4XXai4WXjIM3m`، بعنوان `linux-check-4a` |
| المشروع | `/tmp/opencode/linux-checks/project` |
| الإصدار | `opencode v2.4.3` |

أُنشئت الجلسة وأُرسلت إليها رسائل عبر API الخاص بالخادم المعزول فقط. لم تُستخدم أي كتابة على خدمة المستخدم، ولم يُستدعَ `Service.ensure()` أو `Service.stop()`.

---

## 2. 4(a) — قراءة session snapshot

### الطلبات والنتائج

| الطلب | الاستجابة | ما أُثبت |
|---|---|---|
| `GET /api/session?limit=10` | `200` + `{ data, cursor }` | قائمة الجلسات تعمل، والجلسة المعزولة ظاهرة |
| `GET /api/session/{sessionID}` | `200` + `{ data }` | بيانات الجلسة: `id`, `projectID`, `model`, `cost`, `tokens`, `outcome`, `time`, `title`, `location` |
| `GET /api/session/{sessionID}/message?limit=50` | `200` + `{ data, cursor }` | الرسائل كاملة، مع `cursor.next` و`cursor.previous` |
| `GET /api/session/{sessionID}/message?limit=50&order=asc` | `200` | الترتيب التصاعدي يعمل: `user` ← `assistant` ← `idle` |
| `GET /api/session/{sessionID}/message?limit=2` ثم متابعة `cursor.next` | `200` | ترقيم الصفحات يعمل: 3 صفحات، 6 رسائل بلا تكرار |
| `GET /api/session/{sessionID}/context` | `200` + `{ data }` | سياق الجلسة النشط، بلا `cursor` |
| `GET /api/session/{sessionID}/message/{messageID}` | `200` + `{ data }` | قراءة رسالة مفردة تعمل |

### شكل البيانات المرصود

- رسالة المستخدم: `{ id, time, text, type: "user" }`.
- رسالة المساعد: `{ id, time, type: "assistant", agent, model, content: [...], finish, rawFinish, cost, tokens }`.
- رسالة الخمول: `{ id, time, type: "idle", outcome: "succeeded" }`.
- **ملاحظة مهمة:** محتوى رسالة المساعد يظهر في الحقل **`content`** (مصفوفة عناصر، مثل `{ type: "text", text: "..." }`)، وليس في حقل باسم `parts`، في `v2.4.3` كما رُصد هنا.
- `time` في رسالة المساعد يتضمن `created`, `firstToken`, `streamed`, `completed`.
- `time` في كائن الجلسة يتضمن `created`, `updated`, `busy`, `idle`.

### الترقيم والترتيب

- الترتيب الافتراضي للرسائل `desc` (الأحدث أولًا)، و`order=asc` يعكسه.
- `cursor.next` و`cursor.previous` قيمتان معتمتان (base64) وتحتويان الترتيب والاتجاه.
- **لا يجوز تمرير `order` مع `cursor`:** الطلب يعيد `400` بالخطأ `InvalidCursorError` ورسالة `Cursor cannot be combined with order`. المتابعة الصحيحة تكون بـ `cursor` وحده مع نفس مرشح `type` إن وُجد.
- `GET /api/session/{sessionID}/context` لا يقبل `limit` أو `cursor`؛ يعيد `{ data }` فقط، ويشمل كل الرسائل بعد آخر compaction.

### مطابقة الـ snapshot مع الأحداث

نص رسالة المساعد في الـ snapshot كان `EVENTS-OK`، وهو نفسه النص الذي وصل في حدث `session.text.ended` أثناء التقاط live events. هذا يثبت أن snapshot والـ live stream يعرضان المحتوى نفسه في هذه الجلسة.

---

## 3. 4(b) — استقبال live events

### طريقة الفحص

فُتح `GET /api/event` بـ Basic auth قبل إرسال prompt إلى الجلسة المعزولة، ثم أُرسل prompt حقيقي، وأُغلقت Stream بعد اكتمال التنفيذ. أُعيد الفحص ثلاث مرات في الجلسة نفسها.

### البداية

- الاستجابة: `200` بنوع `text/event-stream`.
- أول إطار: `server.connected` مع `data.stream` (UUID للـ stream).
- ثم تعليق heartbeat دوري بصيغة `: heartbeat`.

### تسلسل الأحداث في التشغيل الأول

| `durable.seq` | الحدث | ملاحظة |
|---|---|---|
| 1 | `session.inbox.enqueued` | يحتوي `inboxID` ونص رسالة المستخدم |
| 2 | `session.execution.started` | بدء التنفيذ |
| 3 | `session.instructions.updated` | `version: 2` |
| 4 | `session.inbox.delivered` | تسليم الرسالة |
| 5 | `session.step.started` | يحتوي `assistantMessageID` والموديل |
| 6 | `session.step.first-token` | أول token |
| 7 | `session.text.started` | بدء جزء نصي، `ordinal: 0` |
| 8 | `session.text.ended` | النص النهائي `EVENTS-OK` |
| 9 | `session.step.streamed` | اكتمال البث |
| 10 | `session.step.ended` | `finish: "stop"` مع `tokens` و`cost` |
| 11 | `session.execution.succeeded` | نجاح التنفيذ |

- بينها حدث `session.text.delta` بالحقل `delta: "EVENTS-OK"`، لكنه **بلا `durable`** (`null`)، بينما `session.text.started` و`session.text.ended` يحملان `durable`.
- حدث `session.usage.updated` وصل أيضًا بلا `durable`.
- إجمالي التشغيل الأول: 25 إطارًا (بما فيها `server.connected`)، واستغرق التنفيذ نحو 5 ثوانٍ.
- التشغيل الثاني والثالث أعادا السلسلة نفسها تقريبًا (14 إطارًا لكل تشغيل، بلا `session.idle`).

### غلاف الحدث

الغلاف العام للأحداث:

```json
{
  "id": "evt_...",
  "created": 1796812905323,
  "type": "session.text.ended",
  "location": { "directory": "/tmp/opencode/linux-checks/project" },
  "data": { "sessionID": "ses_...", "assistantMessageID": "msg_...", "ordinal": 0, "text": "EVENTS-OK" },
  "durable": { "aggregateID": "ses_...", "seq": 8, "version": 1 }
}
```

- `location.directory` يظهر على كثير من الأحداث، و`data.sessionID` يربط الحدث بالجلسة.
- `durable.aggregateID` هو معرف الجلسة، و`seq` تسلسل متزايد يمكن استخدامه للترتيب وكشف الفجوات.
- الأحداث غير الدائمة (مثل `session.text.delta` و`session.usage.updated`) لا تحمل `durable`؛ النص النهائي موجود في `session.text.ended`.

### ملاحظة عن `session.idle`

- لم يصل حدث `session.idle` في أي من التشغيلات الثلاثة: انتظر التشغيل الأول ثوانٍ قليلة بعد `session.execution.succeeded`، وانتظر التشغيل الثاني نحو 12 ثانية، وانتظر التشغيل الثالث نافذة التقاط أطول (نحو 50 ثانية) بعد اكتمال التنفيذ.
- في المقابل، ظهرت رسالة `type: "idle"` مع `outcome: "succeeded"` في snapshot الجلسة.
- **الخلاصة العملية:** لا تعتمد على `session.idle` وحده لمعرفة انتهاء التنفيذ؛ `session.execution.succeeded` و/أو رسالة `idle` في الـ snapshot أوضح في هذه البيئة. يبقى سبب غياب الحدث بحاجة إلى تأكيد عند تثبيت الإصدار.

---

## 4. بديل طباعة الرابط يدويًا (4(g) على Linux headless)

### الفحص

- `DISPLAY` غير مضبوط.
- `xdg-open` غير مثبت (`gio` و`sensible-browser` موجودان، لكن لم يظهر أي أثر لاستدعائهما).
- شُغّل `opencode pair` بدلائل `XDG_*` معزولة، مع ملف تسجيل مؤقت يطابق مخطط `service.json` ويشير إلى خادم الاختبار على `52011`.

### النتيجة

```text
  Open a link to connect. Links work once and expire in 5 minutes.

  http://127.0.0.1:52011/auth/connect/<CODE_REDACTED>
```

- الأمر انتهى بالرمز `0`.
- الرابط المطبوع يشير إلى خادم الاختبار الصحيح، ومساره `/auth/connect/<code>`.
- لم يفتح الأمر متصفحًا، ولم يظهر خطأ متعلق بذلك؛ اكتفى بطباعة الرابط.
- على stderr ظهرت إرشادات SSH forwarding (طبيعية في بيئة بلا واجهة)، ومنها:

```text
  Over SSH? Forward the port, then open the link on your machine:
  ssh -L 52011:127.0.0.1:52011 <host>
```

### التحقق من API مباشرة

| الطلب | النتيجة |
|---|---|
| `POST /api/pair` مع Basic auth | `200` + `{ code, expires_in: 300 }` (كود بطول 22 حرفًا، وصلاحية 300 ثانية) |
| `POST /api/pair` بدون مصادقة | `401` + `{ "_tag": "UnauthorizedError", "message": "Authentication required" }` |

- هذا يؤكد أن `POST /api/pair` ليس وسيلة bootstrap، بل يحتاج اعتمادًا قائمًا، كما هو موثق.
- لم يُستهلك كود الاقتران في هذا الفحص. السلوك «مرة واحدة» و«5 دقائق» سبق التحقق منه في `spike-report.md`؛ هنا أُكدت الطباعة و`expires_in: 300`.
- **ما زال مفتوحًا:** الفتح الفعلي للمتصفح (سطح مكتب Linux/Windows) غير متحقق؛ هذا الفحص يثبت البديل اليدوي فقط.

---

## 5. ما أُغلق وما بقي

| البند | Linux | Windows |
|---|---|---|
| 4(a) قراءة snapshot | مغلق في بيئة معزولة | مفتوح |
| 4(b) استقبال live events | مغلق في بيئة معزولة | مفتوح |
| 4(g) طباعة الرابط يدويًا | مغلق (headless) | مفتوح (لم يُفحص) |
| 4(g) فتح المتصفح فعليًا | مفتوح (بيئة بلا واجهة) | مفتوح |

---

## 6. ملاحظات للتوثيق لاحقًا

هذه ملاحظات من الفحص، ولم تُطبَّق على `pplugin.md`:

1. **`content` وليس `parts`:** في `v2.4.3` ظهر محتوى رسالة المساعد في `content` (مصفوفة)، بينما رسالة المستخدم تستخدم `text` مباشرة. يجب أن يعكس `docs/compatibility.md` الحقل الفعلي عند تثبيت الإصدار.
2. **`cursor` لا يُجمع مع `order`:** متابعة `cursor.next` يجب أن تكون بلا `order`؛ وإلا يعيد الخادم `400 InvalidCursorError`.
3. **`context` بلا ترقيم:** `GET /api/session/{sessionID}/context` يعيد `{ data }` فقط ولا يقبل `limit`/`cursor`.
4. **`session.idle` غير موثوق هنا:** لم يصل في التشغيل الثاني (نحو 12 ثانية) ولا الثالث (نحو 50 ثانية) بعد `session.execution.succeeded`، بينما وصلت رسالة `idle` في الـ snapshot. يُفضَّل الاعتماد على `session.execution.succeeded` أو snapshot.
5. **`session.text.delta` غير دائم:** لا يحمل `durable`، بخلاف `session.text.started`/`session.text.ended`؛ النص النهائي يجب أن يُؤخذ من `ended` أو من الـ snapshot.

---

## 7. السلامة والتنظيف

- خدمة المستخدم على `49374` بقيت تعمل كما هي، ولم تُوقف ولم تُعد تهيئتها.
- خادم الاختبار على `52011` أُوقف بعد الفحص، والمنفذ أُفرغ.
- لم تُسجَّل كلمات مرور أو أكواد اقتران أو توكنات في هذا التقرير؛ الأكواد ظهرت فقط في ملفات مؤقتة أُزيلت.
- `pplugin.md` لم يُعدَّل: بقي بالإصدار rev. 6، الحجم 117,918 بايت، وMD5 `04865d21ec96176b99c5f7f42bd6edce`.
- `pplugin.rev5.backup.md` لم يتغير: MD5 `9dab6dec1461ac4021a7b55024821a45`.
- فحوصات Windows مؤجلة بقرار المستخدم.

**الحالة:** فحوصات Linux المطلوبة مكتملة. لا تنفيذ للمنتج، و`pplugin.md` بانتظار تحديث لاحق بعد اكتمال Windows.
