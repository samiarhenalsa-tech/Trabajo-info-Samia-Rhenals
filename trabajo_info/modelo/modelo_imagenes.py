import os
import csv
from typing import Optional, Tuple

import numpy as np
import pydicom
import nibabel as nib
import cv2


class ModeloImagenes:
    """
    MODELO DEL PUNTO 4

    - Carga imágenes DICOM, NIFTI, JPG, PNG
    - Convierte estudios DICOM de TC a Hounsfield Units (HU)
    - Extrae metadatos de paciente/estudio y los guarda en un CSV
    - Genera cortes axial / sagital / coronal y MIP
    - Aplica operaciones básicas con OpenCV para imágenes 2D
    """

    def __init__(self):
        self.volumen: Optional[np.ndarray] = None
        self.spacing: Optional[Tuple[float, float, float]] = None
        self.meta_primera_imagen = None

    # ---------- CARGA DICOM / NIFTI / 2D ----------
    def cargar_dicom_desde_carpeta(self, folder_path: str, aplicar_hu: bool = True):
        archivos = [
            os.path.join(folder_path, f)
            for f in os.listdir(folder_path)
            if f.lower().endswith(".dcm")
        ]
        if not archivos:
            raise FileNotFoundError("No se encontraron archivos .dcm en la carpeta.")

        slices = [pydicom.dcmread(fp) for fp in archivos]

        try:
            slices.sort(key=lambda s: int(s.InstanceNumber))
        except Exception:
            try:
                slices.sort(key=lambda s: float(s.SliceLocation))
            except Exception:
                pass

        self.meta_primera_imagen = slices[0]

        volumen = np.stack([s.pixel_array for s in slices]).astype(np.int16)

        dz = float(getattr(slices[0], "SliceThickness", 1.0))
        try:
            dy, dx = [float(x) for x in slices[0].PixelSpacing]
        except Exception:
            dy = dx = 1.0
        self.spacing = (dz, dy, dx)

        if aplicar_hu:
            slope = float(getattr(slices[0], "RescaleSlope", 1.0))
            intercept = float(getattr(slices[0], "RescaleIntercept", 0.0))
            volumen = volumen * slope + intercept

        self.volumen = volumen.astype(np.int16)
        return self.volumen

    def cargar_nifti(self, file_path: str):
        img = nib.load(file_path)
        data = img.get_fdata()
        self.meta_primera_imagen = img.header
        self.spacing = img.header.get_zooms()[:3]

        if data.ndim == 4:
            data = data[..., 0]

        if data.shape[2] < data.shape[0]:
            data = np.transpose(data, (2, 0, 1))

        self.volumen = data.astype(np.float32)
        return self.volumen

    def cargar_imagen_2d(self, file_path: str) -> np.ndarray:
        img = cv2.imread(file_path, cv2.IMREAD_GRAYSCALE)
        if img is None:
            raise FileNotFoundError("No se pudo cargar la imagen 2D.")
        return img

    # ---------- METADATOS A CSV ----------
    def guardar_metadata_csv(self, ruta_csv: str = "resultados/metadata_imagenes.csv"):
        if self.meta_primera_imagen is None:
            raise RuntimeError("No hay metadatos cargados todavía.")

        carpeta = os.path.dirname(ruta_csv)
        if carpeta:
            os.makedirs(carpeta, exist_ok=True)

        campos = [
            "PatientName",
            "PatientID",
            "PatientSex",
            "PatientAge",
            "StudyDate",
            "StudyTime",
            "StudyDescription",
            "Modality",
            "SeriesDescription",
        ]

        if isinstance(self.meta_primera_imagen, pydicom.dataset.FileDataset):
            fila = {c: str(getattr(self.meta_primera_imagen, c, "")) for c in campos}
        else:
            fila = {c: "" for c in campos}
            fila["StudyDescription"] = "NIFTI file"
            fila["Modality"] = "N/A"

        existe = os.path.exists(ruta_csv)
        with open(ruta_csv, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=campos)
            if not existe:
                writer.writeheader()
            writer.writerow(fila)

    # ---------- CORTES 3D ----------
    def _verificar_volumen(self):
        if self.volumen is None:
            raise RuntimeError("No hay volumen cargado. Cargue un DICOM o NIFTI primero.")

    def obtener_dimensiones(self):
        self._verificar_volumen()
        return self.volumen.shape  # (Z, Y, X)

    def _normalizar(self, img):
        img = img.astype(np.float32)
        mn, mx = float(np.min(img)), float(np.max(img))
        if mx - mn < 1e-6:
            return np.zeros_like(img, dtype=np.uint8)
        img = (img - mn) / (mx - mn)
        return (img * 255).astype(np.uint8)

    def corte_axial(self, idx):
        self._verificar_volumen()
        idx = np.clip(idx, 0, self.volumen.shape[0] - 1)
        return self._normalizar(self.volumen[idx, :, :])

    def corte_coronal(self, idx):
        self._verificar_volumen()
        idx = np.clip(idx, 0, self.volumen.shape[1] - 1)
        return self._normalizar(self.volumen[:, idx, :])

    def corte_sagital(self, idx):
        self._verificar_volumen()
        idx = np.clip(idx, 0, self.volumen.shape[2] - 1)
        return self._normalizar(self.volumen[:, :, idx])

    def generar_mip(self):
        self._verificar_volumen()
        mip = np.max(self.volumen, axis=0)
        return self._normalizar(mip)

    # ---------- PROCESAMIENTO 2D ----------
    def normalizar_imagen_2d(self, img):
        return self._normalizar(img)

    def filtrar_gaussiano(self, img, ksize=5):
        return cv2.GaussianBlur(img, (ksize, ksize), 0)

    def binarizacion_otsu(self, img):
        _, binary = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return binary

    def umbralizar(self, img, thresh=128):
        _, binary = cv2.threshold(img, thresh, 255, cv2.THRESH_BINARY)
        return binary

    def erosion(self, img, ksize=3):
        k = np.ones((ksize, ksize), np.uint8)
        return cv2.erode(img, k, 1)

    def dilatacion(self, img, ksize=3):
        k = np.ones((ksize, ksize), np.uint8)
        return cv2.dilate(img, k, 1)

    def bordes_canny(self, img, t1=100, t2=200):
        return cv2.Canny(img, t1, t2)
