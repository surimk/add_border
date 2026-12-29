#!/usr/bin/env python3
"""Native desktop UI for add_border.py (Tkinter).

Add image files or folders, set the border size, pick an output folder,
and run. Double-click any row to see its path; the first image in the list
is shown as a live preview of the border.

If the `tkinterdnd2` package is installed (pip install tkinterdnd2),
you can also drag & drop files/folders from Finder straight into the list.
"""

import subprocess
from pathlib import Path

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

from PIL import Image, ImageOps, ImageTk

from add_border import collect_image_paths, process_image

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD

    HAS_DND = True
except ImportError:
    HAS_DND = False

PREVIEW_SIZE = 220


def make_root() -> tk.Tk:
    if HAS_DND:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()
    root.title("Add Border")
    root.geometry("680x460")
    root.minsize(560, 400)
    return root


class AddBorderApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.paths: list[Path] = []
        self._preview_ref = None  # keep a reference so tk doesn't GC the image
        self._build_ui()

        if HAS_DND:
            self.root.drop_target_register(DND_FILES)
            self.root.dnd_bind("<<Drop>>", self.on_drop)

    # ------------------------------------------------------------- UI build
    def _build_ui(self):
        pad = dict(padx=10, pady=5)
        body = ttk.Frame(self.root)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1)

        # --- input buttons
        btns = ttk.Frame(body)
        btns.grid(row=0, column=0, sticky="w", **pad)
        ttk.Button(btns, text="Add Files…", command=self.add_files).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="Add Folder…", command=self.add_folder).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="Remove Selected", command=self.remove_selected).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="Clear", command=self.clear).pack(side="left")

        # --- list + preview
        mid = ttk.Frame(body)
        mid.grid(row=1, column=0, sticky="nsew", **pad)
        mid.columnconfigure(0, weight=1)
        mid.rowconfigure(1, weight=1)

        self.listbox = tk.Listbox(mid, selectmode="extended", exportselection=False)
        self.scroll = ttk.Scrollbar(mid, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=self.scroll.set)
        self.listbox.grid(row=1, column=0, sticky="nsew")
        self.scroll.grid(row=1, column=1, sticky="ns")
        self.listbox.bind("<Double-Button-1>", self.on_double_click)
        self.listbox.bind("<<ListboxSelect>>", lambda _e: self.update_preview())
        ttk.Label(mid, text="Images to process:").grid(row=0, column=0, sticky="w")

        pv = ttk.LabelFrame(mid, text="Preview")
        pv.grid(row=1, column=2, sticky="ns", padx=(10, 0))
        self.preview_label = ttk.Label(pv, text="—")
        self.preview_label.pack(padx=8, pady=8)

        # --- border slider
        row2 = ttk.Frame(body)
        row2.grid(row=2, column=0, sticky="w", **pad)
        self.border_var = tk.DoubleVar(value=5.0)
        self.border_label = ttk.Label(row2, text="Border: 5%", width=12, anchor="w")
        self.border_label.grid(row=0, column=0, sticky="w")
        slider = ttk.Scale(
            row2, from_=1, to=30, variable=self.border_var, orient="horizontal",
            command=self._border_changed,
        )
        slider.grid(row=0, column=1, sticky="ew", padx=(10, 0))
        row2.columnconfigure(1, weight=1)

        # --- output
        row3 = ttk.Frame(body)
        row3.grid(row=3, column=0, sticky="w", **pad)
        ttk.Label(row3, text="Output folder:").grid(row=0, column=0, sticky="w")
        self.output_var = tk.StringVar(value="")
        ttk.Entry(row3, textvariable=self.output_var).grid(row=0, column=1, sticky="ew", padx=(8, 6))
        ttk.Button(row3, text="Browse…", command=self.pick_output).grid(row=0, column=2)
        row3.columnconfigure(1, weight=1)

        # --- run + progress
        row4 = ttk.Frame(body)
        row4.grid(row=4, column=0, sticky="ew", **pad)
        self.run_btn = ttk.Button(row4, text="Run", command=self.run)
        self.run_btn.grid(row=0, column=0, sticky="w")
        self.progress = ttk.Progressbar(row4, mode="determinate")
        self.progress.grid(row=0, column=1, sticky="ew", padx=(10, 0))
        row4.columnconfigure(1, weight=1)

        # --- log
        logf = ttk.LabelFrame(body, text="Log")
        logf.grid(row=5, column=0, sticky="nsew", **pad)
        logf.columnconfigure(0, weight=1)
        logf.rowconfigure(1, weight=1)
        self.log = tk.Text(logf, height=5, state="disabled", wrap="word",
                           font=tkfont.nametofont("TkFixedFont"))
        self.log.grid(row=1, column=0, sticky="nsew")

        hint = "Add files or folders, drag & drop" if HAS_DND else "Add files or folders"
        ttk.Label(body, text=hint + " — border is % of the shorter edge."
                + ("  (pip install tkinterdnd2 to enable drag & drop)" if not HAS_DND else ""),
                  foreground="#888").grid(row=6, column=0, sticky="w", padx=10)

    # ------------------------------------------------------------- events
    def _border_changed(self, _value=None):
        v = self.border_var.get()
        text = f"{v:.0f}%" if v == int(v) else f"{v:.1f}%"
        self.border_label.configure(text=f"Border: {text}")
        self.update_preview()

    def on_drop(self, event):
        items = self.root.tk.splitlist(event.data)
        self.add_paths([Path(p) for p in items])

    def add_files(self):
        files = filedialog.askopenfilenames(
            title="Select images",
            filetypes=[("Images", "*.jpg *.jpeg *.png *.webp *.tif *.tiff"), ("All files", "*.*")],
        )
        self.add_paths([Path(p) for p in files])

    def add_folder(self):
        folder = filedialog.askdirectory(title="Select a folder")
        if folder:
            self.add_paths([Path(folder)])

    def pick_output(self):
        folder = filedialog.askdirectory(title="Choose output folder")
        if folder:
            self.output_var.set(folder)

    def on_double_click(self, _event):
        sel = self.listbox.curselection()
        if not sel:
            return
        path = self.paths[int(sel[0])]
        messagebox.showinfo("Path", str(path))

    # ------------------------------------------------------------- state
    def add_paths(self, new: list[Path]):
        existing = set(self.paths)
        added = 0
        for p in new:
            if p in existing:
                continue
            # expand folders into their images so the list shows real files
            if p.is_dir():
                images = sorted(collect_image_paths([p]))
                for img in images:
                    if img not in existing:
                        self.paths.append(img)
                        existing.add(img)
                        added += 1
            elif p.is_file():
                self.paths.append(p)
                existing.add(p)
                added += 1
        if added or not self.paths:
            self.refresh_list()
            self.log_append(f"Added {added} image(s)." if added else "No new images to add.")

    def refresh_list(self):
        self.listbox.delete(0, "end")
        for p in self.paths:
            self.listbox.insert("end", p.name)
        self.update_preview()

    def remove_selected(self):
        sel = [int(i) for i in reversed(self.listbox.curselection())]
        for i in sel:
            del self.paths[i]
        self.refresh_list()

    def clear(self):
        self.paths.clear()
        self.refresh_list()

    def _preview_path(self):
        """Return the selected image (or the first one if nothing is selected)."""
        sel = self.listbox.curselection()
        if sel:
            return self.paths[int(sel[0])]
        return self.paths[0] if self.paths else None

    def update_preview(self):
        self._preview_ref = None
        p = self._preview_path()
        if not p:
            self.preview_label.configure(text="—", image="")
            return
        try:
            with Image.open(p) as img:
                img = ImageOps.exif_transpose(img)
                border = round(min(img.size) * (self.border_var.get() / 100))
                bordered = ImageOps.expand(img, border=border, fill="white")
                bordered.thumbnail((PREVIEW_SIZE, PREVIEW_SIZE))
                self._preview_ref = ImageTk.PhotoImage(bordered)
            self.preview_label.configure(image=self._preview_ref, text="")
        except Exception as e:  # unreadable/corrupt image
            self.preview_label.configure(text=f"(preview failed: {e})", image="")

    # ------------------------------------------------------------- actions
    def log_append(self, msg: str):
        self.log.configure(state="normal")
        self.log.insert("end", msg + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def run(self):
        if not self.paths:
            messagebox.showwarning("Add Border", "No images selected.")
            return
        output = Path(self.output_var.get()) if self.output_var.get() else \
            self.paths[0].parent / "output"

        self.run_btn.configure(state="disabled")
        self.progress.configure(maximum=len(self.paths), value=0)
        self.log_append(f"Processing {len(self.paths)} image(s) → {output.resolve()}")

        failures = []
        for i, p in enumerate(self.paths, start=1):
            self.progress.configure(value=i)
            self.root.update()
            try:
                process_image(p, output, self.border_var.get())
                self.log_append(f"  [{i}/{len(self.paths)}] {p.name}")
            except Exception as e:
                failures.append((p.name, e))
                self.log_append(f"  [{i}/{len(self.paths)}] {p.name} — FAILED: {e}")

        self.run_btn.configure(state="normal")
        if failures:
            self.log_append(f"Done with {len(failures)} failure(s).")
            messagebox.showerror("Add Border", f"Finished, but {len(failures)} file(s) failed. See log.")
        else:
            self.log_append(f"Done: {len(self.paths)} image(s) → {output.resolve()}")
            if messagebox.askyesno("Add Border",
                                   f"Processed {len(self.paths)} image(s).\nOpen {output} in Finder?"):
                subprocess.run(["open", str(output)])


def main():
    root = make_root()
    AddBorderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
