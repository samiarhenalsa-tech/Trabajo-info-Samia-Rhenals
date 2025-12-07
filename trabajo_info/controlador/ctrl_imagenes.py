import pydicom
from PyQt5.QtWidgets import QFileDialog, QMessageBox, QDialog, QLabel, QHBoxLayout
from PyQt5.QtGui import QImage, QPixmap

from modelo.modelo_imagenes import ModeloImagenes
from modelo.mysql_manager import MySQLManager
from controlador.ctrl_visor3D import CtrlVisor3D
from vista.visor3D import Visor3D


class CtrlImagenes:
    """
    Controla la pestaña 'Imagenes':
    - Carga DICOM/NIFTI y abre el visor3D (punto 4 volumen)
    - Carga JPG/PNG/DICOM 2D y aplica procesamiento básico (OpenCV)
    """

    def __init__(self, vista_main):
        self.main = vista_main
        self.modelo_2d = ModeloImagenes()
        self.db = MySQLManager()

        # Ventana visor3D independiente
        self.visor3d = Visor3D()
        self.ctrl_visor3d = CtrlVisor3D(self.visor3d)

        self.imagen_original_2d = None
        self.imagen_procesada_2d = None

        if hasattr(self.main, "VistaPreviaImagen"):
            self.main.VistaPreviaImagen.setScaledContents(True)

        # Conexión de botones
        self.main.BotonCargarImagen.clicked.connect(self.cargar_imagen)
        self.main.AbrirVisor3D.clicked.connect(self.mostrar_visor3d)

        self.main.Normalizar.clicked.connect(self.aplicar_normalizacion)
        self.main.Filtrar.clicked.connect(self.aplicar_filtrado)
        self.main.Binarizar.clicked.connect(self.aplicar_binarizacion_otsu)
        self.main.Umbralizar.clicked.connect(self.aplicar_umbralizacion_simple)
        self.main.Morfologia.clicked.connect(self.aplicar_morfologia)
        self.main.DeteccionBordes.clicked.connect(self.aplicar_bordes_canny)
        self.main.Comparar.clicked.connect(self.mostrar_comparacion)

    # ----------------- carga -----------------
    def cargar_imagen(self):
        msg = QMessageBox.question(
            self.main,
            "Tipo de imagen",
            "¿Quieres cargar una carpeta DICOM (estudio 3D)?\n\n"
            "Sí -> Carpeta DICOM\n"
            "No -> Archivo (NIFTI / DICOM 2D / JPG / PNG)",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if msg == QMessageBox.Yes:
            carpeta = QFileDialog.getExistingDirectory(
                self.main, "Seleccione la carpeta con archivos DICOM"
            )
            if carpeta:
                self.ctrl_visor3d.cargar_dicom(carpeta)
                self.visor3d.show()
                Z, _, _ = self.ctrl_visor3d.modelo.obtener_dimensiones()
                prev = self.ctrl_visor3d.modelo.corte_axial(Z // 2)
                self._mostrar_array_en_label(prev, self.main.VistaPreviaImagen)
        else:
            ruta, _ = QFileDialog.getOpenFileName(
                self.main,
                "Seleccionar imagen",
                filter=(
                    "Imágenes médicas (*.nii *.nii.gz *.dcm);;"
                    "Imágenes 2D (*.jpg *.jpeg *.png);;Todos los archivos (*)"
                ),
            )
            if ruta:
                ruta_lower = ruta.lower()
                if ruta_lower.endswith((".nii", ".nii.gz")):
                    self.ctrl_visor3d.cargar_nifti(ruta)
                    self.visor3d.show()
                    Z, _, _ = self.ctrl_visor3d.modelo.obtener_dimensiones()
                    prev = self.ctrl_visor3d.modelo.corte_axial(Z // 2)
                    self._mostrar_array_en_label(prev, self.main.VistaPreviaImagen)
                elif ruta_lower.endswith(".dcm"):
                    self._cargar_dicom_2d(ruta)
                else:
                    self._cargar_imagen_2d(ruta)

    def _cargar_dicom_2d(self, ruta):
        ds = pydicom.dcmread(ruta)
        img = ds.pixel_array
        img = self.modelo_2d.normalizar_imagen_2d(img)
        self.imagen_original_2d = img
        self.imagen_procesada_2d = img.copy()
        self._mostrar_array_en_label(img, self.main.VistaPreviaImagen)
        self.db.registrar_actividad(f"Carga de DICOM 2D: {ruta}")

    def _cargar_imagen_2d(self, ruta):
        img = self.modelo_2d.cargar_imagen_2d(ruta)
        img = self.modelo_2d.normalizar_imagen_2d(img)
        self.imagen_original_2d = img
        self.imagen_procesada_2d = img.copy()
        self._mostrar_array_en_label(img, self.main.VistaPreviaImagen)
        self.db.registrar_actividad(f"Carga de imagen 2D: {ruta}")

    def mostrar_visor3d(self):
        self.visor3d.show()

    # ----------------- procesamiento 2D -----------------
    def _hay_imagen(self):
        if self.imagen_procesada_2d is None:
            QMessageBox.warning(
                self.main, "Sin imagen", "Primero debes cargar una imagen 2D."
            )
            return False
        return True

    def aplicar_normalizacion(self):
        if not self._hay_imagen():
            return
        self.imagen_procesada_2d = self.modelo_2d.normalizar_imagen_2d(
            self.imagen_procesada_2d
        )
        self._mostrar_array_en_label(self.imagen_procesada_2d, self.main.VistaPreviaImagen)

    def aplicar_filtrado(self):
        if not self._hay_imagen():
            return
        self.imagen_procesada_2d = self.modelo_2d.filtrar_gaussiano(
            self.imagen_procesada_2d
        )
        self._mostrar_array_en_label(self.imagen_procesada_2d, self.main.VistaPreviaImagen)

    def aplicar_binarizacion_otsu(self):
        if not self._hay_imagen():
            return
        self.imagen_procesada_2d = self.modelo_2d.binarizacion_otsu(
            self.imagen_procesada_2d
        )
        self._mostrar_array_en_label(self.imagen_procesada_2d, self.main.VistaPreviaImagen)

    def aplicar_umbralizacion_simple(self):
        if not self._hay_imagen():
            return
        self.imagen_procesada_2d = self.modelo_2d.umbralizar(
            self.imagen_procesada_2d, 128
        )
        self._mostrar_array_en_label(self.imagen_procesada_2d, self.main.VistaPreviaImagen)

    def aplicar_morfologia(self):
        if not self._hay_imagen():
            return
        er = self.modelo_2d.erosion(self.imagen_procesada_2d)
        self.imagen_procesada_2d = self.modelo_2d.dilatacion(er)
        self._mostrar_array_en_label(self.imagen_procesada_2d, self.main.VistaPreviaImagen)

    def aplicar_bordes_canny(self):
        if not self._hay_imagen():
            return
        self.imagen_procesada_2d = self.modelo_2d.bordes_canny(
            self.imagen_procesada_2d, 100, 200
        )
        self._mostrar_array_en_label(self.imagen_procesada_2d, self.main.VistaPreviaImagen)

    # ----------------- comparación -----------------
    def mostrar_comparacion(self):
        if self.imagen_original_2d is None or self.imagen_procesada_2d is None:
            QMessageBox.warning(
                self.main, "Sin datos", "Debes cargar/procesar una imagen antes."
            )
            return

        dlg = QDialog(self.main)
        dlg.setWindowTitle("Comparación original / procesada")
        layout = QHBoxLayout(dlg)

        lbl_orig = QLabel()
        lbl_proc = QLabel()
        lbl_orig.setScaledContents(True)
        lbl_proc.setScaledContents(True)
        lbl_orig.setFixedSize(256, 256)
        lbl_proc.setFixedSize(256, 256)

        self._mostrar_array_en_label(self.imagen_original_2d, lbl_orig)
        self._mostrar_array_en_label(self.imagen_procesada_2d, lbl_proc)

        layout.addWidget(lbl_orig)
        layout.addWidget(lbl_proc)
        dlg.setLayout(layout)
        dlg.exec_()

    # ----------------- utilidad -----------------
    @staticmethod
    def _mostrar_array_en_label(arr, label):
        h, w = arr.shape
        qimg = QImage(arr.data, w, h, w, QImage.Format_Grayscale8)
        label.setPixmap(QPixmap.fromImage(qimg.copy()))
