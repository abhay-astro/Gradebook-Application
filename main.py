import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import pandas as pd
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import os

SAMPLE_CSV = "grades_sample.csv"

# Simple login credentials (next stage do database or hashed storage)
USERS = {
    "teacher": {"password": "teach123", "role": "teacher"},
    "101": {"password": "stud123", "role": "student"},  # student_id as username
    "102": {"password": "stud456", "role": "student"},
    "103": {"password": "stud789", "role": "student"},
}

class GradebookApp:
    def __init__(self, root, role, user_id=None):
        self.root = root
        self.role = role
        self.user_id = user_id
        self.df = pd.DataFrame()
        self.root.title("Gradebook App")
        self.setup_ui()

    def setup_ui(self):
        top = ttk.Frame(self.root, padding=8)
        top.pack(side="top", fill="x")

        if self.role == "teacher":
            ttk.Button(top, text="Load CSV", command=self.load_csv).pack(side="left")
            ttk.Button(top, text="Sample CSV", command=self.load_sample).pack(side="left")
            ttk.Button(top, text="Class Summary", command=self.show_class_summary).pack(side="left", padx=4)
            ttk.Button(top, text="Top/Bottom 5", command=self.show_top_bottom).pack(side="left", padx=4)
            ttk.Button(top, text="Correlation", command=self.show_scatter).pack(side="left", padx=4)

        if self.role == "student":
            ttk.Button(top, text="Load Sample CSV", command=self.load_sample).pack(side="left")

        # Middle
        self.info_text = tk.Text(self.root, width=60, height=10, state="disabled")
        self.info_text.pack(side="top", fill="x", pady=(5,8))

        self.figure = Figure(figsize=(6,4))
        self.ax = self.figure.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.root)
        self.canvas.get_tk_widget().pack(side="top", fill="both", expand=True)

    def load_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV files","*.csv")])
        if not path: return
        df = pd.read_csv(path)
        self.load_dataframe(df)

    def load_sample(self):
        if not os.path.exists(SAMPLE_CSV):
            messagebox.showerror("Missing file", f"Place {SAMPLE_CSV} in folder")
            return
        df = pd.read_csv(SAMPLE_CSV)
        self.load_dataframe(df)

    def load_dataframe(self, df):
        if 'student_id' not in df.columns or 'name' not in df.columns:
            messagebox.showerror("Invalid CSV", "CSV must have student_id,name")
            return
        self.df = df.copy()
        score_cols = [c for c in self.df.columns if c not in ['student_id','name']]
        self.df[score_cols] = self.df[score_cols].apply(pd.to_numeric, errors='coerce').fillna(0)
        self.df['total'] = self.df[score_cols].sum(axis=1)
        self.df['percentage'] = (self.df['total'] / (len(score_cols)*100) * 100).round(2)

        if self.role == "student":
            self.show_student()
        else:
            self.plot_distribution()

    def show_student(self):
        sid = int(self.user_id)
        row = self.df[self.df['student_id']==sid]
        if row.empty:
            messagebox.showerror("Not found", f"Student {sid} not in data")
            return
        row = row.iloc[0]
        text = f"ID: {row['student_id']}\nName: {row['name']}\n"
        for c in self.df.columns[2:-2]:
            text += f"{c}: {row[c]}\n"
        text += f"Total: {row['total']}\nPercentage: {row['percentage']}%"
        self.show_info(text)

        self.ax.clear()
        score_cols = [c for c in self.df.columns if c not in ['student_id','name','total','percentage']]
        self.ax.bar(score_cols, row[score_cols].values)
        self.ax.set_ylim(0,100)
        self.ax.set_title("Your Scores")
        self.canvas.draw()

    def show_class_summary(self):
        if self.df.empty: return
        df = self.df
        score_cols = [c for c in df.columns if c not in ['student_id','name','total','percentage']]
        summary = df[score_cols].agg(['mean','median','std']).round(2).transpose()
        self.show_info(summary.to_string())

        self.ax.clear()
        summary['mean'].plot(kind='bar', ax=self.ax, color='skyblue')
        self.ax.set_title("Mean per Assignment")
        self.canvas.draw()

    def show_top_bottom(self):
        if self.df.empty: return
        top5 = self.df.nlargest(5,'percentage')[['name','percentage']]
        bot5 = self.df.nsmallest(5,'percentage')[['name','percentage']]
        text = "Top 5:\n" + top5.to_string(index=False) + "\n\nBottom 5:\n" + bot5.to_string(index=False)
        self.show_info(text)

        self.ax.clear()
        self.ax.bar(top5['name'], top5['percentage'], color='green')
        self.ax.bar(bot5['name'], bot5['percentage'], color='red')
        self.ax.set_ylabel("Percentage")
        self.ax.set_title("Top & Bottom 5")
        self.ax.tick_params(axis='x', rotation=45)
        self.canvas.draw()

    def show_scatter(self):
        if self.df.empty: return
        cols = [c for c in self.df.columns if c not in ['student_id','name','total','percentage']]
        if len(cols) < 2:
            self.show_info("Need at least 2 assignments for scatter.")
            return
        self.ax.clear()
        self.ax.scatter(self.df[cols[0]], self.df[cols[1]])
        self.ax.set_xlabel(cols[0]); self.ax.set_ylabel(cols[1])
        self.ax.set_title(f"Correlation {cols[0]} vs {cols[1]}")
        self.canvas.draw()
        self.show_info("Scatter plot shows correlation between first two assignments.")

    def plot_distribution(self):
        if self.df.empty: return
        self.ax.clear()
        self.ax.hist(self.df['percentage'], bins=10, color='orange')
        self.ax.set_title("Grade Distribution")
        self.ax.set_xlabel("Percentage")
        self.ax.set_ylabel("Students")
        self.canvas.draw()
        self.show_info("Class distribution loaded. Use buttons for more views.")

    def show_info(self, text):
        self.info_text.configure(state="normal")
        self.info_text.delete("1.0", tk.END)
        self.info_text.insert(tk.END, text)
        self.info_text.configure(state="disabled")

# ---------------- LOGIN ----------------
class LoginWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("Login")
        ttk.Label(root, text="Username (teacher or student_id):").pack(pady=5)
        self.user_var = tk.StringVar()
        ttk.Entry(root, textvariable=self.user_var).pack()
        ttk.Label(root, text="Password:").pack(pady=5)
        self.pass_var = tk.StringVar()
        ttk.Entry(root, textvariable=self.pass_var, show="*").pack()
        ttk.Button(root, text="Login", command=self.login).pack(pady=10)

    def login(self):
        u, p = self.user_var.get(), self.pass_var.get()
        if u in USERS and USERS[u]['password']==p:
            role = USERS[u]['role']
            self.root.destroy()
            new_root = tk.Tk()
            GradebookApp(new_root, role, u if role=="student" else None)
            new_root.geometry("1000x600")
            new_root.mainloop()
        else:
            messagebox.showerror("Login failed", "Invalid username/password")

if __name__=="__main__":
    root = tk.Tk()
    LoginWindow(root)
    root.mainloop()
