"""Find duplicate files by SHA-256 and summarize file types in a Tkinter GUI."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
from collections import defaultdict, Counter
import hashlib

CHUNK_SIZE = 1024 * 1024


def sha256_file(path):
    """Calculate SHA-256 incrementally, so large files need little memory."""
    digest = hashlib.sha256()
    with open(path, "rb") as file_obj:
        for chunk in iter(lambda: file_obj.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def scan_folder(folder):
    """Return duplicate groups and extension counts for all readable files recursively."""
    hashes = defaultdict(list)
    extensions = Counter()
    errors = []
    files_seen = 0
    for path in Path(folder).rglob("*"):
        if not path.is_file():
            continue
        files_seen += 1
        ext = path.suffix.lower() or "بدون امتداد"
        extensions[ext] += 1
        try:
            hashes[sha256_file(path)].append(path)
        except (OSError, PermissionError) as error:
            errors.append(f"{path}: {error}")
    duplicate_groups = [paths for paths in hashes.values() if len(paths) > 1]
    return duplicate_groups, extensions, files_seen, errors


class DuplicateFinderApp:
    def __init__(self, root):
        self.root = root
        root.title("اكتشاف الملفات المكررة وتصنيفها")
        root.geometry("920x650")
        root.minsize(700, 500)
        root.configure(bg="#f3f6fb")
        self.folder = None

        tk.Label(root, text="اكتشاف الملفات المكررة وتصنيفها", font=("Arial", 21, "bold"),
                 bg="#f3f6fb", fg="#183153").pack(pady=(16, 4))
        tk.Label(root, text="افحص مجلداً للعثور على الملفات المتطابقة حسب محتواها (SHA-256)",
                 font=("Arial", 10), bg="#f3f6fb", fg="#53657d").pack(pady=(0, 10))

        controls = tk.Frame(root, bg="#f3f6fb")
        controls.pack(fill="x", padx=20, pady=5)
        tk.Button(controls, text="اختيار مجلد وفحصه", command=self.choose_folder,
                  font=("Arial", 11, "bold"), bg="#2563eb", fg="white", relief="flat",
                  padx=15, pady=8).pack(side="left", padx=5)
        self.folder_label = tk.Label(controls, text="لم يتم اختيار مجلد", font=("Arial", 10),
                                     bg="#f3f6fb", fg="#53657d", anchor="w")
        self.folder_label.pack(side="left", fill="x", expand=True, padx=8)

        self.summary = tk.Label(root, text="اختر مجلداً لبدء الفحص", font=("Arial", 11, "bold"),
                                bg="#f3f6fb", fg="#183153", justify="left", anchor="w")
        self.summary.pack(fill="x", padx=25, pady=8)

        style = ttk.Style()
        style.configure("Treeview", rowheight=25, font=("Arial", 9))
        style.configure("Treeview.Heading", font=("Arial", 10, "bold"))
        self.tree = ttk.Treeview(root, columns=("type", "location"), show="tree headings")
        self.tree.heading("#0", text="الملف أو مجموعة المكررات")
        self.tree.heading("type", text="النوع / العدد")
        self.tree.heading("location", text="المسار")
        self.tree.column("#0", width=250, anchor="w")
        self.tree.column("type", width=130, anchor="center")
        self.tree.column("location", width=480, anchor="w")
        self.tree.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        tk.Label(root, text="الفحص للقراءة فقط: لا يحذف الملفات ولا يعدّلها.",
                 font=("Arial", 9), bg="#f3f6fb", fg="#64748b").pack(pady=(0, 10))

    def choose_folder(self):
        folder = filedialog.askdirectory(title="اختر المجلد المراد فحصه")
        if not folder:
            return
        self.folder = folder
        self.folder_label.configure(text=folder)
        self.root.configure(cursor="watch")
        self.root.update_idletasks()
        try:
            groups, extensions, file_count, errors = scan_folder(folder)
        except Exception as error:
            self.root.configure(cursor="")
            messagebox.showerror("خطأ في الفحص", str(error))
            return
        self.root.configure(cursor="")
        self.show_results(groups, extensions, file_count, errors)

    def show_results(self, groups, extensions, file_count, errors):
        for item in self.tree.get_children():
            self.tree.delete(item)
        duplicate_files = sum(len(group) for group in groups)
        saved_bytes = sum(path.stat().st_size for group in groups for path in group[1:]
                          if path.exists())
        self.summary.configure(text=(f"الملفات المفحوصة: {file_count}    |    "
                                     f"مجموعات مكررة: {len(groups)}    |    "
                                     f"ملفات ضمن المجموعات: {duplicate_files}    |    "
                                     f"حجم النسخ الإضافية المحتمل: {self.format_size(saved_bytes)}"))
        for index, group in enumerate(groups, start=1):
            group_id = self.tree.insert("", "end", text=f"مجموعة مكررة {index}",
                                        values=(f"{len(group)} ملفات", ""), open=True)
            for path in group:
                self.tree.insert(group_id, "end", text=path.name,
                                 values=(path.suffix.lower() or "بدون امتداد", str(path)))
        extension_root = self.tree.insert("", "end", text="تصنيف الملفات حسب الامتداد",
                                          values=(f"{len(extensions)} أنواع", ""), open=True)
        for extension, count in extensions.most_common():
            self.tree.insert(extension_root, "end", text=extension, values=(f"{count} ملف", ""))
        if errors:
            error_root = self.tree.insert("", "end", text="تعذر قراءة بعض الملفات",
                                          values=(f"{len(errors)} أخطاء", ""), open=False)
            for error in errors:
                self.tree.insert(error_root, "end", text=error, values=("تخطي", ""))
        if not groups:
            messagebox.showinfo("انتهى الفحص", "لم يتم العثور على ملفات مكررة متطابقة في هذا المجلد.")

    @staticmethod
    def format_size(size):
        units = ["بايت", "KB", "MB", "GB"]
        value = float(size)
        for unit in units:
            if value < 1024 or unit == units[-1]:
                return f"{value:.1f} {unit}"
            value /= 1024


if __name__ == "__main__":
    main_window = tk.Tk()
    DuplicateFinderApp(main_window)
    main_window.mainloop()
