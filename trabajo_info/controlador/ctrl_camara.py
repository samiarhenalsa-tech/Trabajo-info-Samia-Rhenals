import os
import datetime
import cv2
from PyQt5.QtGui import QImage, QPixmap
from modelo.mysql_manager import MySQLManager


class CtrlCamara:
    """
    Controla la pestaña 'Inicio':
    - Captura una imagen desde la cámara web al pulsar 'BotonCapturarFoto'
    - Muestra la foto en el QLabel 'Camara'
    - Guarda la captura en la carpeta 'capturas'
    - Registra la actividad en MySQL
    """

    def __init__(self, vista):
        self.vista = vista
        self.db = MySQLManager()

        if hasattr(self.vista, "BotonCapturarFoto"):
            self.vista.BotonCapturarFoto.clicked.connect(self.capturar_imagen)

    def capturar_imagen(self):
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            self.vista.Camara.setText("No se pudo abrir la cámara")
            return

        ret, frame = cap.read()
        cap.release()

        if not ret:
            self.vista.Camara.setText("Error al capturar imagen")
            return

        # Mostrar en el QLabel
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = frame_rgb.shape
        bytes_per_line = ch * w
        qimg = QImage(frame_rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
        self.vista.Camara.setPixmap(QPixmap.fromImage(qimg.copy()))

        # Guardar en carpeta 'capturas'
        os.makedirs("capturas", exist_ok=True)
        nombre = datetime.datetime.now().strftime("captura_%Y%m%d_%H%M%S.png")
        ruta = os.path.join("capturas", nombre)
        cv2.imwrite(ruta, frame)

        # Registrar actividad
        self.db.registrar_actividad(f"Captura de imagen desde cámara: {ruta}")
