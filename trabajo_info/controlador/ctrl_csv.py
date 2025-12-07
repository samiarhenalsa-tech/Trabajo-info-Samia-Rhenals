from PyQt5.QtWidgets import QFileDialog, QMessageBox, QVBoxLayout, QTableWidgetItem
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from modelo.modelo_tabular import ModeloTabular
from modelo.mysql_manager import MySQLManager


class CtrlCSV:
    """
    Controla la pestaña 'CVS':
    - Carga un archivo CSV
    - Muestra los datos en tablaDatosCSV
    - Permite escoger hasta 4 columnas y graficarlas en widgetGraficas
    """

    def __init__(self, vista_main):
        self.main = vista_main
        self.modelo = ModeloTabular()
        self.db = MySQLManager()
        self.canvas = None

        self.main.botonCargarCSV.clicked.connect(self.cargar_csv)
        self.main.botonGraficarCols.clicked.connect(self.graficar_columnas)

    def cargar_csv(self):
        ruta, _ = QFileDialog.getOpenFileName(
            self.main,
            "Seleccionar CSV",
            filter="Archivos CSV (*.csv)"
        )
        if not ruta:
            return

        self.modelo.cargar_csv(ruta)
        self.db.registrar_actividad(f"Carga de CSV: {ruta}")

        headers, rows = self.modelo.datos_tabla()
        self.main.tablaDatosCSV.setColumnCount(len(headers))
        self.main.tablaDatosCSV.setRowCount(len(rows))
        self.main.tablaDatosCSV.setHorizontalHeaderLabels(headers)

        for i, fila in enumerate(rows):
            for j, val in enumerate(fila):
                self.main.tablaDatosCSV.setItem(i, j, QTableWidgetItem(str(val)))

        cols_num = self.modelo.columnas_numericas()
        for combo in (
            self.main.comboBoxCol1,
            self.main.comboBoxCol2,
            self.main.comboBoxCol3,
            self.main.comboBoxCol4,
        ):
            combo.clear()
            combo.addItem("")
            for c in cols_num:
                combo.addItem(c)

        QMessageBox.information(self.main, "CSV", "Archivo CSV cargado correctamente.")

    def graficar_columnas(self):
        columnas = [
            self.main.comboBoxCol1.currentText(),
            self.main.comboBoxCol2.currentText(),
            self.main.comboBoxCol3.currentText(),
            self.main.comboBoxCol4.currentText(),
        ]
        columnas = [c for c in columnas if c]

        if not columnas:
            QMessageBox.warning(self.main, "CSV", "Selecciona al menos una columna.")
            return

        datos = self.modelo.datos_columnas(columnas)

        if self.canvas is not None:
            layout = self.canvas.parent().layout()
            if layout is not None:
                layout.removeWidget(self.canvas)
            self.canvas.setParent(None)

        fig = Figure(figsize=(4, 3))
        self.canvas = FigureCanvas(fig)
        layout = self.main.widgetGraficas.layout()
        if layout is None:
            layout = QVBoxLayout(self.main.widgetGraficas)
            self.main.widgetGraficas.setLayout(layout)
        layout.addWidget(self.canvas)

        ax = self.canvas.figure.subplots()
        ax.clear()

        for nombre, valores in datos.items():
            ax.plot(range(len(valores)), valores, label=nombre)

        ax.set_xlabel("Índice")
        ax.set_ylabel("Valor")
        ax.set_title("Columnas seleccionadas")
        ax.legend()
        self.canvas.draw()
