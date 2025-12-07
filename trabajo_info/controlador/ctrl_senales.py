from PyQt5.QtWidgets import QFileDialog, QMessageBox, QVBoxLayout
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from modelo.modelo_senales import ModeloSenales
from modelo.mysql_manager import MySQLManager


class CtrlSenales:
    """
    Controla la pestaña 'Señales':
    - Carga un archivo .mat
    - Calcula FFT y muestra tabla de frecuencias dominantes
    - Grafica espectro de un canal
    - Grafica histograma de desviación estándar
    """

    def __init__(self, vista_main):
        self.main = vista_main
        self.modelo = ModeloSenales()
        self.db = MySQLManager()

        self.canvas_canal = None
        self.canvas_histo = None

        self.main.CargarMAT.clicked.connect(self.cargar_mat)
        self.main.botonGraficarCanal.clicked.connect(self.graficar_canal)
        self.main.botonGraficarHisto.clicked.connect(self.graficar_histograma)

    # ---------- carga ----------
    def cargar_mat(self):
        ruta, _ = QFileDialog.getOpenFileName(
            self.main,
            "Seleccionar archivo .mat",
            filter="Archivos MAT (*.mat)"
        )
        if not ruta:
            return

        self.modelo.cargar_mat(ruta)
        self.db.registrar_actividad(f"Carga de archivo .mat: {ruta}")

        frecs = self.modelo.frecuencias_dominantes()
        self.main.tablaFrecuencias.setRowCount(len(frecs))
        self.main.tablaFrecuencias.setColumnCount(3)
        self.main.tablaFrecuencias.setHorizontalHeaderLabels(
            ["Canal", "Frecuencia dominante (Hz)", "Amplitud"]
        )

        from PyQt5.QtWidgets import QTableWidgetItem
        for i, (canal, fmax, amax) in enumerate(frecs):
            self.main.tablaFrecuencias.setItem(i, 0, QTableWidgetItem(str(canal)))
            self.main.tablaFrecuencias.setItem(i, 1, QTableWidgetItem(f"{fmax:.2f}"))
            self.main.tablaFrecuencias.setItem(i, 2, QTableWidgetItem(f"{amax:.2f}"))

        self.main.ComboBoxCanal.clear()
        for i in range(self.modelo.num_canales()):
            self.main.ComboBoxCanal.addItem(f"Canal {i}")

        QMessageBox.information(self.main, "Señales", "Archivo .mat cargado correctamente.")

    # ---------- gráficas ----------
    def _get_canvas(self, widget, antiguo_canvas):
        if antiguo_canvas is not None:
            layout = antiguo_canvas.parent().layout()
            if layout is not None:
                layout.removeWidget(antiguo_canvas)
            antiguo_canvas.setParent(None)

        fig = Figure(figsize=(4, 3))
        canvas = FigureCanvas(fig)
        layout = widget.layout()
        if layout is None:
            layout = QVBoxLayout(widget)
            widget.setLayout(layout)
        layout.addWidget(canvas)
        return canvas

    def graficar_canal(self):
        if self.modelo.ecg is None:
            QMessageBox.warning(self.main, "Señales", "Primero carga un archivo .mat.")
            return

        idx_canal = self.main.ComboBoxCanal.currentIndex()
        if idx_canal < 0:
            QMessageBox.warning(self.main, "Señales", "Selecciona un canal.")
            return

        freqs, spec = self.modelo.fft_canal(idx_canal)

        self.canvas_canal = self._get_canvas(self.main.widgetGraficaCanal, self.canvas_canal)
        ax = self.canvas_canal.figure.subplots()
        ax.clear()
        ax.plot(freqs, spec)
        ax.set_xlabel("Frecuencia (Hz)")
        ax.set_ylabel("Amplitud")
        ax.set_title(f"Espectro FFT - Canal {idx_canal}")
        self.canvas_canal.draw()

    def graficar_histograma(self):
        if self.modelo.ecg is None:
            QMessageBox.warning(self.main, "Señales", "Primero carga un archivo .mat.")
            return

        eje_texto = self.main.ComboBoxEje.currentText()
        if "0" in eje_texto:
            eje = 0
        else:
            eje = 1

        std_vals = self.modelo.desviacion_estandar(eje)

        self.canvas_histo = self._get_canvas(
            self.main.widgetGraficaHistograma, self.canvas_histo
        )
        ax = self.canvas_histo.figure.subplots()
        ax.clear()
        ax.bar(range(len(std_vals)), std_vals)
        ax.set_xlabel("Índice")
        ax.set_ylabel("Desviación estándar")
        ax.set_title(f"Histograma de σ (eje {eje})")
        self.canvas_histo.draw()
