from PyQt5.QtGui import QImage, QPixmap
from modelo.modelo_imagenes import ModeloImagenes
from modelo.mysql_manager import MySQLManager


class CtrlVisor3D:
    """
    Controla la ventana visor3D:
    - Carga volúmenes DICOM o NIFTI
    - Configura sliders axial/sagital/coronal
    - Muestra los cortes en los QLabel correspondientes
    - Genera MIP
    """

    def __init__(self, vista):
        self.vista = vista
        self.modelo = ModeloImagenes()
        self.db = MySQLManager()

        self.vista.SliderAxial.valueChanged.connect(self.actualizar_axial)
        self.vista.SliderSagital.valueChanged.connect(self.actualizar_sagital)
        self.vista.SliderCoronal.valueChanged.connect(self.actualizar_coronal)
        self.vista.MIP.clicked.connect(self.generar_mip)

    # ----------- carga de volumen -----------
    def cargar_dicom(self, carpeta):
        vol = self.modelo.cargar_dicom_desde_carpeta(carpeta, aplicar_hu=True)
        self.modelo.guardar_metadata_csv()
        self._despues_de_cargar(vol)
        self.db.registrar_actividad(f"Carga de estudio DICOM desde carpeta: {carpeta}")

    def cargar_nifti(self, ruta):
        vol = self.modelo.cargar_nifti(ruta)
        self.modelo.guardar_metadata_csv()
        self._despues_de_cargar(vol)
        self.db.registrar_actividad(f"Carga de estudio NIFTI: {ruta}")

    def _despues_de_cargar(self, volumen):
        Z, Y, X = volumen.shape
        self.vista.SliderAxial.setMaximum(Z - 1)
        self.vista.SliderSagital.setMaximum(X - 1)
        self.vista.SliderCoronal.setMaximum(Y - 1)

        self.vista.SliderAxial.setValue(Z // 2)
        self.vista.SliderSagital.setValue(X // 2)
        self.vista.SliderCoronal.setValue(Y // 2)

        self.actualizar_axial(self.vista.SliderAxial.value())
        self.actualizar_sagital(self.vista.SliderSagital.value())
        self.actualizar_coronal(self.vista.SliderCoronal.value())

    # ----------- actualización de cortes -----------
    def _mostrar(self, img, label):
        h, w = img.shape
        qimg = QImage(img.data, w, h, w, QImage.Format_Grayscale8)
        label.setPixmap(QPixmap.fromImage(qimg.copy()))

    def actualizar_axial(self, idx):
        if self.modelo.volumen is None:
            return
        img = self.modelo.corte_axial(idx)
        self._mostrar(img, self.vista.Axial)

    def actualizar_sagital(self, idx):
        if self.modelo.volumen is None:
            return
        img = self.modelo.corte_sagital(idx)
        self._mostrar(img, self.vista.Sagital)

    def actualizar_coronal(self, idx):
        if self.modelo.volumen is None:
            return
        img = self.modelo.corte_coronal(idx)
        self._mostrar(img, self.vista.Coronal)

    def generar_mip(self):
        if self.modelo.volumen is None:
            return
        mip = self.modelo.generar_mip()
        self._mostrar(mip, self.vista.ImagenMIP)
        self.db.registrar_actividad("Generación de imagen MIP")
