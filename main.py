# -*- coding: utf-8 -*-
"""نسخة Android مستقلة لنظام سجل الأشخاص – المرحلة الأولى."""
import os
import sqlite3
from kivy.app import App
from kivy.metrics import dp
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    def rtl(value):
        return get_display(arabic_reshaper.reshape(str(value)))
except Exception:
    def rtl(value):
        return str(value)

APP_TITLE = "سجل الأشخاص"
FIELDS=[
"رقم السجل","الاسم الكامل","تاريخ الميلاد","محافظة الميلاد","مديرية الميلاد","عزلة الميلاد","قرية الميلاد",
"محافظة الإقامة","مديرية الإقامة","عزلة الإقامة","قرية الإقامة","الحالة الاجتماعية","فصيلة الدم","نوع الهوية",
"رقم الهوية","تاريخ إصدار الهوية","جهة إصدار الهوية","رقم الهاتف 1","رقم الهاتف 2","اسم الأب","اسم الأم",
"اسم قريب 1","صلة القرابة 1","عنوان سكن قريب 1","هاتف قريب 1","اسم قريب 2","صلة القرابة 2","عنوان سكن قريب 2",
"هاتف قريب 2","المؤهل العلمي","تاريخ التخرج العلمي","مكان التخرج العلمي","المؤهل العسكري","تاريخ التخرج العسكري",
"مكان التخرج العسكري","العمل / الخبرة","من تاريخ","إلى تاريخ","المهارات","ملاحظات","اسم الضمين","رقم هاتف الضمين",
"بصمة المعرف","مسار/مرجع الصورة الشخصية","ملاحظات مراجعة OCR","الصورة الشخصية 4×6"
]

def make_button(caption, callback, color=(0.08, 0.38, 0.48, 1), height=dp(48)):
    button = Button(text=rtl(caption), size_hint_y=None, height=height,
                    background_normal="", background_color=color,
                    color=(1, 1, 1, 1), font_size="16sp")
    button.bind(on_release=callback)
    return button

class HomeScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(9))
        layout.add_widget(Label(text=rtl("سجل الأشخاص"), size_hint_y=None,
                                height=dp(55), font_size="24sp", bold=True,
                                color=(0.08, 0.18, 0.29, 1)))
        self.stats = Label(text="", size_hint_y=None, height=dp(34),
                           font_size="15sp", color=(0.08, 0.35, 0.42, 1))
        layout.add_widget(self.stats)
        self.search = TextInput(hint_text=rtl("ابحث بالاسم أو الهوية أو الهاتف"),
                                multiline=False, size_hint_y=None, height=dp(48),
                                halign="right", font_size="16sp")
        self.search.bind(text=lambda *_: self.refresh())
        layout.add_widget(self.search)
        layout.add_widget(make_button("إضافة شخص جديد", self.add_person,
                                      (0.08, 0.46, 0.31, 1)))
        scroll = ScrollView()
        self.records = GridLayout(cols=1, spacing=dp(7), padding=(0, dp(4)),
                                  size_hint_y=None)
        self.records.bind(minimum_height=self.records.setter("height"))
        scroll.add_widget(self.records)
        layout.add_widget(scroll)
        self.add_widget(layout)

    def on_pre_enter(self, *_):
        self.refresh()

    def refresh(self):
        if not hasattr(self, "records"):
            return
        app = App.get_running_app()
        rows = app.search_records(self.search.text)
        self.stats.text = rtl(f"إجمالي السجلات: {app.count_records()} | النتائج: {len(rows)}")
        self.records.clear_widgets()
        for record_id, name, dob, identity, phone in rows:
            text = f"{name or 'بدون اسم'}\nالميلاد: {dob or '-'} | الهوية: {identity or '-'}\nالهاتف: {phone or '-'}"
            item = Button(text=rtl(text), size_hint_y=None, height=dp(90),
                          halign="right", valign="middle", font_size="14sp",
                          background_normal="", background_color=(0.93, 0.96, 0.97, 1),
                          color=(0.10, 0.18, 0.24, 1))
            item.bind(size=lambda w, *_: setattr(w, "text_size", (w.width-dp(18), None)))
            item.bind(on_release=lambda _, rid=record_id: self.edit_person(rid))
            self.records.add_widget(item)

    def add_person(self, *_):
        App.get_running_app().open_form(None)

    def edit_person(self, record_id):
        App.get_running_app().open_form(record_id)

class FormScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.record_id = None
        self.inputs = {}
        outer = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(7))
        top = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        top.add_widget(make_button("رجوع", self.go_home, (0.30, 0.36, 0.42, 1), dp(46)))
        self.heading = Label(text=rtl("بيانات الشخص"), bold=True, font_size="19sp",
                             color=(0.08, 0.18, 0.29, 1))
        top.add_widget(self.heading)
        outer.add_widget(top)
        scroll = ScrollView()
        self.fields_layout = GridLayout(cols=1, spacing=dp(5), padding=dp(4),
                                        size_hint_y=None)
        self.fields_layout.bind(minimum_height=self.fields_layout.setter("height"))
        scroll.add_widget(self.fields_layout)
        outer.add_widget(scroll)
        actions = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        actions.add_widget(make_button("حفظ", self.save, (0.08, 0.46, 0.31, 1)))
        actions.add_widget(make_button("حذف", self.delete, (0.65, 0.18, 0.18, 1)))
        outer.add_widget(actions)
        self.add_widget(outer)

    def load(self, record_id):
        self.record_id = record_id
        self.heading.text = rtl("تعديل بيانات الشخص" if record_id else "إضافة شخص جديد")
        data = App.get_running_app().get_record(record_id) if record_id else {}
        self.fields_layout.clear_widgets()
        self.inputs = {}
        for field in FIELDS:
            row = BoxLayout(orientation="vertical", size_hint_y=None,
                            height=dp(76), spacing=dp(2))
            label = Label(text=rtl(field), size_hint_y=None, height=dp(27),
                          halign="right", font_size="14sp",
                          color=(0.16, 0.25, 0.32, 1))
            label.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, None)))
            entry = TextInput(text=str(data.get(field) or ""), multiline=False,
                              size_hint_y=None, height=dp(45), halign="right",
                              font_size="16sp")
            self.inputs[field] = entry
            row.add_widget(label)
            row.add_widget(entry)
            self.fields_layout.add_widget(row)

    def save(self, *_):
        data = {field: widget.text.strip() for field, widget in self.inputs.items()}
        if not data.get("الاسم الكامل"):
            self.notify("يرجى إدخال الاسم الكامل.")
            return
        try:
            App.get_running_app().save_record(self.record_id, data)
            self.notify("تم حفظ السجل على الهاتف.")
            self.go_home()
        except Exception as exc:
            self.notify(f"تعذر الحفظ: {exc}")

    def delete(self, *_):
        if not self.record_id:
            self.notify("لا يوجد سجل محدد لحذفه.")
            return
        App.get_running_app().delete_record(self.record_id)
        self.notify("تم حذف السجل.")
        self.go_home()

    def notify(self, message):
        Popup(title=rtl("تنبيه"), content=Label(text=rtl(message)),
              size_hint=(0.84, 0.30)).open()

    def go_home(self, *_):
        self.manager.current = "home"
        self.manager.get_screen("home").refresh()

class PeopleAndroidApp(App):
    title = APP_TITLE

    def build(self):
        os.makedirs(self.user_data_dir, exist_ok=True)
        self.db_path = os.path.join(self.user_data_dir, "سجل_الأشخاص_الهاتف.sqlite3")
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("PRAGMA journal_mode=WAL")
        columns = ", ".join('"' + f.replace('"', '""') + '" TEXT' for f in FIELDS)
        self.conn.execute("CREATE TABLE IF NOT EXISTS people "
                          "(id INTEGER PRIMARY KEY AUTOINCREMENT, " + columns + ")")
        self.conn.commit()
        manager = ScreenManager()
        manager.add_widget(HomeScreen(name="home"))
        manager.add_widget(FormScreen(name="form"))
        return manager

    def on_stop(self):
        if hasattr(self, "conn"):
            self.conn.commit()
            self.conn.close()

    def count_records(self):
        return self.conn.execute("SELECT COUNT(*) FROM people").fetchone()[0]

    def search_records(self, term=""):
        pattern = "%" + (term or "").strip() + "%"
        query = ('SELECT id, "الاسم الكامل", "تاريخ الميلاد", "رقم الهوية", "رقم الهاتف 1" '
                 'FROM people WHERE ? = "%%" OR "الاسم الكامل" LIKE ? OR "اسم الأب" LIKE ? '
                 'OR "اسم الأم" LIKE ? OR "رقم الهوية" LIKE ? OR "رقم الهاتف 1" LIKE ? '
                 'ORDER BY id DESC LIMIT 500')
        return self.conn.execute(query, (pattern, pattern, pattern, pattern, pattern, pattern)).fetchall()

    def get_record(self, record_id):
        if not record_id:
            return {}
        quoted = ", ".join('"' + f.replace('"', '""') + '"' for f in FIELDS)
        row = self.conn.execute("SELECT " + quoted + " FROM people WHERE id=?",
                                (record_id,)).fetchone()
        return dict(zip(FIELDS, row)) if row else {}

    def save_record(self, record_id, data):
        values = [data.get(f, "") for f in FIELDS]
        quoted = ['"' + f.replace('"', '""') + '"' for f in FIELDS]
        if record_id:
            assignments = ", ".join(col + "=?" for col in quoted)
            self.conn.execute("UPDATE people SET " + assignments + " WHERE id=?",
                              values + [record_id])
        else:
            self.conn.execute("INSERT INTO people (" + ", ".join(quoted) + ") VALUES (" +
                              ", ".join("?" for _ in FIELDS) + ")", values)
        self.conn.commit()

    def delete_record(self, record_id):
        self.conn.execute("DELETE FROM people WHERE id=?", (record_id,))
        self.conn.commit()

    def open_form(self, record_id):
        screen = self.root.get_screen("form")
        screen.load(record_id)
        self.root.current = "form"

if __name__ == "__main__":
    PeopleAndroidApp().run()
