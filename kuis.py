#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KUIS PENGETAHUAN UMUM
=====================
Aplikasi kuis pilihan ganda (GUI tkinter, tanpa library tambahan).

Aturan main
-----------
* Setiap babak berisi 10 soal yang diacak dari file soal.txt.
* Semua soal harus dijawab BENAR berturut-turut untuk menang.
* Satu jawaban salah  -> pop up "Jawaban Salah" -> kembali ke beranda.
* 10 jawaban benar    -> pop up "Selamat, kamu menang!" -> kembali ke beranda.

Format file soal.txt (letakkan satu folder dengan kuis.py)
-----------------------------------------------------------
Apa ibu kota Provinsi Sumatera Utara?
A. Banda Aceh
B. Medan
C. Padang
D. Pekanbaru
Jawaban: B

(antar soal dipisah baris kosong; bebas, yang wajib: opsi A-D dan baris
"Jawaban: X" di akhir tiap soal)

Cara menjalankan:  python kuis.py
"""

import random
import re
import sys
import tkinter as tk
import tkinter.font as tkfont
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog

# --------------------------------------------------------------------------
# KONFIGURASI
# --------------------------------------------------------------------------
APP_TITLE = "Kuis Pengetahuan Umum"
QUESTIONS_PER_ROUND = 10          # jumlah soal per babak
QUESTION_FILE = "Bank_Soal.txt"        # nama file soal (satu folder dengan script)
SHUFFLE_OPTIONS = False           # True = urutan pilihan A-D diacak tiap soal
FEEDBACK_DELAY_MS = 850           # jeda menampilkan warna benar/salah

COLORS = {
    "bg": "#0F172A",         # latar utama
    "card": "#1E293B",       # kartu
    "card_hover": "#2B3A55",
    "border": "#334155",
    "text": "#F1F5F9",
    "muted": "#94A3B8",
    "accent": "#6366F1",
    "accent_hover": "#818CF8",
    "success": "#22C55E",
    "success_bg": "#14532D",
    "danger": "#EF4444",
    "danger_bg": "#7F1D1D",
    "gold": "#FBBF24",
}


# --------------------------------------------------------------------------
# MODEL & PARSER SOAL
# --------------------------------------------------------------------------
@dataclass
class Question:
    text: str
    options: list      # 4 teks pilihan (urutan A, B, C, D)
    answer: int        # indeks jawaban benar (0-3)


_BLOCK_RE = re.compile(r"(.*?)Jawaban\s*:\s*([A-Da-d])\b", re.DOTALL | re.IGNORECASE)
_OPTION_SPLIT_RE = re.compile(r"(?m)^[ \t]*([A-Da-d])[.)][ \t]+")


def parse_questions(raw: str):
    """Mengubah isi file txt menjadi daftar Question.

    Return: (daftar_soal, jumlah_blok_yang_dilewati)
    """
    questions, skipped = [], 0
    for match in _BLOCK_RE.finditer(raw):
        body, answer_letter = match.group(1), match.group(2).upper()
        parts = _OPTION_SPLIT_RE.split(body)
        # parts = [teks_soal, 'A', teks_A, 'B', teks_B, 'C', teks_C, 'D', teks_D]
        letters = [p.upper() for p in parts[1::2]]
        if letters != ["A", "B", "C", "D"]:
            skipped += 1
            continue
        text = " ".join(parts[0].split())
        text = re.sub(r"^\d+\s*[.)]\s*", "", text)        # buang nomor "1." di depan
        options = [" ".join(p.split()) for p in parts[2::2]]
        if not text or not all(options):
            skipped += 1
            continue
        questions.append(Question(text, options, "ABCD".index(answer_letter)))
    return questions, skipped


def read_question_file(path: Path):
    raw = path.read_text(encoding="utf-8-sig")
    return parse_questions(raw)


def base_dir() -> Path:
    if getattr(sys, "frozen", False):              # jika dibuat jadi .exe
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


# --------------------------------------------------------------------------
# WIDGET KUSTOM
# --------------------------------------------------------------------------
class FlatButton(tk.Label):
    """Tombol datar berbasis Label (warna konsisten di Windows/macOS/Linux)."""

    def __init__(self, parent, text, command, bg, hover_bg, fg, font, **kw):
        super().__init__(parent, text=text, bg=bg, fg=fg, font=font,
                         cursor="hand2", **kw)
        self._command = command
        self._bg, self._hover_bg = bg, hover_bg
        self._enabled = True
        self.bind("<Enter>", lambda e: self._enabled and self.config(bg=self._hover_bg))
        self.bind("<Leave>", lambda e: self.config(bg=self._bg))
        self.bind("<Button-1>", self._click)

    def _click(self, _event):
        if self._enabled and self._command:
            self._command()

    def set_colors(self, bg, hover_bg=None, fg=None):
        self._bg = bg
        self._hover_bg = hover_bg or bg
        self.config(bg=bg)
        if fg:
            self.config(fg=fg)

    def set_enabled(self, enabled: bool):
        self._enabled = enabled
        self.config(cursor="hand2" if enabled else "arrow")


class Popup(tk.Toplevel):
    """Pop up modal bergaya kartu (menggantikan messagebox bawaan)."""

    def __init__(self, parent, heading, message, accent, icon, button_text, fonts):
        super().__init__(parent, bg=accent)
        self.title(APP_TITLE)
        self.resizable(False, False)
        self.transient(parent)

        card = tk.Frame(self, bg=COLORS["card"], padx=44, pady=32)
        card.pack(padx=3, pady=3)

        tk.Label(card, text=icon, font=(fonts["family"], 44),
                 bg=COLORS["card"], fg=accent).pack()
        tk.Label(card, text=heading, font=fonts["h2"], bg=COLORS["card"],
                 fg=COLORS["text"]).pack(pady=(8, 6))
        tk.Label(card, text=message, font=fonts["body"], bg=COLORS["card"],
                 fg=COLORS["muted"], wraplength=360, justify="center").pack(pady=(0, 22))

        self.button = FlatButton(card, button_text, self.destroy, accent, accent,
                                 "#FFFFFF", fonts["button"], padx=34, pady=10)
        self.button.pack()

        self.bind("<Return>", lambda e: self.destroy())
        self.bind("<Escape>", lambda e: self.destroy())
        self.protocol("WM_DELETE_WINDOW", self.destroy)

        # posisikan di tengah jendela utama
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")

        self.wait_visibility()
        self.grab_set()
        self.focus_force()
        self.wait_window(self)


# --------------------------------------------------------------------------
# APLIKASI UTAMA
# --------------------------------------------------------------------------
class QuizApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.configure(bg=COLORS["bg"])
        self.minsize(680, 600)
        self._center_window(860, 680)

        self.fonts = self._build_fonts()
        self.all_questions: list[Question] = []
        self.round_questions: list[Question] = []
        self.index = 0
        self.correct_index = 0
        self.locked = True
        self.screen = "home"

        self._build_home()
        self._build_quiz()

        self.bind("<Key>", self._on_key)
        self._load_default_file()
        self.show_home()

    # ---------------------------------------------------------------- setup
    def _center_window(self, w, h):
        x = (self.winfo_screenwidth() - w) // 2
        y = (self.winfo_screenheight() - h) // 3
        self.geometry(f"{w}x{h}+{x}+{max(y, 0)}")

    def _build_fonts(self):
        available = set(tkfont.families())
        family = next((f for f in ("Segoe UI", "SF Pro Text", "Helvetica Neue",
                                   "Ubuntu", "DejaVu Sans", "Arial")
                       if f in available), "TkDefaultFont")
        return {
            "family": family,
            "title": (family, 34, "bold"),
            "h2": (family, 20, "bold"),
            "question": (family, 19, "bold"),
            "option": (family, 14),
            "body": (family, 12),
            "small": (family, 10),
            "button": (family, 14, "bold"),
        }

    # ---------------------------------------------------------------- beranda
    def _build_home(self):
        f = self.fonts
        self.home = tk.Frame(self, bg=COLORS["bg"])

        center = tk.Frame(self.home, bg=COLORS["bg"])
        center.place(relx=0.5, rely=0.46, anchor="center")

        tk.Label(center, text="🧠", font=(f["family"], 64), bg=COLORS["bg"],
                 fg=COLORS["text"]).pack()
        tk.Label(center, text=APP_TITLE, font=f["title"], bg=COLORS["bg"],
                 fg=COLORS["text"]).pack(pady=(6, 4))
        tk.Label(center,
                 text=f"Jawab {QUESTIONS_PER_ROUND} soal berturut-turut dengan benar untuk menang.\n"
                      "Satu jawaban salah, permainan kembali ke awal.",
                 font=f["body"], bg=COLORS["bg"], fg=COLORS["muted"],
                 justify="center").pack(pady=(0, 28))

        self.start_btn = FlatButton(center, "▶   MULAI", self.start_round,
                                    COLORS["accent"], COLORS["accent_hover"],
                                    "#FFFFFF", f["button"], padx=60, pady=14)
        self.start_btn.pack()

        self.status_label = tk.Label(center, text="", font=f["small"],
                                     bg=COLORS["bg"], fg=COLORS["muted"],
                                     wraplength=520, justify="center")
        self.status_label.pack(pady=(22, 6))

        self.file_btn = FlatButton(center, "📂  Pilih file soal…", self.choose_file,
                                   COLORS["bg"], COLORS["card"], COLORS["muted"],
                                   f["small"], padx=14, pady=6)
        self.file_btn.pack()

        tk.Label(self.home, text="Tekan Enter untuk memulai  •  Esc untuk keluar",
                 font=f["small"], bg=COLORS["bg"], fg=COLORS["border"]
                 ).pack(side="bottom", pady=14)

    # ---------------------------------------------------------------- layar kuis
    def _build_quiz(self):
        f = self.fonts
        self.quiz = tk.Frame(self, bg=COLORS["bg"], padx=48, pady=28)

        # header: nomor soal + progress segmen
        header = tk.Frame(self.quiz, bg=COLORS["bg"])
        header.pack(fill="x")
        self.counter_label = tk.Label(header, text="", font=f["body"],
                                      bg=COLORS["bg"], fg=COLORS["muted"])
        self.counter_label.pack(side="left")
        tk.Label(header, text=APP_TITLE, font=f["small"], bg=COLORS["bg"],
                 fg=COLORS["border"]).pack(side="right")

        bar = tk.Frame(self.quiz, bg=COLORS["bg"])
        bar.pack(fill="x", pady=(10, 22))
        self.segments = []
        for i in range(QUESTIONS_PER_ROUND):
            seg = tk.Frame(bar, height=8, bg=COLORS["border"])
            seg.pack(side="left", fill="x", expand=True,
                     padx=(0 if i == 0 else 3, 0))
            self.segments.append(seg)

        # kartu pertanyaan
        self.q_card = tk.Frame(self.quiz, bg=COLORS["card"], padx=30, pady=28)
        self.q_card.pack(fill="x")
        self.question_label = tk.Label(self.q_card, text="", font=f["question"],
                                       bg=COLORS["card"], fg=COLORS["text"],
                                       justify="left", anchor="w", wraplength=700)
        self.question_label.pack(fill="x")
        self.q_card.bind("<Configure>", self._on_resize)

        # pilihan jawaban
        self.option_buttons = []
        opts = tk.Frame(self.quiz, bg=COLORS["bg"])
        opts.pack(fill="x", pady=(18, 0))
        for i in range(4):
            btn = FlatButton(opts, "", lambda i=i: self.answer(i),
                             COLORS["card"], COLORS["card_hover"], COLORS["text"],
                             f["option"], anchor="w", justify="left",
                             padx=22, pady=14, wraplength=700)
            btn.pack(fill="x", pady=5)
            self.option_buttons.append(btn)

        tk.Label(self.quiz, text="Tips: tekan  A / B / C / D  atau  1 – 4  di keyboard",
                 font=f["small"], bg=COLORS["bg"], fg=COLORS["border"]
                 ).pack(side="bottom", pady=(14, 0))

    def _on_resize(self, event):
        wrap = max(event.width - 70, 300)
        self.question_label.config(wraplength=wrap)
        for b in self.option_buttons:
            b.config(wraplength=wrap)

    # ---------------------------------------------------------------- data soal
    def _load_default_file(self):
        path = base_dir() / QUESTION_FILE
        if path.exists():
            self._load_file(path)
        else:
            self._set_status(f"File '{QUESTION_FILE}' tidak ditemukan di folder aplikasi.\n"
                             "Klik 'Pilih file soal…' untuk memilih file.", ok=False)

    def choose_file(self):
        path = filedialog.askopenfilename(
            title="Pilih file soal",
            filetypes=[("File teks", "*.txt"), ("Semua file", "*.*")])
        if path:
            self._load_file(Path(path))

    def _load_file(self, path: Path):
        try:
            questions, skipped = read_question_file(path)
        except (OSError, UnicodeDecodeError) as exc:
            self._set_status(f"Gagal membaca file: {exc}", ok=False)
            return
        self.all_questions = questions
        if len(questions) < QUESTIONS_PER_ROUND:
            self._set_status(
                f"Hanya {len(questions)} soal valid di '{path.name}'. "
                f"Minimal dibutuhkan {QUESTIONS_PER_ROUND} soal.", ok=False)
            return
        info = f"{len(questions)} soal dimuat dari '{path.name}'"
        if skipped:
            info += f"  •  {skipped} soal dilewati (format tidak valid)"
        self._set_status(info, ok=True)

    def _set_status(self, message, ok):
        self.status_label.config(text=message,
                                 fg=COLORS["success"] if ok else COLORS["danger"])
        self.start_btn.set_enabled(ok)
        self.start_btn.set_colors(COLORS["accent"] if ok else COLORS["border"],
                                  COLORS["accent_hover"] if ok else COLORS["border"])

    # ---------------------------------------------------------------- navigasi layar
    def show_home(self):
        self.screen = "home"
        self.locked = True
        self.quiz.pack_forget()
        self.home.pack(fill="both", expand=True)

    def show_quiz(self):
        self.screen = "quiz"
        self.home.pack_forget()
        self.quiz.pack(fill="both", expand=True)

    # ---------------------------------------------------------------- alur permainan
    def start_round(self):
        if len(self.all_questions) < QUESTIONS_PER_ROUND:
            return
        self.round_questions = random.sample(self.all_questions, QUESTIONS_PER_ROUND)
        self.index = 0
        self.show_quiz()
        self.show_question()

    def show_question(self):
        q = self.round_questions[self.index]

        order = list(range(4))
        if SHUFFLE_OPTIONS:
            random.shuffle(order)
        self.correct_index = order.index(q.answer)

        self.counter_label.config(text=f"Soal {self.index + 1} dari {QUESTIONS_PER_ROUND}")
        self.question_label.config(text=q.text)
        for i, seg in enumerate(self.segments):
            seg.config(bg=COLORS["success"] if i < self.index
                       else COLORS["accent"] if i == self.index
                       else COLORS["border"])

        for i, btn in enumerate(self.option_buttons):
            btn.config(text=f"{'ABCD'[i]}.   {q.options[order[i]]}")
            btn.set_colors(COLORS["card"], COLORS["card_hover"], COLORS["text"])
            btn.set_enabled(True)
        self.locked = False

    def answer(self, chosen: int):
        if self.locked or self.screen != "quiz":
            return
        self.locked = True
        for b in self.option_buttons:
            b.set_enabled(False)

        correct = chosen == self.correct_index
        good = self.option_buttons[self.correct_index]
        good.set_colors(COLORS["success_bg"], fg=COLORS["success"])

        if correct:
            self.segments[self.index].config(bg=COLORS["success"])
            self.after(FEEDBACK_DELAY_MS, self._next_or_win)
        else:
            self.option_buttons[chosen].set_colors(COLORS["danger_bg"], fg=COLORS["danger"])
            self.segments[self.index].config(bg=COLORS["danger"])
            self.after(FEEDBACK_DELAY_MS, self._lose)

    def _next_or_win(self):
        if self.index + 1 >= QUESTIONS_PER_ROUND:
            self._win()
        else:
            self.index += 1
            self.show_question()

    def _lose(self):
        q = self.round_questions[self.index]
        Popup(self, "Jawaban Salah!",
              f"Jawaban yang benar:\n{'ABCD'[q.answer]}. {q.options[q.answer]}\n\n"
              f"Kamu berhenti di soal {self.index + 1}. Coba lagi dari awal!",
              COLORS["danger"], "✖", "Kembali ke Beranda", self.fonts)
        self.show_home()

    def _win(self):
        Popup(self, "Selamat! 🎉",
              f"Kamu memenangkan permainan ini!\n"
              f"{QUESTIONS_PER_ROUND} dari {QUESTIONS_PER_ROUND} soal dijawab dengan benar.",
              COLORS["gold"], "🏆", "Kembali ke Beranda", self.fonts)
        self.show_home()

    # ---------------------------------------------------------------- keyboard
    def _on_key(self, event):
        key = event.keysym.lower()
        if self.screen == "home":
            if key in ("return", "kp_enter"):
                self.start_round()
            elif key == "escape":
                self.destroy()
        elif self.screen == "quiz":
            mapping = {"a": 0, "b": 1, "c": 2, "d": 3, "1": 0, "2": 1, "3": 2, "4": 3}
            if key in mapping:
                self.answer(mapping[key])


if __name__ == "__main__":
    QuizApp().mainloop()