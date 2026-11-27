# -*- coding: utf-8 -*-
"""KharidYar - Persian shopping list prototype built with Kivy.
Designed as editable source; iOS packaging requires a compatible macOS/Xcode build environment.
"""
import os, sqlite3, json, html
from datetime import datetime
from kivy.app import App
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import ListProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.popup import Popup
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.spinner import Spinner
from kivy.core.text import LabelBase
from kivy.utils import get_color_from_hex

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    def fa(s): return get_display(arabic_reshaper.reshape(str(s)))
except Exception:
    def fa(s): return str(s)

KV = r'''
#:import dp kivy.metrics.dp
<Label>:
    font_name: app.font_name
<Button>:
    font_name: app.font_name
<TextInput>:
    font_name: app.font_name
<MainRoot>:
    orientation: 'vertical'
    padding: dp(12)
    spacing: dp(8)
    canvas.before:
        Color:
            rgba: app.palette['background']
        Rectangle:
            pos: self.pos
            size: self.size
    BoxLayout:
        size_hint_y: None
        height: dp(48)
        Label:
            text: app.fa('خریدیار')
            color: app.palette['text']
            font_size: '24sp'
            halign: 'right'
        Button:
            text: app.fa('رنگ‌ها')
            size_hint_x: None
            width: dp(85)
            on_release: app.palette_popup()
    BoxLayout:
        size_hint_y: None
        height: dp(44)
        spacing: dp(6)
        Button:
            text: app.fa('همه')
            on_release: app.set_filter('all')
        Button:
            text: app.fa('خرید فعلی')
            on_release: app.set_filter('current')
        Button:
            text: app.fa('خرید بعدی')
            on_release: app.set_filter('later')
    BoxLayout:
        size_hint_y: None
        height: dp(44)
        spacing: dp(6)
        TextInput:
            id: search
            hint_text: app.fa('جستجوی محصول')
            multiline: False
            on_text: app.refresh_items()
        Button:
            text: app.fa('+ محصول')
            size_hint_x: None
            width: dp(105)
            on_release: app.product_popup()
    ScrollView:
        do_scroll_x: False
        GridLayout:
            id: items
            cols: 1
            spacing: dp(7)
            size_hint_y: None
            height: self.minimum_height
    BoxLayout:
        size_hint_y: None
        height: dp(42)
        Label:
            id: total
            text: app.fa('خرید فعلی: ۰ | خرید انجام‌شده: ۰ | خرید بعدی: ۰ تومان')
            color: app.palette['text']
            halign: 'right'
            font_size: '13sp'
        Button:
            text: app.fa('فاکتور')
            size_hint_x: None
            width: dp(100)
            on_release: app.invoice_popup()
'''

class MainRoot(BoxLayout):
    pass

class KharidYarApp(App):
    font_name = StringProperty('Roboto')
    palette = {
        'background': get_color_from_hex('#FFF8F0'),
        'card': get_color_from_hex('#FFFFFF'),
        'accent': get_color_from_hex('#287C78'),
        'text': get_color_from_hex('#252525'),
    }
    current_filter = 'all'

    def build(self):
        self.title = 'KharidYar'
        # Put Vazirmatn-Regular.ttf beside main.py to enable Persian glyphs.
        font_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Vazirmatn-Regular.ttf')
        if os.path.isfile(font_path):
            LabelBase.register(name='Vazirmatn', fn_regular=font_path)
            self.font_name = 'Vazirmatn'
        base = self.user_data_dir
        os.makedirs(base, exist_ok=True)
        self.db_path = os.path.join(base, 'kharidyar.sqlite3')
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute('''CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            grams REAL NOT NULL DEFAULT 0, unit_price REAL NOT NULL DEFAULT 0,
            actual_price REAL, purchased INTEGER NOT NULL DEFAULT 0,
            later INTEGER NOT NULL DEFAULT 0, notes TEXT DEFAULT ''
        )''')
        self.conn.commit()
        Builder.load_string(KV)
        root = MainRoot()
        self.root = root
        self.refresh_items()
        return root

    def fa(self, value):
        return fa(value)

    def set_filter(self, value):
        self.current_filter = value
        self.refresh_items()

    def rows(self):
        return self.conn.execute('SELECT id,name,grams,unit_price,actual_price,purchased,later,notes FROM products ORDER BY id DESC').fetchall()

    def refresh_items(self, *_):
        if not self.root:
            return
        box = self.root.ids['items']
        box.clear_widgets()
        query = self.root.ids.search.text.strip().lower()
        shown = []
        for row in self.rows():
            pid, name, grams, price, actual, purchased, later, notes = row
            if query and query not in name.lower():
                continue
            if self.current_filter == 'current' and (later or purchased): continue
            if self.current_filter == 'later' and not later: continue
            shown.append(row)
            card = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(112), padding=dp(8), spacing=dp(3))
            from kivy.graphics import Color, RoundedRectangle
            with card.canvas.before:
                Color(rgba=self.palette['card'])
                RoundedRectangle(pos=card.pos, size=card.size, radius=[dp(10)])
            card.bind(pos=lambda w, p: setattr(w.canvas.before.children[-1], 'pos', p),
                      size=lambda w, s: setattr(w.canvas.before.children[-1], 'size', s))
            top = BoxLayout(size_hint_y=None, height=dp(30))
            top.add_widget(Label(text=fa(name), color=self.palette['text'], halign='right'))
            state = '✓ خرید شد' if purchased else ('بعداً' if later else 'در لیست')
            toggle = Button(text=fa(state), size_hint_x=None, width=dp(95), background_color=self.palette['accent'])
            toggle.bind(on_release=lambda btn, i=pid, p=purchased, l=later: self.toggle_state(i, p, l))
            top.add_widget(toggle)
            card.add_widget(top)
            card.add_widget(Label(text=fa(f'{grams:g} گرم | هر کیلو {price:,.0f} تومان | پیش‌بینی {grams*price/1000:,.0f} تومان'), color=self.palette['text'], halign='right'))
            bottom = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(5))
            for label, fn in [('ویرایش', lambda i=pid: self.product_popup(i)), ('حذف', lambda i=pid: self.delete_product(i)), ('قیمت واقعی', lambda i=pid: self.actual_popup(i))]:
                b = Button(text=fa(label))
                b.bind(on_release=lambda btn, callback=fn: callback())
                bottom.add_widget(b)
            card.add_widget(bottom)
            box.add_widget(card)
        all_rows = self.rows()
        current_total = sum(r[2]*r[3]/1000 for r in all_rows if not r[6] and not r[5])
        purchased_total = sum((r[4] if r[4] is not None else r[2]*r[3]/1000) for r in all_rows if r[5])
        later_total = sum(r[2]*r[3]/1000 for r in all_rows if r[6] and not r[5])
        self.root.ids.total.text = fa(f'خرید فعلی: {current_total:,.0f} | انجام‌شده: {purchased_total:,.0f} | خرید بعدی: {later_total:,.0f} تومان')

    def toggle_state(self, pid, purchased, later):
        if purchased:
            self.conn.execute('UPDATE products SET purchased=0,later=0 WHERE id=?', (pid,))
        elif later:
            self.conn.execute('UPDATE products SET later=0,purchased=0 WHERE id=?', (pid,))
        else:
            self.conn.execute('UPDATE products SET later=1,purchased=0 WHERE id=?', (pid,))
        self.conn.commit(); self.refresh_items()

    def ask(self, title, fields, callback, initial=None):
        layout = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(7))
        inputs = {}
        for key, hint in fields:
            ti = TextInput(hint_text=fa(hint), multiline=False, text=str((initial or {}).get(key, '')))
            layout.add_widget(ti); inputs[key] = ti
        buttons = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        pop = Popup(title=fa(title), title_font=self.font_name, content=layout, size_hint=(.92,.72), auto_dismiss=False)
        save = Button(text=fa('ذخیره')); cancel = Button(text=fa('انصراف'))
        save.bind(on_release=lambda *_: (callback({k:v.text.strip() for k,v in inputs.items()}), pop.dismiss()))
        cancel.bind(on_release=pop.dismiss)
        buttons.add_widget(save); buttons.add_widget(cancel); layout.add_widget(buttons); pop.open()

    def product_popup(self, pid=None):
        old = None
        if pid:
            r = next((x for x in self.rows() if x[0] == pid), None)
            if r:
                old = {'name': r[1], 'grams': r[2], 'price': r[3], 'notes': r[7]}
        layout = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(7))
        name = TextInput(hint_text=fa('نام محصول'), multiline=False, text=str((old or {}).get('name','')))
        amount = TextInput(hint_text=fa('مقدار'), multiline=False, input_filter='float', text=str((old or {}).get('grams','')))
        unit = Spinner(text=fa('گرم'), values=(fa('گرم'), fa('کیلوگرم')), size_hint_y=None, height=dp(44))
        if old:
            unit.text = fa('گرم')
        price = TextInput(hint_text=fa('قیمت هر کیلو به تومان'), multiline=False, input_filter='float', text=str((old or {}).get('price','')))
        notes = TextInput(hint_text=fa('یادداشت اختیاری'), multiline=False, text=str((old or {}).get('notes','')))
        for widget in (name, amount, unit, price, notes):
            layout.add_widget(widget)
        buttons = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        pop = Popup(title=fa('افزودن / ویرایش محصول'), title_font=self.font_name, content=layout, size_hint=(.92,.78), auto_dismiss=False)
        save = Button(text=fa('ذخیره')); cancel = Button(text=fa('انصراف'))
        def do_save(*_):
            try:
                product_name = name.text.strip()
                value = float(amount.text.replace(',','.'))
                unit_value = unit.text
                grams = value * 1000 if unit_value == fa('کیلوگرم') else value
                unit_price = float(price.text.replace(',','.'))
                if not product_name or value < 0 or unit_price < 0:
                    raise ValueError()
            except Exception:
                self.message('ورودی نامعتبر', 'نام، مقدار و قیمت را درست وارد کن.')
                return
            if pid:
                self.conn.execute('UPDATE products SET name=?,grams=?,unit_price=?,notes=? WHERE id=?', (product_name, grams, unit_price, notes.text.strip(), pid))
            else:
                self.conn.execute('INSERT INTO products(name,grams,unit_price,notes) VALUES(?,?,?,?)', (product_name, grams, unit_price, notes.text.strip()))
            self.conn.commit()
            pop.dismiss()
            self.refresh_items()
        save.bind(on_release=do_save)
        cancel.bind(on_release=pop.dismiss)
        buttons.add_widget(save); buttons.add_widget(cancel); layout.add_widget(buttons)
        pop.open()

    def actual_popup(self, pid):
        r = next((x for x in self.rows() if x[0] == pid), None)
        if not r: return
        def save(d):
            try: amount = float(d['actual'].replace(',','.'))
            except Exception: self.message('ورودی نامعتبر','قیمت واقعی را عددی وارد کن.'); return
            self.conn.execute('UPDATE products SET actual_price=?,purchased=1,later=0 WHERE id=?',(amount,pid)); self.conn.commit(); self.refresh_items()
        self.ask('ثبت قیمت واقعی',[('actual','مبلغ پرداخت‌شده به تومان')],save,{'actual':r[4] or ''})

    def delete_product(self, pid):
        self.conn.execute('DELETE FROM products WHERE id=?',(pid,)); self.conn.commit(); self.refresh_items()

    def message(self, title, body):
        Popup(title=fa(title), content=Label(text=fa(body)), size_hint=(.8,.35)).open()

    def invoice_popup(self):
        rows = [r for r in self.rows() if r[5]]
        if not rows:
            self.message('فاکتور','هنوز محصولی به‌عنوان خریدشده ثبت نشده است.'); return
        lines = [f"{r[1]} | {r[2]:g} گرم | پیش‌بینی: {r[2]*r[3]/1000:,.0f} | واقعی: {r[4] or 0:,.0f} تومان" for r in rows]
        predicted = sum(r[2]*r[3]/1000 for r in rows); actual = sum(r[4] or 0 for r in rows)
        all_rows = self.rows()
        current_total = sum(r[2]*r[3]/1000 for r in all_rows if not r[5] and not r[6])
        later_total = sum(r[2]*r[3]/1000 for r in all_rows if not r[5] and r[6])
        difference = predicted - actual
        result_label = 'صرفه‌جویی' if difference >= 0 else 'هزینه بیشتر'
        text = '\n'.join(lines)+f'\n\nجمع پیش‌بینی خریدهای انجام‌شده: {predicted:,.0f} تومان\nجمع پرداختی: {actual:,.0f} تومان\n{result_label}: {abs(difference):,.0f} تومان\n\nخرید فعلیِ باقی‌مانده: {current_total:,.0f} تومان\nخرید بعدی: {later_total:,.0f} تومان'
        layout = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))
        view = TextInput(text=fa('فاکتور خرید\n'+datetime.now().strftime('%Y-%m-%d %H:%M')+'\n'+text), readonly=True)
        layout.add_widget(view)
        b = Button(text=fa('ذخیره فاکتور در پوشه برنامه'), size_hint_y=None, height=dp(42))
        layout.add_widget(b)
        pop = Popup(title=fa('فاکتور'), title_font=self.font_name, content=layout, size_hint=(.94,.8))
        b.bind(on_release=lambda *_: self.save_invoice(text, pop))
        pop.open()

    def save_invoice(self, text, popup):
        path = os.path.join(self.user_data_dir, 'invoice_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.txt')
        with open(path,'w',encoding='utf-8') as f: f.write('فاکتور خرید\n'+text)
        popup.dismiss(); self.message('ذخیره شد', 'فاکتور در پوشه داده‌های برنامه ذخیره شد. برای اشتراک‌گذاری می‌توان قابلیت Share iOS را در مرحله بسته‌بندی اضافه کرد.')

    def palette_popup(self):
        fields=[('background','پس‌زمینه HEX مثل #FFF8F0'),('card','رنگ کارت HEX مثل #FFFFFF'),('accent','رنگ دکمه HEX مثل #287C78'),('text','رنگ نوشته HEX مثل #252525')]
        initial={k:'#%02X%02X%02X'%tuple(int(c*255) for c in self.palette[k][:3]) for k in self.palette}
        def save(d):
            try:
                for k,_ in fields: self.palette[k]=get_color_from_hex(d[k])
                with open(os.path.join(self.user_data_dir,'palette.json'),'w',encoding='utf8') as f: json.dump(d,f)
                self.refresh_items()
            except Exception: self.message('رنگ نامعتبر','کد رنگ را به شکل #RRGGBB وارد کن.')
        self.ask('شخصی‌سازی رنگ‌ها',fields,save,initial)

    def on_stop(self):
        if hasattr(self,'conn'): self.conn.close()

if __name__ == '__main__':
    KharidYarApp().run()
