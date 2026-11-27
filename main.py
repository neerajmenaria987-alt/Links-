import os
import threading
from urllib.parse import urlparse, unquote
import urllib.request

from kivy.app import App
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput

try:
    from android.permissions import request_permissions, Permission
    from android.storage import primary_external_storage_path
    ON_ANDROID = True
except ImportError:
    ON_ANDROID = False


def save_dir(app):
    if ON_ANDROID:
        d = os.path.join(primary_external_storage_path(), "Download")
        if os.access(d, os.W_OK):
            return d
    d = os.path.join(app.user_data_dir, "downloads")
    os.makedirs(d, exist_ok=True)
    return d


class DL(App):
    def build(self):
        if ON_ANDROID:
            request_permissions([Permission.WRITE_EXTERNAL_STORAGE,
                                 Permission.READ_EXTERNAL_STORAGE])
        root = BoxLayout(orientation="vertical", padding=20, spacing=15)
        self.inp = TextInput(hint_text="Link yahan paste karo", multiline=False,
                             size_hint_y=None, height=120)
        self.btn = Button(text="Download", size_hint_y=None, height=140)
        self.btn.bind(on_release=self.start)
        self.status = Label(text="Ready", halign="center")
        self.status.bind(size=lambda w, s: setattr(w, "text_size", s))
        for w in (self.inp, self.btn, self.status):
            root.add_widget(w)
        return root

    def say(self, msg):
        Clock.schedule_once(lambda dt: setattr(self.status, "text", msg))

    def start(self, *_):
        url = self.inp.text.strip()
        if not url.startswith("http"):
            self.say("Sahi link daalo (http/https)")
            return
        self.btn.disabled = True
        self.say("Download ho raha hai...")
        threading.Thread(target=self.work, args=(url,), daemon=True).start()

    def work(self, url):
        out = save_dir(self)
        try:
            name = unquote(os.path.basename(urlparse(url).path))
            if "." in name and len(name.rsplit(".", 1)[-1]) <= 5:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                path = os.path.join(out, name)
                with urllib.request.urlopen(req) as r, open(path, "wb") as f:
                    while chunk := r.read(65536):
                        f.write(chunk)
            else:
                import yt_dlp
                opts = {"outtmpl": os.path.join(out, "%(title)s.%(ext)s"),
                        "quiet": True, "format": "best"}
                with yt_dlp.YoutubeDL(opts) as y:
                    y.download([url])
            self.say("Ho gaya!\nSaved: " + out)
        except Exception as e:
            self.say("Error: " + str(e)[:200])
        Clock.schedule_once(lambda dt: setattr(self.btn, "disabled", False))


DL().run()
