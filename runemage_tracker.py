#!/usr/bin/env python3
"""Runemage chant tracker for BatMUD.

Steps through every base + 3-rune combination (I hope order does not matter),
lets you mark each as no effect / works / skipped, and saves automatically
after every action to runemage_progress.json next to this script.

Needs only Python 3 with tkinter (should be included with the standard
Windows/macOS installers; on Arch: sudo pacman -S tk, Debian/Ubuntu: sudo
apt install python3-tk).
"""
import json
import os
import sys
import tkinter as tk
from collections import Counter
from itertools import combinations
from tkinter import messagebox, ttk

BASES = ["Ean", "Imoe", "Zkalyne"]
RUNES = [
    "Axia", "Brethane", "Carr", "Cera", "Damar", "Drylousp", "Dun", "Dym",
    "Eequex", "Ezry", "Frayronal", "Gedan", "Haed", "Hafr", "Ialiath", "Iasp",
    "Ienush", "Jar", "Lydra", "Mychen", "Mygho", "Namar", "Nevy", "Nye", "Nyr",
    "Ofywop", "Oodra", "Pax", "Pechies", "Pleana", "Qeo", "Qzaekwark",
    "Raekhyma", "Tacie", "Tayraen", "Torysh", "Velotraz", "Via", "Vozy",
    "Weixian", "Ylir", "Ymana",
]
COMBOS = list(combinations(range(len(RUNES)), 3))  # alphabetical order
INDEX = {c: i for i, c in enumerate(COMBOS)}
TOTAL = len(COMBOS)
LABEL = {"n": "no effect", "w": "works", "s": "skipped"}


def save_path():
    base = os.path.dirname(os.path.abspath(
        sys.executable if getattr(sys, "frozen", False) else __file__))
    for folder in (base, os.path.expanduser("~")):
        p = os.path.join(folder, "runemage_progress.json")
        try:
            with open(p, "a"):
                pass
            return p
        except OSError:
            continue
    return "runemage_progress.json"


class App:
    def __init__(self, root):
        self.root = root
        self.path = save_path()
        self.base = BASES[0]
        self.cur = {b: 0 for b in BASES}
        self.res = {b: {} for b in BASES}
        self.hist = []
        self.work_idx = []
        self.load()
        self.build()
        self.refresh()

    # ---------- persistence ----------
    def load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                self.apply_data(json.load(f))
        except (OSError, ValueError):
            pass

    def apply_data(self, d):
        if d.get("base") in BASES:
            self.base = d["base"]
        for b in BASES:
            self.cur[b] = int(d.get("cur", {}).get(b, 0)) % TOTAL
            self.res[b] = {}
            for k, v in d.get("res", {}).get(b, {}).items():
                if v.get("s") in LABEL and 0 <= int(k) < TOTAL:
                    self.res[b][int(k)] = {"s": v["s"], "note": v.get("note", "")}

    def save(self):
        d = {"base": self.base, "cur": self.cur, "res": self.res}
        tmp = self.path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(d, f)
            os.replace(tmp, self.path)
            self.status.set("Saved to " + self.path)
        except OSError as e:
            self.status.set("SAVE FAILED: %s" % e)

    # ---------- helpers ----------
    def chant(self, b, i):
        return b + " " + " ".join(RUNES[x] for x in COMBOS[i])

    def next_free(self, b, start):
        r = self.res[b]
        for k in range(TOTAL):
            i = (start + k) % TOTAL
            if i not in r:
                return i
        return -1

    def counts(self, b):
        c = Counter(v["s"] for v in self.res[b].values())
        return c["n"], c["w"], c["s"]

    # ---------- UI ----------
    def build(self):
        r = self.root
        r.title("Runemage chant tracker")
        r.minsize(560, 640)
        pad = {"padx": 10, "pady": 4}

        self.tab_var = tk.StringVar(value=self.base)
        tabs = ttk.Frame(r)
        tabs.pack(fill="x", **pad)
        self.tab_btns = {}
        for b in BASES:
            rb = tk.Radiobutton(tabs, variable=self.tab_var, value=b,
                                indicatoron=False, command=self.switch,
                                padx=8, pady=6, justify="center")
            rb.pack(side="left", expand=True, fill="x", padx=2)
            self.tab_btns[b] = rb

        card = ttk.LabelFrame(r, text="Next chant to try")
        card.pack(fill="x", **pad)
        self.chant_lbl = tk.Label(card, font=("TkDefaultFont", 18, "bold"),
                                  wraplength=520, justify="left", anchor="w")
        self.chant_lbl.pack(fill="x", padx=8, pady=(6, 0))
        self.meta_lbl = tk.Label(card, anchor="w", justify="left", fg="gray40")
        self.meta_lbl.pack(fill="x", padx=8)
        nf = ttk.Frame(card)
        nf.pack(fill="x", padx=8, pady=4)
        ttk.Label(nf, text="Note:").pack(side="left")
        self.note = ttk.Entry(nf)
        self.note.pack(side="left", fill="x", expand=True, padx=4)
        bf = ttk.Frame(card)
        bf.pack(fill="x", padx=8, pady=(0, 8))
        for text, cmd in (("No effect (N)", lambda: self.mark("n")),
                          ("Works (W)", lambda: self.mark("w")),
                          ("Skip (S)", lambda: self.mark("s")),
                          ("Undo (Z)", self.undo),
                          ("Copy chant", self.copy)):
            ttk.Button(bf, text=text, command=cmd).pack(side="left", padx=2)

        jf = ttk.LabelFrame(r, text="Jump to a combination")
        jf.pack(fill="x", **pad)
        self.jump = []
        for _ in range(3):
            cb = ttk.Combobox(jf, values=RUNES, state="readonly", width=12)
            cb.pack(side="left", padx=4, pady=6)
            self.jump.append(cb)
        ttk.Button(jf, text="Go", command=self.go).pack(side="left", padx=4)
        ttk.Button(jf, text="Next untested", command=self.skip_ahead).pack(side="left")

        pf = ttk.LabelFrame(r, text="Progress")
        pf.pack(fill="x", **pad)
        self.prog = {}
        for b in BASES:
            lbl = ttk.Label(pf)
            lbl.pack(anchor="w", padx=8)
            bar = ttk.Progressbar(pf, maximum=TOTAL)
            bar.pack(fill="x", padx=8, pady=(0, 4))
            self.prog[b] = (lbl, bar)

        wf = ttk.LabelFrame(r, text="Working spells (current base rune)")
        wf.pack(fill="both", expand=True, **pad)
        lf = ttk.Frame(wf)
        lf.pack(fill="both", expand=True, padx=8, pady=4)
        self.lb = tk.Listbox(lf, height=6, activestyle="none")
        sb = ttk.Scrollbar(lf, command=self.lb.yview)
        self.lb.config(yscrollcommand=sb.set)
        self.lb.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        wb = ttk.Frame(wf)
        wb.pack(fill="x", padx=8)
        ttk.Button(wb, text="Open selected", command=self.open_sel).pack(side="left", padx=2)
        ttk.Button(wb, text="Unmark selected", command=self.unmark_sel).pack(side="left", padx=2)
        ttk.Button(wb, text="Import from web tracker…", command=self.import_dialog).pack(side="right")
        self.freq = tk.Label(wf, anchor="w", justify="left", wraplength=520, fg="gray40")
        self.freq.pack(fill="x", padx=8, pady=4)

        self.status = tk.StringVar()
        tk.Label(r, textvariable=self.status, anchor="w", fg="gray40").pack(fill="x", padx=10)

        r.bind_all("<Key>", self.on_key)

    def on_key(self, e):
        if isinstance(e.widget, (tk.Entry, ttk.Entry, ttk.Combobox, tk.Text)):
            return
        k = e.keysym.lower()
        if k in ("n", "w", "s"):
            self.mark(k)
        elif k == "z":
            self.undo()

    # ---------- actions ----------
    def switch(self):
        self.base = self.tab_var.get()
        self.save()
        self.refresh()

    def mark(self, st):
        b, i = self.base, self.cur[self.base]
        self.hist.append((b, i, self.res[b].get(i)))
        note = self.note.get().strip() if st == "w" else ""
        self.res[b][i] = {"s": st, "note": note}
        self.note.delete(0, "end")
        nf = self.next_free(b, i + 1)
        if nf >= 0:
            self.cur[b] = nf
        self.save()
        self.refresh()

    def undo(self):
        if not self.hist:
            return
        b, i, prev = self.hist.pop()
        if prev is None:
            self.res[b].pop(i, None)
        else:
            self.res[b][i] = prev
        self.base, self.cur[b] = b, i
        self.tab_var.set(b)
        self.save()
        self.refresh()

    def copy(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.chant(self.base, self.cur[self.base]))
        self.status.set("Copied to clipboard")

    def go(self):
        try:
            idx = sorted(RUNES.index(cb.get()) for cb in self.jump)
        except ValueError:
            return
        if len(set(idx)) < 3:
            self.status.set("Pick three different runes.")
            return
        self.cur[self.base] = INDEX[tuple(idx)]
        self.save()
        self.refresh()

    def skip_ahead(self):
        n = self.next_free(self.base, self.cur[self.base] + 1)
        if n >= 0:
            self.cur[self.base] = n
            self.save()
            self.refresh()

    def selected(self):
        s = self.lb.curselection()
        return self.work_idx[s[0]] if s else None

    def open_sel(self):
        i = self.selected()
        if i is not None:
            self.cur[self.base] = i
            self.save()
            self.refresh()

    def unmark_sel(self):
        i = self.selected()
        if i is not None:
            self.res[self.base].pop(i, None)
            self.save()
            self.refresh()

    def import_dialog(self):
        win = tk.Toplevel(self.root)
        win.title("Import from web tracker")
        ttk.Label(win, text="Paste the text from the web tracker's Export button.\n"
                  "This replaces your current progress.").pack(padx=10, pady=6)
        txt = tk.Text(win, width=60, height=10)
        txt.pack(padx=10)

        def do():
            try:
                d = json.loads(txt.get("1.0", "end"))
                if "res" not in d:
                    raise ValueError
                self.apply_data(d)
            except (ValueError, TypeError, AttributeError):
                messagebox.showerror("Import", "That is not valid tracker data.", parent=win)
                return
            self.tab_var.set(self.base)
            self.hist.clear()
            self.save()
            self.refresh()
            win.destroy()

        ttk.Button(win, text="Import", command=do).pack(pady=8)

    # ---------- display ----------
    def refresh(self):
        b = self.base
        i = self.cur[b]
        for x in BASES:
            n, w, s = self.counts(x)
            self.tab_btns[x].config(text="%s\n%d / %d · %d working" % (x, n + w + s, TOTAL, w))
            lbl, bar = self.prog[x]
            d = n + w + s
            lbl.config(text="%s: %d of %d (%.1f%%) — %d no effect, %d working, %d skipped"
                       % (x, d, TOTAL, d * 100.0 / TOTAL, n, w, s))
            bar["value"] = d
        self.chant_lbl.config(text=self.chant(b, i))
        rec = self.res[b].get(i)
        meta = "Combination #%d of %d" % (i + 1, TOTAL)
        if rec:
            meta += " — already marked %s%s" % (LABEL[rec["s"]], (" (" + rec["note"] + ")") if rec["note"] else "")
        if self.next_free(b, 0) < 0:
            meta += "  |  every combination for %s has been marked" % b
        self.meta_lbl.config(text=meta)
        for cb, x in zip(self.jump, COMBOS[i]):
            cb.set(RUNES[x])
        self.work_idx = sorted(k for k, v in self.res[b].items() if v["s"] == "w")
        self.lb.delete(0, "end")
        freq = Counter()
        for k in self.work_idx:
            note = self.res[b][k]["note"]
            self.lb.insert("end", self.chant(b, k) + ("  —  " + note if note else ""))
            freq.update(COMBOS[k])
        top = ", ".join("%s ×%d" % (RUNES[r], c) for r, c in freq.most_common(12))
        self.freq.config(text="Most common runes in working spells: " + top if top else
                         "Common runes show up here once you log a working spell.")


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
