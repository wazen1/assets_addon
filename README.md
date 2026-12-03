# Assets add-on

امتداد لـ [ERPNext](https://github.com/frappe/erpnext) يضيف **تقرير بطاقة أصل** (جدول إهلاك شهري + ملخص) مع زر من نموذج **Asset**، ويُربط تلقائياً بمساحة عمل **Assets**.

## المتطلبات

- Frappe / ERPNext (فرع متوافق مع موقعك)
- تطبيق **erpnext** مثبت ومفعّل

## التثبيت

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app https://github.com/<your-user>/assets_addon.git --branch main
bench --site <your-site> install-app assets_addon
bench migrate
```

بعد التثبيت يظهر التقرير تحت **Assets → Asset Reports** (وقائمة التقارير في الشريط الجانبي)، وزر **Asset Card** على مستند الأصل المُقدَّم.

## بيانات تجريبية (اختياري)

```bash
bench --site <your-site> execute assets_addon.setup.seed_demo_assets.seed
```

ينشئ 5 أصول متنوعة بإهلاك شهري لشركة **Aljedar** (يمكن تعديل السكربت لشركتك).

## الاختبارات

```bash
bench --site <your-site> run-tests --app assets_addon
```

## المساهمة

```bash
cd apps/assets_addon
pre-commit install
```

## الترخيص

MIT