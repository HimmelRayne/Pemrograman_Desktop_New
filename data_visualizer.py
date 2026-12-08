import os
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk


class DataVisualizer:
    """Aplikasi visualisasi fungsi matematika dan data menggunakan Tkinter."""

    def __init__(self, root):
        self.root = root
        self.root.title("Data Visualizer - Aplikasi Visualisasi Data")
        self.root.geometry("1150x800")
        self.root.minsize(950, 650)
        self.root.configure(bg="white")

        self.current_data = None
        self.current_view = "math"

        # Real-time simulation menggunakan root.after agar seluruh update
        # GUI tetap berjalan di main thread Tkinter.
        self.realtime_data = []
        self.max_points = 50
        self.realtime_job = None
        self.realtime_active = False

        self.annotations = []
        self.click_cid = None

        self.setup_ui()
        self.setup_controls()
        self.setup_data_controls()
        self.setup_export_controls()
        self.setup_interactive_features()
        self.setup_theme_controls()
        self.setup_plot()
        self.setup_status_bar()
        self.create_menu_bar()
        self.setup_keyboard_shortcuts()

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    # =========================================================
    # UI UTAMA DAN SIDEBAR
    # =========================================================
    def setup_ui(self):
        main_frame = tk.Frame(self.root, bg="white")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        sidebar_container = tk.Frame(main_frame, bg="lightblue", width=275)
        sidebar_container.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        sidebar_container.pack_propagate(False)

        self.sidebar_canvas = tk.Canvas(
            sidebar_container, bg="lightblue",
            highlightthickness=0, width=275
        )
        scrollbar = ttk.Scrollbar(
            sidebar_container, orient=tk.VERTICAL,
            command=self.sidebar_canvas.yview
        )
        self.sidebar_canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.sidebar_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.control_frame = tk.Frame(self.sidebar_canvas, bg="lightblue")
        self.sidebar_window = self.sidebar_canvas.create_window(
            (0, 0), window=self.control_frame, anchor="nw"
        )
        self.control_frame.bind("<Configure>", self.update_sidebar_scrollregion)
        self.sidebar_canvas.bind("<Configure>", self.resize_sidebar_content)

        # Scroll sidebar dengan mouse wheel.
        self.sidebar_canvas.bind_all("<MouseWheel>", self.on_mousewheel)

        self.plot_frame = tk.Frame(main_frame, bg="white")
        self.plot_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        tk.Label(
            self.control_frame, text="KONTROL VISUALISASI",
            font=("Arial", 14, "bold"), bg="lightblue"
        ).pack(pady=(18, 12))

    def on_mousewheel(self, event):
        if self.sidebar_canvas.winfo_exists():
            self.sidebar_canvas.yview_scroll(
                int(-1 * (event.delta / 120)), "units"
            )

    def update_sidebar_scrollregion(self, event=None):
        self.sidebar_canvas.configure(
            scrollregion=self.sidebar_canvas.bbox("all")
        )

    def resize_sidebar_content(self, event):
        self.sidebar_canvas.itemconfigure(
            self.sidebar_window, width=event.width
        )

    def add_section_separator(self):
        tk.Frame(
            self.control_frame, height=2, bg="darkblue"
        ).pack(fill=tk.X, padx=15, pady=14)

    def make_button(self, text, command, bg, fg="white"):
        button = tk.Button(
            self.control_frame, text=text, command=command,
            font=("Arial", 10, "bold"), bg=bg, fg=fg,
            relief=tk.FLAT, cursor="hand2"
        )
        button.pack(fill=tk.X, padx=18, pady=4)
        return button

    # =========================================================
    # KONTROL FUNGSI MATEMATIKA
    # =========================================================
    def setup_controls(self):
        self.frequency = tk.DoubleVar(value=1.0)
        self.amplitude = tk.DoubleVar(value=1.0)
        self.phase = tk.DoubleVar(value=0.0)
        self.function_type = tk.StringVar(value="sin")

        tk.Label(
            self.control_frame, text="FUNGSI MATEMATIKA",
            font=("Arial", 11, "bold"), bg="lightblue"
        ).pack(pady=(3, 8))

        self.create_scale_control(
            "Frekuensi:", self.frequency, 0.1, 5.0, 0.1,
            "freq_value_label", 1
        )
        self.create_scale_control(
            "Amplitudo:", self.amplitude, 0.1, 3.0, 0.1,
            "amp_value_label", 1
        )
        self.create_scale_control(
            "Phase:", self.phase, 0.0, 6.28, 0.1,
            "phase_value_label", 2
        )

        tk.Label(
            self.control_frame, text="Jenis Fungsi:",
            font=("Arial", 10, "bold"), bg="lightblue"
        ).pack(pady=(8, 3))

        combo = ttk.Combobox(
            self.control_frame, textvariable=self.function_type,
            values=["sin", "cos", "tan", "exp", "log"],
            state="readonly", width=18
        )
        combo.pack(pady=(0, 8))
        combo.bind("<<ComboboxSelected>>", self.on_function_change)

    def create_scale_control(
        self, label, variable, min_value, max_value,
        resolution, value_label_name, top_padding
    ):
        tk.Label(
            self.control_frame, text=label,
            font=("Arial", 10, "bold"), bg="lightblue"
        ).pack(pady=(top_padding * 5, 2))

        tk.Scale(
            self.control_frame, from_=min_value, to=max_value,
            resolution=resolution, orient=tk.HORIZONTAL,
            variable=variable, command=self.on_parameter_change,
            length=215, bg="lightblue", highlightthickness=0
        ).pack()

        value_label = tk.Label(
            self.control_frame, text=f"Nilai: {variable.get():.2f}",
            font=("Arial", 9), bg="lightblue"
        )
        value_label.pack()
        setattr(self, value_label_name, value_label)

    def on_function_change(self, event=None):
        self.current_view = "math"
        self.clear_annotation_references()
        self.update_plot()

    def on_parameter_change(self, value=None):
        self.freq_value_label.config(
            text=f"Nilai: {self.frequency.get():.1f}"
        )
        self.amp_value_label.config(
            text=f"Nilai: {self.amplitude.get():.1f}"
        )
        self.phase_value_label.config(
            text=f"Nilai: {self.phase.get():.2f}"
        )
        self.current_view = "math"
        self.clear_annotation_references()
        self.update_plot()

    def update_plot(self):
        if not hasattr(self, "fig"):
            return

        self.fig.clear()
        self.ax = self.fig.add_subplot(111)

        x = np.linspace(0, 10, 500)
        freq = self.frequency.get()
        amp = self.amplitude.get()
        phase = self.phase.get()
        function = self.function_type.get()
        angle = freq * x + phase

        if function == "sin":
            y = amp * np.sin(angle)
            title = f"y = {amp:.1f} × sin({freq:.1f}x + {phase:.2f})"
        elif function == "cos":
            y = amp * np.cos(angle)
            title = f"y = {amp:.1f} × cos({freq:.1f}x + {phase:.2f})"
        elif function == "tan":
            with np.errstate(divide="ignore", invalid="ignore"):
                raw_y = amp * np.tan(angle)
            y = np.ma.masked_where(
                (np.abs(np.cos(angle)) < 0.05) |
                (np.abs(raw_y) > 10) | ~np.isfinite(raw_y),
                raw_y
            )
            self.ax.set_ylim(-10, 10)
            title = f"y = {amp:.1f} × tan({freq:.1f}x + {phase:.2f})"
        elif function == "exp":
            with np.errstate(over="ignore", invalid="ignore"):
                y = amp * np.exp(freq * (x - 5) + phase)
            y = np.clip(y, 0, 100)
            title = f"y = {amp:.1f} × exp({freq:.1f}(x-5) + {phase:.2f})"
        else:
            y = amp * np.log(freq * x + 1) + phase
            title = f"y = {amp:.1f} × log({freq:.1f}x + 1) + {phase:.2f}"

        self.ax.plot(x, y, color="blue", linewidth=2)
        self.ax.set_title(title, fontsize=13, pad=12)
        self.ax.set_xlabel("X")
        self.ax.set_ylabel("Y")
        self.ax.set_xlim(0, 10)
        self.ax.grid(self.show_grid.get() if hasattr(self, "show_grid") else True,
                     alpha=0.3)
        if function != "tan":
            self.ax.relim()
            self.ax.autoscale_view(scalex=False, scaley=True)
            self.ax.margins(y=0.1)
        self.finish_plot("Grafik fungsi matematika siap")

    # =========================================================
    # INPUT DATA DAN JENIS PLOT
    # =========================================================
    def setup_data_controls(self):
        self.add_section_separator()
        tk.Label(
            self.control_frame, text="VISUALISASI DATA",
            font=("Arial", 11, "bold"), bg="lightblue"
        ).pack(pady=(0, 8))

        self.make_button("Load Data CSV", self.load_data, "orange")
        self.make_button(
            "Generate Sample Data", self.generate_sample_data, "green"
        )

        self.data_info_label = tk.Label(
            self.control_frame, text="Belum ada data dimuat",
            font=("Arial", 9), bg="lightblue",
            wraplength=225, justify=tk.CENTER
        )
        self.data_info_label.pack(padx=12, pady=7)

        tk.Label(
            self.control_frame, text="Jenis Plot:",
            font=("Arial", 10, "bold"), bg="lightblue"
        ).pack(pady=(8, 3))

        self.plot_type = tk.StringVar(value="line")
        plot_combo = ttk.Combobox(
            self.control_frame, textvariable=self.plot_type,
            values=["line", "scatter", "bar", "histogram", "box"],
            state="readonly", width=18
        )
        plot_combo.pack(pady=(0, 5))
        plot_combo.bind("<<ComboboxSelected>>", self.on_plot_type_change)

        self.use_subplot = tk.BooleanVar(value=False)
        tk.Checkbutton(
            self.control_frame, text="Gunakan Multiple Subplot",
            variable=self.use_subplot, command=self.toggle_subplot,
            font=("Arial", 9), bg="lightblue",
            activebackground="lightblue"
        ).pack(pady=5)

        self.add_section_separator()
        tk.Label(
            self.control_frame, text="REAL-TIME SIMULATION",
            font=("Arial", 11, "bold"), bg="lightblue"
        ).pack(pady=(0, 7))

        self.realtime_btn = self.make_button(
            "Start Real-time", self.toggle_realtime, "red"
        )

        tk.Label(
            self.control_frame, text="Update Speed (ms):",
            font=("Arial", 9), bg="lightblue"
        ).pack(pady=(7, 0))

        self.update_speed = tk.IntVar(value=500)
        tk.Scale(
            self.control_frame, from_=100, to=2000, resolution=100,
            orient=tk.HORIZONTAL, variable=self.update_speed,
            length=215, bg="lightblue", highlightthickness=0
        ).pack(pady=(0, 5))

        self.realtime_status = tk.Label(
            self.control_frame, text="Simulasi berhenti",
            font=("Arial", 9), bg="lightblue"
        )
        self.realtime_status.pack(pady=(0, 10))

    def load_data(self):
        file_path = filedialog.askopenfilename(
            title="Pilih file CSV",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if not file_path:
            return

        self.update_status("Memuat data CSV...")
        try:
            data = pd.read_csv(file_path)
            if data.empty:
                messagebox.showwarning(
                    "Data kosong", "File CSV tidak memiliki data."
                )
                self.update_status("File CSV kosong")
                return

            # Deteksi kolom tanggal/waktu berdasarkan nama kolom.
            for column in data.columns:
                name = str(column).lower()
                if any(word in name for word in
                       ("date", "tanggal", "time", "waktu")):
                    converted = pd.to_datetime(data[column], errors="coerce")
                    if converted.notna().any():
                        data[column] = converted

            self.current_data = data
            self.current_view = "data"
            self.use_subplot.set(False)

            rows, cols = data.shape
            self.data_info_label.config(
                text=f"Data dimuat:\n{rows} baris, {cols} kolom\n"
                     f"File: {os.path.basename(file_path)}"
            )
            self.plot_data()
            self.update_status(f"Data berhasil dimuat: {rows} baris")
        except Exception as error:
            self.update_status("Gagal memuat data")
            messagebox.showerror("Error", f"Gagal membaca file:\n{error}")

    def generate_sample_data(self):
        dates = pd.date_range(
            start="2023-01-01", end="2023-12-31", freq="D"
        )
        count = len(dates)
        position = np.arange(count)

        trend = np.linspace(100, 200, count)
        seasonal = 30 * np.sin(2 * np.pi * position / 365.25)
        sales = trend + seasonal + np.random.normal(0, 15, count)

        temp_base = 25 + 10 * np.sin(2 * np.pi * position / 365.25)
        temperature = temp_base + np.random.normal(0, 5, count)

        self.current_data = pd.DataFrame({
            "Date": dates,
            "Sales": sales,
            "Temperature": temperature,
            "Category_A": sales * 0.6 + np.random.normal(0, 10, count),
            "Category_B": sales * 0.4 + np.random.normal(0, 8, count)
        })

        self.current_view = "data"
        self.use_subplot.set(False)
        rows, cols = self.current_data.shape
        self.data_info_label.config(
            text=f"Sample data dibuat:\n{rows} baris, {cols} kolom\n"
                 "Data penjualan tahunan"
        )
        self.plot_data()

    def get_data_columns(self):
        if self.current_data is None:
            return [], []

        numeric_columns = self.current_data.select_dtypes(
            include=[np.number]
        ).columns.tolist()

        date_columns = self.current_data.select_dtypes(
            include=["datetime", "datetimetz"]
        ).columns.tolist()

        return numeric_columns, date_columns

    def on_plot_type_change(self, event=None):
        if self.current_data is None:
            messagebox.showwarning(
                "Peringatan", "Muat atau buat data terlebih dahulu."
            )
            return
        self.current_view = "data"
        self.use_subplot.set(False)
        self.plot_data_advanced()

    def plot_data(self):
        if self.current_data is None:
            return
        self.current_view = "data"
        if self.use_subplot.get():
            self.setup_subplot()
        else:
            self.plot_data_advanced()

    def plot_data_advanced(self):
        """Validasi dan jalankan proses plotting dengan penanganan error."""
        if not self.validate_data_requirements(min_numeric_cols=1):
            return
        self.safe_execute(self._plot_data_advanced_impl, "Gagal membuat visualisasi data")

    def _plot_data_advanced_impl(self):
        if self.current_data is None:
            return

        start_time = time.perf_counter()
        self.update_status("Membuat visualisasi data...")

        self.fig.clear()
        self.ax = self.fig.add_subplot(111)

        numeric_columns, date_columns = self.get_data_columns()
        plot_type = self.plot_type.get()
        data = self.current_data
        colors = self.get_colors(max(1, len(numeric_columns)))

        if not numeric_columns:
            self.show_plot_requirement(
                "Tidak ada kolom numerik untuk divisualisasikan."
            )
            self.update_performance_info(start_time)
            self.update_status("Tidak ditemukan kolom numerik")
            return

        if plot_type == "line":
            if date_columns:
                x_col = date_columns[0]
                for i, column in enumerate(numeric_columns[:5]):
                    self.ax.plot(
                        data[x_col], data[column],
                        label=column, linewidth=1.8, color=colors[i]
                    )
                self.ax.set_xlabel(x_col)
                self.ax.xaxis.set_major_formatter(
                    mdates.DateFormatter("%Y-%m")
                )
                self.ax.xaxis.set_major_locator(mdates.AutoDateLocator())
                plt.setp(
                    self.ax.xaxis.get_majorticklabels(),
                    rotation=35, ha="right"
                )
                self.ax.legend()
            else:
                for i, column in enumerate(numeric_columns[:5]):
                    self.ax.plot(
                        data[column].reset_index(drop=True),
                        label=column, linewidth=1.8, color=colors[i]
                    )
                self.ax.set_xlabel("Index")
                self.ax.legend()
            self.ax.set_ylabel("Nilai")

        elif plot_type == "scatter":
            if len(numeric_columns) < 2:
                self.show_plot_requirement(
                    "Scatter plot membutuhkan minimal 2 kolom numerik."
                )
                self.update_performance_info(start_time)
                self.update_status("Scatter membutuhkan 2 kolom numerik")
                return
            x_col, y_col = numeric_columns[:2]
            self.ax.scatter(
                data[x_col], data[y_col], alpha=0.6,
                s=28, color=colors[0]
            )
            self.ax.set_xlabel(x_col)
            self.ax.set_ylabel(y_col)
            self.ax.set_title(f"{x_col} vs {y_col}")

        elif plot_type == "bar":
            column = numeric_columns[0]
            sample = data[column].head(20)
            self.ax.bar(
                range(len(sample)), sample,
                color=colors[0], edgecolor="white"
            )
            self.ax.set_xlabel("Index")
            self.ax.set_ylabel(column)

        elif plot_type == "histogram":
            column = numeric_columns[0]
            self.ax.hist(
                data[column].dropna(), bins=30,
                alpha=0.75, color=colors[0], edgecolor="black"
            )
            self.ax.set_xlabel(column)
            self.ax.set_ylabel("Frekuensi")

        elif plot_type == "box":
            columns = numeric_columns[:5]
            values = [data[column].dropna().values for column in columns]
            self.ax.boxplot(values, labels=columns)
            self.ax.set_ylabel("Nilai")
            plt.setp(
                self.ax.xaxis.get_majorticklabels(),
                rotation=30, ha="right"
            )

        if plot_type != "scatter":
            self.ax.set_title(f"{plot_type.title()} Plot")

        self.ax.grid(self.show_grid.get(), alpha=0.3)
        self.finish_plot()
        self.update_performance_info(start_time)
        self.update_status("Plot siap")

    def show_plot_requirement(self, message):
        self.fig.clear()
        self.ax = self.fig.add_subplot(111)
        self.ax.text(
            0.5, 0.5, message, ha="center", va="center",
            wrap=True, transform=self.ax.transAxes
        )
        self.ax.set_axis_off()
        self.finish_plot()

    # =========================================================
    # MULTIPLE SUBPLOT
    # =========================================================
    def toggle_subplot(self):
        if self.current_data is None:
            messagebox.showwarning(
                "Peringatan", "Muat atau buat data terlebih dahulu."
            )
            self.use_subplot.set(False)
            return

        self.current_view = "data"
        if self.use_subplot.get():
            self.setup_subplot()
        else:
            self.plot_data_advanced()

    def setup_subplot(self):
        if self.current_data is None:
            return

        numeric_columns, _ = self.get_data_columns()
        if len(numeric_columns) < 2:
            messagebox.showinfo(
                "Info", "Minimal 2 kolom numerik diperlukan untuk subplot."
            )
            self.use_subplot.set(False)
            self.plot_data_advanced()
            return

        start_time = time.perf_counter()
        self.update_status("Membuat multiple subplot...")
        self.fig.clear()

        n_plots = min(len(numeric_columns), 6)
        columns = 2 if n_plots <= 4 else 3
        rows = int(np.ceil(n_plots / columns))
        colors = self.get_colors(n_plots)

        for index, column in enumerate(numeric_columns[:n_plots]):
            ax = self.fig.add_subplot(rows, columns, index + 1)
            values = self.current_data[column].dropna()

            if index % 4 == 0:
                ax.plot(
                    self.current_data[column].reset_index(drop=True),
                    color=colors[index], linewidth=1.4
                )
                ax.set_title(f"Line: {column}")
            elif index % 4 == 1:
                ax.hist(
                    values, bins=20, alpha=0.7, color=colors[index]
                )
                ax.set_title(f"Histogram: {column}")
            elif index % 4 == 2:
                ax.boxplot(values)
                ax.set_title(f"Box: {column}")
            else:
                ax.scatter(
                    self.current_data[numeric_columns[0]],
                    self.current_data[column],
                    alpha=0.6, color=colors[index]
                )
                ax.set_title(
                    f"Scatter: {numeric_columns[0]} vs {column}"
                )
            ax.grid(self.show_grid.get(), alpha=0.3)

        self.finish_plot()
        self.update_performance_info(start_time)
        self.update_status("Multiple subplot siap")

    # =========================================================
    # REAL-TIME SIMULATION
    # =========================================================
    def toggle_realtime(self):
        if not self.realtime_active:
            self.realtime_active = True
            self.current_view = "realtime"
            self.realtime_data = []
            self.realtime_btn.config(text="Stop Real-time", bg="green")
            self.realtime_status.config(text="Simulasi berjalan")
            self.update_status("Simulasi real-time berjalan")
            self.update_realtime_plot()
        else:
            self.stop_realtime()

    def stop_realtime(self):
        self.realtime_active = False
        if self.realtime_job is not None:
            try:
                self.root.after_cancel(self.realtime_job)
            except tk.TclError:
                pass
            self.realtime_job = None

        if hasattr(self, "realtime_btn"):
            self.realtime_btn.config(text="Start Real-time", bg="red")
        if hasattr(self, "realtime_status"):
            self.realtime_status.config(text="Simulasi berhenti")

    def update_realtime_plot(self):
        if not self.realtime_active:
            return

        timestamp = (
            self.realtime_data[-1]["timestamp"] + 1
            if self.realtime_data else 0
        )
        value1 = 50 + 20 * np.sin(timestamp * 0.1) + np.random.normal(0, 5)
        value2 = 30 + 15 * np.cos(timestamp * 0.15) + np.random.normal(0, 3)
        value3 = 40 + 10 * np.sin(timestamp * 0.08) + np.random.normal(0, 4)

        self.realtime_data.append({
            "timestamp": timestamp,
            "sensor1": value1,
            "sensor2": value2,
            "sensor3": value3
        })
        self.realtime_data = self.realtime_data[-self.max_points:]

        self.fig.clear()
        self.ax = self.fig.add_subplot(111)

        timestamps = [item["timestamp"] for item in self.realtime_data]
        self.ax.plot(
            timestamps, [item["sensor1"] for item in self.realtime_data],
            "b-", label="Sensor 1", linewidth=1.8
        )
        self.ax.plot(
            timestamps, [item["sensor2"] for item in self.realtime_data],
            "r-", label="Sensor 2", linewidth=1.8
        )
        self.ax.plot(
            timestamps, [item["sensor3"] for item in self.realtime_data],
            "g-", label="Sensor 3", linewidth=1.8
        )

        self.ax.set_title("Real-time Sensor Data")
        self.ax.set_xlabel("Time")
        self.ax.set_ylabel("Value")
        self.ax.legend(loc="upper left")
        self.ax.grid(self.show_grid.get(), alpha=0.3)

        if len(timestamps) > 1:
            left = max(0, timestamps[-1] - self.max_points + 1)
            right = max(self.max_points - 1, timestamps[-1])
            self.ax.set_xlim(left, right)

        self.fig.tight_layout()
        self.canvas.draw_idle()

        self.realtime_job = self.root.after(
            self.update_speed.get(), self.update_realtime_plot
        )

    # =========================================================
    # EXPORT DAN SIMPAN
    # =========================================================
    def setup_export_controls(self):
        self.add_section_separator()
        tk.Label(
            self.control_frame, text="EXPORT & SAVE",
            font=("Arial", 11, "bold"), bg="lightblue"
        ).pack(pady=8)

        self.make_button("Save Plot", self.save_plot, "purple")

        tk.Label(
            self.control_frame, text="Format:",
            font=("Arial", 10), bg="lightblue"
        ).pack(pady=(8, 2))

        self.export_format = tk.StringVar(value="png")
        ttk.Combobox(
            self.control_frame, textvariable=self.export_format,
            values=["png", "jpg", "pdf", "svg", "eps"],
            state="readonly", width=18
        ).pack(pady=4)

        tk.Label(
            self.control_frame, text="Resolusi (DPI):",
            font=("Arial", 10), bg="lightblue"
        ).pack(pady=(8, 2))

        self.dpi_setting = tk.IntVar(value=300)
        tk.Scale(
            self.control_frame, from_=100, to=600, resolution=50,
            orient=tk.HORIZONTAL, variable=self.dpi_setting,
            length=215, bg="lightblue", highlightthickness=0
        ).pack(pady=4)

        self.make_button(
            "Export Data CSV", self.export_data_csv, "brown"
        )

    def save_plot(self):
        if not hasattr(self, "fig"):
            return

        format_ext = self.export_format.get().lower()
        file_path = filedialog.asksaveasfilename(
            title="Simpan Plot",
            defaultextension=f".{format_ext}",
            filetypes=[
                (f"{format_ext.upper()} files", f"*.{format_ext}"),
                ("All files", "*.*")
            ]
        )
        if not file_path:
            return

        try:
            self.fig.savefig(
                file_path, dpi=self.dpi_setting.get(),
                bbox_inches="tight", facecolor="white",
                edgecolor="none"
            )
            messagebox.showinfo(
                "Berhasil",
                f"Plot berhasil disimpan ke:\n{file_path}\n"
                f"Resolusi: {self.dpi_setting.get()} DPI"
            )
            self.update_status("Plot berhasil disimpan")
        except Exception as error:
            messagebox.showerror(
                "Error", f"Gagal menyimpan plot:\n{error}"
            )

    def export_data_csv(self):
        if self.current_data is None:
            messagebox.showwarning(
                "Peringatan", "Tidak ada data untuk diekspor!"
            )
            return

        file_path = filedialog.asksaveasfilename(
            title="Export Data ke CSV",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if not file_path:
            return

        try:
            self.current_data.to_csv(file_path, index=False)
            messagebox.showinfo(
                "Berhasil", f"Data berhasil diekspor ke:\n{file_path}"
            )
            self.update_status("Data CSV berhasil diekspor")
        except Exception as error:
            messagebox.showerror(
                "Error", f"Gagal mengekspor data:\n{error}"
            )

    # =========================================================
    # INTERAKTIVITAS DAN ANOTASI
    # =========================================================
    def setup_interactive_features(self):
        self.interactive_mode = tk.BooleanVar(value=False)

        tk.Checkbutton(
            self.control_frame,
            text="Mode Interaktif (Click to Annotate)",
            variable=self.interactive_mode,
            command=self.toggle_interactive,
            font=("Arial", 9), bg="lightblue",
            wraplength=220
        ).pack(pady=8)

        self.make_button(
            "Clear Annotations", self.clear_annotations, "gray"
        )

    def toggle_interactive(self):
        if self.interactive_mode.get():
            if self.click_cid is None:
                self.click_cid = self.canvas.mpl_connect(
                    "button_press_event", self.on_plot_click
                )
        else:
            if self.click_cid is not None:
                self.canvas.mpl_disconnect(self.click_cid)
                self.click_cid = None

    def on_plot_click(self, event):
        if (
            not self.interactive_mode.get()
            or event.inaxes != self.ax
            or event.xdata is None
            or event.ydata is None
        ):
            return

        annotation = self.ax.annotate(
            f"({event.xdata:.2f}, {event.ydata:.2f})",
            xy=(event.xdata, event.ydata),
            xytext=(10, 10), textcoords="offset points",
            bbox=dict(
                boxstyle="round,pad=0.3",
                facecolor="yellow", alpha=0.7
            ),
            arrowprops=dict(arrowstyle="->")
        )
        self.annotations.append(annotation)
        self.canvas.draw_idle()

    def clear_annotation_references(self):
        # Plot yang digambar ulang menghapus axes lama beserta anotasinya.
        self.annotations = []

    def clear_annotations(self):
        for annotation in self.annotations:
            try:
                annotation.remove()
            except (ValueError, AttributeError):
                pass
        self.annotations.clear()
        if hasattr(self, "canvas"):
            self.canvas.draw_idle()

    # =========================================================
    # TEMA, WARNA, DAN GRID
    # =========================================================
    def setup_theme_controls(self):
        self.add_section_separator()
        tk.Label(
            self.control_frame, text="TEMA & STYLE",
            font=("Arial", 11, "bold"), bg="lightblue"
        ).pack(pady=(8, 6))

        tk.Label(
            self.control_frame, text="Plot Style:",
            font=("Arial", 10), bg="lightblue"
        ).pack(pady=(5, 2))

        self.plot_style = tk.StringVar(value="default")
        style_combo = ttk.Combobox(
            self.control_frame, textvariable=self.plot_style,
            values=[
                "default", "ggplot", "seaborn",
                "classic", "dark_background"
            ],
            state="readonly", width=18
        )
        style_combo.pack(pady=4)
        style_combo.bind("<<ComboboxSelected>>", self.on_style_change)

        tk.Label(
            self.control_frame, text="Color Scheme:",
            font=("Arial", 10), bg="lightblue"
        ).pack(pady=(8, 2))

        self.color_scheme = tk.StringVar(value="default")
        color_combo = ttk.Combobox(
            self.control_frame, textvariable=self.color_scheme,
            values=[
                "default", "viridis", "plasma",
                "inferno", "cool", "warm"
            ],
            state="readonly", width=18
        )
        color_combo.pack(pady=4)
        color_combo.bind(
            "<<ComboboxSelected>>", self.on_color_scheme_change
        )

        self.show_grid = tk.BooleanVar(value=True)
        tk.Checkbutton(
            self.control_frame, text="Show Grid",
            variable=self.show_grid, command=self.update_grid,
            font=("Arial", 9), bg="lightblue"
        ).pack(pady=5)

    def on_style_change(self, event=None):
        style = self.plot_style.get()
        # Nama style seaborn berubah pada beberapa versi Matplotlib.
        style_name = "seaborn-v0_8" if style == "seaborn" else style
        try:
            plt.style.use(style_name)
            self.redraw_current_view()
        except OSError:
            messagebox.showerror(
                "Error", f"Style '{style}' tidak tersedia pada Matplotlib ini."
            )
            self.plot_style.set("default")
            plt.style.use("default")
            self.redraw_current_view()

    def on_color_scheme_change(self, event=None):
        self.redraw_current_view()

    def get_colors(self, n_colors):
        scheme = self.color_scheme.get()
        fallback = [
            "blue", "red", "green", "orange", "purple", "brown"
        ]
        if scheme == "default":
            return [fallback[i % len(fallback)] for i in range(n_colors)]

        try:
            cmap = plt.get_cmap(scheme)
            if n_colors == 1:
                return [cmap(0.5)]
            return [
                cmap(i / (n_colors - 1)) for i in range(n_colors)
            ]
        except (ValueError, AttributeError):
            return [fallback[i % len(fallback)] for i in range(n_colors)]

    def update_grid(self):
        if hasattr(self, "ax"):
            self.ax.grid(self.show_grid.get(), alpha=0.3)
            self.canvas.draw_idle()

    def redraw_current_view(self):
        if self.current_view == "realtime" and self.realtime_active:
            # Render ulang data real-time yang sudah terkumpul.
            self.redraw_realtime_existing()
        elif self.current_view == "data" and self.current_data is not None:
            self.plot_data()
        else:
            self.update_plot()

    def redraw_realtime_existing(self):
        if not self.realtime_data:
            self.update_realtime_plot()
            return

        self.fig.clear()
        self.ax = self.fig.add_subplot(111)
        timestamps = [item["timestamp"] for item in self.realtime_data]
        for key, label in (
            ("sensor1", "Sensor 1"),
            ("sensor2", "Sensor 2"),
            ("sensor3", "Sensor 3")
        ):
            self.ax.plot(
                timestamps, [item[key] for item in self.realtime_data],
                label=label, linewidth=1.8
            )
        self.ax.set_title("Real-time Sensor Data")
        self.ax.set_xlabel("Time")
        self.ax.set_ylabel("Value")
        self.ax.legend(loc="upper left")
        self.ax.grid(self.show_grid.get(), alpha=0.3)
        self.finish_plot()


    # =========================================================
    # MENU BAR, KEYBOARD SHORTCUTS, DAN FITUR FINAL
    # =========================================================
    def create_menu_bar(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(
            label="Load Data CSV", command=self.load_data, accelerator="Ctrl+O"
        )
        file_menu.add_command(
            label="Generate Sample", command=self.generate_sample_data,
            accelerator="Ctrl+G"
        )
        file_menu.add_separator()
        file_menu.add_command(
            label="Save Plot", command=self.save_plot, accelerator="Ctrl+S"
        )
        file_menu.add_command(
            label="Export Data", command=self.export_data_csv, accelerator="Ctrl+E"
        )
        file_menu.add_separator()
        file_menu.add_command(
            label="Exit", command=self.on_closing, accelerator="Ctrl+Q"
        )

        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="View", menu=view_menu)
        view_menu.add_checkbutton(
            label="Show Grid", variable=self.show_grid, command=self.update_grid
        )
        view_menu.add_checkbutton(
            label="Interactive Mode", variable=self.interactive_mode,
            command=self.toggle_interactive
        )
        view_menu.add_checkbutton(
            label="Multiple Subplot", variable=self.use_subplot,
            command=self.toggle_subplot
        )
        view_menu.add_separator()
        view_menu.add_command(
            label="Clear Annotations", command=self.clear_annotations
        )
        view_menu.add_command(label="Reset View", command=self.reset_view)

        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_command(
            label="Start/Stop Real-time", command=self.toggle_realtime
        )
        tools_menu.add_separator()
        tools_menu.add_command(label="Statistics", command=self.show_statistics)
        tools_menu.add_command(label="Data Info", command=self.show_data_info)

        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(
            label="Keyboard Shortcuts", command=self.show_shortcuts
        )
        help_menu.add_command(label="About", command=self.show_about)

    def setup_keyboard_shortcuts(self):
        self.root.bind("<Control-o>", lambda event: self.load_data())
        self.root.bind("<Control-g>", lambda event: self.generate_sample_data())
        self.root.bind("<Control-s>", lambda event: self.save_plot())
        self.root.bind("<Control-e>", lambda event: self.export_data_csv())
        self.root.bind("<Control-q>", lambda event: self.on_closing())
        self.root.bind("<F5>", lambda event: self.refresh_plot())
        self.root.bind("<Escape>", lambda event: self.clear_annotations())

    def reset_view(self):
        if not hasattr(self, "ax"):
            return
        try:
            self.ax.relim()
            self.ax.autoscale_view()
            self.canvas.draw_idle()
            self.update_status("Tampilan plot direset")
        except Exception as error:
            messagebox.showerror(
                "Error", f"Gagal mereset tampilan plot:\n{error}"
            )
            self.update_status("Gagal mereset tampilan")

    def refresh_plot(self):
        if self.current_view == "realtime" and self.realtime_active:
            self.redraw_realtime_existing()
        elif self.current_view == "data" and self.current_data is not None:
            self.plot_data()
        else:
            self.update_plot()
        self.update_status("Plot berhasil diperbarui")

    def show_statistics(self):
        if not self.validate_data_requirements(min_numeric_cols=1):
            return

        numeric_columns = self.current_data.select_dtypes(
            include=[np.number]
        ).columns

        stats_window = tk.Toplevel(self.root)
        stats_window.title("Statistik Data")
        stats_window.geometry("650x450")
        stats_window.minsize(500, 300)
        stats_window.configure(bg="white")

        text_frame = tk.Frame(stats_window, bg="white")
        text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        stats_text = tk.Text(
            text_frame, wrap=tk.WORD, font=("Courier New", 10), padx=8, pady=8
        )
        scrollbar = ttk.Scrollbar(
            text_frame, orient=tk.VERTICAL, command=stats_text.yview
        )
        stats_text.configure(yscrollcommand=scrollbar.set)
        stats_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        stats_info = (
            "STATISTIK DATA\n"
            + "=" * 55
            + f"\nJumlah baris: {len(self.current_data)}"
            + f"\nJumlah kolom: {len(self.current_data.columns)}\n\n"
        )

        for column in numeric_columns:
            values = self.current_data[column].dropna()
            stats_info += f"KOLOM: {column}\n" + "-" * 35 + "\n"
            if values.empty:
                stats_info += "Tidak ada nilai numerik yang valid.\n\n"
                continue
            stats_info += (
                f"Count : {values.count()}\n"
                f"Mean  : {values.mean():.4f}\n"
                f"Std   : {values.std():.4f}\n"
                f"Min   : {values.min():.4f}\n"
                f"25%   : {values.quantile(0.25):.4f}\n"
                f"50%   : {values.median():.4f}\n"
                f"75%   : {values.quantile(0.75):.4f}\n"
                f"Max   : {values.max():.4f}\n\n"
            )

        stats_text.insert(tk.END, stats_info)
        stats_text.config(state=tk.DISABLED)

    def show_data_info(self):
        if self.current_data is None:
            messagebox.showwarning(
                "Peringatan", "Tidak ada data yang dimuat!"
            )
            return

        rows, columns = self.current_data.shape
        numeric_count = len(
            self.current_data.select_dtypes(include=[np.number]).columns
        )
        text_count = len(
            self.current_data.select_dtypes(include=["object", "string"]).columns
        )
        datetime_count = len(
            self.current_data.select_dtypes(
                include=["datetime", "datetimetz"]
            ).columns
        )

        info = (
            "INFORMASI DATA\n\n"
            f"Dimensi: {rows} baris × {columns} kolom\n"
            f"Kolom numerik: {numeric_count}\n"
            f"Kolom teks: {text_count}\n"
            f"Kolom tanggal/waktu: {datetime_count}\n\n"
            "KOLOM YANG TERSEDIA:\n"
            + ", ".join(map(str, self.current_data.columns.tolist()))
            + "\n\nSAMPLE DATA (5 baris pertama):\n"
            + self.current_data.head().to_string()
        )
        messagebox.showinfo("Informasi Data", info)

    def show_shortcuts(self):
        shortcuts = (
            "KEYBOARD SHORTCUTS:\n\n"
            "Ctrl+O - Load Data CSV\n"
            "Ctrl+G - Generate Sample Data\n"
            "Ctrl+S - Save Plot\n"
            "Ctrl+E - Export Data CSV\n"
            "Ctrl+Q - Exit Application\n"
            "F5 - Refresh Plot\n"
            "Esc - Clear Annotations\n\n"
            "MOUSE INTERACTION:\n"
            "- Klik plot saat Interactive Mode aktif untuk menambah annotation\n"
            "- Gunakan toolbar untuk zoom, pan, dan navigasi plot"
        )
        messagebox.showinfo("Keyboard Shortcuts", shortcuts)

    def show_about(self):
        about_text = (
            "DATA VISUALIZER v1.0\n\n"
            "Aplikasi visualisasi fungsi matematika dan data yang dibuat dengan:\n"
            "- Python 3.x\n"
            "- Tkinter (GUI Framework)\n"
            "- Matplotlib (Plotting Library)\n"
            "- NumPy & Pandas (Data Processing)\n\n"
            "Fitur Utama:\n"
            "✓ Visualisasi fungsi matematika\n"
            "✓ Import dan visualisasi data CSV\n"
            "✓ Line, scatter, bar, histogram, dan box plot\n"
            "✓ Multiple subplot dan simulasi real-time\n"
            "✓ Interactive annotations\n"
            "✓ Export plot dan data CSV\n"
            "✓ Tema, color scheme, dan grid\n"
            "✓ Statistik, informasi data, dan keyboard shortcuts\n\n"
            "Developed for educational purposes."
        )
        messagebox.showinfo("About Data Visualizer", about_text)

    def safe_execute(self, func, error_message="Terjadi kesalahan"):
        """Menjalankan fungsi dan menampilkan pesan error yang mudah dipahami."""
        try:
            return func()
        except Exception as error:
            details = f"{error_message}\n\nDetail teknis:\n{error}"
            messagebox.showerror("Error", details)
            self.update_status(f"Error: {error_message}")
            return None

    def validate_data_requirements(self, min_numeric_cols=1):
        """Memastikan data tersedia dan memiliki kolom numerik yang dibutuhkan."""
        if self.current_data is None:
            messagebox.showwarning(
                "Data diperlukan", "Silakan load atau generate data terlebih dahulu."
            )
            return False

        numeric_columns = self.current_data.select_dtypes(
            include=[np.number]
        ).columns
        if len(numeric_columns) < min_numeric_cols:
            messagebox.showwarning(
                "Data tidak mencukupi",
                f"Diperlukan minimal {min_numeric_cols} kolom numerik."
            )
            return False
        return True

    def on_closing(self):
        if messagebox.askokcancel(
            "Keluar", "Apakah Anda yakin ingin keluar dari aplikasi?"
        ):
            self.on_close()

    # =========================================================
    # STATUS BAR DAN PERFORMANCE
    # =========================================================
    def setup_status_bar(self):
        self.status_bar = tk.Frame(self.root, bg="gray", height=30)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        self.status_bar.pack_propagate(False)

        self.status_label = tk.Label(
            self.status_bar, text="Ready",
            bg="gray", fg="white", font=("Arial", 9)
        )
        self.status_label.pack(side=tk.LEFT, padx=10, pady=5)

        self.perf_label = tk.Label(
            self.status_bar, text="",
            bg="gray", fg="white", font=("Arial", 9)
        )
        self.perf_label.pack(side=tk.RIGHT, padx=10, pady=5)

    def update_status(self, message):
        if hasattr(self, "status_label"):
            self.status_label.config(text=message)
            self.root.update_idletasks()

    def update_performance_info(self, start_time):
        duration = (time.perf_counter() - start_time) * 1000
        if hasattr(self, "perf_label"):
            self.perf_label.config(text=f"Render time: {duration:.1f} ms")

    # =========================================================
    # CANVAS DAN PENUTUPAN APLIKASI
    # =========================================================
    def setup_plot(self):
        self.fig = Figure(
            figsize=(7, 5), dpi=100, facecolor="white"
        )
        self.ax = self.fig.add_subplot(111)

        self.canvas = FigureCanvasTkAgg(
            self.fig, master=self.plot_frame
        )
        self.canvas.get_tk_widget().pack(
            side=tk.TOP, fill=tk.BOTH, expand=True
        )

        self.toolbar = NavigationToolbar2Tk(
            self.canvas, self.plot_frame
        )
        self.toolbar.update()

        self.update_plot()

    def finish_plot(self, status_message=None):
        self.fig.tight_layout()
        self.canvas.draw_idle()
        if status_message:
            self.update_status(status_message)

    def on_close(self):
        self.stop_realtime()
        if self.click_cid is not None:
            try:
                self.canvas.mpl_disconnect(self.click_cid)
            except Exception:
                pass
        try:
            self.sidebar_canvas.unbind_all("<MouseWheel>")
        except Exception:
            pass
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = DataVisualizer(root)
    root.mainloop()
