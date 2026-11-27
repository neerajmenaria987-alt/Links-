import os
import threading
import urllib.request
from urllib.parse import urlparse, unquote

from kivy.app import App
from kivy.core.clipboard import Clipboard
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.progressbar import ProgressBar
from kivy.uix.scrollview import ScrollView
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
        self.title = "Link Downloader"
        if ON_ANDROID:
            request_permissions([Permission.WRITE_EXTERNAL_STORAGE,
                                 Permission.READ_EXTERNAL_STORAGE])
        root = BoxLayout(orientation="vertical", padding=20, spacing=12)

        self.inp = TextInput(hint_text="Link yahan paste karo", multiline=False,
                             size_hint_y=None, height=120)
        root.add_widget(self.inp)

        row1 = BoxLayout(size_hint_y=None, height=120, spacing=10)
        paste = Button(text="Paste")
        paste.bind(on_release=lambda *_: setattr(self.inp, "text", Clipboard.paste() or ""))
        clear = Button(text="Clear")
        clear.bind(on_release=lambda *_: setattr(self.inp, "text", ""))
        row1.add_widget(paste)
        row1.add_widget(clear)
        root.add_widget(row1)

        row2 = BoxLayout(size_hint_y=None, height=140, spacing=10)
        self.b_dl = Button(text="Download")
        self.b_dl.bind(on_release=lambda *_: self.start(False))
        self.b_au = Button(text="Sirf Audio")
        self.b_au.bind(on_release=lambda *_: self.start(True))
        row2.add_widget(self.b_dl)
        row2.add_widget(self.b_au)
        root.add_widget(row2)

        self.bar = ProgressBar(max=100, value=0, size_hint_y=None, height=30)
        root.add_widget(self.bar)

        self.status = Label(text="Ready", size_hint_y=None, height=120, halign="center")
        self.status.bind(size=lambda w, s: setattr(w, "text_size", s))
        root.add_widget(self.status)

        root.add_widget(Label(text="Downloads ki list:", size_hint_y=None, height=50))
        sv = ScrollView()
        self.history = Label(text="(abhi koi nahi)", size_hint_y=None, halign="left",
                             valign="top")
        self.history.bind(texture_size=lambda w, s: setattr(w, "height", s[1]))
        self.history.bind(width=lambda w, v: setattr(w, "text_size", (v, None)))
        sv.add_widget(self.history)
        root.add_widget(sv)
        self.items = []
        return root

    # ---- UI helpers (thread-safe) ----
    def say(self, msg):
        Clock.schedule_once(lambda dt: setattr(self.status, "text", msg))

    def prog(self, v):
        Clock.schedule_once(lambda dt: setattr(self.bar, "value", v))

    def lock(self, flag):
        def f(dt):
            self.b_dl.disabled = flag
            self.b_au.disabled = flag
        Clock.schedule_once(f)

    def add_history(self, name):
        def f(dt):
            self.items.append(name)
            self.history.text = "\n".join(
                "%d. %s" % (i + 1, n) for i, n in enumerate(self.items))
        Clock.schedule_once(f)

    # ---- actions ----
    def start(self, audio):
        url = self.inp.text.strip()
        if not url.startswith("http"):
            self.say("Sahi link daalo (http/https se shuru)")
            return
        self.lock(True)
        self.prog(0)
        self.say("Shuru ho raha hai...")
        threading.Thread(target=self.work, args=(url, audio), daemon=True).start()

    def work(self, url, audio):
        out = save_dir(self)
        try:
            name = unquote(os.path.basename(urlparse(url).path))
            ext = name.rsplit(".", 1)[-1] if "." in name else ""
            if ext and len(ext) <= 5 and not audio:
                self.direct(url, out, name)
            else:
                self.media(url, out, audio)
            self.say("Ho gaya!\nSaved: " + out)
            self.prog(100)
        except Exception as e:
            self.say("Error: " + str(e)[:200])
        self.lock(False)

    def direct(self, url, out, name):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req) as r, open(os.path.join(out, name), "wb") as f:
            total = int(r.headers.get("Content-Length", 0))
            done = 0
            while True:
                chunk = r.read(65536)
                if not chunk:
                    break
                f.write(chunk)
                done += len(chunk)
                if total:
                    self.prog(done * 100 / total)
                    self.say("Download: %d%%" % (done * 100 // total))
        self.add_history(name)

    def media(self, url, out, audio):
        import yt_dlp

        def hook(d):
            if d["status"] == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                if total:
                    p = d["downloaded_bytes"] * 100 / total
                    self.prog(p)
                    self.say("Download: %d%%" % p)
            elif d["status"] == "finished":
                self.add_history(os.path.basename(d.get("filename", "file")))

        fmt = "bestaudio[ext=m4a]/bestaudio" if audio else "best"
        opts = {"outtmpl": os.path.join(out, "%(title)s.%(ext)s"),
                "quiet": True, "format": fmt, "progress_hooks": [hook]}
        with yt_dlp.YoutubeDL(opts) as y:
            y.download([url])


DL().run()
