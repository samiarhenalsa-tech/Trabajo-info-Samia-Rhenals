import os
from PyQt5 import uic
from PyQt5.QtWidgets import QMainWindow


class VentanaPrincipal(QMainWindow):
    def __init__(self):
        super().__init__()
        ruta_ui = os.path.join(os.path.dirname(__file__), "ventana_principal.ui")
        uic.loadUi(ruta_ui, self)

        # Ajustes visuales útiles
        if hasattr(self, "Camara"):
            self.Camara.setScaledContents(True)
        if hasattr(self, "VistaPreviaImagen"):
            self.VistaPreviaImagen.setScaledContents(True)
