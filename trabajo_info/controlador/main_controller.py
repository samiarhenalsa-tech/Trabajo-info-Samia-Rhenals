import sys
from PyQt5.QtWidgets import QApplication

from vista.ventana_principal import VentanaPrincipal
from controlador.ctrl_camara import CtrlCamara
from controlador.ctrl_imagenes import CtrlImagenes
from controlador.ctrl_senales import CtrlSenales
from controlador.ctrl_csv import CtrlCSV


class MainController:
    """
    Orquesta toda la aplicación:
    - Ventana principal con sus pestañas
    - Controladores: cámara, imágenes, señales y CSV
    """

    def __init__(self):
        self.app = QApplication(sys.argv)
        self.vista = VentanaPrincipal()

        # Crear controladores por pestaña
        self.ctrl_camara = CtrlCamara(self.vista)
        self.ctrl_imagenes = CtrlImagenes(self.vista)
        self.ctrl_senales = CtrlSenales(self.vista)
        self.ctrl_csv = CtrlCSV(self.vista)

    def ejecutar(self):
        self.vista.show()
        sys.exit(self.app.exec_())
