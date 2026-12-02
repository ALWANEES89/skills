<div dir="rtl">

# 🧩 مكتبة سكيلات الونيس

مجموعة سكيلات (مهارات) جاهزة لـ **Claude**. كل سكيل تعلّم Claude طريقة شغل معيّنة، وتقدر تركّبها عندك في دقيقة.

## 📚 السكيلات المتوفرة

<!-- CATALOG:START -->
| السكيل | الوصف | الإصدار | تحميل |
|---|---|---|---|
| `hilal-presentation-studio` | Build cinematic, interactive Arabic RTL or bilingual HTML presentations, workshops and pitch decks with animations, audience interactions, speaker mode and QA. | 2.0.0 | [ZIP](https://github.com/ALWANEES89/skills/releases/latest/download/hilal-presentation-studio.zip) |

**تركيب سريع في Claude Code (خطوة وحدة):**

```
/plugin install hilal-presentation-studio --marketplace ALWANEES89/skills
```
<!-- CATALOG:END -->

---

## ⬇️ طريقة التركيب

### الطريقة ١: claude.ai أو تطبيق Claude (الأسهل)

1. اضغط **ZIP** جنب السكيل اللي تبيها في الجدول فوق، وبيتحمّل الملف عندك.
2. افتح Claude، وروح **Customize ← Skills**.
3. اضغط **+**، ثم **Create skill**، ثم **Upload a skill**.
4. ارفع ملف الـZIP **مثل ما هو** (لا تفك ضغطه).
5. تأكد إن السكيل مفعّلة، وجرّبها.

> لازم تكون خاصية **Code execution / Create and edit files** مفعّلة من **Settings ← Capabilities**.

### الطريقة ٢: Claude Code أو تطبيق سطح المكتب

لسكيل وحدة بخطوة وحدة (الأمر موجود تحت الجدول فوق):

</div>

```
/plugin install skill-name --marketplace ALWANEES89/skills
```

<div dir="rtl">

أو أضف المكتبة كاملة مرة وحدة:

</div>

```
/plugin marketplace add ALWANEES89/skills
```

<div dir="rtl">

بعدها ركّب أي سكيل باسمها:

</div>

```
/plugin install skill-name@alwanees-skills
```

<div dir="rtl">

وفي تطبيق سطح المكتب: افتح صفحة **Plugins**، اضغط **Add marketplace**، واكتب `ALWANEES89/skills`.

---

## 🔄 التحديثات

- **claude.ai:** حمّل الـZIP من جديد، واحذف النسخة القديمة من Customize ← Skills، وبعدها ارفع الجديدة.
- **Claude Code:** شغّل `/plugin marketplace update alwanees-skills`.

---

## 🛡️ ملاحظة أمان

راجع أي سكيل قبل ما تركّبها، سواء من هني أو من أي مكان ثاني. افتح ملف `SKILL.md` واقرأ وش تطلب من Claude يسوي. سكيلاتي ما تطلب منك أي كلمة سر أو مفتاح API.

---

## 🗂️ بنية المستودع (للمطورين)

</div>

```
skills/
├── .claude-plugin/marketplace.json   ← فهرس المكتبة
├── plugins/
│   └── <skill-name>/
│       ├── .claude-plugin/plugin.json
│       └── skills/<skill-name>/SKILL.md   ← السكيل نفسها
├── templates/skill-template/         ← قالب لسكيل جديدة
├── scripts/skills.py                 ← إضافة / فحص / بناء
└── .github/workflows/release.yml     ← يبني ملفات ZIP وينشرها تلقائياً
```

```bash
python3 scripts/skills.py add path/to/my-skill   # يضيف أو يحدّث سكيل (مجلد أو ZIP)
python3 scripts/skills.py check                  # يفحص الأسماء والأوصاف والأسرار
python3 scripts/skills.py build                  # يبني dist/<name>.zip
```

<div dir="rtl">

صُنع بـ ❤️ في عُمان — [@ALWANEES89](https://github.com/ALWANEES89)

</div>
